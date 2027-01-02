"""A sysop's sign-on message that talks about registration is not the BBS
asking for it.

Issue #12 (2027-01-01): a node's Telnet sign-on message listed "1. Your
Name ... 4. Using the ZIP command (Your zip code)". QtC took that for the
new-user name question, never sent `bbs`, and the login failed.
"""
import os, sys, socket, threading
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
import bbs_session as bs
import transport as tp

fails = 0
def check(name, cond, extra=""):
    global fails
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   {extra}" if extra and not cond else ""))

QUESTIONS = (
    "If you are new user to my BBS please take minute to answer these 4 questions.\r\n"
    "1. Your Name\r\n"
    "2. Using the HOME command (Your home bbs) if you don't have your welcome "
    "to C&P this one N0BBS.#EPA.PA.USA.NOAM\r\n"
    "3. Using the QTH command (Your town, Your State) \r\n"
    "4. Using the ZIP command (Your zip code)\r\n")
SIGNON = (" \r\n--- SYSTEM MESSAGE ---\r\nWelcome To The Node Portal.\r\n\r\n"
          + QUESTIONS + "Thank You!\r\n\r\nConnecting N0CALL to N0BBS Node...\r\n\r\n"
          "Welcome to the Telnet Server\r\n Enter ? for list of commands\r\n\r\n\r")
INFO = {"name": "Tester", "qth": "Anytown IN", "zip": "12345",
        "home_bbs": "N0BBS.IN.USA.NOAM"}

ask = bs.BBSSession(None, "N0CALL")._registration_field
check("sign-on message is not a question", ask(SIGNON) is None)
for n in range(1, len(QUESTIONS.splitlines()) + 1):
    part = "\r\n".join(QUESTIONS.splitlines()[:n]) + "\r\n"
    check(f"nor is it when the read stops after line {n}", ask(part) is None)
for text, field in (("Please enter your Name\r\n>", "name"),
                    ("Please enter your Name\r>", "name"),
                    ("Please enter your Name >", "name"),
                    ("Enter your name:", "name"),
                    ("Please enter your Name\r\n(first name only)\r\n>", "name"),
                    ("Enter your QTH:", "qth"),
                    ("Enter your Zip:", "zip"),
                    ("Enter your Home BBS:", "home_bbs"),
                    (SIGNON + "Please enter your Name\r\n>", "name"),
                    ("Hello. Your name is on file.\r\nde N0BBS>", None)):
    check(f"...{text[-32:]!r} asks for {field}", ask(text) == field, ask(text))


def login(new_user):
    srv = socket.create_server(("127.0.0.1", 0))
    got = []
    def serve():
        c, _ = srv.accept()
        put = lambda s: c.sendall(s.encode())
        put("Callsign:")
        try:
            for line in c.makefile("r", newline=None, encoding="latin-1"):
                line = line.strip()
                if not line:
                    continue
                got.append(line)
                if len(got) == 1:
                    put("Password:")
                elif len(got) == 2:
                    put(SIGNON)
                elif line == "bbs":
                    put("Connected to BBS\r\n[BPQ-6.0.26.1-B2FWIHJM$]\r\n"
                        + ("Please enter your Name\r\n>" if new_user
                           else "de N0BBS>\r\n"))
                else:
                    put("ok\r\nde N0BBS>\r\n")
        except OSError:
            pass
    threading.Thread(target=serve, daemon=True).start()
    t = tp.TelnetTransport("127.0.0.1", srv.getsockname()[1])
    s = bs.BBSSession(t, "N0CALL", password="pw", telnet_user="N0CALL",
                      user_info=INFO)
    s._log = lambda *a: None
    ok = s._telnet_login()
    who = "new user" if new_user else "known user"
    check(f"{who}: logs in past the sign-on message", ok, got)
    check(f"{who}: bbs sent, name only when asked",
          got[2:] == (["bbs", "Tester"] if new_user else ["bbs"]), got)
    check(f"{who}: prompt learned", s.PROMPT_BBS == "de N0BBS>", s.PROMPT_BBS)
    t.disconnect()
    srv.close()

login(False)
login(True)


# Radio: sign-on message and name question arrive in one go. The name is
# answered first; the commands the message names are not the question.
class Script:
    connected = True
    def __init__(self, replies): self.replies, self.sent = list(replies), []
    def send(self, d): self.sent.append(d)
    def read_until(self, p, timeout=None):
        return self.replies.pop(0) if self.replies else ""

t = Script(["Hello Tester\r\nde N0BBS>"])
s = bs.BBSSession(t, "N0CALL", user_info=INFO)
s._log = lambda *a: None
s._handle_registration(SIGNON + "Please enter your Name\r\n>")
check("sign-on message above a real question: the name goes first",
      t.sent[:1] == ["Tester"], t.sent)

print("\nALL PASS" if not fails else f"\n{fails} FAILED")
sys.exit(1 if fails else 0)
