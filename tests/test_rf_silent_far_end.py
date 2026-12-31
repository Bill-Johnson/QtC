"""An RF login that connects but hears nothing says so, not "check callsign".

2026-12-18: a KPC-3 PBBS left in converse mode took the connect, acked
every frame and never sent a character: connects went to its owner's
unattended terminal. QtC waited out its silence timer and then said
"Login failed - check callsign and BBS address", which sends a new user
off to check their own settings. Now the reason names the far station.

Also checked: the link dropping mid-login, the user pressing Stop, text
with no prompt (keeps the generic hint), and a normal login. Calls here
are made up.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
import bbs_session as bs

fails = 0
def check(name, cond, extra=""):
    global fails
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   {extra}" if extra and not cond else ""))


class FakeRF:
    """Stands in for VARA / AGW after the link is up. `script` is what the
    far end sends, delivered on the first read; `drop` ends the link."""
    modem_name = "AGW"
    def __init__(self, script="", drop=False, abort=False):
        self.buf, self.connected, self._abort = script, True, abort
        self.drop, self.sent = drop, []
    def connect(self): pass
    def send(self, data): self.sent.append(data)
    def read_until(self, expected, timeout=15):
        got, self.buf = self.buf, ""
        if self.drop:
            self.connected = False
        return got
    def abort_requested(self): return self._abort


def login(tr):
    s = bs.BBSSession(tr, "N0CALL")
    s._log = lambda *a: None
    s.LOGIN_QUIET_SECS = 0.2          # silence timer, shortened for the test
    s.login_error = None
    ok = s._rf_login()
    return ok, s.login_error, tr.sent


# 1. The KPC case: link up, not one byte.
ok, why, sent = login(FakeRF(""))
check("silent far end: login fails", ok is False)
check("silent far end: reason names converse mode",
      why == bs.BBSSession.RF_SILENT_FAR_END, repr(why))
check("silent far end: QtC typed nothing", sent == [], repr(sent))

# 2. Whitespace only (a bare CR from a TNC) counts as silent too.
ok, why, _ = login(FakeRF("\r\n"))
check("only a blank line: same reason", why == bs.BBSSession.RF_SILENT_FAR_END, repr(why))

# 3. The link drops before any prompt.
ok, why, _ = login(FakeRF("", drop=True))
check("link dropped: says the BBS closed the connection",
      why == "The BBS closed the connection during login.", repr(why))

# 4. The user pressed Stop / Cancel: not blamed on the far end. Since
#    2026-12-19 it says Cancelled (test_login_cancel.py has the details).
ok, why, _ = login(FakeRF("", abort=True))
check("user stopped: says Cancelled, no far-end reason",
      ok is False and why == bs.BBSSession.LOGIN_CANCELLED, repr(why))

# 5. Text but no prompt: keep the generic hint (could be anything).
ok, why, _ = login(FakeRF("*** CONNECTED to N0CALL-1\r"))
check("text without a prompt: generic hint kept", ok is False and why is None, repr(why))

# 6. A normal LinBPQ login is unchanged.
ok, why, _ = login(FakeRF("[BPQ-6.0.25.40-B12FWIHJM$]\rHello\rde N0CALL>\r"))
check("normal login still succeeds", ok is True and why is None, repr((ok, why)))

print("\nALL PASS" if not fails else f"\n{fails} FAILED")
sys.exit(1 if fails else 0)
