# QtC v1.1.0-dev — transport.py  (built 2027-01-01)
# QtC — A multi-modem BBS mail client for amateur radio.
# Connects to LinBPQ/BPQ32 nodes over RF modems, packet, and Telnet.
#
# Copyright (C) 2025-2027 Bill Johnson, KC9MTP
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.
import re
import socket
import struct
import time
import threading

# PTT is optional — only imported when a PTTController is attached
try:
    from ptt import PTTController
except ImportError:
    PTTController = None

# Codecs offered for decoding BBS content. utf-8 is the default; cp437 and
# cp850 are the DOS "OEM" code pages used by bulletins with 8-bit ASCII
# box-drawing / block graphics. All are single-byte (cp437/cp850) or
# self-synchronizing (utf-8), so per-chunk decoding in the reader is safe.
SUPPORTED_TEXT_CODECS = ("utf-8", "cp437", "cp850")

# Security review 2026-11-23, #6: nothing used to bound what a station
# could make QtC buffer. A host streaming text with no prompt grew the
# receive buffer forever, and the silence-based timeout never fired while
# bytes kept coming. 2 MB is hours of RF airtime and far beyond
# any real BBS reply; past it the oldest bytes are dropped (the prompt we
# wait for is at the end), and a read waiting on a prompt gives up as if
# it had timed out. Silence timeouts are unchanged.
MAX_RX_BUFFER = 2 * 1024 * 1024


class ConnectCancelled(ConnectionError):
    """The operator pressed Disconnect while a connect was still under way.
    Not an error: the GUI goes back to idle without an error box."""


def _capped(buf: bytes) -> bytes:
    return buf[-MAX_RX_BUFFER:] if len(buf) > MAX_RX_BUFFER else buf

def _validate_codec(codec: str) -> str:
    """Return a known-good codec name, defaulting to utf-8 for anything
    unrecognized so a typo in config.json can never break the data path."""
    name = (codec or "").strip().lower().replace("_", "-")
    return name if name in SUPPORTED_TEXT_CODECS else "utf-8"


# Characters a BBS prompt can end on with no CR/LF behind it: "Username:",
# "de N0CALL>", "<CR> = Continue..>". They only END A LINE when they are the
# last thing that arrived. Flushing on every one of them chopped ordinary
# sentences into pieces — LinBPQ's node line "MYNODE:N0CALL-7} Invalid
# command - Enter ? for command list" came out as three [RX] lines, and a
# subject line like "Re: tonight's net" split at the colon (Bill,
# 2026-09-20).
_PROMPT_ENDS = (">", ":", "?")


def _stream_rx_lines(text: str, line_buf: str, emit) -> str:
    """Feed newly arrived text through the [RX] line splitter and return
    the new partial-line buffer.

    A line flushes on CR/LF, or on a prompt character that is the last
    non-blank thing in `text` — so a prompt with nothing after it still
    shows the instant it lands, while a line split across two reads (or
    two AX.25 frames) is reassembled instead of being printed in pieces.
    A prompt arriving with trailing blanks ("Username: ") still counts.

    Display only. The receive buffer the protocol code matches against is
    filled separately by the caller and is not touched here, so changing
    what the user sees can never change what QtC reads.
    """
    for i, ch in enumerate(text):
        if ch in ("\r", "\n"):
            emit(line_buf.strip())
            line_buf = ""
        elif ch in _PROMPT_ENDS and not text[i + 1:].strip():
            emit((line_buf + ch).strip())
            line_buf = ""
        else:
            line_buf += ch
    return line_buf


class TelnetTransport:
    """
    Raw TCP transport replacing telnetlib (removed in Python 3.13).
    Handles basic Telnet IAC negotiation so LinBPQ doesn't get confused.
    """

    IAC  = bytes([255])
    DONT = bytes([254])
    DO   = bytes([253])
    WONT = bytes([252])
    WILL = bytes([251])

    # Terminal view only: print a half-line that has sat unfinished this
    # long with nothing new arriving. Catches prompts that end in neither
    # CR/LF nor > : ? — a BBS menu app's "Press [Enter] to restore
    # master menu loop configuration..." stayed hidden until Bill typed
    # something (2026-11-25). Telnet ONLY: the two halves of a TCP-split
    # line land milliseconds apart, so 2 s can never cut a real line in
    # two. RF frame gaps can run several seconds — the RF readers keep
    # the no-timer rule (Bill, 2026-11-26).
    PARTIAL_FLUSH_S = 2.0

    def __init__(self, host, port, timeout=30):
        self.host    = host
        self.port    = port
        self.timeout = timeout
        self.sock    = None
        self.connected = False
        self._buf  = b""
        self._lock = threading.Lock()      # protects self._buf
        # _terminal_mode controls whether the reader emits [RX] lines.
        # Reader thread itself is always running while the socket is open
        # (single-reader pattern — see _reader() docstring).
        self._terminal_mode   = False
        self._stop_reader     = threading.Event()
        self._reader_thread   = None
        self._log = None   # set by SessionWorker to emit [RX] log lines
        # Codec used to decode BBS content (terminal view + message bodies).
        # Default UTF-8; can be switched to cp437/cp850 so bulletins built
        # with DOS 8-bit ASCII box-drawing graphics render correctly.
        self._text_codec = "utf-8"
        # User-abort flag. Set from the GUI thread to break a blocking
        # read_until() immediately (e.g. bailing on a slow download) instead
        # of waiting out the multi-minute message timeout.
        self._abort = threading.Event()
        # The BBS hung up on its own (not after our sign-off). Set by
        # SessionWorker, like VaraTransport / AGWTransport, so the GUI
        # goes to Disconnected at once. Without it a LinBPQ Telnet port
        # with CloseOnDisconnect=1 dropped the socket after `d` on an
        # ATTACHed port and QtC sat "connected" with nothing behind it
        # until Bill typed `b` twice (2026-12-03).
        self._on_disconnected_cb = None
        self._closing = False   # our own sign-off is in progress
        # File data on a Telnet port, see set_binary().
        self._binary   = False
        self._after_cr = False  # the last byte received was a CR
        self._raw_port = False  # CRs arrive without an LF

    def disconnect_budget_secs(self) -> float:
        """Longest a clean disconnect() can take: closing a socket."""
        return 5.0

    def expect_close(self):
        """We are about to sign off: the BBS closing the socket is the
        answer, not news. Call BEFORE sending `b` — LinBPQ Telnet hangs
        up ~60 ms after it."""
        self._closing = True

    def set_binary(self, on: bool):
        """Carry bytes exactly, for a file transfer (YAPP). Turn on before
        the command that starts it, off when the line is text again.

        LinBPQ's ordinary Telnet port is made for typed lines (TelnetV6.c),
        and broke every YAPP download in three ways (found 2027-01-01):
          - It keeps what we send until a line ending comes, so YAPP's
            2-byte replies never reached the BBS. An LF after them sends
            them on, and LinBPQ drops the LF itself.
          - It puts an LF after every CR, in file data too: taken out again.
          - 255 is plain data there, not doubled and not a Telnet command.
        Its FBB port changes nothing either way. Which one this is shows in
        the text before: only the ordinary port has an LF after each CR."""
        self._binary = on

    def _from_binary(self, raw: bytes) -> bytes:
        """Take out the LF the ordinary port put after each CR."""
        if self._raw_port:
            return raw
        out = bytearray()
        for b in raw:
            if self._after_cr and b == 10:
                self._after_cr = False
                continue
            self._after_cr = b == 13
            out.append(b)
        return bytes(out)

    def _note_line_ends(self, text: bytes):
        """Remember whether this port's CRs come with an LF."""
        for b in text:
            if self._after_cr:
                self._raw_port = b not in (10, 0)
            self._after_cr = b == 13

    def _socket_gone(self) -> bool:
        """The socket has closed (the BBS hung up, or we did): whatever is
        buffered is all there will ever be. Caller holds self._lock."""
        return not self.connected

    def set_text_codec(self, codec: str):
        """Select the codec for decoding BBS content. Falls back to utf-8
        if the name is unknown so a bad config value can never crash I/O."""
        self._text_codec = _validate_codec(codec)

    def request_abort(self):
        """Break any in-progress read_until() right away (thread-safe)."""
        self._abort.set()

    def clear_abort(self):
        self._abort.clear()

    def abort_requested(self) -> bool:
        return self._abort.is_set()

    def set_terminal_mode(self, enabled: bool):
        """Toggle [RX] line streaming. Reader thread runs either way.
        Called by the session worker: False while it reads a reply itself
        (it logs that reply whole at the end), True when it is done."""
        self._auto_hold = not enabled
        self._terminal_mode = enabled

    def set_view_streaming(self, enabled: bool):
        """The GUI's view switch. While the worker holds streaming off for
        a read, only remember the wish: flipping it mid-read made the
        worker skip logging what it had already collected, so the first
        page of an LM vanished from Terminal and Debug (R3, 2026-12-06).
        The worker turns streaming back on when its read is done."""
        self._view_streaming = enabled
        if not getattr(self, "_auto_hold", False):
            self._terminal_mode = enabled

    def _reader(self):
        """
        Single-reader thread — the ONLY caller of recv() on self.sock.

        Buffers every incoming byte into self._buf under self._lock so
        read_until() / read_raw_bytes() can consume it without ever
        touching the socket directly. Eliminates the race where a
        background streamer and a foreground _expect() both call recv()
        on the same socket and end up with fragmented or duplicated lines.

        When _terminal_mode is True, also emits complete lines as [RX]
        log entries, via _stream_rx_lines: CR/LF, or a prompt character
        that is the last thing in the chunk. A line split across two
        recv() calls is reassembled, not printed in pieces. A half-line
        left waiting PARTIAL_FLUSH_S with no new data is printed anyway
        (CR-less prompts that end in some other character).
        """
        line_buf = ""
        last_rx = time.monotonic()

        def _emit_line(s: str):
            if s and self._log:
                self._log("RX", s)

        while not self._stop_reader.is_set():
            if not self.connected or self.sock is None:
                time.sleep(0.1)
                continue
            chunk = self._recv_chunk(timeout=0.5)
            if not chunk:
                # Print a held half-line after a quiet spell, or at once
                # if the BBS just closed the connection — one BBS menu app
                # hangs up 1 s after "Session Terminated", before the
                # timer, and the held text was silently lost (2026-11-26).
                if (line_buf.strip() and self._terminal_mode
                        and (not self.connected
                             or time.monotonic() - last_rx
                             >= self.PARTIAL_FLUSH_S)):
                    _emit_line(line_buf.strip())
                    line_buf = ""
                if not self.connected:
                    # The socket closed under us. Ours (disconnect() /
                    # sign-off) is already handled; anything else is the
                    # BBS hanging up — say so and tell the GUI, once.
                    self._remote_closed()
                    return
                continue
            last_rx = time.monotonic()
            with self._lock:
                self._buf = _capped(self._buf + chunk)
            if not self._terminal_mode:
                line_buf = ""
                continue
            text = chunk.decode(self._text_codec, errors="replace")
            line_buf = _stream_rx_lines(text, line_buf, _emit_line)

    def _remote_closed(self):
        """Reader thread: the socket closed and we did not close it."""
        if self._stop_reader.is_set() or self._closing:
            return
        if self._log:
            self._log("SYS", "The BBS closed the connection")
        if self._on_disconnected_cb:
            self._on_disconnected_cb()

    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        try:
            self.sock.connect((self.host, self.port))
            self.connected = True
        except (ConnectionRefusedError, OSError) as e:
            raise ConnectionError(
                f"Could not connect to {self.host}:{self.port} — {e}")
        # Start the single reader — owns recv() for the rest of the session
        self._stop_reader.clear()
        self._reader_thread = threading.Thread(
            target=self._reader, daemon=True, name="telnet-reader")
        self._reader_thread.start()

    def disconnect(self):
        self._stop_reader.set()
        if self._reader_thread:
            self._reader_thread.join(timeout=2.0)
            self._reader_thread = None
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
        self.sock = None
        self.connected = False

    def send(self, text):
        if not self.connected:
            raise ConnectionError("Not connected")
        if isinstance(text, str):
            text = (text + "\r\n").encode("utf-8", errors="replace")
        self.sock.sendall(text)

    def _recv_chunk(self, timeout=None):
        """Read a chunk from the socket, stripping Telnet IAC sequences."""
        if timeout is not None:
            self.sock.settimeout(timeout)
        try:
            raw = self.sock.recv(4096)
        except socket.timeout:
            return b""
        except OSError:
            self.connected = False
            return b""

        if not raw:
            self.connected = False
            return b""

        if self._binary:
            return self._from_binary(raw)

        # Strip and respond to Telnet IAC negotiation
        # LinBPQ may send DO/WILL options on connect — we refuse them all
        cleaned = b""
        i = 0
        while i < len(raw):
            if raw[i:i+1] == self.IAC and i + 2 < len(raw):
                cmd  = raw[i+1:i+2]
                opt  = raw[i+2:i+3]
                # Reply: DONT to DO requests, WONT to WILL requests
                if cmd == self.DO:
                    self.sock.sendall(self.IAC + self.WONT + opt)
                elif cmd == self.WILL:
                    self.sock.sendall(self.IAC + self.DONT + opt)
                i += 3
            else:
                cleaned += raw[i:i+1]
                i += 1
        self._note_line_ends(cleaned)
        return cleaned

    def flush_input(self):
        """Discard any unread bytes in the buffer.

        Under single-reader, the reader thread is the only one that calls
        recv() — flush_input just empties the shared buffer. Any bytes
        still en route from the wire will be picked up by the reader
        and end up in the next read_until() result.
        """
        with self._lock:
            self._buf = b""

    def peek_input(self) -> str:
        """Everything buffered and not yet read, without consuming it."""
        with self._lock:
            return self._buf.decode(self._text_codec, errors="replace")

    def read_until(self, expected: str, timeout: int = 15) -> str:
        """Read from _buf until expected string appears.

        Consumes from _buf only — never calls recv() (the reader does).
        """
        if isinstance(expected, str):
            expected_b = expected.encode("utf-8")
        else:
            expected_b = expected

        deadline = time.time() + timeout
        seen = -1
        while True:
            with self._lock:
                # User abort — return whatever's buffered now. The caller
                # checks abort_requested() and stops; the flag stays set
                # until the abort path resyncs.
                if self._abort.is_set():
                    result = self._buf
                    self._buf = b""
                    return result.decode(self._text_codec, errors="replace")
                if len(self._buf) != seen:
                    # Silence-based timeout — see read_until_any()
                    seen = len(self._buf)
                    deadline = time.time() + timeout
                idx = self._buf.lower().find(expected_b.lower())
                if idx >= 0:
                    end = idx + len(expected_b)
                    result = self._buf[:end]
                    self._buf = self._buf[end:]
                    return result.decode(self._text_codec, errors="replace")
                # Socket closed: nothing more can arrive, so don't sit out
                # the silence timer (the 2026-12-03 crash left a login
                # waiting 18 s on a dead socket). See _socket_gone().
                if (self._socket_gone() or time.time() >= deadline
                        or len(self._buf) >= MAX_RX_BUFFER):
                    result = self._buf
                    self._buf = b""
                    return result.decode(self._text_codec, errors="replace")
            time.sleep(0.05)

    def read_until_any(self, expected, timeout: int = 15):
        """Read until ANY string in `expected` appears.

        Returns (text, matched) where `matched` is the entry from
        `expected` that fired, or None on timeout/abort. Same
        consume-from-buffer contract as read_until() — never calls
        recv(); the reader thread owns the socket.

        Used for BBS paged output: with `OP n` set, LinBPQ interrupts a
        listing with "<A>bort, <R Msg(s)>, <CR> = Continue..>" instead of
        returning to the command prompt, so a caller has to watch for both
        terminators at once. Order matters — the first entry that matches
        at the EARLIEST buffer position wins, so pass the page prompt
        before the BBS prompt (the page prompt also ends in '>').
        """
        if isinstance(expected, str):
            expected = [expected]
        needles = [(e, e.encode("utf-8") if isinstance(e, str) else e)
                   for e in expected]

        deadline = time.time() + timeout
        seen = -1
        while True:
            with self._lock:
                if self._abort.is_set():
                    result = self._buf
                    self._buf = b""
                    return (result.decode(self._text_codec,
                                          errors="replace"), None)
                if len(self._buf) != seen:
                    # Time out on SILENCE, not total time: the deadline
                    # moves on while bytes keep arriving. Half-duplex RF
                    # can take minutes over one reply — never jump ahead.
                    seen = len(self._buf)
                    deadline = time.time() + timeout
                low = self._buf.lower()
                best_idx, best = -1, None
                for entry, needle in needles:
                    i = low.find(needle.lower())
                    if i >= 0 and (best_idx < 0 or i < best_idx):
                        best_idx, best = i, (entry, needle)
                if best is not None:
                    end = best_idx + len(best[1])
                    result = self._buf[:end]
                    self._buf = self._buf[end:]
                    return (result.decode(self._text_codec,
                                          errors="replace"), best[0])
                if (self._socket_gone() or time.time() >= deadline
                        or len(self._buf) >= MAX_RX_BUFFER):
                    result = self._buf
                    self._buf = b""
                    return (result.decode(self._text_codec,
                                          errors="replace"), None)
            time.sleep(0.05)

    def read_eager(self) -> str:
        """Return and drain whatever is immediately in the buffer."""
        with self._lock:
            result = self._buf
            self._buf = b""
            return result.decode(self._text_codec, errors="replace")

    def read_all_pending(self, settle_time: float = 0.5) -> str:
        """Read all pending data, waiting briefly for the reader to drain new bytes."""
        time.sleep(settle_time)
        result = ""
        chunk = self.read_eager()
        while chunk:
            result += chunk
            time.sleep(0.2)
            chunk = self.read_eager()
        return result

    def read_raw_bytes(self, n: int, timeout: float = 10.0) -> bytes:
        """
        Read exactly n raw bytes from _buf (populated by the reader).
        Used by YappReceiver for binary frame reading.
        Returns fewer than n bytes only if timeout expires.
        """
        deadline = time.time() + timeout
        seen = -1
        while True:
            with self._lock:
                if len(self._buf) != seen:
                    # Silence-based timeout — see read_until_any()
                    seen = len(self._buf)
                    deadline = time.time() + timeout
                if len(self._buf) >= n:
                    result = self._buf[:n]
                    self._buf = self._buf[n:]
                    return result
                if self._socket_gone() or time.time() >= deadline:
                    result = self._buf
                    self._buf = b""
                    return result
            time.sleep(0.02)

    def send_raw(self, data: bytes):
        """Send raw bytes without appending \\r\\n. Used for YAPP ACK/NAK
        bytes. In binary mode the ordinary Telnet port gets the LF it waits
        for, which it does not pass on (see set_binary)."""
        if not self.connected:
            raise ConnectionError("Not connected")
        if self._binary and not self._raw_port:
            data = data.replace(b"\r", b"\r\n")
            if not data.endswith(b"\n"):
                data += b"\n"
        self.sock.sendall(data)


