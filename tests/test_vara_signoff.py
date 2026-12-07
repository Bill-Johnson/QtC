"""VARA-family sign-off: QtC lets the BBS end the link after `b`
(2026-12-02).

DISCONNECT used to go to the modem 0.5 s after `b`, while `b` was still
in its TX buffer (Data2G log 2026-11-15: BUFFER 1, then DISCONNECT), so
QtC and the BBS tore the link down at the same time. Now
VaraTransport.disconnect() waits for BUFFER 0, then up to hangup_wait for
the BBS's DISCONNECTED, and only sends DISCONNECT itself if the BBS
didn't hang up. Packet and TNC already worked this way.

Checks:
  * BBS hangs up after `b`: QtC sends no DISCONNECT, logs "hung up",
    does not report a lost link or fire the remote-disconnect callback
  * BBS doesn't hang up: DISCONNECT goes out after BUFFER 0 + hangup_wait
  * a slow TX buffer is waited out before the hang-up window starts
  * a modem that never reports BUFFER still gets its DISCONNECT
  * a BUFFER 0 from before `b` doesn't count: a modem that reports
    BUFFER is waited on even when it is slower than the 3 s grace
  * a DISCONNECTED outside sign-off is still a lost link (callback fires)
  * every profile carries a hangup_wait
"""
import os, sys, socket, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
from transport import VaraTransport, VARA_MODEMS

fails = 0
total = 0
def check(name, cond):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}")


class SignoffModem:
    """Answers the connect handshake, then reacts to data from QtC.

    buffer_hold  seconds `b` sits in the buffer (BUFFER n ... BUFFER 0);
                 None = this modem never reports BUFFER
    bbs_hangs_up seconds after BUFFER 0 the BBS ends the link; None = never
    """
    def __init__(self, buffer_hold=0.2, bbs_hangs_up=0.5):
        self.buffer_hold = buffer_hold
        self.bbs_hangs_up = bbs_hangs_up
        self.cmd_lines = []          # (time, line) from QtC
        self.buffer_zero_at = None
        self.report_delay = 0        # s before the modem reports a send
        self.cmd = None
        self.ls = []
        for _ in range(2):
            l = socket.socket()
            l.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            l.bind(("127.0.0.1", 0))
            l.listen(4)
            self.ls.append(l)
        self.cmd_port = self.ls[0].getsockname()[1]
        self.data_port = self.ls[1].getsockname()[1]
        threading.Thread(target=self._cmd_accept, daemon=True).start()
        threading.Thread(target=self._data_accept, daemon=True).start()

    def _send_cmd(self, b):
        try:
            self.cmd.sendall(b)
        except (OSError, AttributeError):
            pass

    def _cmd_accept(self):
        try:
            c, _ = self.ls[0].accept()
        except OSError:
            return
        self.cmd = c
        buf = b""
        while True:
            try:
                b = c.recv(1024)
            except OSError:
                return
            if not b:
                return
            buf += b
            while b"\r" in buf:
                line, buf = buf.split(b"\r", 1)
                txt = line.decode().strip()
                self.cmd_lines.append((time.time(), txt))
                word = txt.split(" ")[0]
                self._send_cmd(b"OK\r")
                if word == "CONNECT":
                    parts = txt.split()
                    self._send_cmd(f"CONNECTED {parts[1]} {parts[2]} 500\r"
                                   .encode())
                if word in ("DISCONNECT", "ABORT"):
                    self._send_cmd(b"PTT ON\r")
                    time.sleep(0.1)
                    self._send_cmd(b"PTT OFF\rDISCONNECTED\r")

    def _data_accept(self):
        try:
            c, _ = self.ls[1].accept()
        except OSError:
            return
        while True:
            try:
                b = c.recv(1024)
            except OSError:
                return
            if not b:
                return
            threading.Thread(target=self._on_data, daemon=True).start()

    def _on_data(self):
        time.sleep(self.report_delay)
        if self.buffer_hold is not None:
            self._send_cmd(b"BUFFER 3\r")
            time.sleep(self.buffer_hold)
            self.buffer_zero_at = time.time()
            self._send_cmd(b"BUFFER 0\r")
        else:
            self.buffer_zero_at = time.time()
        if self.bbs_hangs_up is not None:
            time.sleep(self.bbs_hangs_up)
            self._send_cmd(b"PTT ON\r")
            time.sleep(0.1)
            self._send_cmd(b"PTT OFF\rDISCONNECTED\r")

    def sent(self, word):
        return [t for t, ln in self.cmd_lines if ln.split(" ")[0] == word]

    def close(self):
        for l in self.ls:
            l.close()


def make(m, hangup_wait=2):
    t = VaraTransport("127.0.0.1", m.cmd_port, m.data_port,
                      "N0CALL", "N0BBS-1", timeout=5, bandwidth="500")
    t.hangup_wait = hangup_wait
    t.log_lines = []
    t._log = lambda d, s: t.log_lines.append((d, s))
    t.cb_fired = False
    def _cb():
        t.cb_fired = True
    t._on_disconnected_cb = _cb
    return t

def sys_lines(t):
    return [s for d, s in t.log_lines if d == "SYS"]


