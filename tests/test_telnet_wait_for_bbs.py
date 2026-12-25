"""Telnet login waits for the server before typing `bbs`.

2026-12-03 22:00:10: LinBPQ 6.0.25.36 died with SIGSEGV in ProcessLine
(BBSUtilities.c:12720, user->Temp on a NULL user). On a Telnet port whose
USER line names APPL=BBS, LinBPQ sends its welcome, then types BBS into
the Node itself, and the BBS attaches a moment later. QtC sent `bbs` the
instant the welcome showed, and it landed on a BBS session that was not
set up yet (a VARA caller entering the BBS in the same second widened the
gap). Then the socket closed, and the login sat 18 s on the dead socket
before saying "Login failed — check callsign".

Now: read until the BBS prompt (direct-to-BBS port, no timer) or a short
silence (Node landing), and only then send `bbs`. A closed socket ends
every wait at once, and the failure says what happened.

A fake clock stands in for the silence waits, so this runs instantly.
"""
import os, sys, time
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

WELCOME = ("Welcome to NWI LinBPQ Telnet Server\r\n"
           "Enter ? for list of commands\r\n\r\n")
SID     = "\r\nMYNODE:N0CALL-7} Connected to BBS\r\n[BPQ-6.0.25.36-IHJM$]\r\n"
PROMPT  = "de N0CALL>\r\n"
INVALID = "Invalid Command\r\nde N0CALL>\r\n"


class FakeLinBPQ:
    """Scripted LinBPQ Telnet port.

    after_pw: chunks the server sends on its own once the password is
              accepted, one per read (welcome, then — on an APPL=BBS port —
              the BBS greeting). An empty string is a read that times out.
    after_bbs: what typing `bbs` brings back.
    close_after_pw: the server hangs up once its after_pw chunks are out.
    Reads with nothing queued advance the fake clock by their timeout —
    unless the socket is closed, which returns at once, as the real
    TelnetTransport now does."""
    host, port = "192.168.1.50", 8110

    def __init__(self, after_pw, after_bbs=(), close_after_pw=False,
                 close_on_bbs=False):
        self.after_pw, self.after_bbs = list(after_pw), list(after_bbs)
        self.close_after_pw, self.close_on_bbs = close_after_pw, close_on_bbs
        self.queue, self.sent = [], []
        self.delivered = ""          # everything handed to QtC so far
        self.bbs_seen_with = None    # what QtC had received when it sent bbs
        self.connected = False
        self._closing_when_empty = False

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
            self._closing_when_empty = self.close_after_pw
        elif data == "bbs":
            self.bbs_seen_with = self.delivered
            if self.close_on_bbs:
                self.connected = False      # LinBPQ crashed
            else:
                self.queue.extend(self.after_bbs)

    def _take(self, timeout):
        if self.queue:
            got = self.queue.pop(0)
            if got == "":                   # a scripted quiet spell
                clock.now += timeout
            self.delivered += got
            if not self.queue and self._closing_when_empty:
                self.connected = False
            return got
        if self.connected:
            clock.now += timeout
        return ""
    def read_until(self, expected, timeout=15): return self._take(timeout)
    def read_until_any(self, markers, timeout=10):
        got = self._take(timeout)
        return got, next((m for m in markers if m.lower() in got.lower()), None)
    def read_all_pending(self, settle_time=0.5):
        clock.now += settle_time
        return ""
    def abort_requested(self): return False


def login(tr):
    s = bs.BBSSession(tr, "N0CALL", password="pw", telnet_user="TESTUSER",
                      user_info={"name": "Tester"})
    s._log = lambda *a: None
    real = time.time
    time.time = clock.time
    try:
        t0 = clock.now
        ok = s._telnet_login()
        return ok, s, clock.now - t0
    finally:
        time.time = real


# 1. APPL=BBS port (a typical LinBPQ setup): welcome, then the BBS greets on
#    its own. `bbs` goes only once the BBS prompt is in, and no quiet
#    timer is spent waiting for it.
tr = FakeLinBPQ([WELCOME, SID + PROMPT], after_bbs=[INVALID])
ok, s, took = login(tr)
check("direct-to-BBS: login succeeds", ok)
check("direct-to-BBS: bbs sent only after the BBS prompt arrived",
      tr.bbs_seen_with is not None and "de N0CALL>" in tr.bbs_seen_with,
      repr(tr.bbs_seen_with))
check("direct-to-BBS: no silence timer spent before bbs",
      took < bs.BBSSession.TELNET_LANDING_QUIET_SECS, f"{took:.1f}s")
check("direct-to-BBS: prompt found", s.PROMPT_BBS == "de N0CALL>", s.PROMPT_BBS)