# ── VARA-protocol modems ──────────────────────────────────────────────
# Everything that speaks VARA's TCP interface (command port + data port
# on the next number). key = the BBS entry's "transport" value.
#
# "VARA" in the code names here (VARA_MODEMS, VaraTransport, VaraControl,
# config["vara"]) means that protocol, not the VARA program: Mercury,
# Data2G and VardeFM use it too. A new modem that speaks it only needs an
# entry in VARA_MODEMS. The names and saved keys ("vara_hf") stay as they
# are so existing settings files keep working.
#
#   bw / bw_default  bandwidth choices shown in QtC; [] = the modem sets
#                    its own width (VardeFM's --mode) and QtC sends none
#   bw_style         wire form: "hf" -> BW500, "fm" -> bare NARROW/WIDE,
#                    "none" -> no bandwidth command
#   experimental     still being tested; needs the full timing set below.
#                    Always offered in the Mode lists (the Settings switch
#                    was removed 2026-11-22, Issue #7)
#   connect_timeout  QtC's safety net on CONNECT. The modem gives up and
#                    says DISCONNECTED on its own; this only has to be
#                    longer than the modem's own calling. With
#                    modem_decides it is a SILENCE window instead: it
#                    starts over on every line the modem sends.
#   modem_decides    True: the modem, not a QtC clock, ends a call or a
#                    session (Data2G's author, 2026-11-15: QtC timed out
#                    calls his modem was still retrying). Any command-port
#                    line (PTT, BUSY, MODE, BUFFER...) counts as "still
#                    working": it restarts the connect wait and keeps
#                    data-port reads waiting, up to MODEM_ACTIVITY_CAP
#                    past the last data byte. VARA HF/FM too since
#                    2026-12-04 (Bill: "the modem always knows when it
#                    connected or dropped, not a timer"): in a session
#                    VARA reports PTT, BITRATE, SN and BUFFER all the time.
#                    IAMALIVE never counts - it is a heartbeat, not work
#                    on our link.
#   connect_cap      hard limit on a modem_decides CONNECT, for a modem
#                    that never stops reporting (a busy channel) - Abort
#                    is not live while connecting.
#   min_reply_wait   floor on every "silence while waiting for the BBS"
#                    (BBSSession._reply_wait), like AGW's MIN_REPLY_WAIT.
#                    Must exceed the modem's longest single frame plus a
#                    turnaround, or QtC gives up mid-frame.
#   min_nudge_wait   floor on the login 'A' nudge after the BPQ banner, so
#                    a slow second frame of the banner isn't talked over.
#   disconnect_wait  how long to wait for DISCONNECTED after DISCONNECT
#                    (the modem delivers what is queued first).
#   reset_wait       seconds to pause before connecting again right after
#                    a session, and the cue for the longer command-port
#                    retry. 0 for every modem since 2026-12-02: the open
#                    modems keep listening and take a new client at once
#                    (VardeFM/Mercury source, Data2G log), and VARA FM
#                    reconnected first try 1-3 s after DISCONNECTED with
#                    no pause (QA F15). Kept as a knob in case a modem
#                    turns out to need one.
#   hangup_wait      after `b` has left the modem's TX buffer, how long to
#                    let the BBS end the link itself before QtC sends
#                    DISCONNECT. Must cover one BBS turnaround at the
#                    modem's slowest frame, like AGW's HANGUP_WAIT_SECS.
#
# VARA's numbers are exactly what QtC used before profiles existed.
# Mercury (measured on air 2026-11-14): BW500 slowest frames key ~27 s;
# it calls for up to 300 s; DISCONNECT delivers queued data first,
# minutes at the slowest rung. Data2G (measured on air 2026-11-14, BW500,
# about 100 keydowns each end): longest keydown 6 s, typical 2 s; with no
# answer it gave up by itself in 55 s; DISCONNECT closed in 6-7 s. VardeFM (docs/PROTOCOL.md): connect fails in ~17 s, a
# burst is at most ~4 s of payload, retries 1.2 s.
def _is_heartbeat(line: str) -> bool:
    """A modem's keep-alive (VARA's IAMALIVE): says the modem program is
    up, nothing about our link, so it never extends a wait."""
    return line.strip().upper() == "IAMALIVE"


# Link stats the modem reports on its command port while linked.
# Seen on air: VARA HF, VARA FM and Data2G all send
#   BITRATE (1)  566 bps TX     (level in brackets, then the speed)
#   SN 25.6                     (signal-to-noise, dB; can be negative on HF)
_BITRATE_RE = re.compile(r"^BITRATE\b(?:\s*\(\s*\d+\s*\))?\s*(\d+)", re.I)
_SN_RE = re.compile(r"^SN\s+(-?\d+(?:\.\d+)?)\b", re.I)


def parse_link_stat(cmd_line: str):
    """One line from the modem's command port → ("bps", int),
    ("sn", float), or None when it isn't a link stat."""
    s = cmd_line.strip()
    m = _BITRATE_RE.match(s)
    if m:
        return ("bps", int(m.group(1)))
    m = _SN_RE.match(s)
    if m:
        return ("sn", float(m.group(1)))
    return None


def format_link_stats(stats: dict) -> str:
    """The status-bar text for the stats seen so far: "566 bps  ·  S/N 25.6 dB"."""
    parts = []
    if stats.get("bps"):
        parts.append(f"{stats['bps']} bps")
    if "sn" in stats:
        parts.append(f"S/N {stats['sn']:.1f} dB")
    return "  ·  ".join(parts)


# long_tx_s: a keydown longer than this gets a note in the log (ptt.py
# LONG_TX_S). VARA, Data2G and VardeFM overs are a few seconds (Data2G's
# longest seen on air 6 s); Mercury's carousel rounds run to 30 s by design.
VARA_MODEMS = {
    "vara_hf": dict(name="VARA HF", bw=["500", "2300"], bw_default="500",
                    bw_style="hf", experimental=False,
                    connect_timeout=90, min_reply_wait=0,
                    min_nudge_wait=0, disconnect_wait=60,
                    hangup_wait=10, reset_wait=0, modem_decides=True,
                    connect_cap=900,
                    long_tx_s=20),
    "vara_fm": dict(name="VARA FM", bw=["NARROW", "WIDE"], bw_default="NARROW",
                    bw_style="fm", experimental=False,
                    connect_timeout=90, min_reply_wait=0,
                    min_nudge_wait=0, disconnect_wait=60,
                    hangup_wait=10, reset_wait=0, modem_decides=True,
                    connect_cap=900,
                    long_tx_s=20),
    "mercury": dict(name="Mercury", bw=["500", "2300"], bw_default="500",
                    bw_style="hf", experimental=True,
                    connect_timeout=330, min_reply_wait=90,
                    min_nudge_wait=60, disconnect_wait=240,
                    hangup_wait=60, modem_decides=True, connect_cap=900,
                    long_tx_s=31),
    "data2g":  dict(name="Data2G", bw=["500", "2300"], bw_default="500",
                    bw_style="hf", experimental=True,
                    connect_timeout=300, min_reply_wait=30,
                    min_nudge_wait=20, disconnect_wait=60,
                    hangup_wait=20, modem_decides=True, connect_cap=900,
                    long_tx_s=20),
    "vardefm": dict(name="VardeFM", bw=[], bw_default="",
                    bw_style="none", experimental=True,
                    connect_timeout=300, min_reply_wait=30,
                    min_nudge_wait=20, disconnect_wait=60,
                    hangup_wait=15, modem_decides=True, connect_cap=900,
                    long_tx_s=20),
}


def vara_config_prefix(key: str) -> str:
    """Prefix of this modem's host/port keys in config["vara"]: VARA keeps
    its historic hf_/fm_; the others use their own key and fall back to
    the hf_ values (so a modem on VARA's default ports needs no setup)."""
    return {"vara_hf": "hf", "vara_fm": "fm"}.get(key, key)


def vara_address(vara_cfg: dict, key: str):
    """(host, cmd_port, data_port) for a VARA-protocol modem."""
    p = vara_config_prefix(key)
    host = vara_cfg.get(f"{p}_host", vara_cfg.get("hf_host", "127.0.0.1"))
    cmd  = int(vara_cfg.get(f"{p}_cmd_port", vara_cfg.get("hf_cmd_port", 8300)))
    if f"{p}_data_port" in vara_cfg:
        data = int(vara_cfg[f"{p}_data_port"])
    elif f"{p}_cmd_port" in vara_cfg:
        data = cmd + 1          # own command port: data is the next one
    else:
        data = int(vara_cfg.get("hf_data_port", cmd + 1))
    return host, cmd, data


