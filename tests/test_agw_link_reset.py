#!/usr/bin/env python3
"""A second CONNECTED on a live packet link stops the run (2026-12-02).

E7, 2026-10-01: after a v2.2 -> v2.0 fall-back Direwolf sent stray SABMs
on the live link, LinBPQ restarted the session, Direwolf reported
CONNECTED again, and QtC read the new banner as LM's answer ("0 listed",
really 15). An AGW client cannot ask Direwolf for v2.0, so QtC now spots
the reset, stops, and names the fix (MAXV22 0) in the message.

No radio, no modem: frames are handed to _handle_frame directly."""
import os, sys, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import transport as t

fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)

CONN = b"*** CONNECTED To Station N0BBS-1\r"

def make(connected=True):
    a = t.AGWTransport("127.0.0.1", 8000, "N0CALL", "N0BBS-1")
    a.connected = connected
    a.logs = []
    a._log = lambda d, s: a.logs.append((d, s))
    a.sent = []
    a._send_frame = lambda kind, **kw: a.sent.append(kind)
    a.cb = 0
    def _cb():
        a.cb += 1
    a._on_disconnected_cb = _cb
    return a

# 1. Mid-session reset while a read waits (the E7 case)
a = make()
err = {}
def _read():
    try:
        a.read_until(">", timeout=10)
        err["e"] = None
    except ConnectionError as e:
        err["e"] = str(e)
th = threading.Thread(target=_read)
th.start()
time.sleep(0.3)
a._handle_frame("C", "N0BBS-1", "N0CALL", CONN)
th.join(5)
msg = err.get("e") or ""
check("reset: the waiting read stops with an error", bool(msg))
check("reset: message names MAXV22 0 and direwolf.conf",
      "MAXV22 0" in msg and "direwolf.conf" in msg)
check("reset: message names the BBS", "N0BBS-1" in msg)
check("reset: link marked down", not a.connected)
for _ in range(40):                  # the hang-up runs on its own thread
    if a.sent:
        break
    time.sleep(0.05)
check("reset: QtC sends a disconnect ('d') to end the BBS's new session",
      a.sent == ["d"])
check("reset: remote-disconnect callback fired once", a.cb == 1)
check("reset: logged as [SYS]",
      any(d == "SYS" and "MAXV22 0" in s for d, s in a.logs))

# 2. The first CONNECTED (during connect) is not a reset
a = make(connected=False)
a._handle_frame("C", "N0BBS-1", "N0CALL", CONN)
check("first CONNECTED: link up, nothing sent, no callback",
      a.connected and a.sent == [] and a.cb == 0 and a._lost_reason is None)

# 3. A CONNECTED during our own sign-off is not reported
a = make()
a._closing = True
a._handle_frame("C", "N0BBS-1", "N0CALL", CONN)
check("CONNECTED while closing: no reset message, no 'd', no callback",
      a._lost_reason is None and a.sent == [] and a.cb == 0)

# 4. After a reset QtC keeps the socket until the modem confirms its 'd'
#    (2026-12-04: it used to sleep 0.5 s and close from the reader thread,
#    where the confirmation could never be received).
a = make()
a._handle_frame("C", "N0BBS-1", "N0CALL", CONN)
for _ in range(40):
    if a.sent:
        break
    time.sleep(0.05)
time.sleep(0.6)                      # longer than the old 0.5 s guess
check("reset: socket still open while waiting for the modem's 'd'",
      not a._sock_gone)
a._handle_frame("d", "N0BBS-1", "N0CALL", b"*** DISCONNECTED From Station N0BBS-1\r")
for _ in range(40):
    if a._sock_gone:
        break
    time.sleep(0.05)
check("reset: closes as soon as the modem confirms", a._sock_gone)
check("reset: GUI told once, not again on the confirmation", a.cb == 1)

print()
print("FAILURES: none" if not fails else f"FAILURES: {len(fails)}")
sys.exit(1 if fails else 0)