# 2. Same port, but the BBS is slow to attach (a VARA caller entering in
#    the same second): a quiet read between welcome and greeting shorter
#    than... the fake can't split time finer than a read, so model the
#    greeting arriving in a second chunk after the welcome's own line.
tr = FakeLinBPQ([WELCOME, SID, PROMPT], after_bbs=[INVALID])
ok, s, took = login(tr)
check("slow attach: login succeeds", ok)
check("slow attach: bbs waits for the prompt, not the SID",
      tr.bbs_seen_with is not None and "de N0CALL>" in tr.bbs_seen_with,
      repr(tr.bbs_seen_with))

# 3. Node landing: welcome, then nothing until `bbs` is typed.
tr = FakeLinBPQ([WELCOME], after_bbs=[SID + PROMPT])
ok, s, took = login(tr)
check("Node landing: login succeeds", ok)
check("Node landing: bbs sent after the quiet spell",
      tr.sent.count("bbs") == 1 and took >= bs.BBSSession.TELNET_LANDING_QUIET_SECS,
      f"{tr.sent} {took:.1f}s")
check("Node landing: quiet spell is short (not the old 15 s)",
      took < 10, f"{took:.1f}s")

# 4. New user on an APPL=BBS port: the BBS asks for a name straight away.
#    `bbs` must not be sent — it would become the name.
tr = FakeLinBPQ([WELCOME, SID + "Please enter your Name\r\n>\r\n"],
                after_bbs=[INVALID])
real_reg = bs.BBSSession._handle_registration
bs.BBSSession._handle_registration = lambda self, b: (True, PROMPT)
try:
    ok, s, _ = login(tr)
finally:
    bs.BBSSession._handle_registration = real_reg
check("new user: bbs never sent at the name prompt", "bbs" not in tr.sent, tr.sent)
check("new user: login carries on to registration", ok)

# 5. Last night: the server dies the moment `bbs` arrives. The login
#    must stop at once and say the BBS hung up, not "check callsign".
tr = FakeLinBPQ([WELCOME], close_on_bbs=True)
ok, s, took = login(tr)
check("hang-up after bbs: login fails", not ok)
check("hang-up after bbs: reason is the hang-up",
      s.login_error and "closed the connection" in s.login_error,
      repr(s.login_error))
check("hang-up after bbs: no 15 s wait on the dead socket",
      took < bs.BBSSession.TELNET_LANDING_QUIET_SECS + 1, f"{took:.1f}s")

# 6. The server hangs up right after the welcome: no `bbs` at all.
tr = FakeLinBPQ([WELCOME], close_after_pw=True)
ok, s, took = login(tr)
check("hang-up after welcome: login fails", not ok)
check("hang-up after welcome: bbs never sent", "bbs" not in tr.sent, tr.sent)
check("hang-up after welcome: no silence timer", took < 1, f"{took:.1f}s")

# 6b. Wrong password: LinBPQ just asks again (Pi test BBS, 2026-12-24).
#     Say so, and don't type `bbs` as the next password.
for label, again in (("password", "\r\npassword:"), ("username", "\r\nUsername: ")):
    tr = FakeLinBPQ([again])
    ok, s, took = login(tr)
    check(f"refused, asks {label} again: login fails", not ok)
    check(f"refused, asks {label} again: bbs never sent", "bbs" not in tr.sent, tr.sent)
    check(f"refused, asks {label} again: says why",
          s.login_error == s.TELNET_LOGIN_REFUSED, repr(s.login_error))
tr = FakeLinBPQ(["Forgot your password: ask the sysop.\r\n" + WELCOME],
                after_bbs=[SID + PROMPT])
ok, s, took = login(tr)
check("welcome that mentions a password is not a refusal", ok, repr(s.login_error))

# 7. The real TelnetTransport: reads return at once on a closed socket,
#    with whatever was buffered.
t = tp.TelnetTransport("127.0.0.1", 1)
t.connected = False
t._buf = b"partial"
t0 = time.monotonic()
got = t.read_until("de N0CALL>", timeout=15)
check("transport: read_until returns at once when closed",
      time.monotonic() - t0 < 1 and got == "partial", repr(got))
t._buf = b"x"
t0 = time.monotonic()
got, m = t.read_until_any(["de N0CALL>"], timeout=15)
check("transport: read_until_any returns at once when closed",
      time.monotonic() - t0 < 1 and m is None and got == "x", repr(got))
t._buf = b"ab"
t0 = time.monotonic()
got = t.read_raw_bytes(10, timeout=15)
check("transport: read_raw_bytes returns at once when closed",
      time.monotonic() - t0 < 1 and got == b"ab", repr(got))

print(f"\n{'OK' if not fails else 'FAILURES'} — {fails} failure(s)")
sys.exit(1 if fails else 0)