# 1. The BBS hangs up after `b` — QtC sends no DISCONNECT
m = SignoffModem(buffer_hold=0.3, bbs_hangs_up=0.5)
t = make(m, hangup_wait=5)
t.connect()
t.send("b")
start = time.time()
t.disconnect()
took = time.time() - start
time.sleep(0.2)
check("BBS hang-up: no DISCONNECT sent by QtC", not m.sent("DISCONNECT"))
check("BBS hang-up: link is down", not t.connected)
check("BBS hang-up: logged 'N0BBS-1 hung up'",
      any("N0BBS-1 hung up" in s for s in sys_lines(t)))
check("BBS hang-up: not reported as a lost link",
      not any("is gone" in s for s in sys_lines(t)))
check("BBS hang-up: remote-disconnect callback NOT fired "
      "(the caller updates the GUI itself)", not t.cb_fired)
check(f"BBS hang-up: disconnect() returns promptly ({took:.1f} s < 3 s)",
      took < 3)
m.close()

# 2. The BBS doesn't hang up — DISCONNECT after BUFFER 0 + hangup_wait
m = SignoffModem(buffer_hold=0.3, bbs_hangs_up=None)
t = make(m, hangup_wait=1.0)
t.connect()
t.send("b")
t.disconnect()
d = m.sent("DISCONNECT")
check("no hang-up: QtC sends DISCONNECT", len(d) == 1)
gap = (d[0] - m.buffer_zero_at) if d and m.buffer_zero_at else -1
check(f"no hang-up: DISCONNECT waited the hang-up window "
      f"({gap:.1f} s >= 0.9 s after BUFFER 0)", gap >= 0.9)
check("no hang-up: link is down", not t.connected)
m.close()

# 3. A slow TX buffer is waited out before the window starts
m = SignoffModem(buffer_hold=2.0, bbs_hangs_up=None)
t = make(m, hangup_wait=0.5)
t.connect()
t.send("b")
t.disconnect()
d = m.sent("DISCONNECT")
check("slow buffer: DISCONNECT only after BUFFER 0",
      bool(d) and m.buffer_zero_at is not None and d[0] > m.buffer_zero_at)
m.close()

# 3b. The BBS hangs up while `b` still shows in the buffer (slow ack)
m = SignoffModem(buffer_hold=1.5, bbs_hangs_up=None)
t = make(m, hangup_wait=0.5)
t.connect()
t.send("b")
threading.Timer(0.6, lambda: m._send_cmd(b"DISCONNECTED\r")).start()
t.disconnect()
check("hang-up during drain: no DISCONNECT sent", not m.sent("DISCONNECT"))
check("hang-up during drain: no callback", not t.cb_fired)
m.close()

# 4. A modem that never reports BUFFER still gets DISCONNECT
m = SignoffModem(buffer_hold=None, bbs_hangs_up=None)
t = make(m, hangup_wait=0.5)
t.connect()
sent_at = time.time()
t.send("b")
t.disconnect()
d = m.sent("DISCONNECT")
check("no BUFFER reports: DISCONNECT still sent", len(d) == 1)
check("no BUFFER reports: after the drain grace + window "
      f"({(d[0] - sent_at) if d else -1:.1f} s >= "
      f"{VaraTransport.TX_DRAIN_GRACE_SECS + 0.5:.1f} s)",
      bool(d) and d[0] - sent_at >= VaraTransport.TX_DRAIN_GRACE_SECS + 0.4)
m.close()

# 4b. A BUFFER 0 from an earlier send doesn't count for `b` (2026-12-04)
m = SignoffModem(buffer_hold=0.3, bbs_hangs_up=None)
t = make(m, hangup_wait=0.5)
t.connect()
t.send("x")
deadline = time.time() + 3
while not (t._buffer_seen and t._buffer_empty_since_send) \
        and time.time() < deadline:
    time.sleep(0.05)
m.report_delay = VaraTransport.TX_DRAIN_GRACE_SECS + 1.5
m.buffer_zero_at = None
t.send("b")
t.disconnect()
d = m.sent("DISCONNECT")
check("stale BUFFER 0: DISCONNECT only after the modem's BUFFER 0 for `b`",
      bool(d) and m.buffer_zero_at is not None and d[0] > m.buffer_zero_at)
check("stale BUFFER 0: and the hang-up window after it",
      bool(d) and m.buffer_zero_at is not None
      and d[0] - m.buffer_zero_at >= 0.4)
m.close()

# 5. DISCONNECTED outside a sign-off is still a lost link
m = SignoffModem(buffer_hold=None, bbs_hangs_up=None)
t = make(m)
t.connect()
m._send_cmd(b"DISCONNECTED\r")
deadline = time.time() + 3
while t.connected and time.time() < deadline:
    time.sleep(0.05)
time.sleep(0.2)
check("unexpected DISCONNECTED: link down", not t.connected)
check("unexpected DISCONNECTED: callback fired", t.cb_fired)
check("unexpected DISCONNECTED: reported as gone",
      any("is gone" in s for s in sys_lines(t)))
m.close()

# 6. Every profile has a hang-up window
check("every VARA_MODEMS profile has hangup_wait > 0",
      all(p.get("hangup_wait", 0) > 0 for p in VARA_MODEMS.values()))
check("Mercury's window covers one slow frame + turnaround (>= 45 s)",
      VARA_MODEMS["mercury"]["hangup_wait"] >= 45)

print()
print(f"{total - fails}/{total} passed")
print("FAILURES: none" if not fails else f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