# AX.25 packet modems reached over AGW — transport key -> display name.
AGW_MODEMS = {"direwolf": "Direwolf", "soundmodem": "(Qt)SoundModem"}
AGW_DEFAULT_PORT = 8000   # Direwolf and QtSoundModem both default here


def entry_vara_address(vara_cfg: dict, entry: dict):
    """(host, cmd_port, data_port) for a BBS entry on a VARA-protocol
    modem. The entry's own vara_host / vara_cmd_port win (set in its
    Edit dialog, 2026-11-14); a blank one falls back to config["vara"]
    via vara_address, so entries saved before then work unchanged. The
    data port is always the command port + 1, as on VARA, Mercury,
    Data2G and VardeFM."""
    host, cmd, data = vara_address(vara_cfg or {},
                                   entry.get("transport", "vara_hf"))
    if str(entry.get("vara_host") or "").strip():
        host = str(entry["vara_host"]).strip()
    port = str(entry.get("vara_cmd_port") or "").strip()
    if port.isdigit():
        cmd, data = int(port), int(port) + 1
    return host, cmd, data


# What tells apart two BBS List entries for the same BBS on the same modem
# (VARA HF on 80 m and on 40 m, say).
_ENTRY_DETAILS = ("name", "freq", "bw", "vara_host", "vara_cmd_port",
                  "agw_port", "agw_radio_port", "telnet_port")


def ready_bbs_entry(entry) -> dict:
    """A BBS List entry as Connect needs it: a copy, with whatever an old or
    hand-edited entry leaves out filled in. {} gives an empty VARA HF one."""
    e = dict(entry or {})
    t = e.get("transport") or "vara_hf"
    if t != "telnet" and t not in VARA_MODEMS and t not in AGW_MODEMS:
        t = "vara_fm"       # a name from an older version
    e["transport"] = t
    e["callsign"] = str(e.get("callsign") or "").strip().upper()
    if t == "telnet":
        e["host"] = str(e.get("host") or "").strip()
        port = str(e.get("telnet_port") or "").strip()
        e["telnet_port"] = int(port) if port.isdigit() else 8010
        e["callsign"] = e["callsign"] or e["host"].upper().split(".")[0]
    elif t in AGW_MODEMS:
        e["vara_type"], e["bw"] = None, ""
    else:
        p = VARA_MODEMS[t]
        e["vara_type"] = p["bw_style"]
        if e.get("bw") not in p["bw"]:
            e["bw"] = p["bw_default"] if p["bw"] else ""
    return e


def bbs_entry_labels(entries: list) -> list:
    """(name, call, transport) for each entry, as the toolbar shows it.
    Any that would read the same also get their frequency, and if that
    doesn't tell them apart, their address."""
    ready = [ready_bbs_entry(e) for e in entries]
    out = []
    for e in ready:
        t, name = e["transport"], str(e.get("name") or "").strip()
        how = ("Telnet" if t == "telnet" else AGW_MODEMS.get(t)
               or f"{VARA_MODEMS[t]['name']} {e['bw']}".strip())
        out.append(("" if name.upper() == e["callsign"] else name,
                    e["callsign"], how))

    def freq(e):
        f = str(e.get("freq") or "").strip()
        return f"{f} MHz" if f else ""

    def address(e):
        if e["transport"] == "telnet":
            return f"{e['host']}:{e['telnet_port']}"
        if e["transport"] in AGW_MODEMS:
            return f"{e.get('host', '')}:{e.get('agw_port', '')}"
        return "%s:%s" % entry_vara_address({}, e)[:2]

    for extra in (freq, address):
        same = [out.count(x) > 1 for x in out]
        out = [(n, c, f"{how}, {extra(e)}" if twin and extra(e) else how)
               for (n, c, how), e, twin in zip(out, ready, same)]
    return out


def bbs_entry_key(entry: dict) -> dict:
    """What Mail-Call saves to find its BBS List entry again."""
    key = {"callsign":  entry.get("callsign", "").upper(),
           "transport": entry.get("transport", ""),
           "host":      entry.get("host", "")}
    key.update({k: entry[k] for k in _ENTRY_DETAILS if k in entry})
    return key


def find_bbs_entry(entries, key: dict) -> int:
    """Index in `entries` of the entry `key` was made from, or -1.

    Callsign, transport and host must match. When several entries do, the
    one sharing the most details wins, so a renamed or edited entry is
    still found. A key saved before 2026-12-23 has no details and gets the
    first match, as it always did."""
    key = key or {}
    if not key.get("callsign"):
        return -1
    best, best_score = -1, -1
    for i, e in enumerate(entries):
        e = e or {}
        if (e.get("callsign", "").upper() != key["callsign"]
                or e.get("transport", "") != key.get("transport", "")
                or e.get("host", "") != key.get("host", "")):
            continue
        score = sum(1 for k in _ENTRY_DETAILS
                    if k in key and e.get(k) == key[k])
        if score > best_score:
            best, best_score = i, score
    return best


def follow_bbs_entry(old: list, idx: int, new: list) -> int:
    """Where the entry old[idx] is in `new`, after the BBS List was edited.

    -1 when it was removed. An entry whose callsign, transport or host was
    edited no longer matches itself, so when the list is the same length
    and its place holds an entry that wasn't there before, that's the one."""
    if not 0 <= idx < len(old):
        return -1
    if old[idx] in new:
        return new.index(old[idx])
    if len(new) == len(old) and new[idx] not in old:
        return idx
    return find_bbs_entry(new, bbs_entry_key(old[idx]))


