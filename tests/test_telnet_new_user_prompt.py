"""First Telnet login as a new user: QtC must learn the BBS prompt AFTER
registration, not from the "Please enter your Name" question.

2026-12-24, Pi test BBS (BPQ 6.0.24.52): LinBPQ asks a new user
    Please enter your Name\\r\\n>
and QtC took that '\\n>' as the BBS's command prompt. The real prompt is
"de N0CALL>", so nothing matched for the rest of the session: 15 s lost
after the name, 15 s after QTH, 30 s after OP and 120 s after LM, although
the BBS answered each one at once. The RF login already registered first
and learned the prompt second.

A real TelnetTransport talks to a scripted LinBPQ on 127.0.0.1.
"""
import os, sys, socket, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
import bbs_session as bs
import transport as tp

fails = 0
def check(name, cond, extra=""):
    global fails
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   {extra}" if extra and not cond else ""))

HELLO = ("Hello Tester. Latest Message is 583, Last listed is 0{e}"
         "Please enter your Home BBS using the Home command.{e}"
         "You may also enter your QTH and ZIP/Postcode using qth and zip "
         "commands.{e}de N0CALL>{e}")


def serve(srv, eol, new_user, got):
    c, _ = srv.accept()
    def put(s): c.sendall(s.replace("{e}", eol).encode())
    put("user:")
    f = c.makefile("r", newline=None, encoding="latin-1")
    named = not new_user
    try:
        for line in f:
            line = line.strip()
            if not line:
                continue
            got.append(line)
            n = len(got)
            if n == 1:
                put("password:")
            elif n == 2:
                put("Welcome to the Telnet Server{e}Enter ? for list of commands{e}")
            elif line == "bbs":
                put("MYNODE:N0CALL-7} Connected to BBS{e}[BPQ-6.0.24.52-B2FWIHJM$]{e}")
                put("de N0CALL>{e}" if named else "Please enter your Name{e}>{e}")
            elif not named:
                named = True
                put(HELLO)
            elif line.upper().startswith("QTH "):
                put(f"QTH is {line[4:]}{{e}}de N0CALL>{{e}}")
            elif line.upper().startswith("ZIP "):
                put(f"ZIP is {line[4:]}{{e}}de N0CALL>{{e}}")
            elif line.upper().startswith("HOME "):
                put(f"HomeBBS is {line[5:]}{{e}}de N0CALL>{{e}}")
            elif line.lower().startswith("op "):
                put(f"Page Length is {line[3:]}{{e}}de N0CALL>{{e}}")
            else:                                   # lm: empty mailbox
                put("de N0CALL>{e}")
    except OSError:
        pass


def run(label, eol, new_user):
    srv = socket.create_server(("127.0.0.1", 0))
    got = []
    threading.Thread(target=serve, args=(srv, eol, new_user, got),
                     daemon=True).start()
    t = tp.TelnetTransport("127.0.0.1", srv.getsockname()[1])
    s = bs.BBSSession(t, "N0CALL", password="pw", telnet_user="TESTUSER",
                      user_info={"name": "Tester", "qth": "Anytown IN",
                                 "zip": "12345", "home_bbs": "N0BBS.IN.USA.NOAM"})
    s._log = lambda *a: None
    ok = s._telnet_login()
    check(f"{label}: login succeeds", ok)
    check(f"{label}: prompt is the BBS's own", s.PROMPT_BBS == "de N0CALL>",
          repr(s.PROMPT_BBS))
    if new_user:
        check(f"{label}: name, QTH, zip and Home BBS sent once each",
              got[3:] == ["Tester", "QTH Anytown IN", "ZIP 12345",
                          "HOME N0BBS.IN.USA.NOAM"], got)
    else:
        check(f"{label}: nothing about registration sent", got[3:] == [], got)
    # The next commands must return on the prompt, not on a timeout.
    t0 = time.monotonic()
    s._send("op 0")
    raw = s._expect(s.PROMPT_BBS, timeout=5)
    took = time.monotonic() - t0
    check(f"{label}: next command answered without waiting out the timer",
          "Page Length is 0" in raw and took < 3, f"{took:.1f}s {raw!r}")
    t.disconnect()
    srv.close()


# Registration alone, no sockets: what gets sent for each kind of BBS.
class Script:
    """Hands back one scripted reply per read."""
    connected = True
    def __init__(self, replies): self.replies, self.sent = list(replies), []
    def send(self, d): self.sent.append(d)
    def read_until(self, p, timeout=None):
        return self.replies.pop(0) if self.replies else ""

def register(replies, **info):
    t = Script(replies)
    s = bs.BBSSession(t, "N0CALL", user_info={"name": "Tester", **info})
    s._log = lambda *a: None
    s._handle_registration("Please enter your Name\r\n>")
    return t.sent

INVITE = HELLO.replace("{e}", "\r")
OK     = "ok\rde N0CALL>"
check("blank zip and Home BBS are skipped",
      register([INVITE, OK], qth="Anytown IN") == ["Tester", "QTH Anytown IN"])
check("nothing filled in: only the name goes",
      register([INVITE]) == ["Tester"])
check("Home BBS alone goes",
      register([INVITE, "HomeBBS is N0BBS\rde N0CALL>"], home_bbs="N0BBS")
      == ["Tester", "HOME N0BBS"])
check("no reply to QTH: nothing more is sent",
      register([INVITE, ""], qth="Anytown IN", zip="12345")
      == ["Tester", "QTH Anytown IN"])
bare = INVITE.replace("de N0CALL>", ">")
check("bare '>' BBS: 'HomeBBS is' reply is not a new question",
      register([bare, "QTH is X\r>", "HomeBBS is N0BBS\r>", "HomeBBS is N0BBS\r>"],
               qth="X", home_bbs="N0BBS") == ["Tester", "QTH X", "HOME N0BBS"])
check("BBS that only asks for a name gets only the name",
      register(["Hello Tester\rde N0CALL>"], qth="X", zip="1", home_bbs="N0BBS")
      == ["Tester"])

# Radio login from Mail view: the banner and the name question must reach
# the Terminal too (Bill's Direwolf shot 2026-12-24 started at "Bob"), and
# only once when the reader is already streaming them.
for streaming in (False, True):
    t = Script(["[BPQ-6.0.24.52-B2FWIHJM$]\rPlease enter your Name\r>", INVITE, OK])
    t._terminal_mode = streaming
    t.connect = lambda: None
    s = bs.BBSSession(t, "N0CALL", user_info={"name": "Tester", "qth": "X"})
    lines = []
    s._log = lambda k, m: lines.append((k, m))
    ok = s._rf_login()
    shown = [i for i, (k, m) in enumerate(lines) if k == "RX" and "enter your Name" in m]
    typed = lines.index(("TX", "Tester"))
    check(f"radio login, reader streaming={streaming}: name question shown "
          + ("by the reader only" if streaming else "before the answer"),
          ok and (shown == [] if streaming else len(shown) == 1 and shown[0] < typed),
          lines)

# Side by side: each login has a few seconds of real waiting in it.
jobs = [threading.Thread(target=run, args=a) for a in (
    ("new user, CR LF", "\r\n", True),
    ("new user, CR",    "\r",   True),
    ("known user",      "\r\n", False))]
for j in jobs: j.start()
for j in jobs: j.join()

print("\nALL PASS" if not fails else f"\n{fails} FAILED")
sys.exit(1 if fails else 0)
