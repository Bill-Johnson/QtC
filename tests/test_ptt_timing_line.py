"""PTT timing line (dev / QA only, 2026-12-13).

QTC_PTT_TIMING=1 adds "in N.NN ms" to the PTT TX / RX Debug lines, for
the Linux-vs-Windows VARA FM PTT timing tests. Off, the lines must be
exactly as before. No serial port or radio: a fake port object.
"""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
import ptt

fails = total = 0


def check(name, cond, detail=""):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}" +
          (f"   {detail}" if detail and not cond else ""))


class FakeSerial:
    is_open = True
    rts = False
    dtr = False


def run(timing):
    ptt.PTT_TIMING = timing
    lines = []
    c = ptt.PTTController(port="COM5", mode="rts")
    c._log = lambda d, t: lines.append(t)
    c._ser = FakeSerial()
    c.tx()
    keyed = c._ser.rts
    c.rx()
    return lines, keyed, c._ser.rts


lines, keyed, after = run(False)
check("off: keys and releases", keyed and not after)
check("off: TX line unchanged", lines[0] == "TX  (rts HIGH on COM5)", lines)
check("off: RX line unchanged", lines[1] == "RX  (rts LOW on COM5)", lines)

lines, keyed, after = run(True)
check("on: keys and releases", keyed and not after)
pat = re.compile(r"  in \d+\.\d\d ms$")
check("on: TX line has the time",
      lines[0].startswith("TX  (rts HIGH on COM5)") and pat.search(lines[0]),
      lines)
check("on: RX line has the time",
      lines[1].startswith("RX  (rts LOW on COM5)") and pat.search(lines[1]),
      lines)

print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