class VaraTransport:
    """
    Transport for every VARA-protocol modem (see VARA_MODEMS).

    The modem exposes two TCP ports:
      cmd_port  (default 8300) — ASCII command/response channel
      data_port (default 8301) — raw data stream (what goes over RF)

    Connect sequence:
      1. Open both sockets
      2. Send MYCALL <mycall> on cmd port
      3. Send CONNECT <mycall> <target_call> on cmd port
      4. Poll cmd port for CONNECTED response
      5. Once CONNECTED, data port is live — BBSSession uses it like Telnet

    Disconnect sequence:
      1. Send DISCONNECT on cmd port (waits for TX buffer empty)
         or ABORT for immediate dirty disconnect
      2. Wait for DISCONNECTED on cmd port
      3. Close both sockets

    The cmd port is monitored in a background thread so we don't miss
    DISCONNECTED or BUSY notifications while BBSSession is reading data.
    """

    # Modem command responses we care about
    RESP_CONNECTED    = "CONNECTED"
    RESP_DISCONNECTED = "DISCONNECTED"
    RESP_BUSY_ON      = "BUSY ON"
    RESP_BUSY_OFF     = "BUSY OFF"
    RESP_BUFFER       = "BUFFER"
    RESP_OK           = "OK"
    RESP_WRONG        = "WRONG"

    # modem_decides: how long modem activity alone (no data) may keep a
    # data-port read waiting past its last byte. A connected modem that
    # sends idle keep-alives must not hold QtC forever; its own
    # DISCONNECTED is still what normally ends a dead link.
    MODEM_ACTIVITY_CAP = 300

    def __init__(self, vara_host, cmd_port, data_port, mycall, target_call,
                 timeout=60, bandwidth="2300", vara_type="hf",
                 profile: dict = None):
        self.vara_host   = vara_host
        self.cmd_port    = cmd_port
        self.data_port   = data_port
        self.mycall      = mycall.upper()
        self.target_call = target_call.upper()
        self.timeout     = timeout
        # HF: "500" / "2300" (sent on the wire as BW500 / BW2300).
        # FM: "NARROW" / "WIDE" (sent as bare keyword — no BW prefix).
        self.bandwidth   = str(bandwidth)
        self.vara_type   = (vara_type or "hf").lower()
        # Per-modem timing (see VARA_MODEMS). Defaults are VARA's — what
        # QtC used before profiles. MIN_REPLY_WAIT / MIN_NUDGE_WAIT are
        # read by BBSSession through getattr, same as AGW's class floor.
        p = profile or {}
        self.modem_name      = p.get("name", "VARA")
        self.MIN_REPLY_WAIT  = p.get("min_reply_wait", 0)
        self.MIN_NUDGE_WAIT  = p.get("min_nudge_wait", 0)
        self.disconnect_wait = p.get("disconnect_wait", 60)
        self.hangup_wait     = p.get("hangup_wait", 10)
        self.modem_decides   = bool(p.get("modem_decides", False))
        self.connect_cap     = p.get("connect_cap", 900)
        # time.time() of the last command-port line from the modem (PTT,
        # BUSY, MODE...). Only read when modem_decides.
        self._last_modem_activity = 0.0
        if profile:
            self.timeout   = p.get("connect_timeout", timeout)
            self.vara_type = p.get("bw_style", self.vara_type)

        self._cmd_sock  = None
        self._data_sock = None

        self.connected  = False          # True once the modem says CONNECTED
        self._lost_reason = None         # why the modem ended the link, if it did
        self._busy      = False          # Channel busy flag
        self._buffer    = 0             # Bytes in the modem's TX queue
        self._last_send = 0.0           # time.time() of the last send()
        self._buffer_empty_since_send = True  # BUFFER 0 seen after it
        self._buffer_seen = False       # the modem reports BUFFER at all
        self._closing   = False         # our own sign-off is in progress
        # Connect pacing, set by the GUI before connect() (2026-12-02):
        # startup_wait     seconds to let the modem reset after our last
        #                  session before the first try (was a GUI-thread
        #                  sleep that froze the window)
        # port_retry_secs  how long to keep retrying a refused command
        #                  port. Short by default — nothing listening
        #                  usually means the modem isn't running; the GUI
        #                  makes it longer right after a session, when VARA
        #                  really is resetting its listener.
        self.startup_wait    = 0.0
        self._modem_reached  = False    # cmd port opened during connect()
        self.port_retry_secs = self.PORT_RETRY_SHORT
        self._cancel_evt     = threading.Event()
        self._last_cmd_resp = ""        # Last raw response from cmd port

        self._cmd_buf   = b""           # Unprocessed bytes from cmd port
        # The modem closed its command / data socket (stopped or crashed).
        # A closed socket is an event, not silence (2026-12-04).
        self._cmd_eof   = False
        self._data_eof  = False
        self._data_buf  = b""           # Unprocessed bytes from data port

        self._cmd_lock  = threading.Lock()
        self._data_lock = threading.Lock()  # protects _data_buf
        self._stop_evt  = threading.Event()
        self._cmd_thread = None
        self._data_thread = None
        # _terminal_mode controls whether the data reader emits [RX] lines
        # for the terminal view. The reader thread runs the whole time the
        # data socket is open, regardless of this flag — single-reader
        # pattern, the only caller of recv() on the data socket.
        self._terminal_mode = False

        # Callback for log messages — set by _make_session same as Telnet
        self._log = None

        # Optional PTTController — set by _make_session before connect()
        self.ptt: "PTTController | None" = None

        # Optional callback fired when the modem sends DISCONNECTED unexpectedly
        # (BBS or remote timeout). Set by SessionWorker to trigger GUI update.
        self._on_disconnected_cb = None

        # Codec for decoding BBS content on the data port (terminal view +
        # message bodies). The cmd port is always ASCII/utf-8 (VARA's own
        # protocol) and is never affected by this. See _validate_codec.
        self._text_codec = "utf-8"
        # User-abort flag — see TelnetTransport. Set from the GUI thread to
        # break a blocking data-port read_until() immediately.
        self._abort = threading.Event()

    def set_text_codec(self, codec: str):
        """Select the codec for decoding BBS content on the data port.
        Falls back to utf-8 for any unknown name."""
        self._text_codec = _validate_codec(codec)

    def request_abort(self):
        """Break any in-progress read_until() right away (thread-safe)."""
        self._abort.set()

    def clear_abort(self):
        self._abort.clear()

    def abort_requested(self) -> bool:
        return self._abort.is_set()

    # ── Internal helpers ──────────────────────────────────────────

    def _emit(self, direction, text):
        if self._log:
            self._log(direction, text)

    def _send_cmd(self, cmd: str):
        """Send a command to the modem's command port.

        CR only, as the VARA spec says. Real VARA shrugged off CR+LF, but
        Mercury ends a line at CR alone, so the LF started the NEXT
        command and every command after the first got WRONG (seen on
        the tap 2026-11-14)."""
        raw = (cmd + "\r").encode("utf-8")
        self._emit("TX-CMD", cmd)
        self._cmd_sock.sendall(raw)

    def _handle_async(self, upper: str):
        """Act on a status line that can arrive at any time (PTT, BUSY)."""
        if upper == "PTT ON":
            if self.ptt:
                self.ptt.tx()
        elif upper == "PTT OFF":
            if self.ptt:
                self.ptt.rx()
        elif upper.startswith(self.RESP_BUSY_ON):
            self._busy = True
        elif upper.startswith(self.RESP_BUSY_OFF):
            self._busy = False

    # How long a setup command may go with no word at all from the modem
    # before QtC carries on without its OK. Any line the modem sends
    # (PTT, BUFFER, REGISTERED...) shows it is alive and starts this over.
    CMD_REPLY_SILENCE_SECS = 10.0

    def _cmd_reply(self, cmd: str,
                   timeout: float = CMD_REPLY_SILENCE_SECS) -> str:
        """Send `cmd` and wait for its OK / WRONG.

        Returns "OK", "WRONG", or "" if no answer came. The wait is on the
        modem, not a clock: it ends at OK / WRONG, at once if the modem
        closes its command port, and otherwise only after `timeout` s with
        no line from the modem at all (any status line starts it over).
        Until 2026-12-04 it was a flat 3 s and a slow reply was silently
        taken as accepted. Status lines that arrive meanwhile (PTT, BUSY,
        REGISTERED, BUFFER...) are logged and handled. A CONNECTED /
        DISCONNECTED is put back so the connect wait still sees it."""
        self._send_cmd(cmd)
        last_heard = time.time()
        while True:
            if self._cmd_eof:
                return ""
            remaining = last_heard + timeout - time.time()
            if remaining <= 0:
                self._emit("SYS", f"No reply from {self.modem_name} to "
                                  f"'{cmd}' in {int(timeout)} s — carrying on")
                return ""
            line = self._read_cmd_line(timeout=remaining)
            if not line:
                continue
            last_heard = time.time()
            upper = line.upper()
            if upper.startswith((self.RESP_CONNECTED, self.RESP_DISCONNECTED)):
                self._cmd_buf = line.encode("utf-8") + b"\r" + self._cmd_buf
                return ""
            self._emit("RX-CMD", line)
            if upper == self.RESP_OK:
                return "OK"
            if upper == self.RESP_WRONG:
                return "WRONG"
            self._handle_async(upper)

    def _abort_connect(self):
        """Give up on a CONNECT still in progress: ABORT it so the modem
        stops calling, wait briefly for its DISCONNECTED, release PTT
        and close. Before 2026-11-14 a connect timeout just closed the
        sockets and left the modem to notice (Mercury did; VARA may not)."""
        try:
            self._send_cmd("ABORT")
            deadline = time.time() + 5
            while time.time() < deadline:
                line = self._read_cmd_line(timeout=deadline - time.time())
                if not line:
                    continue
                self._emit("RX-CMD", line)
                upper = line.upper()
                if upper.startswith(self.RESP_DISCONNECTED):
                    break
                self._handle_async(upper)
        except OSError:
            pass
        if self.ptt:
            self.ptt.rx()
        self._cleanup()

    def _read_cmd_line(self, timeout: float = 2.0) -> str:
        """
        Read one CR/LF-terminated line from the command socket.
        Returns empty string on timeout or if socket is gone.
        """
        if self._cmd_sock is None:
            return ""

        deadline = time.time() + timeout
        while True:
            # Check buffer for a complete line
            for sep in (b"\r\n", b"\n", b"\r"):
                if sep in self._cmd_buf:
                    idx  = self._cmd_buf.index(sep)
                    line = self._cmd_buf[:idx].decode("utf-8", errors="replace").strip()
                    self._cmd_buf = self._cmd_buf[idx + len(sep):]
                    if line:
                        return line

            remaining = deadline - time.time()
            if remaining <= 0:
                return ""

            if self._cmd_sock is None:
                return ""

            self._cmd_sock.settimeout(min(remaining, 0.5))
            try:
                chunk = self._cmd_sock.recv(1024)
                if chunk:
                    self._cmd_buf += chunk
                else:
                    # The modem closed its command port (it stopped or
                    # crashed). Not the same as a quiet spell: say so.
                    self._cmd_eof = True
                    return ""
            except socket.timeout:
                pass
            except OSError:
                self._cmd_eof = True
                return ""

    def _cmd_monitor(self):
        """
        Background thread — reads the modem's command port continuously.
        Updates connected/busy/buffer state and logs responses.
        Called after initial connect handshake is complete.
        Exits cleanly if the socket is closed (remote or local disconnect).
        """
        while not self._stop_evt.is_set():
            if self._cmd_sock is None:
                break
            line = self._read_cmd_line(timeout=1.0)
            if not line:
                if self._cmd_eof:
                    self._modem_gone()
                    return
                continue
            if not _is_heartbeat(line):
                self._last_modem_activity = time.time()
            self._emit("RX-CMD", line)
            with self._cmd_lock:
                self._last_cmd_resp = line
                upper = line.upper()
                if upper.startswith(self.RESP_CONNECTED):
                    self.connected = True
                elif upper.startswith(self.RESP_DISCONNECTED):
                    # The monitor only runs while linked — disconnect()
                    # stops it before sending DISCONNECT — so this one is
                    # never ours. While _closing it is the BBS answering
                    # our `b`: the clean ending, not a lost link, and the
                    # caller of disconnect() updates the GUI itself.
                    closing = self._closing
                    if closing:
                        self.connected = False
                        self._emit("SYS", f"{self.target_call} hung up")
                    else:
                        # Set the reason before connected drops: a blocked
                        # read raises with it the moment it looks.
                        self._lost_reason = (
                            f"{self.modem_name} reports the link to {self.target_call} is gone")
                        self.connected = False
                        self._emit("SYS", self._lost_reason)
                    # Remote-initiated disconnect (BBS timeout, far-end bye, etc.)
                    # Stop the monitor thread, release PTT, and clean up sockets
                    # so VARA can reset its TCP listener before the next connect.
                    self._stop_evt.set()
                    if self.ptt:
                        self.ptt.rx()
                        try:
                            self.ptt.close()
                        except Exception:
                            pass
                    if self._on_disconnected_cb and not closing:
                        self._on_disconnected_cb()
                    self._cleanup()
                    return   # exit the monitor thread cleanly
                elif upper.startswith(self.RESP_BUSY_ON):
                    self._busy = True
                elif upper.startswith(self.RESP_BUSY_OFF):
                    self._busy = False
                elif upper.startswith(self.RESP_BUFFER):
                    try:
                        self._buffer = int(line.split()[1])
                        self._buffer_seen = True
                        if self._buffer == 0:
                            self._buffer_empty_since_send = True
                    except (IndexError, ValueError):
                        pass
                elif upper == "PTT ON":
                    if self.ptt:
                        self.ptt.tx()
                elif upper == "PTT OFF":
                    if self.ptt:
                        self.ptt.rx()

    def _modem_gone(self):
        """Command-monitor thread: the modem closed its command port while
        linked. It has stopped or crashed, so the link is gone too - treat
        it exactly like DISCONNECTED instead of letting reads run out their
        silence timers and then send into a dead socket (2026-12-04)."""
        with self._cmd_lock:
            if self._stop_evt.is_set():
                return             # our own disconnect closed it
            closing = self._closing
            if not closing:
                self._lost_reason = (
                    f"{self.modem_name} closed its connection to QtC — "
                    f"is it still running? The link to {self.target_call} "
                    f"is gone")
            self.connected = False
            self._stop_evt.set()
        self._emit("SYS", self._lost_reason if not closing else
                   f"{self.modem_name} closed its connection to QtC")
        if self.ptt:
            self.ptt.rx()
            try:
                self.ptt.close()
            except Exception:
                pass
        if self._on_disconnected_cb and not closing:
            self._on_disconnected_cb()
        self._cleanup()

    def _data_reader(self):
        """
        Single-reader thread — the ONLY caller of recv() on _data_sock.

        Runs the whole time the socket is open, regardless of terminal_mode.
        Every byte recv()'d goes into self._data_buf under self._data_lock,
        which is what read_until() / read_raw_bytes() / read_eager() /
        flush_input() consume from. Having only one recv() caller is what
        prevents the ghost/fragment/duplicate issues — there is no race
        between background streaming and a foreground _expect().

        When _terminal_mode is True, the reader ALSO emits complete lines
        as [RX] log entries for the terminal view, via _stream_rx_lines:
        CR/LF, or a prompt character with nothing after it. No
        timeout-based partial flush, so a line split across two RF frames
        is reassembled instead of being printed in two pieces.

        Defense in depth (unchanged from prior design):
          * `recent[]` — suppresses identical lines repeated within a short
            window. VARA occasionally double-delivers a line on retransmit.
          * Half-line duplicate check — when a single emit comes through as
            "Enter Title:Enter Title:" the second half is stripped.
        """
        line_buf = ""       # accumulates chars until a terminator
        recent = []         # last N lines logged — suppress duplicates in window

        def _emit_line(s: str):
            """Apply dedup heuristics and emit one [RX] line."""
            if not s or not self._log:
                return
            n = len(s)
            half = n // 2
            if half > 4 and n % 2 == 0 and s[:half] == s[half:]:
                s = s[:half]
            if s not in recent:
                self._log("RX", s)
            recent.append(s)
            if len(recent) > 6:
                recent.pop(0)

        while not self._stop_evt.is_set():
            if self._data_sock is None:
                time.sleep(0.1)
                continue
            try:
                self._data_sock.settimeout(0.5)
                chunk = self._data_sock.recv(4096)
            except socket.timeout:
                continue
            except OSError:
                self._data_eof = True
                break

            if not chunk:
                # The modem closed the data port: no more data can come,
                # so reads stop at once (_link_lost) instead of sitting
                # out their silence timer. Used to spin here at full CPU.
                # The command port says whether the link itself is gone.
                self._data_eof = True
                break

            # Always buffer the bytes — read_until/read_raw_bytes consume from here
            with self._data_lock:
                self._data_buf = _capped(self._data_buf + chunk)
                self._note_rx(len(chunk))

            # Stream to [RX] only when the user is watching (Terminal/Debug view)
            if not self._terminal_mode:
                # Reset recent[] when we're not streaming so a later switch
                # to terminal mode starts with a clean dedup window.
                if recent:
                    recent.clear()
                line_buf = ""
                continue

            text = chunk.decode(self._text_codec, errors="replace")
            line_buf = _stream_rx_lines(text, line_buf, _emit_line)

    # ── Public interface (mirrors TelnetTransport) ────────────────

    # Command-port retry windows (seconds) — see port_retry_secs.
    PORT_RETRY_SHORT  = 2.0     # modem probably not running: say so fast
    PORT_RETRY_RESET  = 15.0    # just after a session: VARA resets ~15 s
    PORT_RETRY_DELAY  = 1.0

    def cancel_connect(self) -> bool:
        """Stop a connect that is still under way (GUI thread). True if the
        link wasn't up yet, so connect() will stop and raise
        ConnectCancelled; False once linked — use disconnect() then."""
        self._cancel_evt.set()
        return not self.connected

    def _check_cancel(self):
        if self._cancel_evt.is_set():
            raise ConnectCancelled(
                f"Connect to {self.target_call} cancelled")

    def connect(self):
        """
        Open command + data sockets, handshake with the modem, initiate RF connect.
        Raises ConnectionError if anything fails, ConnectCancelled if the
        operator pressed Disconnect first.
        """
        self._lost_reason = None
        self._closing = False
        self._cmd_eof = self._data_eof = False
        self._buffer_seen = False
        self._buffer_empty_since_send = True
        # 0. Let the modem finish resetting after our last session.
        if self.startup_wait > 0:
            self._emit("SYS", f"Waiting {self.startup_wait:.0f} s for "
                              f"{self.modem_name} to reset…")
            if self._cancel_evt.wait(self.startup_wait):
                self._check_cancel()
        # 1. Open command socket. Refused straight away means nothing is
        #    listening: usually the modem isn't running, so the default
        #    window is short. Right after a session the GUI widens it,
        #    because VARA takes up to ~15 s to reset its listener.
        last_err = None
        deadline = time.time() + self.port_retry_secs
        attempt  = 0
        while True:
            self._check_cancel()
            attempt += 1
            try:
                self._cmd_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self._cmd_sock.settimeout(10)
                self._cmd_sock.connect((self.vara_host, self.cmd_port))
                last_err = None
                self._modem_reached = True
                break   # connected OK
            except OSError as e:
                last_err = e
                self._cmd_sock.close()
                self._cmd_sock = None
                if time.time() + self.PORT_RETRY_DELAY > deadline:
                    break
                if attempt == 1:
                    self._emit("SYS",
                        f"{self.modem_name} not answering on "
                        f"{self.vara_host}:{self.cmd_port} — retrying for up "
                        f"to {self.port_retry_secs:.0f} s (Disconnect stops it)…")
                if self._cancel_evt.wait(self.PORT_RETRY_DELAY):
                    self._check_cancel()

        if last_err is not None:
            raise ConnectionError(
                f"{self.modem_name} isn't answering on "
                f"{self.vara_host}:{self.cmd_port} ({last_err}).\n\n"
                f"Is {self.modem_name} running? Start it, or check the Host "
                f"and Command port in this BBS entry, then Connect again.")

        # 2. Open data socket
        try:
            self._data_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._data_sock.settimeout(self.timeout)
            self._data_sock.connect((self.vara_host, self.data_port))
        except OSError as e:
            self._cmd_sock.close()
            raise ConnectionError(
                f"Cannot reach {self.modem_name} data port {self.vara_host}:{self.data_port} — {e}")

        # 3. Drain any startup banner the modem may send
        time.sleep(0.3)
        self._cmd_sock.settimeout(0.5)
        try:
            banner = self._cmd_sock.recv(1024)
            if banner:
                self._cmd_buf += banner
        except socket.timeout:
            pass

        # 4. Set bandwidth, then our callsign.
        # HF takes "BW500" / "BW2300"; FM takes a bare "NARROW" / "WIDE".
        # Each command now waits for its OK / WRONG (until 2026-11-14 they
        # went out on fixed sleeps and the replies were never read).
        # bw_style "none" (VardeFM: width set by its own --mode) or an
        # empty bandwidth sends nothing. Nor does VARA FM: its Narrow /
        # Wide is a setting in VARA FM itself, and it answers WRONG to a
        # NARROW / WIDE command (on air 2026-12-02; NARROW / WIDE only
        # appear in what VARA FM reports, e.g. CONNECTED ... NARROW).
        if self.vara_type in ("none", "fm") or not self.bandwidth.strip():
            bw_cmd = ""
        else:
            bw_cmd = f"BW{self.bandwidth}"
        if bw_cmd and self._cmd_reply(bw_cmd) == "WRONG":
            self._emit("SYS", f"Modem did not accept '{bw_cmd}' — "
                              f"keeping its own bandwidth setting")
        if self._cmd_reply(f"MYCALL {self.mycall}") == "WRONG":
            self._cleanup()
            raise ConnectionError(
                f"The modem rejected MYCALL {self.mycall} — check the "
                f"callsign in Settings")

        # 5. Initiate RF connection — unless Disconnect came in meanwhile
        if self._cancel_evt.is_set():
            self._cleanup()
            self._check_cancel()
        if self._cmd_reply(f"CONNECT {self.mycall} {self.target_call}") == "WRONG":
            self._cleanup()
            raise ConnectionError(
                f"The modem refused CONNECT {self.target_call} — it may "
                f"still be finishing a session. Wait a moment and try again.")

        # 6. Wait for CONNECTED (or failure) on cmd port
        self._emit("SYS", f"Waiting for {self.modem_name} connection to {self.target_call}…")
        # VARA: a fixed self.timeout from CONNECT. modem_decides: the
        # modem ends a failed call with DISCONNECTED; self.timeout is
        # only a silence window that starts over on every line it sends,
        # with connect_cap as the outer limit (2026-11-15).
        start    = time.time()
        last_act = start
        timed_out_why = ""
        while True:
            now = time.time()
            if now - last_act >= self.timeout:
                timed_out_why = (
                    f"no word from {self.modem_name} for {int(self.timeout)} s"
                    if self.modem_decides else "")
                break
            if self.modem_decides and now - start >= self.connect_cap:
                timed_out_why = (f"{self.modem_name} still calling after "
                                 f"{int(self.connect_cap // 60)} min")
                break
            if self._cancel_evt.is_set():
                # Stop the modem calling, then hand back to the GUI.
                self._abort_connect()
                self._check_cancel()
            line = self._read_cmd_line(timeout=1.0)
            if not line:
                if self._cmd_eof:
                    # The modem closed its command port mid-call: it has
                    # stopped or crashed. Nothing more will come.
                    if self.ptt:
                        self.ptt.rx()
                    self._cleanup()
                    raise ConnectionError(
                        f"{self.modem_name} closed its connection to QtC "
                        f"while calling {self.target_call} — is it still "
                        f"running?")
                continue
            if self.modem_decides and not _is_heartbeat(line):
                last_act = time.time()
            self._emit("RX-CMD", line)
            upper = line.upper()
            if upper.startswith(self.RESP_CONNECTED):
                self.connected = True
                self._emit("SYS", f"{self.modem_name} connected to {self.target_call}")
                break
            elif upper.startswith(self.RESP_DISCONNECTED):
                # Ensure PTT is released and sockets are closed cleanly so
                # VARA can reset its TCP listener before the next attempt.
                if self.ptt:
                    self.ptt.rx()
                self._cleanup()
                raise ConnectionError(
                    f"{self.modem_name} could not connect to {self.target_call} — station not responding")
            elif upper.startswith(self.RESP_BUSY_ON):
                self._emit("SYS", "Channel busy — waiting…")
                # keep waiting, the modem will retry
            elif upper == "PTT ON":
                if self.ptt:
                    self.ptt.tx()
            elif upper == "PTT OFF":
                if self.ptt:
                    self.ptt.rx()
        if not self.connected:
            self._abort_connect()
            raise ConnectionError(
                f"Timed out waiting for {self.modem_name} connection to "
                f"{self.target_call}"
                + (f" ({timed_out_why})" if timed_out_why else ""))

        # 7. Start background cmd monitor thread
        self._stop_evt.clear()
        self._cmd_thread = threading.Thread(
            target=self._cmd_monitor, daemon=True, name="vara-cmd-monitor")
        self._cmd_thread.start()
        # Start the single data-port reader. This owns recv() on _data_sock
        # for the entire session — read_until / read_raw_bytes / etc.
        # consume from _data_buf, never from the socket directly.
        self._data_thread = threading.Thread(
            target=self._data_reader, daemon=True, name="vara-data-reader")
        self._data_thread.start()

    def disconnect(self):
        """
        Clean disconnect — sends DISCONNECT, keeps processing PTT ON/OFF
        commands while VARA drains its TX buffer and sends the CW ID,
        then closes sockets once DISCONNECTED is received.
        """
        if not (self._cmd_sock and self.connected):
            self._cleanup()
            return

        # Let the BBS end it first. DISCONNECT used to go 0.5 s after `b`,
        # while `b` was still in the modem's buffer (Data2G log 2026-11-15:
        # BUFFER 1, then DISCONNECT), so both ends tore the link down at
        # once. Packet and TNC already wait like this (HANGUP_WAIT_SECS).
        self._closing = True
        if self._wait_for_bbs_hangup():
            return   # the cmd monitor saw DISCONNECTED and cleaned up

        # Signal the background monitor to stop — we take over cmd reading
        # here so we can handle PTT during the drain + CW ID
        self._stop_evt.set()

        try:
            self._send_cmd("DISCONNECT")

            # Wait for DISCONNECTED — PTT ON/OFF keep firing during
            # buffer drain and CW ID; process them so the radio keys/
            # unkeys correctly throughout. VARA: 60 s. Mercury delivers
            # everything queued before it closes, minutes at its slowest
            # rung, so the wait comes from the modem's profile.
            deadline = time.time() + self.disconnect_wait
            while time.time() < deadline:
                line = self._read_cmd_line(timeout=1.0)
                if not line:
                    if self._cmd_eof:
                        break    # the modem closed its port: nothing to wait for
                    continue
                self._emit("RX-CMD", line)
                upper = line.upper()
                if upper == "PTT ON":
                    if self.ptt:
                        self.ptt.tx()
                elif upper == "PTT OFF":
                    if self.ptt:
                        self.ptt.rx()
                elif upper.startswith(self.RESP_DISCONNECTED):
                    break

        except OSError:
            pass

        # Final safety — ensure PTT is released
        if self.ptt:
            self.ptt.rx()

        self.connected = False
        self._cleanup()

    # Only for a modem that never reports BUFFER at all (no signal to wait
    # on): once this long has passed since the last send, treat what was
    # sent as gone. A modem that does report BUFFER is waited on instead.
    TX_DRAIN_GRACE_SECS = 3.0

    def disconnect_budget_secs(self) -> float:
        """Longest a clean disconnect() can take, from this modem's own
        profile: TX drain + the BBS's chance to hang up + the wait for
        DISCONNECTED (VARA 130 s, Mercury 540 s)."""
        return 2 * self.disconnect_wait + self.hangup_wait

    def wait_until_sent(self, stall_secs: float = 180, why: str = "") -> bool:
        """Block until the modem reports BUFFER 0 after our last send:
        everything we handed it is on the air and acknowledged. The VARA
        side of AGWTransport.wait_until_sent ('Y' frames).

        Until then the BBS has not seen the end of what we sent, so it
        can't have answered yet: a reply wait started earlier is timing
        our own transmission (a long message body at a low VARA rung).

        Ends on the modem's word, never on total time: True at BUFFER 0
        (or at once for a modem that never reports BUFFER), False if the
        link drops or the count stops going down for `stall_secs`."""
        reported, last_change, last_note = None, time.time(), 0.0
        while self.connected:
            with self._cmd_lock:
                if not self._buffer_seen or self._buffer_empty_since_send:
                    return True
                left = self._buffer
            now = time.time()
            if left != reported:
                last_change, reported = now, left
                if now - last_note >= 30:
                    self._emit("SYS",
                        f"Waiting for {self.modem_name} to send {left} "
                        f"byte(s) {why}…".replace("  ", " "))
                    last_note = now
            elif now - last_change >= stall_secs:
                self._emit("SYS",
                    f"{left} byte(s) still in {self.modem_name}'s buffer — "
                    f"no progress in {int(stall_secs)} s")
                return False
            time.sleep(0.2)
        return False

    def _wait_for_bbs_hangup(self) -> bool:
        """After `b`: wait for the modem to send it (BUFFER 0), then up to
        hangup_wait for the BBS to end the link. True if it did — the cmd
        monitor has then released PTT and closed the sockets. The cmd
        monitor keeps running throughout, so PTT and the CW ID are still
        handled."""
        # 1. `b` on the air. A modem that reports BUFFER: until it says
        #    BUFFER 0 after our send (while the count keeps going down;
        #    disconnect_wait with no progress is the backstop). Until
        #    2026-12-04 a BUFFER 0 left over from before the send counted
        #    after 3 s, so the hang-up window could start before the modem
        #    had even queued `b`. A modem that never reports BUFFER: the
        #    short grace, as there is nothing else to go on.
        if self._buffer_seen:
            self.wait_until_sent(stall_secs=self.disconnect_wait,
                                 why="before signing off")
        else:
            drain_end = time.time() + self.TX_DRAIN_GRACE_SECS
            while time.time() < drain_end:
                if not self.connected:
                    return True
                with self._cmd_lock:
                    if (self._buffer_seen
                            and self._buffer_empty_since_send):
                        break
                time.sleep(0.2)
        if not self.connected:
            return True
        hang_end = time.time() + self.hangup_wait
        while time.time() < hang_end:
            if not self.connected:
                return True
            time.sleep(0.2)
        return not self.connected

    def _cleanup(self):
        """Close sockets — called after disconnect or on error."""
        for sock in (self._data_sock, self._cmd_sock):
            if sock:
                try:
                    sock.close()
                except OSError:
                    pass
        self._cmd_sock  = None
        self._data_sock = None

    def abort(self):
        """Immediate dirty disconnect — use if clean disconnect hangs."""
        self._stop_evt.set()
        if self.ptt:
            self.ptt.rx()
        if self._cmd_sock:
            try:
                self._send_cmd("ABORT")
            except OSError:
                pass
        self.connected = False
        self._cleanup()

    def set_terminal_mode(self, enabled: bool):
        """
        Toggle whether the data reader emits [RX] log lines for terminal view.

        Under the single-reader architecture the reader thread is always
        running and always populates _data_buf — this flag only controls
        whether it also streams complete lines to the log. read_until()
        and friends work the same in either mode.

        flush_input() is NOT called here. Callers (mail check, YAPP, etc.)
        decide when to flush. See bbs_session.py docstrings for the
        per-operation ordering rules.

        Called by the session worker; the GUI's view switch uses
        set_view_streaming() so it can't flip this mid-read.
        """
        self._auto_hold = not enabled
        self._terminal_mode = enabled

    set_view_streaming = TelnetTransport.set_view_streaming

    def send(self, text):
        """Send text over RF via the modem's data port."""
        if not self.connected:
            raise ConnectionError(f"{self.modem_name} not connected")
        if isinstance(text, str):
            text = (text + "\r\n").encode("utf-8", errors="replace")
        with self._cmd_lock:
            self._last_send = time.time()
            self._buffer_empty_since_send = False
        self._data_sock.sendall(text)

    def flush_input(self):
        """Discard any unread bytes in the data buffer.

        Under single-reader, the background reader is the only thread that
        recv()'s from the socket. flush_input simply empties the shared
        buffer — bytes already on the wire will be picked up by the reader
        and end up in the next caller's read_until() result.
        """
        with self._data_lock:
            if self._data_buf:
                self._log("SYS",
                    f"flush_input: discarding {len(self._data_buf)} stale bytes")
            self._data_buf = b""

    def _link_lost(self):
        """Why a blocked read should give up now because the link is gone,
        or None while linked. Same rule as AGWTransport._link_lost.

        Until 2026-10-04 VARA reads ignored DISCONNECTED and ran out their
        silence timer instead. On air that day a VARA FM link failed during
        the login wait: VARA said DISCONNECTED at 16:04:57, but the login
        read kept going for a full minute, sent its 'A' nudge, then popped
        "Login failed" over the next session Bill had already started."""
        if self.connected:
            if self._data_eof:
                return (f"{self.modem_name} closed its data connection to "
                        f"QtC — is it still running?")
            return None
        return self._lost_reason or f"Not linked to {self.target_call}"

    def _note_rx(self, n: int):
        """Reader-side count of data handed over by the modem (caller holds
        _data_lock). Only for rx_stats()."""
        self._rx_frames = getattr(self, "_rx_frames", 0) + 1
        self._rx_bytes  = getattr(self, "_rx_bytes", 0) + n
        self._rx_last   = time.time()

    def rx_stats(self) -> dict:
        """What the modem has handed QtC so far, for a diagnostic line when
        a wait times out (R3 2026-12-06: Direwolf delivered a YAPP refusal
        that the YAPP wait never saw)."""
        th = (getattr(self, "_reader_thread", None)
              or getattr(self, "_data_thread", None))
        with self._data_lock:
            return {"frames":  getattr(self, "_rx_frames", 0),
                    "bytes":   getattr(self, "_rx_bytes", 0),
                    "last":    getattr(self, "_rx_last", 0.0),
                    "unread":  len(self._data_buf),
                    "reader_alive": bool(th and th.is_alive()),
                    "streaming": bool(self._terminal_mode),
                    "linked":  bool(getattr(self, "connected", False))}

    def peek_input(self) -> str:
        """Everything buffered and not yet read, without consuming it."""
        with self._data_lock:
            return self._data_buf.decode(self._text_codec, errors="replace")

    def _silence_over(self, data_deadline: float, timeout: float,
                      last_data: float) -> bool:
        """True once a data-port read has waited long enough.

        `data_deadline` is the usual silence deadline (last data byte +
        timeout). With modem_decides, a modem that is still keying,
        hearing, or switching modes is still working on the link, so the
        wait also runs to its last command-port line + timeout - but no
        further than MODEM_ACTIVITY_CAP past the last data byte."""
        now = time.time()
        if now < data_deadline:
            return False
        if not self.modem_decides:
            return True
        if now - last_data >= max(timeout, self.MODEM_ACTIVITY_CAP):
            return True
        return now >= self._last_modem_activity + timeout

    def last_link_activity(self) -> float:
        """time.time() of the last command-port line from a modem_decides
        modem (VARA too since 2026-12-04); 0.0 otherwise."""
        return self._last_modem_activity if self.modem_decides else 0.0

    def read_until(self, expected: str, timeout: int = 30) -> str:
        """
        Read from the modem's data port until expected string appears.
        Consumes from _data_buf — never calls recv() (the reader thread does).
        Same interface as TelnetTransport.read_until().
        """
        if isinstance(expected, str):
            expected_b = expected.encode("utf-8")
        else:
            expected_b = expected

        deadline = time.time() + timeout
        seen = -1
        last_data = time.time()
        while True:
            with self._data_lock:
                # User abort — return whatever's buffered now. The caller
                # checks abort_requested() and stops; the flag stays set
                # until the abort path resyncs.
                if self._abort.is_set():
                    result = self._data_buf
                    self._data_buf = b""
                    return result.decode(self._text_codec, errors="replace")
                if len(self._data_buf) != seen:
                    # Silence-based timeout — see read_until_any()
                    seen = len(self._data_buf)
                    deadline = time.time() + timeout
                    last_data = time.time()
                idx = self._data_buf.lower().find(expected_b.lower())
                if idx >= 0:
                    end = idx + len(expected_b)
                    result = self._data_buf[:end]
                    self._data_buf = self._data_buf[end:]
                    return result.decode(self._text_codec, errors="replace")
                lost = self._link_lost()
                if lost:
                    raise ConnectionError(lost)
                if (self._silence_over(deadline, timeout, last_data)
                        or len(self._data_buf) >= MAX_RX_BUFFER):
                    result = self._data_buf
                    self._data_buf = b""
                    return result.decode(self._text_codec, errors="replace")
            # No match yet — give the reader a moment to add more bytes
            time.sleep(0.05)

    def read_until_any(self, expected, timeout: int = 30):
        """Read until ANY string in `expected` appears.

        Returns (text, matched) where `matched` is the entry from
        `expected` that fired, or None on timeout/abort. Same
        consume-from-buffer contract as read_until() — never calls
        recv(); the reader thread owns the socket.

        Used for BBS paged output: with `OP n` set, LinBPQ interrupts a
        listing with "<A>bort, <R Msg(s)>, <CR> = Continue..>" instead of
        returning to the command prompt, so a caller has to watch for both
        terminators at once. Order matters — the first entry that matches
        at the EARLIEST buffer position wins, so pass the page prompt
        before the BBS prompt (the page prompt also ends in '>').
        """
        if isinstance(expected, str):
            expected = [expected]
        needles = [(e, e.encode("utf-8") if isinstance(e, str) else e)
                   for e in expected]

        deadline = time.time() + timeout
        seen = -1
        last_data = time.time()
        while True:
            with self._data_lock:
                if self._abort.is_set():
                    result = self._data_buf
                    self._data_buf = b""
                    return (result.decode(self._text_codec,
                                          errors="replace"), None)
                if len(self._data_buf) != seen:
                    # Time out on SILENCE, not total time: the deadline
                    # moves on while bytes keep arriving. Half-duplex RF
                    # can take minutes over one reply — never jump ahead.
                    seen = len(self._data_buf)
                    deadline = time.time() + timeout
                    last_data = time.time()
                low = self._data_buf.lower()
                best_idx, best = -1, None
                for entry, needle in needles:
                    i = low.find(needle.lower())
                    if i >= 0 and (best_idx < 0 or i < best_idx):
                        best_idx, best = i, (entry, needle)
                if best is not None:
                    end = best_idx + len(best[1])
                    result = self._data_buf[:end]
                    self._data_buf = self._data_buf[end:]
                    return (result.decode(self._text_codec,
                                          errors="replace"), best[0])
                lost = self._link_lost()
                if lost:
                    raise ConnectionError(lost)
                if (self._silence_over(deadline, timeout, last_data)
                        or len(self._data_buf) >= MAX_RX_BUFFER):
                    result = self._data_buf
                    self._data_buf = b""
                    return (result.decode(self._text_codec,
                                          errors="replace"), None)
            time.sleep(0.05)

    def read_eager(self) -> str:
        """Return and drain whatever is immediately in the buffer."""
        with self._data_lock:
            result = self._data_buf
            self._data_buf = b""
            return result.decode(self._text_codec, errors="replace")

    def read_all_pending(self, settle_time: float = 0.5) -> str:
        """Read all pending data, waiting briefly for the reader to drain new frames."""
        time.sleep(settle_time)
        result = ""
        chunk = self.read_eager()
        while chunk:
            result += chunk
            time.sleep(0.2)
            chunk = self.read_eager()
        return result

    def read_raw_bytes(self, n: int, timeout: float = 10.0) -> bytes:
        """
        Read exactly n raw bytes from _data_buf (populated by the reader).
        Used by YappReceiver for binary frame reading.
        Returns fewer than n bytes only if timeout expires.
        """
        deadline = time.time() + timeout
        seen = -1
        last_data = time.time()
        while True:
            with self._data_lock:
                if len(self._data_buf) != seen:
                    # Silence-based timeout — see read_until_any()
                    seen = len(self._data_buf)
                    deadline = time.time() + timeout
                    last_data = time.time()
                if len(self._data_buf) >= n:
                    result = self._data_buf[:n]
                    self._data_buf = self._data_buf[n:]
                    return result
                lost = self._link_lost()
                if lost:
                    raise ConnectionError(lost)
                if self._silence_over(deadline, timeout, last_data):
                    result = self._data_buf
                    self._data_buf = b""
                    return result
            time.sleep(0.02)

    def send_raw(self, data: bytes):
        """Send raw bytes without appending \\r\\n. Used for YAPP ACK/NAK bytes."""
        if not self.connected:
            raise ConnectionError(f"{self.modem_name} not connected")
        self._data_sock.sendall(data)


