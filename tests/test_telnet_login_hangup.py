"""F18 (2026-12-06): the BBS hangs up during a Telnet login.

6ff1d2f named the cause only for a hang-up after the password. A hang-up
before the username prompt, after the username, or after the password
still said "check callsign and BBS address". Every stage now sets
login_error = "The BBS closed the connection during login." and gives up
at once. Real TelnetTransport against a local socket; nothing leaves the box.
"""
import os, sys, socket, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bbs_session as bs
from transport import TelnetTransport

fails = []
def check(name, cond, extra=""):
    print(("  ok   " if cond else "  FAIL ") + name + (f"  {extra!r}" if extra else ""))
    if not cond: fails.append(name)

def server(mode):
    srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 0)); srv.listen(1)
    def run():
        c, _ = srv.accept()
        if mode != "at_once":
            c.sendall(b"user:"); c.recv(100)
            if mode == "after_pass":
                c.sendall(b"password:"); c.recv(100)
        time.sleep(0.3)
        c.close(); srv.close()
    threading.Thread(target=run, daemon=True).start()
    return srv.getsockname()[1]

WANT = "The BBS closed the connection during login."
for mode in ("at_once", "after_user", "after_pass"):
    t = TelnetTransport("127.0.0.1", server(mode))
    s = bs.BBSSession(t, "N0CALL")
    s.telnet_user, s.password = "N0CALL", "pw"
    s._log = lambda *_: None
    t0 = time.time()
    try:
        ok = s.connect_and_login()
    finally:
        try: t.disconnect()
        except Exception: pass
    took = time.time() - t0
    check(f"{mode}: login fails", ok is False, ok)
    check(f"{mode}: says the BBS closed it", s.login_error == WANT, s.login_error)
    check(f"{mode}: at once (< 3 s)", took < 3, round(took, 2))

print(f"\n{'PASS' if not fails else 'FAIL'}: telnet login hang-up ({len(fails)} failures)")
sys.exit(1 if fails else 0)
