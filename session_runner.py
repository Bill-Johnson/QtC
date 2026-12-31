# QtC v1.1.0-dev — session_runner.py  (built 2026-12-31)
# VARA BBS Client — A modern BBS client for LinBPQ/BPQ32 nodes
# via VARA HF, VARA FM, and Telnet.
#
# Copyright (C) 2025-2026 Bill Johnson, KC9MTP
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
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""The BBS session engine: connect, log in, check and read mail, send,
bulletins, categories, YAPP downloads, disconnect.

Moved out of main_window.SessionWorker on 2026-12-12 (refactor step 3; see
CLAUDE.md, "Core modules vs main_window.py"). Qt-free. The code is the same,
only its home changed.

SessionRunner is a mixin. It reports everything through attributes named
sig_log, sig_connected, ... (SIGNAL_NAMES), each with an .emit(...):
  - main_window.SessionWorker(QThread, SessionRunner) supplies them as Qt
    signals and runs tasks on its own thread, queued as before;
  - HeadlessSession below supplies plain Python Signals and runs a task on
    the caller's thread (tests, and later a headless / Pi / phone front end).

Tests that stub save_config for these flows must patch
session_runner.save_config (this module calls it directly).
"""
import time

from transport import TelnetTransport
from transport import VARA_MODEMS, entry_vara_address
from transport import ConnectCancelled
from bbs_session import BBSSession, DownloadAborted, SendAbandoned
from config import save_config, entry_page_limit
import credentials

# AX.25 packet modems reached over AGW — transport key -> display name.
AGW_MODEMS = {"direwolf": "Direwolf", "soundmodem": "(Qt)SoundModem"}
AGW_DEFAULT_PORT = 8000   # Direwolf and QtSoundModem both default here

# Carried on sig_yapp_error to mean "the user pressed Abort", which is not
# a failure and must not raise an error box. A sentinel rather than a second
# signal, so nothing downstream of the worker had to change.
_YAPP_ABORTED = "__user_aborted__"

# Every event the engine reports (main_window's SessionWorker declares the
# same names as pyqtSignals).
SIGNAL_NAMES = (
    "sig_log",
    "sig_connected",
    "sig_rf_connected",
    "sig_disconnected",
    "sig_connect_cancelled",
    "sig_mail_summary",
    "sig_download_done",
    "sig_send_result",
    "sig_error",
    "sig_ll_ready",
    "sig_progress",
    "sig_bulletin_check",
    "sig_bulletin_done",
    "sig_categories_ready",
    "sig_yapp_progress",
    "sig_yapp_done",
    "sig_yapp_error",
)


class Signal:
    """A plain stand-in for a Qt signal: connect(fn), emit(*args)."""

    def __init__(self):
        self._slots = []

    def connect(self, fn):
        self._slots.append(fn)

    def emit(self, *args):
        for fn in list(self._slots):
            fn(*args)


class SessionRunner:
    """The session engine as a mixin; see the module docstring."""

    # Paging (OP): re-send `OP n` to a BBS after this many days.
    OP_REFRESH_DAYS = 30

    def _init_runner(self, config, bbs_entry, db):
        self.config    = config
        self.bbs_entry = bbs_entry
        self.db        = db
        self.session   = None
        self._task     = None
        # Set from the GUI thread by Cancel on Bulletins → Refresh now;
        # read by _run_connect_lc between the login and the LC.
        self.lc_cancel = False
        # Connect pacing for VARA-protocol modems, set by the GUI before
        # the connect (see VaraTransport.startup_wait / port_retry_secs),
        # and Disconnect-while-connecting (cancel_connect).
        self.modem_startup_wait = 0.0
        self.modem_port_retry   = None
        self._cancel_requested  = False

    def cancel_connect(self) -> bool:
        """Disconnect pressed while connecting (GUI thread). For a
        VARA-protocol modem this stops the port retries or the modem's
        calling at once; connect() then raises ConnectCancelled. Returns
        False when it can't help (other transports, or the link is
        already up) — use do_disconnect() then."""
        if self.bbs_entry.get("transport") not in VARA_MODEMS:
            return False
        s = self.session
        t = getattr(s, "transport", None) if s else None
        if t is None:
            self._cancel_requested = True     # _make_session passes it on
            return True
        if t.connected:
            return False
        self._cancel_requested = True
        return t.cancel_connect()

    def do_abort(self):
        """Stop an in-progress download immediately (called from the GUI
        thread). Sets the transport abort flag so the worker's blocked read
        returns at once; the download path then sends 'A' to the BBS and
        resyncs to the command prompt, leaving the session connected. Safe
        to call mid-download — it only flips a threading.Event."""
        s = self.session
        if s and getattr(s, "transport", None) \
                and hasattr(s.transport, "request_abort"):
            s.transport.request_abort()

    def _make_session(self):
        e         = self.bbs_entry
        transport = e.get("transport", "vara_hf")

        if transport == "telnet":
            t = TelnetTransport(e["host"], e["telnet_port"], timeout=30)
            t._log = lambda d, txt: self.sig_log.emit(f"[{d}] {txt.strip()}")
            # BBS hung up on its own — update the GUI like VARA / AGW do
            t._on_disconnected_cb = lambda: self.sig_disconnected.emit()
            user_info = {k: self.config["user"].get(k, "")
                         for k in ("name", "qth", "zip", "home_bbs")}
            # This BBS's own login; the password comes from config.json or
            # the keyring. No login saved -> "" (Terminal view: you type it).
            t_user, t_pw, src = credentials.resolve_telnet_login(self.config, e)
            if src == "none":
                self.sig_log.emit("[SYS] Telnet: no login saved for this BBS")
            else:
                self.sig_log.emit(
                    f"[SYS] Telnet login: {t_user} "
                    f"({'this BBS' if src == 'bbs' else 'old My Station login'})")
            s = BBSSession(t,
                           mycall=self.config["user"]["callsign"],
                           password=t_pw,
                           telnet_user=t_user,
                           user_info=user_info)

        elif transport in VARA_MODEMS:
            from transport import VaraTransport
            profile       = VARA_MODEMS[transport]
            vara_host, vara_cmd_port, vara_data_port = entry_vara_address(
                self.config.get("vara", {}), e)
            mycall        = self.config["user"]["callsign"]
            target_call   = e.get("callsign", "")
            if not target_call:
                raise ValueError(
                    f"No BBS callsign set for {profile['name']} connection.")
            # Fall back to the modem's default BW when the entry lacks a
            # saved value (legacy entries pre-FM-BW support). The profile
            # supplies the timeouts — VARA's are the old fixed values.
            bw = e.get("bw") if e.get("bw") in profile["bw"] else profile["bw_default"]
            t = VaraTransport(
                vara_host=vara_host,
                cmd_port=vara_cmd_port,
                data_port=vara_data_port,
                mycall=mycall,
                target_call=target_call,
                bandwidth=bw,
                profile=profile,
            )
            t._log = lambda d, txt: self.sig_log.emit(f"[{d}] {txt.strip()}")
            t.startup_wait = self.modem_startup_wait
            if self.modem_port_retry:
                t.port_retry_secs = self.modem_port_retry
            if self._cancel_requested:
                t._cancel_evt.set()

            # Wire remote-disconnect callback so BBS/VARA timeout updates the GUI
            t._on_disconnected_cb = lambda: self.sig_disconnected.emit()

            # Attach PTT controller if configured (COM RTS/DTR, flrig, rigctld)
            from ptt import make_ptt, PTTController
            ptt = make_ptt(self.config.get("ptt", {}))
            if ptt is not None:
                ptt._log = lambda d, txt: self.sig_log.emit(f"[{d}] {txt.strip()}")
                # Stuck key / 35 s watchdog (every PTT kind since
                # 2026-12-19) — fired from a worker thread, so it goes
                # out through a signal, never a QMessageBox here.
                ptt._on_alert = lambda m: self.sig_error.emit(m)
                ptt.long_tx_s = profile.get("long_tx_s", 20)
                ptt.modem_name = profile["name"]
                ptt.open()
                if not ptt.is_open:
                    # Don't abort the connect — VOX users and "I'll fix it later"
                    # users can still operate. But shout about it so the user
                    # isn't watching the waterfall transmit with a silent radio.
                    if isinstance(ptt, PTTController):
                        msg = (f"PTT port {ptt.port!r} did not open: "
                               f"{ptt.last_error or 'unknown error'}. "
                               f"This port may be open in Vara Terminal or another "
                               f"app — close it and reconnect.")
                    else:
                        msg = (f"PTT: could not reach {ptt.KIND} at {ptt.where}: "
                               f"{ptt.last_error or 'unknown error'}. "
                               f"Start {ptt.KIND} (with the radio connected) "
                               f"and reconnect.")
                    self.sig_log.emit(f"[PTT] *** {msg} ***")
                    self.sig_error.emit(msg)
                t.ptt = ptt

            user_info = {k: self.config["user"].get(k, "")
                         for k in ("name", "qth", "zip", "home_bbs")}
            s = BBSSession(t, mycall=mycall, user_info=user_info)
            s._rf_connected_cb = lambda: self.sig_rf_connected.emit()

        elif transport in AGW_MODEMS:
            from transport import AGWTransport
            mycall      = self.config["user"]["callsign"]
            target_call = e.get("callsign", "")
            if not target_call:
                raise ValueError("No BBS callsign set for packet connection.")
            t = AGWTransport(
                host=e.get("host") or "127.0.0.1",
                port=e.get("agw_port") or AGW_DEFAULT_PORT,
                mycall=mycall,
                target_call=target_call,
                radio_port=e.get("agw_radio_port", 0),
                modem_name=AGW_MODEMS[transport],
                # QtSoundModem sends each 'D' frame as ONE I-frame with no
                # PACLEN split of its own, so QtC's chunk is the on-air
                # frame size. Direwolf re-splits to its PACLEN either way.
                max_frame_data=128 if transport == "soundmodem" else 256,
            )
            t._log = lambda d, txt: self.sig_log.emit(f"[{d}] {txt.strip()}")
            # BBS or modem ended the link — update the GUI like VARA does
            t._on_disconnected_cb = lambda: self.sig_disconnected.emit()
            # No PTTController here: the modem keys the radio itself, or
            # VOX does. AGW has no PTT ON/OFF message for QtC to act on.

            user_info = {k: self.config["user"].get(k, "")
                         for k in ("name", "qth", "zip", "home_bbs")}
            s = BBSSession(t, mycall=mycall, user_info=user_info)
            s._rf_connected_cb = lambda: self.sig_rf_connected.emit()

        else:
            raise ValueError(f"Unknown transport: {transport}")

        # Apply the user-selected text codec for decoding BBS content
        # (utf-8 default; cp437/cp850 render DOS box-drawing bulletins —
        # GitHub issue #2). The transport validates the name and silently
        # falls back to utf-8 if it is unknown.
        if hasattr(t, "set_text_codec"):
            t.set_text_codec(self.config.get("app", {}).get("text_codec", "utf-8"))

        s._log = lambda d, txt: self.sig_log.emit(f"[{d}] {txt.strip()}")
        return s

    def _maybe_set_page_length(self, mycall_bbs: str):
        """
        Send `OP n` if this BBS has never been told, the number changed in
        Settings, or the last one is older than OP_REFRESH_DAYS.

        The BBS stores this in the user record, so it is one line on the
        wire every 30 days — not every connect. See
        feedback_rf_airtime_politeness: recurring TX is gated by a time
        delta, never by "every connect".
        """
        import datetime as _dt
        want = entry_page_limit(self.config, self.bbs_entry)
        # The BBS keeps OP in the record of the user who logged in. Over
        # Telnet that is the Telnet username (which can differ from the
        # callsign), so it gets its own record here — otherwise a Telnet
        # entry at OP 0 and an RF entry at OP 20 for the same BBS would
        # keep "changing" each other's value and re-send OP every time.
        t_user = (self.bbs_entry.get("telnet_user") or "").strip().upper()
        if self.bbs_entry.get("transport") == "telnet" and t_user:
            mycall_bbs = f"{t_user}@{mycall_bbs.split('@', 1)[-1]}"
        store = self.config.setdefault("bbs_paging", {})
        rec   = store.get(mycall_bbs) or {}

        due = True
        if rec.get("value") == want and rec.get("set_at"):
            try:
                last = _dt.datetime.strptime(
                    str(rec["set_at"]).replace("Z", ""), "%Y-%m-%dT%H:%M:%S")
                due = (_dt.datetime.utcnow() - last) >= \
                      _dt.timedelta(days=self.OP_REFRESH_DAYS)
            except (ValueError, TypeError):
                due = True   # unreadable stamp — treat as never set

        if not due:
            self.session.page_length = want
            self.sig_log.emit(
                f"[SYS] Page limit already set on this BBS (OP {want}) "
                f"— not resending")
            return

        self.sig_log.emit(f"[SYS] Setting BBS page limit — OP {want}")
        result = self.session.set_page_length(want)

        if result == "refused":
            # The value is out of range for this BBS, so paging is still
            # at whatever it was. Do NOT record it: recording would mean
            # not trying again for OP_REFRESH_DAYS, and the user has not
            # had a chance to correct the setting yet.
            self.sig_log.emit(
                f"[SYS] BBS refused OP {want} — this BBS entry's page "
                f"limit (BBS List → Edit) is below what this BBS accepts "
                f"(LinBPQ wants {BBSSession.PAGE_MIN} or more, or 0 for "
                f"no paging). Nothing recorded; QtC will try again.")
            return

        store[mycall_bbs] = {
            "value":  want,
            "set_at": _dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S"),
        }
        save_config(self.config)
        if result != "confirmed":
            self.sig_log.emit(
                f"[SYS] BBS did not confirm OP {want} — it may not support "
                f"paging. QtC handles either case.")

    def _bump_watermark(self, mycall_bbs: str, messages):
        """
        Keep bbs_watermarks current from whatever we listed this session.

        Nothing reads it any more — the LM / L> scheme does not need it.
        It is maintained so a future Advanced mode can offer the old
        BBS-wide `L <watermark>-` sweep without needing a catch-up
        connect first. See CLAUDE.md → ARCHITECTURE NOTES.
        """
        if not messages:
            return
        high = max(m.msg_number for m in messages)
        prev = self.db.get_watermark(mycall_bbs) or 0
        if high > prev:
            self.db.set_watermark(mycall_bbs, high)

    def _run_terminal_connect(self):
        """Terminal / Debug view: a dumb terminal (Bill, 2026-09-13). Bring
        up the link, stream whatever the BBS sends, and stop — no OP, no LM,
        no login script. The one exception is Telnet's username and password
        (BBSSession.connect_only). The `bbs` command, registration answers
        and a parked page menu are the user's to type.
        Buttons still work: the worker picks up the BBS prompt from what
        was shown (BBSSession.learn_prompt), and OP is caught up before a
        bulletin sweep (_run_check_bulletins)."""
        t = self.session.transport
        if hasattr(t, "set_terminal_mode"):
            t.set_terminal_mode(True)     # before connect, so the banner shows
        self.session.connect_only()
        self.sig_connected.emit()
        self.sig_log.emit(
            "[SYS] Terminal connect — from here nothing is sent or read "
            "until you type it")

    def _login_failed_text(self) -> str:
        """The session's own reason when it has one (e.g. the BBS hung up
        mid-login), else the generic hint."""
        why = getattr(self.session, "login_error", None)
        if getattr(self.session, "login_cancelled", False):
            return why          # "Cancelled — QtC hung up …", not a failure
        return (f"Login failed — {why}" if why else
                "Login failed — check callsign and BBS address.")

    def _run_connect_lc(self):
        """Bulletins → Refresh now when nothing is connected (Bill,
        2026-11-29): connect to the Home BBS, log in, send LC, hang up.
        Nothing else goes on the air — no OP, no LM, no bulletin sweep, no
        outbox — so the user gets the category list for the cost of one
        command. sig_ll_ready never fires, which is what keeps the GUI's
        mail autopilot out of it. Registration questions on a first visit
        are answered by connect_and_login exactly as on a normal connect."""
        self.session = self._make_session()
        if not self.session.connect_and_login():
            # Close what the login left open (2026-12-19): a packet link
            # stayed up on the BBS, a Telnet socket stayed open.
            self.session.abandon_login()
            self.sig_error.emit(self._login_failed_text())
            return
        self.sig_connected.emit()
        if self.session.new_user:
            self.sig_log.emit("[SYS] New user registration completed.")
        try:
            if self.lc_cancel:
                self.sig_log.emit("[SYS] Category refresh cancelled — hanging up")
            else:
                self.sig_log.emit(
                    "[SYS] Category refresh — sending LC, then hanging up")
                self._run_list_categories(False)
        finally:
            self._run_disconnect()

    def _run_connect_and_check(self, login_only: bool = False):
        self.session = self._make_session()
        if login_only:
            self._run_terminal_connect()
            return
        if not self.session.connect_and_login():
            # Close what the login left open (2026-12-19): a packet link
            # stayed up on the BBS, a Telnet socket stayed open.
            self.session.abandon_login()
            self.sig_error.emit(self._login_failed_text())
            return
        self.sig_connected.emit()

        if self.session.new_user:
            self.sig_log.emit("[SYS] New user registration completed.")

        mycall    = self.config.get("user", {}).get("callsign", "NOCALL").upper()
        bbs_call  = self.bbs_entry.get("callsign", "").upper()
        mycall_bbs = f"{mycall}@{bbs_call}"

        # Pause the terminal monitor for the whole OP / LM sequence
        if hasattr(self.session.transport, "set_terminal_mode"):
            self.session.transport.set_terminal_mode(False)
        self.session.transport.flush_input()

        try:
            # ── Page limit — first connect here, or every 30 days ──
            self._maybe_set_page_length(mycall_bbs)

            # ── Personal mail: LM, and only LM ─────────────────────
            # LM lists just the messages addressed to this callsign, so
            # its size tracks YOUR mailbox and not the BBS's traffic.
            # The old scheme listed the whole BBS from a watermark
            # (`L 279-`), which after a fortnight away from a busy node
            # meant hundreds or thousands of header lines on the air
            # before a single byte of your own mail moved.
            self.sig_log.emit("[SYS] Checking personal mail — sending LM")
            summary  = self.session.check_mail(new_only=False)
            messages = summary.all_messages
        finally:
            if hasattr(self.session.transport, "set_terminal_mode"):
                self.session.transport.set_terminal_mode(True)

        self._bump_watermark(mycall_bbs, messages)

        # LM already guarantees "addressed to me", so the filtering here is
        # only about type and origin. Match on the base callsign so mail to
        # an SSID of ours (N0CALL-1) is not thrown away.
        mybase = mycall.split("-")[0]

        def _is_my_personal(m):
            return (m.msg_type == "P"
                    and m.to_call.split("-")[0] == mybase
                    and m.to_call != "SYSOP"
                    and m.from_call != "SYSTEM")

        # PN only — new unread personal mail (normal auto-download)
        new_only = [
            m for m in messages if _is_my_personal(m) and m.status == "N"
        ]
        # PN + PY — all personal mail (first-visit "All" choice)
        all_personal = [
            m for m in messages if _is_my_personal(m)
        ]

        self.sig_log.emit(
            f"[SYS] LM: {len(messages)} listed, "
            f"{len(new_only)} new personal, "
            f"{len(all_personal)} personal total")

        # Bulletins are no longer scraped out of a BBS-wide listing — they
        # get their own bounded `L> CATEGORY` sweep after the mail stage,
        # so the third list is always empty here. The signal signature is
        # unchanged so nothing downstream had to move.
        self.sig_ll_ready.emit(bbs_call, new_only, all_personal, [])

    def _run_mail_check(self, new_only: bool):
        # Disable data streaming while _expect handles the LM response,
        # then always hand the monitor back — _run_download turns it off
        # again itself if there is anything to fetch.
        if hasattr(self.session.transport, "set_terminal_mode"):
            self.session.transport.set_terminal_mode(False)
        # Whatever was typed and answered in the Terminal is still in the
        # receive buffer — LM would match the first stale prompt in it.
        self.session.transport.flush_input()
        try:
            summary = self.session.check_mail(new_only=new_only)
        finally:
            if hasattr(self.session.transport, "set_terminal_mode"):
                self.session.transport.set_terminal_mode(True)
        self.sig_mail_summary.emit(summary)

    def _run_terminal_send(self, cmd: str):
        """
        Send a raw command to the BBS in terminal mode.
        The data monitor thread streams all responses directly to the
        terminal display as [RX] log lines — no _expect() needed here.
        """
        if not self.session:
            self.sig_log.emit("[SYS] Not connected — cannot send command")
            return
        sign_off = cmd.strip().upper() in (
            "B", "BYE", "LOGOUT", "LOGOFF", "Q", "QUIT")
        try:
            if sign_off:
                # Before the send: LinBPQ Telnet hangs up ~60 ms after `b`,
                # and that must not also be reported as the BBS dropping us.
                expect = getattr(self.session.transport, "expect_close", None)
                if expect:
                    expect()
            self.session._send(cmd)
            # B command — clean up session after RF disconnect
            if sign_off:
                import time; time.sleep(0.5)
                self.session.logout(skip_bye=True)
                self.session = None
                self.sig_disconnected.emit()
        except Exception as e:
            self.sig_log.emit(f"[SYS] Terminal send error: {e}")

    def _run_download(self, messages):
        mycall = self.config.get("user", {}).get("callsign", "NOCALL").upper()
        bbs_id = f"{mycall}@{self.bbs_entry['callsign']}"
        count = 0
        total = len(messages)
        # Pause the terminal monitor for the entire download sequence.
        # Without this the monitor thread races _expect on the same socket,
        # consuming bytes that download_message needs and causing hangs.
        if hasattr(self.session.transport, "set_terminal_mode"):
            self.session.transport.set_terminal_mode(False)
        # Clear any stale abort flag so a previous bail can't kill this run.
        if hasattr(self.session.transport, "clear_abort"):
            self.session.transport.clear_abort()
        self.session.transport.flush_input()
        try:
            for i, msg in enumerate(messages, 1):
                if not self.db.message_exists(msg.msg_number, bbs_id):
                    detail = f"msg #{msg.msg_number} · ~{msg.size} bytes"
                    # 1-based: this is the message going over the air now,
                    # not the count already finished. See _on_progress.
                    self.sig_progress.emit("downloading", i, total, detail)
                    self.sig_log.emit(
                        f"[SYS] Downloading message {i} of {total} "
                        f"(#{msg.msg_number}, ~{msg.size} bytes)")
                    msg.body = self.session.download_message(
                        msg.msg_number, size_hint=msg.size)
                    msg.downloaded = True
                    self.db.save_to_inbox(msg, bbs_id)
                    count += 1
        except DownloadAborted:
            # User hit Abort: read was already interrupted; tell the BBS to
            # stop sending ('A') and resync to the prompt. Stay connected.
            self.session._abort_to_prompt()
        finally:
            # Hand back a session that is at the command prompt, whatever
            # happened above. A no-op unless the last read left us parked
            # at a page menu; _abort_to_prompt has already cleared it on
            # the abort path.
            self.session.resync_to_prompt("downloads finished")
            if hasattr(self.session.transport, "set_terminal_mode"):
                self.session.transport.set_terminal_mode(True)
        self.sig_progress.emit("done", 0, 0, "")
        self.sig_download_done.emit(count)

    def _run_send(self, to_call, subject, body, msg_type, at_bbs,
                  index: int = 1, total: int = 1):
        # Emitted here, before a byte goes out, so "Sending 2 of 3" means
        # the one on the air right now.
        if self.session is None:
            # An earlier send in this batch hung up (SendAbandoned): the
            # rest wait in the Outbox. _on_disconnected already reset the
            # batch, so no result is owed.
            self.sig_log.emit(
                f"[SYS] Not connected — message to {to_call} stays in the Outbox")
            return
        self.sig_progress.emit("sending", index, total, f"to {to_call}")
        if hasattr(self.session.transport, "set_terminal_mode"):
            self.session.transport.set_terminal_mode(False)
        self.session.transport.flush_input()
        try:
            ok = self.session.send_message(to_call, subject, body, msg_type, at_bbs)
        except SendAbandoned as e:
            # QtC hung up mid-send on purpose; report it like a lost link.
            self.session = None
            self.sig_log.emit(f"[SYS] {e}")
            self.sig_send_result.emit(False, to_call)
            self.sig_disconnected.emit()
            return
        finally:
            if self.session and hasattr(self.session.transport,
                                        "set_terminal_mode"):
                self.session.transport.set_terminal_mode(True)
        self.sig_send_result.emit(ok, to_call)

    def _run_disconnect(self):
        if self.session:
            self.session.logout()
            self.session = None
        self.sig_disconnected.emit()

    def _run_check_bulletins(self, subscriptions: list,
                             unattended: bool = False):
        """
        Sweep each subscribed category with `L> CATEGORY`.

        Bounded by category, not by BBS traffic: with OP 20 one page is
        the 20 newest bulletins in that category — roughly three weeks of
        a daily bulletin. Anything older simply is not offered, which is
        the deal we make to keep a long absence off the air.

        Status flags (N / Y / $ / F / D) are ignored throughout. They
        record what the BBS's forwarding and housekeeping have done with a
        bulletin, not what this user has read. The only test is "do we
        already have it" — the messages table plus the tombstone table.

        unattended=True (a Mail-Call session) reads each category's wanted
        bulletins the moment the listing pauses, sending `R <msg#>`
        straight to the page menu. That both ends the listing and starts
        the read, saving an 'A' round trip per category. The interactive
        path cannot do that: it shows one selection dialog covering every
        category, so each listing has to be closed before the next one
        starts, and we must never hold the BBS at a page prompt while a
        modal window waits on the user.
        """
        import time as _time
        if hasattr(self.session.transport, "set_terminal_mode"):
            self.session.transport.set_terminal_mode(False)
        if hasattr(self.session.transport, "clear_abort"):
            self.session.transport.clear_abort()
        self.session.transport.flush_input()
        _time.sleep(0.5)

        mycall   = self.config.get("user", {}).get("callsign", "NOCALL").upper()
        bbs_call = self.bbs_entry["callsign"]
        bbs_id   = f"{mycall}@{bbs_call}"
        bull_key = f"bulletins_seen@{bbs_call}"

        # A Terminal / Debug connect skips OP, and `L> CATEGORY` is only held
        # to one page once OP is on — catch it up first. Sends nothing when
        # this BBS already has it and it isn't OP_REFRESH_DAYS old.
        if not self.session.page_length:
            self._maybe_set_page_length(f"{mycall}@{bbs_call.upper()}")
        visited  = self.config.get("visited_bbs", {})

        # First bulletin connect to this BBS — keep only the newest few per
        # category and tombstone the rest, so a new user is not handed a
        # backlog. VARA HF and packet are slow, so cap tighter there.
        first_connect = bull_key not in visited
        _t = self.bbs_entry.get("transport", "vara_hf")
        first_keep = 2 if (VARA_MODEMS.get(_t, {}).get("bw_style") == "hf"
                           or _t in AGW_MODEMS) else 3

        def _already_have(m):
            return (self.db.bulletin_exists(m.msg_number, bbs_id)
                    or self.db.bulletin_tombstone_exists(m.msg_number, bbs_id))

        results   = {}
        listed    = []
        dl_count  = 0
        try:
            for cat in subscriptions:
                cat = cat.upper().strip()
                if not cat:
                    continue
                msgs, parked = self.session.list_category(cat)
                bulls = [m for m in msgs if m.msg_type == "B"]
                listed.extend(bulls)

                if first_connect and bulls:
                    newest = sorted(bulls, key=lambda m: m.msg_number,
                                    reverse=True)
                    stale = newest[first_keep:]
                    if stale:
                        self.db.add_bulletin_tombstones_batch(stale, bbs_id)
                        self.sig_log.emit(
                            f"[SYS] First bulletin connect — tombstoned "
                            f"{len(stale)} old {cat} bulletins, keeping "
                            f"{len(newest[:first_keep])} newest")

                wanted = [m for m in bulls if not _already_have(m)]

                if unattended and wanted:
                    # Parked at the page prompt — `R <msg#>` answers the
                    # menu directly, so no 'A' is needed first.
                    dl_count += self._download_bulletins_now(
                        cat, wanted, bbs_id)
                    continue

                if parked:
                    self.session.end_listing(
                        "nothing wanted" if not wanted
                        else f"{len(wanted)} wanted, dialog first")
                if wanted:
                    results[cat] = wanted
                    self.sig_log.emit(
                        f"[SYS] Bulletins: {len(wanted)} wanted in {cat}")
                else:
                    self.sig_log.emit(f"[SYS] Bulletins: nothing new in {cat}")
        except DownloadAborted:
            self.session._abort_to_prompt()
        finally:
            # Always hand the terminal monitor back. _run_download_bulletins
            # turns it off again itself if the user picks something, so this
            # is safe on every path — and it stops the terminal view going
            # dead for the rest of the session when a sweep finds nothing.
            if hasattr(self.session.transport, "set_terminal_mode"):
                self.session.transport.set_terminal_mode(True)

        if first_connect:
            self.config.setdefault("visited_bbs", {})[bull_key] = True
            save_config(self.config)

        self._bump_watermark(bbs_id, listed)

        if unattended:
            self.sig_progress.emit("done", 0, 0, "")
            self.sig_bulletin_done.emit(dl_count)
        else:
            self.sig_bulletin_check.emit(results)

    def _download_bulletins_now(self, cat: str, wanted: list,
                                bbs_id: str) -> int:
        """Read and save one category's bulletins immediately.

        Used by the unattended sweep, where the first `R <msg#>` is the
        reply to the listing's page prompt. Returns how many were saved.
        """
        import re as _re
        import time as _time
        total = len(wanted)
        saved = 0
        for i, msg in enumerate(wanted, 1):
            if getattr(self.session.transport, "abort_requested",
                       lambda: False)():
                raise DownloadAborted()
            self.sig_progress.emit(
                "downloading", i - 1, total,
                f"{cat} #{msg.msg_number} · ~{msg.size} bytes")
            self.sig_log.emit(
                f"[SYS] Downloading bulletin {i}/{total} "
                f"{cat} #{msg.msg_number} ~{msg.size} bytes")
            msg.body = self.session.download_message(
                msg.msg_number, size_hint=msg.size)
            bid_m = _re.search(r'Bid:\s*(\S+)', msg.body, _re.I)
            self.db.save_bulletin(msg, bbs_id,
                                  bid=bid_m.group(1) if bid_m else "")
            saved += 1
            _time.sleep(0.3)
        # The last `R <msg#>` answered the page menu, so BPQ has returned
        # to that menu rather than to the command prompt. Close it before
        # the sweep moves on — the next category's `l> CAT` (or the `b` at
        # the end of the session) would otherwise be typed into the menu.
        self.session.resync_to_prompt(f"{cat} downloads finished")
        return saved

    def _run_download_bulletins(self, messages_by_cat: dict):
        """Download selected bulletins and save to database."""
        import time as _time
        if hasattr(self.session.transport, "set_terminal_mode"):
            self.session.transport.set_terminal_mode(False)
        # Clear any stale abort flag so a previous bail can't kill this run.
        if hasattr(self.session.transport, "clear_abort"):
            self.session.transport.clear_abort()
        self.session.transport.flush_input()
        bbs_id = (f"{self.config.get('user',{}).get('callsign','NOCALL').upper()}"
                  f"@{self.bbs_entry['callsign']}")
        count = 0
        total = sum(len(msgs) for msgs in messages_by_cat.values())
        i = 0
        try:
            for cat, msgs in messages_by_cat.items():
                for msg in msgs:
                    i += 1
                    detail = f"{cat} #{msg.msg_number} · ~{msg.size} bytes"
                    self.sig_progress.emit("downloading", i, total, detail)
                    self.sig_log.emit(
                        f"[SYS] Downloading bulletin {i}/{total} "
                        f"{cat} #{msg.msg_number} ~{msg.size} bytes")
                    body = self.session.download_message(
                        msg.msg_number, size_hint=msg.size)
                    msg.body = body
                    # Extract BID from body header if present
                    import re as _re
                    bid_m = _re.search(r'Bid:\s*(\S+)', body, _re.I)
                    bid = bid_m.group(1) if bid_m else ""
                    self.db.save_bulletin(msg, bbs_id, bid=bid)
                    count += 1
                    _time.sleep(0.3)   # brief pause between bulletins
        except DownloadAborted:
            # User hit Abort: read was already interrupted; tell the BBS to
            # stop sending ('A') and resync to the prompt. Stay connected.
            self.session._abort_to_prompt()
        finally:
            # Hand back a session that is at the command prompt, whatever
            # happened above. A no-op unless the last read left us parked
            # at a page menu; _abort_to_prompt has already cleared it on
            # the abort path.
            self.session.resync_to_prompt("downloads finished")
            if hasattr(self.session.transport, "set_terminal_mode"):
                self.session.transport.set_terminal_mode(True)
        self.sig_progress.emit("done", 0, 0, "")
        self.sig_bulletin_done.emit(count)

    def _run_list_categories(self, open_dialog: bool):
        """Run LC on the active session, diff against known_categories,
        emit one inbox notification per newly-appeared category, persist
        last_lc_at + known_categories, then emit sig_categories_ready."""
        import time as _time
        import datetime as _dt
        if not self.session:
            self.sig_error.emit("Not connected to BBS.")
            return
        if hasattr(self.session.transport, "set_terminal_mode"):
            self.session.transport.set_terminal_mode(False)
        self.session.transport.flush_input()
        _time.sleep(0.5)
        try:
            categories = self.session.list_categories()
        finally:
            if hasattr(self.session.transport, "set_terminal_mode"):
                self.session.transport.set_terminal_mode(True)

        bull_cfg  = self.config.setdefault("bulletins", {})
        auto_cfg  = bull_cfg.setdefault("auto_category_update", {})
        prev      = auto_cfg.get("known_categories") or []

        if categories is None:
            # Cancelled or timed out before the BBS finished answering LC.
            # Keep the saved list and last_lc_at as they were: an empty
            # save here wiped the list and reset the 10-day timer
            # (R1, 2026-12-06). Hand the old list on so callers still
            # finish (dialog button, any post-LC step).
            self.sig_log.emit("[SYS] Category list not updated — LC got "
                              "no full answer; keeping the saved list")
            old = [tuple(c) for c in prev
                   if isinstance(c, (list, tuple)) and len(c) == 2]
            self.sig_categories_ready.emit(old, open_dialog)
            return
        prev_names = {c[0] if isinstance(c, (list, tuple)) else c
                      for c in prev}
        mycall    = self.config.get("user", {}).get(
            "callsign", "NOCALL").upper()
        home_bbs  = self.config.get("user", {}).get(
            "home_bbs", "").strip().upper()

        # Drop one inbox notification per newly-appeared category name.
        # Skip on the very first run (prev empty) — that's the baseline,
        # not a "new" event.
        if prev_names:
            for cat, count in categories:
                if cat not in prev_names:
                    subject = (f"New bulletin category on "
                               f"{home_bbs or 'Home BBS'}: {cat}")
                    body = (
                        f"Your Home BBS ({home_bbs or '?'}) has a new "
                        f"bulletin category since the last check:\n\n"
                        f"    {cat}  ({count} bulletins currently posted)\n\n"
                        f"To subscribe:\n"
                        f"  - Open Settings → Bulletins\n"
                        f"  - Tick {cat} in the category list\n\n"
                        f"You'll then receive new {cat} bulletins on "
                        f"your next Home BBS connect.\n\n"
                        f"-- QtC Category Update\n")
                    try:
                        self.db.create_system_message(mycall, subject, body)
                        self.sig_log.emit(
                            f"[SYS] New bulletin category detected: {cat} "
                            f"(see 🔔 Notifications folder)")
                    except Exception as e:
                        self.sig_log.emit(
                            f"[SYS] Could not insert category notification "
                            f"for {cat}: {e}")

        # Persist cache + timestamp. Stored as list-of-lists for JSON.
        auto_cfg["known_categories"] = [[c, n] for c, n in categories]
        auto_cfg["last_lc_at"] = _dt.datetime.utcnow().strftime(
            "%Y-%m-%dT%H:%M:%SZ")
        save_config(self.config)

        self.sig_categories_ready.emit(categories, open_dialog)

    def _run_yapp_download(self, filename: str, save_dir: str):
        """
        Download a file from the BBS using YAPP protocol.
        Sends 'yapp <filename>', receives the binary transfer, saves to save_dir.
        Emits sig_yapp_progress during transfer, sig_yapp_done on success,
        or sig_yapp_error on failure.
        """
        if not self.session:
            self.sig_yapp_error.emit("Not connected to BBS.")
            return
        try:
            def _progress(done: int, total: int):
                self.sig_yapp_progress.emit(done, total, filename)

            save_path, _nbytes = self.session.download_file(
                filename, save_dir, progress_cb=_progress)
            import os as _os
            self.sig_yapp_done.emit(save_path, _os.path.basename(save_path))
        except DownloadAborted:
            # The user pressed Abort. The receiver has already sent CN and
            # drained the wire, and download_file's finally block has put
            # the BBS back at its prompt — nothing is wrong, so don't
            # report it as an error.
            self.sig_yapp_error.emit(_YAPP_ABORTED)
        except Exception as e:
            self.sig_yapp_error.emit(str(e))

    def _dispatch(self, t):
        """Run one task tuple on the calling thread: ("connect_check", ...),
        ("send", ...) and so on. Errors are reported through sig_error /
        sig_connect_cancelled, never raised."""
        try:
            # A Terminal / Debug connect never ran the login that finds
            # the BBS prompt — pick it up before a button's step runs.
            if (self.session and t[0] not in
                    ("connect_check", "connect_lc", "disconnect",
                     "terminal_send")):
                self.session.learn_prompt()
            if   t[0] == "connect_check": self._run_connect_and_check(*t[1:])
            elif t[0] == "connect_lc":    self._run_connect_lc()
            elif t[0] == "download":      self._run_download(t[1])
            elif t[0] == "disconnect":    self._run_disconnect()
            elif t[0] == "mail_check":    self._run_mail_check(t[1])
            elif t[0] == "terminal_send": self._run_terminal_send(t[1])
            elif t[0] == "send":          self._run_send(*t[1:])
            elif t[0] == "check_bulletins":    self._run_check_bulletins(*t[1:])
            elif t[0] == "download_bulletins": self._run_download_bulletins(t[1])
            elif t[0] == "list_categories":    self._run_list_categories(t[1])
            elif t[0] == "yapp_download":      self._run_yapp_download(t[1], t[2])
        except ConnectCancelled as e:
            # Operator's choice, not an error: back to idle, no box.
            t_obj = getattr(self.session, "transport", None)
            touched = bool(getattr(t_obj, "_modem_reached", False))
            self.session = None
            self._cancel_requested = False
            self.sig_log.emit(f"[SYS] {e}")
            self.sig_connect_cancelled.emit(touched)
        except Exception as e:
            self.sig_error.emit(str(e))


class HeadlessSession(SessionRunner):
    """The engine with no Qt: plain Signals, tasks run on the caller's
    thread. run_task(("connect_check", False)) etc."""

    def __init__(self, config, bbs_entry, db):
        for name in SIGNAL_NAMES:
            setattr(self, name, Signal())
        self._init_runner(config, bbs_entry, db)

    def run_task(self, task):
        self._dispatch(task)
