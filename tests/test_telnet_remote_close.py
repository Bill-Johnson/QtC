"""The BBS hanging up on a Telnet session must reach the GUI at once.

Bill, 2026-12-03: Terminal view, `node`, `attach <port>`, `d`. LinBPQ answered
"*** Disconnected from Stream 1" and (Telnet port CloseOnDisconnect=1)
closed the socket. QtC's reader saw it but told nobody, so QtC sat
"connected" until `b` was typed twice. Same when LinBPQ itself stopped
at 14:59.

Real TelnetTransport reader against a fake server:
  1. server hangs up on its own  -> callback fires once, one SYS line,
                                    the half-line before it still shown
  2. our `b` sign-off (expect_close), then the server hangs up
                                 -> no callback (it is our own sign-off)
  3. we close the socket ourselves (disconnect()) -> no callback
"""
import os, socket, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
from transport import TelnetTransport


def fake_bbs(script, hang_up_after=None, wait_for_b=False):
    """Serve one connection: send script, then hang up (after a delay,
    or once the client sends `b`, or never)."""
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)

    def serve():
        c, _ = srv.accept()
        for part in script:
            c.sendall(part)
            time.sleep(0.1)
        if wait_for_b:
            c.settimeout(5)
            try:
                while b"b" not in c.recv(64):
                    pass
            except OSError:
                pass
            time.sleep(0.06)          # LinBPQ: ~60 ms after `b`
            c.close()
        elif hang_up_after is not None:
            time.sleep(hang_up_after)
            c.close()
        else:
            time.sleep(5)
            c.close()
        srv.close()

    threading.Thread(target=serve, daemon=True).start()
    return srv.getsockname()[1]


def open_transport(port):
    calls, lines = [], []
    t = TelnetTransport("127.0.0.1", port)
    t._log = lambda tag, msg: lines.append((tag, msg))
    t._on_disconnected_cb = lambda: calls.append(time.monotonic())
    t.set_terminal_mode(True)
    t.connect()
    return t, calls, lines


fails, total = 0, 0


def check(name, good, detail=""):
    global fails, total
    total += 1
    fails += not good
    print(f"{'PASS' if good else 'FAIL'}  {name}"
          + (f"   ({detail})" if detail and not good else ""))


# 1. The BBS hangs up by itself (attach + d, or LinBPQ stopping)
port = fake_bbs([b"VARA} OK\r\n", b"*** Disconnected from Stream 1"],
                hang_up_after=0.3)
t, calls, lines = open_transport(port)
time.sleep(1.5)
sys_lines = [m for tag, m in lines if tag == "SYS"]
rx_lines = [m for tag, m in lines if tag == "RX"]
check("BBS hang-up: GUI told exactly once", len(calls) == 1, f"{calls}")
check("BBS hang-up: one 'closed the connection' line",
      sys_lines == ["The BBS closed the connection"], f"{sys_lines}")
check("BBS hang-up: half-line before it still shown",
      rx_lines[-1:] == ["*** Disconnected from Stream 1"], f"{rx_lines}")
check("BBS hang-up: transport no longer connected", not t.connected)
check("BBS hang-up: reader thread stopped (no idle spin)",
      t._reader_thread is not None and not t._reader_thread.is_alive())
t.disconnect()
check("BBS hang-up: disconnect() afterwards adds nothing", len(calls) == 1)

# 2. Our own sign-off: expect_close() before `b`, BBS hangs up 60 ms later
port = fake_bbs([b"de N0CALL>"], wait_for_b=True)
t, calls, lines = open_transport(port)
time.sleep(0.4)
t.expect_close()
t.send("b")
time.sleep(0.8)
check("our sign-off: GUI not told a second time", calls == [], f"{calls}")
check("our sign-off: no 'closed the connection' line",
      not any(tag == "SYS" for tag, _ in lines), f"{lines}")
t.disconnect()

# 3. We close it ourselves
port = fake_bbs([b"de N0CALL>"])
t, calls, lines = open_transport(port)
time.sleep(0.4)
t.disconnect()
time.sleep(0.3)
check("our disconnect(): GUI not told", calls == [], f"{calls}")

print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
