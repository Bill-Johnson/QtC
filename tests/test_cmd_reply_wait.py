"""VARA-family setup commands wait for the modem's answer (2026-12-04).

_cmd_reply used a flat 3 s and took no answer as "accepted". Now it waits
until the modem answers OK / WRONG, any status line from the modem starts
the wait over (it is alive and busy), only CMD_REPLY_SILENCE_SECS of total
silence ends it (logged), and a modem that closed its port ends it at once.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
from transport import VaraTransport

fails = 0
total = 0
def check(name, cond, detail=""):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f"  ({detail})" if detail and not cond else ""))


def make(script, silence=None):
    """script: list of (delay_s, line) the fake modem sends after the cmd;
    line None = the modem closes its command port."""
    t = VaraTransport("127.0.0.1", 1, 2, "N0CALL", "N0BBS-1", timeout=5)
    t.logs = []
    t._emit = lambda d, s: t.logs.append((d, s))
    t._send_cmd = lambda c: setattr(t, "_t0", time.time())
    queue = list(script)
    t._cmd_eof = False
    def read(timeout):
        if not queue:
            time.sleep(timeout)
            return ""
        delay, line = queue[0]
        due = t._t0 + delay
        wait = due - time.time()
        if wait > timeout:
            time.sleep(timeout)
            return ""
        time.sleep(max(0, wait))
        queue.pop(0)
        if line is None:
            t._cmd_eof = True
            return ""
        return line
    t._read_cmd_line = read
    return t


# 1. A slow OK (after the old 3 s) is still heard
t = make([(4.0, "OK")])
check("slow OK: returns OK, not ''", t._cmd_reply("MYCALL N0CALL") == "OK")

# 2. Status lines keep the wait open past the silence window
t = make([(1.0, "PTT ON"), (2.0, "BUFFER 0"), (3.0, "PTT OFF"),
          (3.5, "WRONG")])
r = t._cmd_reply("BW500", timeout=1.5)
check("status lines restart the wait: WRONG heard after 3.5 s with a "
      "1.5 s silence window", r == "WRONG", r)

# 3. Total silence ends it, and says so
t = make([])
t0 = time.time()
r = t._cmd_reply("MYCALL N0CALL", timeout=1.0)
dt = time.time() - t0
check("silence: returns ''", r == "")
check("silence: after the window, not before", 0.9 <= dt < 2, f"{dt:.1f}")
check("silence: logged 'No reply ... carrying on'",
      any("No reply" in s and "carrying on" in s for d, s in t.logs))

# 4. A modem that closes its port ends it at once
t = make([(0.2, None)])
t0 = time.time()
r = t._cmd_reply("MYCALL N0CALL", timeout=10)
dt = time.time() - t0
check("modem closed: returns '' at once", r == "" and dt < 2, f"{dt:.1f}")

# 5. Default window is longer than the old 3 s
check("default silence window > 3 s",
      VaraTransport.CMD_REPLY_SILENCE_SECS > 3)

print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
