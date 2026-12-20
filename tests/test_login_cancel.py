"""Cancel during login stops the login, and a failed login closes the link.

2026-12-19, found on air with a fresh install (Settings -> Bulletins ->
Refresh now, Cancel pressed while it was logging in):
  * Telnet to the Pi BBS: the Cancel cut QtC's wait for the welcome short,
    and QtC typed `bbs` 10 ms after the welcome line. That is the gap that
    crashed LinBPQ 6.0.25.36 on 2026-12-03 (see test_telnet_wait_for_bbs).
  * Packet to the Home BBS: the Cancel landed as the link came up. QtC said
    "Login failed - check callsign" and never hung up: the AX.25 link
    stayed up on the BBS, and Direwolf kept answering LinBPQ's polls.

Now a Cancel is checked before every line QtC types and after every wait,
the login returns at once with "Cancelled - QtC hung up without logging
in.", and the worker closes whatever the login left open (packet: an
immediate DISC; Telnet: the socket) for any login that does not finish.

A fake clock stands in for the silence waits, so this runs instantly.
Calls here are made up.
"""
import os, sys, time, types
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
import bbs_session as bs
import transport as tp

fails = 0
def check(name, cond, extra=""):
    global fails
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   {extra}" if extra and not cond else ""))


class Clock:
    now = 1_000_000.0
    def time(self): return self.now

clock = Clock()

WELCOME = ("Welcome to N0CALL's Telnet Server\r\n"
           "Enter ? for list of commands\r\n\r\n")
SID     = "\r\nMYNODE:N0CALL-7} Connected to BBS\r\n[BPQ-6.0.25.36-IHJM$]\r\n"
PROMPT  = "de N0CALL>\r\n"
INVALID = "Invalid Command\r\nde N0CALL>\r\n"


class FakeTelnet:
    """Scripted LinBPQ Telnet port with a Cancel button.

    cancel_when_delivered: the user presses Cancel as soon as a chunk
        containing this text has reached QtC.
    cancel_when_sent: ...or as soon as QtC has sent this line.
    cancel_at_start: Cancel was already pressed when the login began."""
    host, port = "192.168.1.50", 8110

    def __init__(self, after_pw, after_bbs=(), cancel_when_delivered=None,
                 cancel_when_sent=None, cancel_at_start=False):
        self.after_pw, self.after_bbs = list(after_pw), list(after_bbs)
        self.cancel_when_delivered = cancel_when_delivered
        self.cancel_when_sent = cancel_when_sent
        self._abort = cancel_at_start
        self.queue, self.sent = [], []
        self.connected = False

    def connect(self):
        self.connected = True
        self.queue.append("Username:")

    def send(self, data):
        if not self.connected:
            raise ConnectionError("Not connected")
        self.sent.append(data)
        if data == "TESTUSER":
            self.queue.append("Password:")
        elif data == "pw":
            self.queue.extend(self.after_pw)
        elif data == "bbs":
            self.queue.extend(self.after_bbs)
        if self.cancel_when_sent is not None and data == self.cancel_when_sent:
            self._abort = True

    def _take(self, timeout):
        if self._abort:
            return ""                   # an aborted read returns at once
        if self.queue:
            got = self.queue.pop(0)
            if got == "":
                clock.now += timeout
            if (self.cancel_when_delivered is not None
                    and self.cancel_when_delivered in got):
                self._abort = True
            return got
        clock.now += timeout
        return ""
    def read_until(self, expected, timeout=15): return self._take(timeout)
    def read_until_any(self, markers, timeout=10):
        got = self._take(timeout)
        return got, next((m for m in markers if m.lower() in got.lower()), None)
    def read_all_pending(self, settle_time=0.5):
        clock.now += settle_time
        return ""
    def abort_requested(self): return self._abort


def telnet_login(tr):
    s = bs.BBSSession(tr, "N0CALL", password="pw", telnet_user="TESTUSER",
                      user_info={"name": "Tester"})
    s._log = lambda *a: None
    real = time.time
    time.time = clock.time
    try:
        s.login_error = None
        s.login_cancelled = False
        ok = s._telnet_login()
        return ok, s
    finally:
        time.time = real


CANCELLED = bs.BBSSession.LOGIN_CANCELLED

print("A. Telnet: Cancel stops the login where it is")

# A1. The 12-19 case: Cancel right after the welcome, while the BBS is
#     still attaching. No `bbs` may follow.
tr = FakeTelnet([WELCOME, SID + PROMPT], after_bbs=[INVALID],
                cancel_when_delivered="Welcome")
ok, s = telnet_login(tr)
check("A1 Cancel after the welcome: login stops", ok is False)
check("A1 ...and `bbs` is never typed", "bbs" not in tr.sent, repr(tr.sent))
check("A1 ...reported as a Cancel, not a failure",
      s.login_cancelled and s.login_error == CANCELLED, repr(s.login_error))

# A2. Cancel already pressed before the login started: nothing typed at all
#     (not even the username into a prompt that never came).
tr = FakeTelnet([WELCOME, SID + PROMPT], cancel_at_start=True)
ok, s = telnet_login(tr)
check("A2 Cancel before the username: nothing sent", ok is False and tr.sent == [],
      repr(tr.sent))
check("A2 ...reported as a Cancel", s.login_cancelled, repr(s.login_error))

# A3. Cancel while waiting for the password prompt: the password is not sent.
tr = FakeTelnet([WELCOME, SID + PROMPT], cancel_when_sent="TESTUSER")
ok, s = telnet_login(tr)
check("A3 Cancel at the password prompt: password not sent",
      ok is False and tr.sent == ["TESTUSER"], repr(tr.sent))
check("A3 ...reported as a Cancel", s.login_cancelled, repr(s.login_error))

