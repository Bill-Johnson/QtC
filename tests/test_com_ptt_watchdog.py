"""COM-port PTT gets the maximum-TX release, like CAT (2026-12-19).

The cap went 30 -> 35 s the same day: Mercury's carousel rounds key for
up to 30 s by design, plus PTT lead and tail. A keydown longer than the
modem's normal (20 s; Mercury 31 s) now leaves a note in the log.

Until now only CAT PTT (flrig / rigctld) had it; a Digirig or any other
RTS/DTR interface stayed keyed for as long as the modem's PTT OFF didn't
come. Bill: "30 sec for any PTT driven by QtC" — stray RF in the cables
often wedges the serial/USB port or loses the PTT OFF, with lots of
software, not just QtC.

Also: an unkey that fails (port knocked out) now raises an alert
instead of an exception on the modem's reader thread.

A fake `serial` module stands in for pyserial; a short max_tx_s keeps
the run fast. No hardware.
"""
import os, sys, time, types
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory

fails = total = 0
def check(name, cond, extra=""):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f"   {extra}" if extra and not cond else ""))


class FakeSerial:
    wedged = False          # True = the USB port has dropped out
    def __init__(self):
        self.port = None
        self._rts = self._dtr = False
        self.is_open = False
    def open(self):  self.is_open = True
    def close(self): self.is_open = False
    def _set(self, name, v):
        if FakeSerial.wedged:
            raise OSError("device reports readiness to read but returned no data")
        setattr(self, name, v)
    rts = property(lambda s: s._rts, lambda s, v: s._set("_rts", v))
    dtr = property(lambda s: s._dtr, lambda s, v: s._set("_dtr", v))

fake = types.ModuleType("serial")
fake.Serial = FakeSerial
sys.modules["serial"] = fake

import ptt as P

check("1 the cap is 35 s by default for COM PTT",
      P.PTTController("COM3", "rts").max_tx_s == 35.0)

log, alerts = [], []
c = P.PTTController("COM3", "rts", max_tx_s=0.3)
c._log = lambda d, t: log.append(t)
c._on_alert = alerts.append
c.open()
check("2 port opens", c.is_open)

c.tx()
check("3 tx keys the radio (RTS high)", c._ser.rts is True)
time.sleep(0.6)
check("4 after the cap, QtC releases it (RTS low)", c._ser.rts is False)
check("5 and says so", c.watchdog_fired and alerts
      and "maximum TX time" in alerts[-1], str(alerts))

# A normal over: PTT OFF in time cancels the guard.
alerts.clear(); c.watchdog_fired = False
c.tx(); time.sleep(0.1); c.rx(); time.sleep(0.5)
check("6 a normal PTT OFF in time: no release, no alert",
      not c.watchdog_fired and not alerts, str(alerts))

# Every new key restarts the clock (VARA keys many short overs).
for _ in range(4):
    c.tx(); time.sleep(0.15); c.rx()
time.sleep(0.4)
check("7 many short overs never trip it", not c.watchdog_fired)

# Close while keyed: unkeyed, guard cancelled.
c.tx(); c.close(); time.sleep(0.5)
check("8 close while keyed: no late watchdog", not c.watchdog_fired)

# DTR and RTS+DTR modes are covered too.
d = P.PTTController("COM4", "rts+dtr", max_tx_s=0.2)
d.open(); d.tx(); time.sleep(0.45)
check("9 RTS+DTR: both lines released", d._ser.rts is False and d._ser.dtr is False)
d.close()

# Port knocked out by stray RF while keyed: no exception, a loud alert.
alerts.clear()
e = P.PTTController("COM5", "rts", max_tx_s=5)
e._on_alert = alerts.append
e.open(); e.tx()
FakeSerial.wedged = True
try:
    e.rx()
    raised = False
except Exception:
    raised = True
FakeSerial.wedged = False
check("10 unkey on a dead port does not raise", not raised)
check("11 it alerts 'check the radio NOW'",
      alerts and "Check the radio NOW" in alerts[-1], str(alerts))
e.close()

# CAT keeps the same guard (shared class).
check("12 CAT and COM share one watchdog",
      P.FlrigPTT._watchdog_expired is P.PTTController._watchdog_expired)

# Long-transmission note: a log line, never a popup.
log2, alerts2 = [], []
f = P.PTTController("COM6", "rts", max_tx_s=5)
f._log = lambda d, s: log2.append(s)
f._on_alert = alerts2.append
f.long_tx_s, f.modem_name = 0.2, "VARA HF"
f.open()
f.tx(); time.sleep(0.05); f.rx()
check("13 a short over: no note", not any("long transmission" in s for s in log2))
f.tx(); time.sleep(0.35); f.rx()
notes = [s for s in log2 if "long transmission" in s]
check("14 a long over: one note in the log", len(notes) == 1, str(log2))
check("15 it names the modem and points at the manual",
      notes and "VARA HF" in notes[0] and "Chapter 6" in notes[0], str(notes))
check("16 the note is not a popup", not alerts2, str(alerts2))
f.close()

import transport as T
check("17 Mercury's note threshold sits above its 30 s rounds",
      T.VARA_MODEMS["mercury"]["long_tx_s"] > 30
      and T.VARA_MODEMS["mercury"]["long_tx_s"] < P.MAX_TX_S)
check("18 the others note at 20 s",
      all(T.VARA_MODEMS[k]["long_tx_s"] == 20
          for k in ("vara_hf", "vara_fm", "data2g", "vardefm")))

print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
