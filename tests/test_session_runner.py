"""The session engine (session_runner.py) runs with no Qt at all.

Refactor step 3 (2026-12-12): SessionWorker's connect/login/mail/send/
disconnect code moved into session_runner.SessionRunner. This drives it
through HeadlessSession (plain Python signals, no QThread) against a fake
LinBPQ-style Telnet BBS on 127.0.0.1, in a sandboxed data folder:

  1. PyQt6 is never imported (blocked outright)
  2. connect + mail check: login, `bbs`, `op 0`, `lm`; the new message is read
  3. a send: `sp`, subject, body, /ex, reported as sent
  4. disconnect: `b`, sig_disconnected
  5. the Qt SessionWorker declares exactly the signals the engine emits

Nothing leaves the machine.
"""
import os, sys, socket, tempfile, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory

sandbox = tempfile.mkdtemp(prefix="qtc-runner-")
os.environ["XDG_DATA_HOME"] = sandbox
os.environ["APPDATA"] = sandbox


class _NoQt:
    """Fail any PyQt6 import (proves the engine is Qt-free)."""
    def find_spec(self, name, path=None, target=None):
        if name == "PyQt6" or name.startswith("PyQt6."):
            raise ImportError("PyQt6 blocked by test_session_runner")
        return None


sys.meta_path.insert(0, _NoQt())

fails, total = 0, 0


def check(name, good, detail=""):
    global fails, total
    total += 1
    fails += not good
    print(f"{'PASS' if good else 'FAIL'}  {name}"
          + (f"   ({detail})" if detail and not good else ""))


import session_runner as SR
from database import MessageDatabase
check("session_runner imported without PyQt6",
      not any(m.startswith("PyQt6") for m in sys.modules))

PROMPT = b"de N0BBS>\r\n"
LISTING = (b"1201   12-Dec PN      42 N0CALL         K0TST  Hello from the test\r\n"
           + PROMPT)
MESSAGE = (b"From: K0TST\r\nTo: N0CALL\r\nType/Status: PN\r\n"
           b"Date/Time: 12-Dec 18:00Z\r\nBid: 1201_N0BBS\r\n"
           b"Title: Hello from the test\r\n\r\nTest body line.\r\n\r\n"
           b"[End of Message #1201 from K0TST]\r\n" + PROMPT)


def fake_bbs():
    """One Telnet login, then answer commands like LinBPQ's BBS would.
    Returns (port, list of command lines received)."""
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    got = []

    def serve():
        c, _ = srv.accept()
        c.settimeout(20)
        buf = b""

        def line():
            nonlocal buf
            while b"\r" not in buf and b"\n" not in buf:
                d = c.recv(4096)
                if not d:
                    raise OSError("closed")
                buf += d
            i = min(x for x in (buf.find(b"\r"), buf.find(b"\n")) if x >= 0)
            ln, buf = buf[:i], buf[i + 1:].lstrip(b"\r\n")
            return ln.decode("latin-1")

        try:
            c.sendall(b"user:")
            got.append(("user", line()))
            c.sendall(b"password:")
            got.append(("password", line()))
            c.sendall(b"Connected to TEST Telnet Server\r\n"
                      b"[BPQ-6.0.25.36-IHJM$]\r\n\r\n" + PROMPT)
            in_send = False
            while True:
                ln = line()
                got.append(("cmd", ln))
                low = ln.strip().lower()
                if in_send:
                    if low == "/ex":
                        in_send = False
                        c.sendall(b"Message: 1202 Bid:  1202_N0BBS Size: 20\r\n"
                                  + PROMPT)
                    continue
                if low == "b":
                    time.sleep(0.05)
                    break
                if low == "lm":
                    c.sendall(LISTING)
                elif low.startswith("r 1201"):
                    c.sendall(MESSAGE)
                elif low.startswith("sp "):
                    c.sendall(b"Enter Title (only):\r\n")
                    got.append(("title", line()))
                    c.sendall(b"Enter Message Text (end with /ex or ctrl/z)\r\n")
                    in_send = True
                elif low == "bbs":
                    c.sendall(b"Invalid Command\r\n" + PROMPT)
                else:
                    c.sendall(PROMPT)
        except OSError:
            pass
        finally:
            c.close()
            srv.close()

    threading.Thread(target=serve, daemon=True).start()
    return srv.getsockname()[1], got