class AGWTransport:
    """
    AX.25 packet transport through an AGWPE-compatible modem — Direwolf,
    or (Qt)SoundModem.

    Unlike VARA there is ONE TCP socket (default port 8000), and
    everything on it is a frame: a 36-byte little-endian header followed
    by data_len bytes of data.

      offset  0  port       int32    radio port, 0 = first channel
              4  kind       1 byte   'C' connect, 'D' data, 'd' disconnect…
              6  pid        1 byte   0xF0 for BBS text
              8  call_from  10 bytes NUL padded
             18  call_to    10 bytes NUL padded
             28  data_len   uint32
             32  user       uint32   unused

    The modem runs the AX.25 link itself — QtC never builds an AX.25
    frame. BBS text arrives in 'D' frames and goes into _data_buf, the
    same shared buffer VaraTransport uses, so BBSSession can't tell the
    two apart.

    Connect sequence:
      1. Open the socket, start the single reader thread
      2. 'R' version and 'G' port list — logged; 'G' also checks that the
         radio port exists before anything is transmitted
      3. 'C' mycall -> BBS
      4. Wait for 'C' "*** CONNECTED With Station <BBS>", or a 'd' frame
         if the station never answers ("RETRYOUT" from Direwolf) or
         refuses ("From Station" — also (Qt)SoundModem's retry-out text)

    Disconnect sequence:
      1. BBSSession has already sent `b`
      2. Poll 'Y' (frames not yet acknowledged) until it reaches 0 — a
         'd' throws away anything still queued, `b` included
      3. Give the BBS HANGUP_WAIT_SECS to hang up by itself — LinBPQ
         sends its own DISC right after `b`
      4. Still linked? Send 'd' and wait for the modem's 'd' reply
         (DISC/UA on air)
      5. Only then close the socket. Closing it with the link still up
         frees the link inside Direwolf WITHOUT a DISC on the air, which
         leaves the BBS holding a dead session.

    The modems silently drop 'D' / 'd' / 'Y' frames whose callsigns don't
    match the link exactly (case and SSID), so the remote call is taken
    from the modem's own 'C' reply rather than from what the user typed.
    """

    _HDR        = struct.Struct("<IBxBx10s10sII")
    HEADER_LEN  = _HDR.size          # 36
    PID_TEXT    = 0xF0               # no layer 3 — plain BBS text
    # A header claiming more than this is a desync (wrong port, not an
    # AGW server), not a real frame. Direwolf itself caps data near 2 KB.
    MAX_RX_DATA = 65536

    # Floor, in seconds of SILENCE, for any wait on a BBS reply (applied
    # by BBSSession._reply_wait). Half-duplex 300 baud with RF retries can
    # go quiet a long while mid-reply, and a genuinely dead link is
    # reported by the modem itself (retries run out → 'd'), so QtC must
    # never give up early and send its next command over the BBS.
    MIN_REPLY_WAIT = 120

    # After `b` is acknowledged, how long disconnect() waits for the BBS to
    # hang up by itself before sending our own DISC. LinBPQ hangs up about
    # a second after `b`; sending 'd' straight away crossed its DISC on the
    # air and cost two wasted frames (our DISC, its DM) — 2026-09-10.
    HANGUP_WAIT_SECS = 10

    # Shown when the link is reset mid-session (see _handle_frame 'C').
    # Names the Direwolf fix on purpose (Bill, 2026-12-02): an AGW client
    # cannot ask for v2.0, only direwolf.conf can.
    LINK_RESET_MSG = (
        "The packet link to {bbs} was reset in the middle of the session, "
        "and the BBS started over, so QtC stopped. If you use Direwolf, "
        "add the line MAXV22 0 to direwolf.conf and restart Direwolf.")

    # The connect wait (2026-12-04, Bill's rule: the modem decides). The
    # modem ends every failed call itself with a 'd' once its retries run
    # out (Direwolf: RETRY x FRACK, longer on a busy channel or 300 baud),
    # so QtC no longer gives up after a fixed 120 s. While the call goes
    # on, QtC asks the modem for its version ('R', local, nothing on the
    # air) every CONNECT_PROBE_SECS; a modem that stops answering for
    # PROBE_REPLY_WAIT is reported as hung. CONNECT_CAP is the outer
    # backstop only, as VARA's connect_cap.
    CONNECT_PROBE_SECS = 30
    PROBE_REPLY_WAIT   = 10
    CONNECT_CAP        = 900

    def __init__(self, host, port, mycall, target_call, radio_port=0,
                 timeout=CONNECT_CAP, modem_name="Direwolf",
                 max_frame_data=256):
        self.host        = host
        self.port        = int(port)
        self.mycall      = self._norm_call(mycall)
        self.target_call = self._norm_call(target_call)
        self.radio_port  = int(radio_port)
        # QtC's outer backstop for the connect wait (see CONNECT_CAP). The
        # modem reports a failed connect itself; this only fires if it
        # keeps answering probes but never ends the call.
        self.timeout     = timeout
        self.modem_name  = modem_name
        # Largest payload QtC puts in one 'D' frame. Direwolf re-splits to
        # its own PACLEN; the cap keeps a long send under Direwolf's ~2 KB
        # receive buffer, which drops the client when exceeded.
        self.max_frame_data = max_frame_data
        # Callsign the modem uses for the far end — replaced by the
        # call_from of its 'C' reply once connected.
        self.remote_call = self.target_call

        self.sock        = None
        self.connected   = False
        self.agw_version = None
        self.radio_ports = []            # descriptions from the 'G' reply

        self._data_buf  = b""            # BBS bytes for read_until & co.
        self._data_lock = threading.Lock()
        self._send_lock = threading.Lock()   # sendall() from several threads
        self._stop_evt  = threading.Event()
        self._reader_thread = None
        self._line_buf  = ""             # reader-only: partial [RX] line
        self._terminal_mode = False

        # Reader -> connect()/disconnect() hand-off, all under _cond.
        self._cond       = threading.Condition()
        self._replies    = {}            # 'R' / 'G' / 'Y' -> latest data
        self._link_event = None          # ('C' | 'd', text) of the last link frame
        self._modem_hung = False         # stopped answering probes while calling
        self._sock_gone  = False         # modem closed the socket, or we did
        self._closing    = False         # our own disconnect is in progress
        self._lost_reason = None         # why the far end or the modem ended it

        self._log = None
        # Kept for interface parity with VaraTransport. The modem keys the
        # radio itself (or VOX does) — nothing here drives PTT.
        self.ptt  = None
        # Fired when the BBS or the modem ends the link unexpectedly.
        self._on_disconnected_cb = None
        self._text_codec = "utf-8"
        self._abort = threading.Event()

    # Buffer consumers are identical to VaraTransport's — same attribute
    # names (_data_buf, _data_lock, _abort, _text_codec, _terminal_mode,
    # _log) — so borrow them instead of keeping a third copy in step.
    # The readers ask self._link_lost(), which this class overrides.
    set_text_codec    = VaraTransport.set_text_codec
    request_abort     = VaraTransport.request_abort
    clear_abort       = VaraTransport.clear_abort
    abort_requested   = VaraTransport.abort_requested
    set_terminal_mode = VaraTransport.set_terminal_mode
    set_view_streaming = VaraTransport.set_view_streaming
    flush_input       = VaraTransport.flush_input
    read_until        = VaraTransport.read_until
    read_until_any    = VaraTransport.read_until_any
    read_eager        = VaraTransport.read_eager
    read_all_pending  = VaraTransport.read_all_pending
    read_raw_bytes    = VaraTransport.read_raw_bytes
    _note_rx          = VaraTransport._note_rx
    rx_stats          = VaraTransport.rx_stats
    peek_input        = VaraTransport.peek_input
    # The borrowed readers ask these about modem activity. AGW has no
    # such clock (modem_decides stays False), but they must exist: a737367
    # added the call and AGW reads crashed with AttributeError until
    # 2026-11-18 (tests/test_agw_reads.py).
    _silence_over      = VaraTransport._silence_over
    last_link_activity = VaraTransport.last_link_activity
    modem_decides        = False
    _last_modem_activity = 0.0

    # ── Internal helpers ──────────────────────────────────────────

    @staticmethod
    def _norm_call(call: str) -> str:
        """Uppercase, and drop a -0 SSID — the modems report SSID 0 as the
        bare call, and every later frame has to match their spelling."""
        c = (call or "").strip().upper()
        if c.endswith("-0"):
            c = c[:-2]
        return c

    @staticmethod
    def _frame_text(data: bytes) -> str:
        """Status texts end in CR plus a NUL counted in data_len."""
        return data.split(b"\0", 1)[0].decode("ascii", errors="replace").strip()

    def _emit(self, direction, text):
        if self._log:
            self._log(direction, text)

    def _send_frame(self, kind: str, data: bytes = b"",
                    call_from: str = "", call_to: str = "", pid: int = 0):
        # 9 characters max so byte 10 of each call field stays NUL.
        header = self._HDR.pack(
            self.radio_port, ord(kind), pid,
            call_from.encode("ascii", errors="replace")[:9],
            call_to.encode("ascii", errors="replace")[:9],
            len(data), 0)
        with self._send_lock:
            if self.sock is None:
                raise ConnectionError(f"{self.modem_name} not connected")
            try:
                self.sock.sendall(header + data)
            except OSError as e:
                raise ConnectionError(
                    f"Lost the connection to {self.modem_name} — {e}") from e

    def _wait_reply(self, kind: str, timeout: float, while_linked=False):
        """Wait for the modem's answer to an 'R' / 'G' / 'Y' request.
        Returns its data, or None on timeout. while_linked=True also stops
        waiting the moment the link goes down."""
        with self._cond:
            self._cond.wait_for(
                lambda: (kind in self._replies or self._sock_gone
                         or (while_linked and not self.connected)),
                timeout)
            return self._replies.pop(kind, None)

    def _wait_link_event(self, timeout: float):
        """Wait for the next 'C' / 'd' frame. Returns it, or None."""
        with self._cond:
            self._cond.wait_for(
                lambda: self._link_event is not None or self._sock_gone,
                timeout)
            return self._link_event

    def _reader(self):
        """
        Single-reader thread — the ONLY caller of recv() on self.sock.

        Reassembles the byte stream into AGW frames (a header can arrive
        split across recv() calls) and dispatches each one. 'D' data goes
        into _data_buf exactly as VaraTransport's data reader does, and is
        streamed as [RX] lines when _terminal_mode is on.
        """
        rx = b""
        while not self._stop_evt.is_set():
            sock = self.sock
            if sock is None:
                break
            try:
                chunk = sock.recv(4096)
            except socket.timeout:
                continue
            except OSError:
                chunk = b""
            if not chunk:
                self._on_socket_closed()
                return
            rx += chunk
            while len(rx) >= self.HEADER_LEN:
                (_port, kind, _pid, call_from, call_to,
                 data_len, _user) = self._HDR.unpack_from(rx)
                if data_len > self.MAX_RX_DATA:
                    self._emit("SYS",
                        f"{self.modem_name} sent a frame QtC can't read "
                        f"(length {data_len}) — is {self.host}:{self.port} "
                        f"really its AGW port?")
                    self._on_socket_closed()
                    return
                end = self.HEADER_LEN + data_len
                if len(rx) < end:
                    break
                data = rx[self.HEADER_LEN:end]
                rx = rx[end:]
                self._handle_frame(
                    chr(kind),
                    call_from.split(b"\0", 1)[0].decode("ascii", "replace"),
                    call_to.split(b"\0", 1)[0].decode("ascii", "replace"),
                    data)

    def _handle_frame(self, kind, call_from, call_to, data):
        if kind == "D":
            with self._data_lock:
                self._data_buf = _capped(self._data_buf + data)
                self._note_rx(len(data))
            if self._terminal_mode:
                self._stream_lines(data)
            else:
                self._line_buf = ""
        elif kind == "C":
            text = self._frame_text(data)
            self._emit("RX-CMD", text)
            with self._cond:
                # A second CONNECTED on a live link means the link was
                # reset and the BBS has started a new session: whatever
                # QtC is waiting for is gone, and the fresh banner would
                # be read as its answer (E7, 2026-10-01: "LM: 0 listed",
                # really 15). Direwolf does this after a v2.2 -> v2.0
                # fall-back; QtSoundModem only speaks v2.0 and never does.
                reset = self.connected and not self._closing
                if reset:
                    self._lost_reason = self.LINK_RESET_MSG.format(
                        bbs=self.remote_call)
                    self.connected = False
                else:
                    if call_from:
                        self.remote_call = call_from
                    self.connected = True
                self._link_event = ("C", text)
                self._cond.notify_all()
            if reset:
                self._emit("SYS", self._lost_reason)
                # End the BBS's new session too, so it doesn't sit idle -
                # on another thread, so this reader stays free to receive
                # the modem's 'd' confirming it. It used to send 'd', sleep
                # 0.5 s and close the socket from here, so the confirmation
                # could never arrive (timing audit, 2026-12-04). The GUI
                # hears at once: the link it was using is gone now.
                if self._on_disconnected_cb:
                    self._on_disconnected_cb()
                threading.Thread(target=self._end_reset_session,
                                 daemon=True, name="agw-reset-hangup").start()
        elif kind == "d":
            text = self._frame_text(data)
            self._emit("RX-CMD", text)
            with self._cond:
                unsolicited = self.connected and not self._closing
                if unsolicited:
                    # Set before connected drops — a blocked read raises
                    # with this text the moment it sees the link gone.
                    if "RETRYOUT" in text.upper():
                        self._lost_reason = (
                            f"Link to {self.remote_call} lost — "
                            f"{self.modem_name} ran out of retries")
                    else:
                        self._lost_reason = f"{self.remote_call} disconnected"
                self.connected   = False
                self._link_event = ("d", text)
                self._cond.notify_all()
            if unsolicited:
                self._emit("SYS", self._lost_reason)
                self._drop_link()
        elif kind in ("R", "G", "Y"):
            with self._cond:
                self._replies[kind] = data
                self._cond.notify_all()
        # Anything else ('X' register replies, monitor frames) is not ours.

    def _stream_lines(self, data: bytes):
        """Emit complete [RX] lines through the shared splitter, so a line
        split across AX.25 frames is reassembled, not printed in pieces.
        _line_buf carries the partial line between frames."""
        def _emit_line(s: str):
            if s:
                self._emit("RX", s)

        text = data.decode(self._text_codec, errors="replace")
        self._line_buf = _stream_rx_lines(text, self._line_buf, _emit_line)

    def _on_socket_closed(self):
        """The modem closed the socket (or quit), or we closed it."""
        with self._cond:
            unsolicited = (self.connected and not self._closing
                           and not self._stop_evt.is_set())
            if unsolicited:
                self._lost_reason = (
                    f"{self.modem_name} closed the connection — the link to "
                    f"{self.remote_call} is gone")
            self.connected  = False
            self._sock_gone = True
            self._cond.notify_all()
        if unsolicited:
            self._emit("SYS", self._lost_reason)
            self._drop_link()

    def _end_reset_session(self):
        """After a link reset (see the 'C' handler): ask the modem to end
        the BBS's fresh session and wait for its 'd' confirmation - the
        modem's word, not a sleep - then tear down. Not on the reader
        thread: the reader has to be running to receive that 'd'."""
        with self._cond:
            self._link_event = None
        try:
            self._send_frame("d", call_from=self.mycall,
                             call_to=self.remote_call)
            if self._wait_link_event(self.DISC_CONFIRM_WAIT) is None:
                self._emit("SYS",
                    f"No disconnect confirmation from {self.modem_name} "
                    f"— closing anyway")
        except ConnectionError:
            pass
        self._stop_evt.set()
        self._cleanup()          # the GUI was told when the reset came in

    def _drop_link(self):
        """Tear down after the far end or the modem ended the link.
        Runs on the reader thread, like VaraTransport's cmd monitor."""
        self._stop_evt.set()
        if self._on_disconnected_cb:
            self._on_disconnected_cb()
        self._cleanup()

    def _link_lost(self):
        """Why a blocked BBS read should stop now, or None while linked.

        Once the modem reports the link gone, nothing more can arrive. The
        one reader thread files every 'D' frame into _data_buf before it
        handles the 'd' that follows, so a read still matches anything
        that got through first. Waiting out MIN_REPLY_WAIT after that cost
        2+ minutes before the session noticed, and a read that timed out
        handed back half a message as if it were whole."""
        if self.connected:
            return None
        return self._lost_reason or f"Not linked to {self.remote_call}"

    def _handshake(self):
        self._send_frame("R")
        ver = self._wait_reply("R", 3.0)
        if ver is None or len(ver) < 8:
            raise ConnectionError(
                f"{self.host}:{self.port} did not answer like an AGW port.\n"
                f"Check that {self.modem_name} is running and that its AGW "
                f"port matches this BBS entry.")
        major, minor = struct.unpack_from("<II", ver)
        self.agw_version = f"{major}.{minor}"
        self._emit("SYS", f"{self.modem_name} AGW version {self.agw_version}")

        self._send_frame("G")
        info = self._wait_reply("G", 3.0)
        if info is None:
            self._emit("SYS", f"{self.modem_name} did not list its channels")
            return
        # "1;Port1 first soundcard mono;" — a count, then one description
        # per port. Port1 in the text is radio port 0 on the wire.
        parts = self._frame_text(info).split(";")
        self.radio_ports = [p.strip() for p in parts[1:] if p.strip()]
        for i, desc in enumerate(self.radio_ports):
            self._emit("SYS", f"  channel {i}: {desc}")
        try:
            count = int(parts[0])
        except ValueError:
            return
        if self.radio_port >= count:
            raise ConnectionError(
                f"{self.modem_name} has no channel {self.radio_port} — it "
                f"reports {count} channel(s), numbered from 0. Set Channel in "
                f"the BBS entry to match CHANNEL in the modem's config.")

    def _open_link(self):
        with self._cond:
            self._link_event = None
        self._emit("TX-CMD",
            f"CONNECT {self.mycall} {self.target_call} "
            f"(channel {self.radio_port})")
        self._send_frame("C", call_from=self.mycall, call_to=self.target_call)
        self._emit("SYS",
            f"Waiting for {self.modem_name} connection to {self.target_call}…")

        event = self._wait_for_call_result()
        if event and event[0] == "C":
            self._emit("SYS",
                f"{self.modem_name} connected to {self.remote_call}")
            return
        if event and event[0] == "d":
            if "RETRYOUT" in event[1].upper():
                why = "no answer"
            else:
                why = "no answer, or the station refused the connection"
            raise ConnectionError(
                f"{self.modem_name} could not connect to {self.target_call} "
                f"— {why}")
        if self._sock_gone:
            raise ConnectionError(
                f"{self.modem_name} closed the connection while connecting "
                f"to {self.target_call}")
        if self._modem_hung:
            self._cancel_call()
            raise ConnectionError(
                f"{self.modem_name} stopped answering QtC while calling "
                f"{self.target_call} — is it still running?")
        # Our own backstop fired — cancel the attempt so the modem stops
        # calling on the air.
        self._cancel_call()
        raise ConnectionError(
            f"Timed out waiting for {self.modem_name} connection to "
            f"{self.target_call} after {int(self.timeout)} s")

    def _cancel_call(self):
        """Ask the modem to stop a call still in progress."""
        self._closing = True
        try:
            self._send_frame("d", call_from=self.mycall,
                             call_to=self.target_call)
            self._wait_link_event(10)
        except (ConnectionError, OSError):
            pass

    def _wait_for_call_result(self):
        """Wait for the modem's 'C' (connected) or 'd' (failed) after our
        'C'. Returns the event, or None if the socket closed, the modem
        stopped answering probes (_modem_hung), or CONNECT_CAP passed."""
        self._modem_hung = False
        start = time.time()
        last_note = start
        while True:
            remaining = start + self.timeout - time.time()
            if remaining <= 0:
                return None
            event = self._wait_link_event(
                min(self.CONNECT_PROBE_SECS, remaining))
            if event is not None or self._sock_gone:
                return event
            # Still calling. Is the modem itself still there?
            with self._cond:
                self._replies.pop("R", None)
            try:
                self._send_frame("R")
            except (ConnectionError, OSError):
                return None
            if self._wait_reply("R", self.PROBE_REPLY_WAIT) is None:
                with self._cond:
                    if self._link_event is not None or self._sock_gone:
                        return self._link_event
                self._modem_hung = True
                return None
            now = time.time()
            if now - last_note >= 60:
                self._emit("SYS",
                    f"Still calling {self.target_call} — {self.modem_name} "
                    f"is still trying ({int(now - start)} s)")
                last_note = now

    DISC_CONFIRM_WAIT = 60   # for the modem's 'd' after ours

    def disconnect_budget_secs(self) -> float:
        """Longest a clean disconnect() normally takes: a TX drain that
        stops moving for 60 s, the BBS's chance to hang up, and the wait
        for the modem's DISC confirmation. (A drain that keeps moving can
        run longer - that is the link working, not stuck.)"""
        return 60 + self.HANGUP_WAIT_SECS + self.DISC_CONFIRM_WAIT

    def _wait_for_tx_drain(self, limit_secs: float = 60):
        """Poll 'Y' until nothing is queued or unacknowledged on the link,
        so the `b` sent just before disconnect() actually reaches the BBS."""
        self.wait_until_sent(stall_secs=limit_secs,
                             why="before disconnecting")

    def wait_until_sent(self, stall_secs: float = 180, why: str = "") -> bool:
        """Block until everything handed to the modem is on the air and
        acknowledged — 'Y' reports 0 frames outstanding.

        Until then the BBS has not even received the end of what we sent,
        so it cannot have answered: a reply wait started earlier is timing
        our own transmission. At 300 baud with MAXFRAME 1 each frame and
        its RR take ~5 s, so a 2 KB message body stays on the air longer
        than the 120 s silence floor, and the wait for "Message nnn saved"
        would run out while Direwolf is still sending the body.

        Gives up only when the count stops going down for `stall_secs` —
        never on total time; frame size, PACLEN and MAXFRAME don't matter.
        Returns True once nothing is outstanding (or the modem doesn't
        answer 'Y'), False if the link dropped or stalled.
        """
        reported, last_change, last_note = None, time.time(), 0.0
        while self.connected:
            with self._cond:
                self._replies.pop("Y", None)
            self._send_frame("Y", call_from=self.mycall,
                             call_to=self.remote_call)
            reply = self._wait_reply("Y", 2.0, while_linked=True)
            if reply is None or len(reply) < 4:
                # Link already gone, or the modem doesn't answer 'Y' for it.
                return self.connected
            outstanding = struct.unpack_from("<I", reply)[0]
            if outstanding == 0:
                return True
            now = time.time()
            if outstanding != reported:
                last_change = now
                reported = outstanding
                # First count, then at most every 30 s — a long body would
                # otherwise log one line per acknowledged frame.
                if now - last_note >= 30:
                    self._emit("SYS",
                        f"Waiting for {outstanding} frame(s) to be "
                        f"acknowledged {why}…".replace("  ", " "))
                    last_note = now
            elif now - last_change >= stall_secs:
                self._emit("SYS",
                    f"{outstanding} frame(s) still unacknowledged — no "
                    f"progress in {int(stall_secs)} s")
                return False
            time.sleep(1.0)
        return False

    def _cleanup(self):
        """Close the socket — called after disconnect or on error."""
        self._stop_evt.set()
        with self._send_lock:
            sock, self.sock = self.sock, None
        if sock:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass
        with self._cond:
            self.connected  = False
            self._sock_gone = True
            self._cond.notify_all()

    # ── Public interface (mirrors VaraTransport) ──────────────────

    def connect(self):
        """
        Open the AGW socket, check the modem, and bring up the AX.25 link.
        Raises ConnectionError if anything fails.
        """
        if not self.target_call:
            raise ConnectionError("No BBS callsign set.")
        for call in (self.mycall, self.target_call):
            if len(call) > 9:
                raise ConnectionError(
                    f"Callsign {call} is too long for AX.25 packet "
                    f"(9 characters at most, e.g. N0CALL-15).")
        try:
            self.sock = socket.create_connection((self.host, self.port),
                                                 timeout=5)
        except OSError as e:
            self.sock = None
            raise ConnectionError(
                f"Cannot reach {self.modem_name} AGW port "
                f"{self.host}:{self.port} — {e}\n"
                f"Is {self.modem_name} running?")
        # Short timeout so the reader notices _stop_evt promptly. Sends
        # are a few hundred bytes to a local socket, well inside it.
        self.sock.settimeout(0.5)
        self._stop_evt.clear()
        with self._cond:
            self._replies.clear()
            self._link_event = None
            self._sock_gone  = False
            self._closing    = False
            self._lost_reason = None
        self._reader_thread = threading.Thread(
            target=self._reader, daemon=True, name="agw-reader")
        self._reader_thread.start()

        try:
            self._handshake()
            self._open_link()
        except Exception:
            self._cleanup()
            raise

    def disconnect(self):
        """
        Clean disconnect — let the modem deliver what's queued (the `b`),
        then ask it for a DISC and wait for confirmation before closing.
        """
        if not (self.sock and self.connected):
            self._cleanup()
            return
        self._closing = True
        try:
            self._wait_for_tx_drain()
            if self.connected and self.HANGUP_WAIT_SECS:
                # Let the BBS end it — see HANGUP_WAIT_SECS
                with self._cond:
                    self._cond.wait_for(
                        lambda: not self.connected or self._sock_gone,
                        self.HANGUP_WAIT_SECS)
                if not self.connected:
                    self._emit("SYS", f"{self.remote_call} hung up")
            if self.connected:
                with self._cond:
                    self._link_event = None
                self._emit("TX-CMD", f"DISCONNECT {self.remote_call}")
                self._send_frame("d", call_from=self.mycall,
                                 call_to=self.remote_call)
                if self._wait_link_event(self.DISC_CONFIRM_WAIT) is None:
                    self._emit("SYS",
                        f"No disconnect confirmation from {self.modem_name} "
                        f"— closing anyway")
        except ConnectionError:
            pass
        self._cleanup()

    def abort(self):
        """Immediate disconnect — no drain. Still sends 'd' so the modem
        puts a DISC on the air instead of silently dropping the link."""
        self._closing = True
        if self.sock and self.connected:
            try:
                with self._cond:
                    self._link_event = None
                self._send_frame("d", call_from=self.mycall,
                                 call_to=self.remote_call)
                # Keep the socket until the modem confirms with its own
                # 'd' (it has put the DISC on the air), not a 0.5 s guess.
                self._wait_link_event(self.DISC_CONFIRM_WAIT)
            except ConnectionError:
                pass
        self._cleanup()

    def send(self, text):
        """Send text to the BBS. Lines end in CR only — the packet
        convention; LinBPQ treats CR as end of line."""
        if isinstance(text, str):
            text = (text + "\r").encode("utf-8", errors="replace")
        self.send_raw(text)

    def send_raw(self, data: bytes):
        """Send raw bytes without a line ending. Used for YAPP ACK/NAK bytes."""
        if not self.connected:
            raise ConnectionError(f"{self.modem_name} not connected")
        for i in range(0, len(data), self.max_frame_data):
            self._send_frame("D", data[i:i + self.max_frame_data],
                             call_from=self.mycall, call_to=self.remote_call,
                             pid=self.PID_TEXT)