# A4. Cancel after `bbs` went (Node landing), while waiting for the BBS.
tr = FakeTelnet([WELCOME, ""], after_bbs=[SID + PROMPT],
                cancel_when_sent="bbs")
ok, s = telnet_login(tr)
check("A4 Cancel after `bbs`: login stops, nothing more typed",
      ok is False and tr.sent == ["TESTUSER", "pw", "bbs"], repr(tr.sent))
check("A4 ...reported as a Cancel", s.login_cancelled, repr(s.login_error))

# A5. No Cancel: the login is unchanged, and `bbs` still waits for the prompt.
tr = FakeTelnet([WELCOME, SID + PROMPT], after_bbs=[INVALID])
ok, s = telnet_login(tr)
check("A5 no Cancel: login succeeds", ok is True)
check("A5 ...`bbs` sent once, after the BBS prompt",
      tr.sent == ["TESTUSER", "pw", "bbs"], repr(tr.sent))
check("A5 ...not flagged as cancelled", not s.login_cancelled)


print("B. RF (packet / VARA): Cancel stops the login")

class FakeRF:
    """VARA / AGW after the link is up. `script` arrives on the first read."""
    modem_name = "AGW"
    def __init__(self, script="", abort=False):
        self.buf, self.connected, self._abort = script, True, abort
        self.sent = []
    def connect(self): pass
    def send(self, data): self.sent.append(data)
    def read_until(self, expected, timeout=15):
        if self._abort:
            return ""
        got, self.buf = self.buf, ""
        return got
    def abort_requested(self): return self._abort


def rf_login(tr):
    s = bs.BBSSession(tr, "N0CALL")
    s._log = lambda *a: None
    s.LOGIN_QUIET_SECS = 0.2
    s.login_error = None
    s.login_cancelled = False
    return s._rf_login(), s

# B1. The 12-19 packet case: Cancel as the link comes up, prompt not in yet.
tr = FakeRF("[BPQ-6.0.25.36-IHJM$]\rde N0CALL>\r", abort=True)
ok, s = rf_login(tr)
check("B1 Cancel as the link comes up: login stops", ok is False)
check("B1 ...says Cancelled, not 'check callsign'",
      s.login_cancelled and s.login_error == CANCELLED, repr(s.login_error))
check("B1 ...nothing typed", tr.sent == [], repr(tr.sent))

# B2. No Cancel: a normal packet login is unchanged.
tr = FakeRF("[BPQ-6.0.25.36-IHJM$]\rde N0CALL>\r")
ok, s = rf_login(tr)
check("B2 no Cancel: login succeeds", ok is True and not s.login_cancelled)


print("C. abandon_login closes what a failed login left open")

def make(cls, connected=True):
    t = cls.__new__(cls)
    t.connected = connected
    t.calls = []
    t.abort = lambda: t.calls.append("abort")
    t.disconnect = lambda: t.calls.append("disconnect")
    return t

def abandon(t):
    s = bs.BBSSession.__new__(bs.BBSSession)
    s.transport = t
    s._log = lambda *a: None
    s.abandon_login()
    return t.calls

check("C1 packet (AGW): an immediate DISC, no `b`",
      abandon(make(tp.AGWTransport)) == ["abort"])
check("C2 Telnet: the socket is closed",
      abandon(make(tp.TelnetTransport)) == ["disconnect"])
check("C3 VARA: left to the modem reset, as before",
      abandon(make(tp.VaraTransport)) == [])
check("C4 link already gone: nothing to do",
      abandon(make(tp.AGWTransport, connected=False)) == [])


print("D. The worker closes the link and words a Cancel as a Cancel")
from PyQt6.QtWidgets import QApplication
app = QApplication.instance() or QApplication([])
import main_window as mw

calls = []
class FailSession:
    new_user = False
    def __init__(self, cancelled):
        self.login_cancelled = cancelled
        self.login_error = CANCELLED if cancelled else None
        self.transport = types.SimpleNamespace(
            flush_input=lambda: None, set_terminal_mode=lambda on: None)
    def connect_and_login(self): calls.append("login"); return False
    def abandon_login(self):     calls.append("abandon")

class FakeDB:
    def create_system_message(self, *a): pass

def worker(sess, transport="direwolf"):
    w = mw.SessionWorker({"user": {"callsign": "N0CALL", "home_bbs": "N0BBS"},
                          "bulletins": {}}, {"callsign": "N0BBS-1",
                          "transport": transport}, FakeDB())
    w._make_session = lambda: sess
    got = {"err": [], "connected": 0}
    w.sig_error.connect(lambda m: got["err"].append(m))
    w.sig_connected.connect(lambda: got.__setitem__("connected", 1))
    w.sig_log.connect(lambda m: None)
    return w, got

for name, run in (("Refresh now", "_run_connect_lc"),
                  ("Mail-view connect", "_run_connect_and_check")):
    calls.clear()
    w, got = worker(FailSession(cancelled=True))
    getattr(w, run)()
    check(f"D {name}, Cancel: link closed, never 'connected'",
          calls == ["login", "abandon"] and not got["connected"], calls)
    check(f"D {name}, Cancel: message says Cancelled",
          got["err"] == [CANCELLED], got["err"])

    calls.clear()
    w, got = worker(FailSession(cancelled=False))
    getattr(w, run)()
    check(f"D {name}, failed login: link closed too",
          calls == ["login", "abandon"], calls)
    check(f"D {name}, failed login: generic hint unchanged",
          got["err"] == ["Login failed — check callsign and BBS address."],
          got["err"])

print()
print(f"FAILURES: {fails}" if fails else "FAILURES: none")
sys.exit(1 if fails else 0)
