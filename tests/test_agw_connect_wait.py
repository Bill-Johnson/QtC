#!/usr/bin/env python3
"""Packet connect: the modem decides when a call has failed (2026-12-04).

QtC used to give up on an AGW call after a fixed 120 s, which can be
shorter than Direwolf's own RETRY x FRACK on a busy channel or at 300
baud. Now QtC waits for the modem's 'C' or 'd', checks every
CONNECT_PROBE_SECS that the modem still answers ('R', nothing on the
air), reports a modem that stops answering, and keeps CONNECT_CAP only
as the outer backstop.

No radio, no modem: _send_frame is stubbed and the fake modem's frames
are handed to _handle_frame."""
import os, sys, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import transport as t

fails = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f"  ({detail})" if detail and not cond else ""))
    if not cond:
        fails.append(name)

VER = (2).to_bytes(4, "little") + (0).to_bytes(4, "little")

def make(result_after=None, result="d", answers_r=True, hang_after=None,
         probe=0.3, reply_wait=0.3, cap=30):
    """result_after: s after 'C' the modem reports `result`;
    hang_after: s after 'C' the modem stops answering 'R'."""
    a = t.AGWTransport("127.0.0.1", 8000, "N0CALL", "N0BBS-1", timeout=cap)
    a.CONNECT_PROBE_SECS = probe
    a.PROBE_REPLY_WAIT = reply_wait
    a.logs = []
    a._log = lambda d, s: a.logs.append((d, s))
    a.sent = []
    a.c_at = None
    def fake_send(kind, data=b"", **kw):
        a.sent.append((time.time(), kind))
        if kind == "C":
            a.c_at = time.time()
            if result_after is not None:
                text = (b"*** CONNECTED With Station N0BBS-1\r" if result == "C"
                        else b"*** DISCONNECTED RETRYOUT With N0BBS-1\r")
                threading.Timer(result_after, a._handle_frame,
                                (result, "N0BBS-1", "N0CALL", text)).start()
        elif kind == "d":
            threading.Timer(0.05, a._handle_frame,
                            ("d", "N0BBS-1", "N0CALL",
                             b"*** DISCONNECTED From N0BBS-1\r")).start()
        elif kind == "R":
            alive = answers_r and (hang_after is None
                                   or time.time() - a.c_at < hang_after)
            if alive:
                threading.Timer(0.02, a._handle_frame,
                                ("R", "", "", VER)).start()
    a._send_frame = fake_send
    return a

def run(a):
    t0 = time.time()
    try:
        a._open_link()
        return None, time.time() - t0
    except ConnectionError as e:
        return str(e), time.time() - t0

def probes(a):
    return sum(1 for _, k in a.sent if k == "R")


# 1. A slow retry-out (longer than several probes) is the modem's call
a = make(result_after=2.0, result="d")
err, dt = run(a)
check("slow retry-out: fails with the modem's 'no answer'",
      err and "no answer" in err, err)
check("slow retry-out: waited for the modem (not cut short)", dt >= 1.9,
      f"{dt:.1f}")
check("slow retry-out: probed the modem meanwhile", probes(a) >= 3,
      probes(a))
check("slow retry-out: QtC sent no 'd' of its own",
      not any(k == "d" for _, k in a.sent))

# 2. A slow connect succeeds
a = make(result_after=1.5, result="C")
err, dt = run(a)
check("slow connect: connected", err is None and a.connected, err)

# 3. The modem stops answering while calling
a = make(result_after=None, hang_after=0.8)
err, dt = run(a)
check("modem hung: connect fails", bool(err))
check("modem hung: says it stopped answering",
      err and "stopped answering" in err, err)
check("modem hung: soon after it went quiet, not at the cap",
      dt < 3, f"{dt:.1f}")
check("modem hung: QtC still asks it to stop calling ('d')",
      any(k == "d" for _, k in a.sent))

# 4. Modem answers probes but never ends the call: the outer cap
a = make(result_after=None, cap=1.5)
err, dt = run(a)
check("cap: times out at the outer cap", err and "Timed out" in err
      and 1.4 <= dt < 3, f"{err} {dt:.1f}")
check("cap: 'd' sent to stop the call", any(k == "d" for _, k in a.sent))

# 5. A 'd' that lands while a probe waits is still the result
a = make(result_after=0.35, result="d", answers_r=False, probe=0.3,
         reply_wait=0.5)
err, dt = run(a)
check("'d' during a probe: reported as no answer, not as hung",
      err and "no answer" in err, err)

# 6. Defaults
check("default cap is far past the old 120 s",
      t.AGWTransport.CONNECT_CAP >= 600)
check("constructed with no timeout gets the cap",
      t.AGWTransport("h", 1, "N0CALL", "N0BBS").timeout
      == t.AGWTransport.CONNECT_CAP)

print()
print("FAILURES: none" if not fails else f"FAILURES: {len(fails)}")
sys.exit(1 if fails else 0)