port, got = fake_bbs()
config = {"user": {"callsign": "N0CALL", "name": "Test", "qth": "",
                   "zip": "", "home_bbs": "N0BBS"},
          "bbs_list": [], "bulletins": {"subscriptions": []},
          "mail_call": {}, "app": {}}
entry = {"callsign": "N0BBS-1", "transport": "telnet", "host": "127.0.0.1",
         "telnet_port": port, "telnet_user": "N0CALL", "password": "pw",
         "page_limit": 0, "page_limit_recorded": 0}
config["bbs_list"].append(entry)
db = MessageDatabase(os.path.join(sandbox, "messages.db"))

s = SR.HeadlessSession(config, entry, db)
events = {n: [] for n in SR.SIGNAL_NAMES}
for n in SR.SIGNAL_NAMES:
    getattr(s, n).connect(lambda *a, _n=n: events[_n].append(a))

# 2. connect + mail check (the Mail view's Connect)
s.run_task(("connect_check", False))
cmds = [c for k, c in got if k == "cmd"]
check("logged in with the entry's own login",
      ("user", "N0CALL") in got and ("password", "pw") in got, got[:2])
check("connected reported", len(events["sig_connected"]) == 1,
      events["sig_connected"])
check("no error", events["sig_error"] == [], events["sig_error"])
check("sent bbs, page limit, then lm", cmds[:3] == ["bbs", "op 0", "lm"], cmds)
summary = events["sig_ll_ready"] or events["sig_mail_summary"]
check("mail check reported", bool(summary), {k: len(v) for k, v in events.items()})

# The GUI reads new mail on sig_ll_ready; do the same step here.
if events["sig_ll_ready"]:
    _bbs, new_only, personal, _bulls = events["sig_ll_ready"][0]
    want = [m for m in personal if m.msg_number == 1201]
    check("listing parsed (msg 1201)", len(want) == 1,
          [m.msg_number for m in personal])
    if want:
        s.run_task(("download", want))
        check("read with r 1201", any(c.lower().startswith("r 1201")
                                      for k, c in got if k == "cmd"),
              [c for k, c in got if k == "cmd"])
        check("download reported", events["sig_download_done"][-1:] == [(1,)],
              events["sig_download_done"])

# 3. send one personal message
s.run_task(("send", "K0TST", "Reply from test", "Hi there.", "P", "", 1, 1))
check("sp K0TST sent", any(c.lower().startswith("sp k0tst")
                           for k, c in got if k == "cmd"),
      [c for k, c in got if k == "cmd"])
check("title sent", ("title", "Reply from test") in got, got)
check("send reported ok", events["sig_send_result"][-1:][:1]
      and events["sig_send_result"][-1][0] is True, events["sig_send_result"])

# 4. disconnect
s.run_task(("disconnect",))
time.sleep(0.3)
check("signed off with b", any(c.strip().lower() == "b"
                               for k, c in got if k == "cmd"),
      [c for k, c in got if k == "cmd"])
check("disconnected reported", len(events["sig_disconnected"]) >= 1,
      events["sig_disconnected"])
check("still no error", events["sig_error"] == [], events["sig_error"])

# 5. the Qt wrapper declares the same signals (source check: no Qt here)
src = open(os.path.join(os.path.dirname(SR.__file__), "main_window.py")).read()
qt_cls = src[src.index("class SessionWorker(QThread, SessionRunner):"):]
qt_cls = qt_cls[:qt_cls.index("\n    def ")]
declared = tuple(l.split("=")[0].strip() for l in qt_cls.splitlines()
                 if "pyqtSignal(" in l and l.strip().startswith("sig_"))
check("SessionWorker signals == SIGNAL_NAMES", declared == SR.SIGNAL_NAMES,
      set(declared) ^ set(SR.SIGNAL_NAMES))
# 6. every self.CONSTANT the runner uses is defined on the class
#    (OP_REFRESH_DAYS was left behind in the split: on-air error 2026-12-12)
import re
used = set(re.findall(r"self\.([A-Z][A-Z0-9_]+)\b", open(SR.__file__).read()))
missing = sorted(u for u in used if not hasattr(SR.SessionRunner, u))
check("class constants all defined", not missing, missing)
check("OP_REFRESH_DAYS = 30", getattr(SR.SessionRunner, "OP_REFRESH_DAYS", None) == 30)
check("PyQt6 still never imported",
      not any(m.startswith("PyQt6") for m in sys.modules))

print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