class VaraControl:
    """
    Persistent connection to a VARA-protocol modem's command and data ports.

    Holds both port 8300 (cmd) and port 8301 (data) open continuously
    while the app is running — exactly like LinBPQ and VARA Terminal do.
    This keeps VARA's TCP indicator green and keeps VARA in a ready state.

    When a BBS session starts, both sockets are closed so VaraTransport
    can take them over.  They are re-opened when the session ends.
    """

    def __init__(self, vara_host: str = "127.0.0.1",
                 cmd_port: int = 8300, data_port: int = 8301):
        self.vara_host = vara_host
        self.cmd_port  = cmd_port
        self.data_port = data_port
        self._sock      = None   # cmd port 8300
        self._data_sock = None   # data port 8301
        self._lock     = threading.Lock()
        self._log      = None
        # Pre-session DCD/channel-busy tracking. VARA emits "BUSY ON" /
        # "BUSY OFF" lines on the cmd port whenever channel activity is
        # detected. A small reader thread keeps `_busy` current so
        # Mail-Call can do a polite pre-flight check before transmitting.
        # Default False = clear; VARA only emits on state change so a
        # genuinely-quiet channel never sets this True.
        self._busy = False
        self._busy_last_update = 0.0
        self._linked_at = 0.0      # time.monotonic() of the last cmd link
        self._reader_thread = None
        self._reader_stop = threading.Event()
        # Bumped by close(). open(gen=...) from a background re-link does
        # nothing if a close() happened since the caller read `gen` — so a
        # re-link in flight can never take the port back from a session
        # that is just starting.
        self.gen = 0
        # True while a session (VaraTransport) owns the modem's ports.
        # open() refuses until reclaim(). Mercury takes one command client
        # and a NEW connection replaces the old one, so an idle re-open
        # in the middle of a connect killed the call (2026-11-14: the
        # 8 s _vara_recover of an earlier failed connect fired 4 s into
        # the next one). Real VARA hid this.
        self._lent = False

    def _emit(self, direction: str, text: str):
        if self._log:
            self._log(direction, text)

    def open(self, gen: int = None) -> bool:
        """
        Open both the command (8300) and data (8301) sockets.
        Returns True if at least the command port connected.
        Never raises.  Safe to call multiple times.
        gen: skip the open if close() was called since this value of
        self.gen was read.
        """
        with self._lock:
            if self._lent:
                return False
            if gen is not None and gen != self.gen:
                return False
            # Command port
            if not self._sock:
                try:
                    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    s.settimeout(2.0)
                    s.connect((self.vara_host, self.cmd_port))
                    self._sock = s
                    self._linked_at = time.monotonic()
                except OSError:
                    self._sock = None

            # Data port — hold open so VARA sees a connected client
            if not self._data_sock:
                try:
                    d = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    d.settimeout(2.0)
                    d.connect((self.vara_host, self.data_port))
                    self._data_sock = d
                except OSError:
                    self._data_sock = None

        # Spin up the BUSY-state reader if the cmd port opened and the
        # thread isn't already running. Daemon thread; dies with the app.
        if self._sock and (self._reader_thread is None
                           or not self._reader_thread.is_alive()):
            self._reader_stop.clear()
            self._reader_thread = threading.Thread(
                target=self._reader_loop,
                name="VaraIdleReader",
                daemon=True,
            )
            self._reader_thread.start()

        return self._sock is not None

    def close(self):
        """Close both sockets and stop the busy-reader thread."""
        self._reader_stop.set()
        with self._lock:
            self.gen += 1
            for sock in (self._sock, self._data_sock):
                if sock:
                    try:
                        sock.close()
                    except OSError:
                        pass
            self._sock      = None
            self._data_sock = None
        if self._reader_thread and self._reader_thread.is_alive():
            self._reader_thread.join(timeout=2.0)
        self._reader_thread = None
        # What this link reported says nothing about the next one, which
        # may be another modem.
        self._busy = False

    def lend(self):
        """Hand the ports to a session: close, and refuse open() until
        reclaim()."""
        with self._lock:
            self._lent = True
        self.close()

    def reclaim(self, gen: int = None, reopen: bool = True) -> bool:
        """Take the ports back after a session and re-open.
        gen: only if no newer lend()/close() happened since gen was read,
        so a late recovery timer can't steal the port from a newer
        connect.
        reopen=False: just take the ports back; the caller opens them off
        its own thread (the GUI uses its background re-link: a blocking
        open with the modem closed costs 4 s on Windows)."""
        with self._lock:
            if gen is not None and gen != self.gen:
                return False
            self._lent = False
        return self.open() if reopen else True

    @property
    def lent(self) -> bool:
        return self._lent

    def retarget(self, host: str, cmd_port: int, data_port: int) -> bool:
        """Point the idle link at another modem address (the selected BBS
        entry's). Closes the old link; the caller or the re-link timer
        opens the new one. Does nothing while a session has the ports
        (lent) or when the address is unchanged. Returns True if moved."""
        new = (host, int(cmd_port), int(data_port))
        if self._lent or new == (self.vara_host, int(self.cmd_port),
                                 int(self.data_port)):
            return False
        self.close()
        self.vara_host, self.cmd_port, self.data_port = new
        return True

    def linked_secs(self) -> float:
        """How long the modem has been linked; 0 when it isn't."""
        return time.monotonic() - self._linked_at if self.is_open else 0.0

    def is_busy(self) -> bool:
        """Return VARA's current BUSY state (DCD-equivalent).

        False = clear OR unknown (no traffic since startup). VARA emits
        BUSY ON / BUSY OFF only on state changes; a genuinely quiet
        channel never flips this to True. Used by Mail-Call's pre-flight
        check to avoid transmitting over an active QSO.
        """
        return self._busy

    def _reader_loop(self):
        """
        Read lines from the cmd port and track BUSY state.

        Stays silent (does not call self._emit) — the verbose [RX-CMD]
        logging belongs to VaraTransport's monitor thread during an
        active session. While idle, we just track _busy invisibly.
        """
        buf = b""
        while not self._reader_stop.is_set():
            sock = self._sock
            if sock is None:
                self._reader_stop.wait(1.0)
                continue
            try:
                chunk = sock.recv(4096)
            except socket.timeout:
                continue
            except OSError:
                self._drop_dead(sock)
                buf = b""
                self._reader_stop.wait(0.5)
                continue
            if not chunk:
                # Socket closed by VARA (VARA quit). Forget both sockets so
                # is_open goes False and the GUI's re-link timer can reopen
                # them once VARA is back — until 2026-10-01 a dead socket
                # stayed "open" for good.
                self._drop_dead(sock)
                buf = b""
                self._reader_stop.wait(1.0)
                continue
            buf += chunk
            while True:
                # Find the earliest line terminator (\r or \n)
                idx = -1
                for ch in (b"\r", b"\n"):
                    p = buf.find(ch)
                    if p >= 0 and (idx < 0 or p < idx):
                        idx = p
                if idx < 0:
                    break
                line = buf[:idx].decode("utf-8", errors="replace").strip()
                buf = buf[idx + 1:]
                if not line:
                    continue
                upper = line.upper()
                if upper.startswith("BUSY ON"):
                    self._busy = True
                    self._busy_last_update = time.time()
                elif upper.startswith("BUSY OFF"):
                    self._busy = False
                    self._busy_last_update = time.time()

    def _drop_dead(self, sock):
        """Forget both sockets after the cmd socket `sock` died, unless
        open()/close() already replaced it in the meantime."""
        with self._lock:
            if self._sock is not sock:
                return
            for s in (self._sock, self._data_sock):
                if s:
                    try:
                        s.close()
                    except OSError:
                        pass
            self._sock      = None
            self._data_sock = None
            self._busy      = False

    def send(self, cmd: str) -> bool:
        """
        Send a single command to the modem.  Tries to reconnect once if the
        socket has gone stale.  Returns True if the send succeeded.
        """
        for attempt in range(2):
            with self._lock:
                if self._sock is None:
                    break
                try:
                    # CR only — see VaraTransport._send_cmd
                    self._sock.sendall((cmd + "\r").encode("utf-8"))
                    self._emit("TX-CMD", cmd)
                    return True
                except OSError:
                    try:
                        self._sock.close()
                    except OSError:
                        pass
                    self._sock = None
            if attempt == 0:
                self.open()
        return False

    def set_bandwidth(self, bw: str) -> bool:
        """Push a bandwidth selection to the modem: BW500 / BW2300.

        Caller passes the raw user-facing value — "500", "2300",
        "NARROW" or "WIDE". VARA FM's Narrow / Wide is set in VARA FM
        itself (it answers WRONG to a NARROW / WIDE command, on air
        2026-12-02), so those send nothing."""
        if not bw:
            return False
        up = bw.upper().strip()
        if up in ("NARROW", "WIDE"):
            return False
        return self.send(f"BW{up}")

    @property
    def is_open(self) -> bool:
        return self._sock is not None

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, *_):
        self.close()
