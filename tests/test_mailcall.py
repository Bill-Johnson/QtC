"""Mail-Call schedule rules (mailcall.py): slots, next fire, validate, status.

Offline, no Qt for the rules. The last part drives the real
MailCallScheduler (Qt, offscreen) with a fake clock, to check it still
fires once per slot, skips when busy, and never catches up a missed slot.
"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
from datetime import date, datetime

import mailcall as MC

failures = 0
def check(name, ok):
    global failures
    print(("PASS " if ok else "FAIL ") + name)
    failures += (not ok)

D = date(2026, 12, 12)
def hm(slots):
    return [(s.hour, s.minute) for s in slots]

# ── slots ──
check("once = 08:00", hm(MC.slots_for_day(D, {"schedule_mode": "once"})) == [(8, 0)])
check("twice is the default", hm(MC.slots_for_day(D, {})) == [(8, 0), (20, 0)])
check("thrice", hm(MC.slots_for_day(D, {"schedule_mode": "thrice"})) ==
      [(6, 0), (14, 0), (22, 0)])
check("every 2 h = 12 slots", len(MC.slots_for_day(
    D, {"schedule_mode": "every", "every_n_hours": 2})) == 12)
check("every 1 h floors to 2 h", len(MC.slots_for_day(
    D, {"schedule_mode": "every", "every_n_hours": 1})) == 12)
check("every 5 h", hm(MC.slots_for_day(
    D, {"schedule_mode": "every", "every_n_hours": 5})) ==
    [(0, 0), (5, 0), (10, 0), (15, 0), (20, 0)])
check("custom sorted, bad entries skipped", hm(MC.slots_for_day(
    D, {"schedule_mode": "custom",
        "custom_times": ["23:59", "bad", None, "07:05"]})) == [(7, 5), (23, 59)])
check("unknown mode = no slots",
      MC.slots_for_day(D, {"schedule_mode": "bogus"}) == [])

# ── next fire: always strictly after, never catches up ──
tw = {"schedule_mode": "twice"}
check("before 08:00 -> 08:00",
      MC.next_fire(tw, datetime(2026, 12, 12, 7, 59)) == datetime(2026, 12, 12, 8, 0))
check("exactly 08:00 -> 20:00 (strictly after)",
      MC.next_fire(tw, datetime(2026, 12, 12, 8, 0)) == datetime(2026, 12, 12, 20, 0))
check("after 20:00 -> tomorrow 08:00",
      MC.next_fire(tw, datetime(2026, 12, 12, 21, 0)) == datetime(2026, 12, 13, 8, 0))
check("year end rolls over",
      MC.next_fire(tw, datetime(2026, 12, 31, 22, 0)) == datetime(2027, 1, 1, 8, 0))
check("no slots -> None", MC.next_fire({"schedule_mode": "custom"},
                                       datetime(2026, 12, 12)) is None)

# ── find_entry / validate ──
BL = [{"callsign": "N0CALL-1", "transport": "telnet", "host": "192.168.1.50"},
      {"callsign": "N0CALL-1", "transport": "vara_hf", "host": ""}]
def cfg(enabled=True, key=None, acc=0):
    return {"bbs_list": BL, "mail_call": {
        "enabled": enabled, "bbs_key": key or {},
        "responsibility_accepted_rf_version": acc}}
TEL = {"callsign": "N0CALL-1", "transport": "telnet", "host": "192.168.1.50"}
HF  = {"callsign": "N0CALL-1", "transport": "vara_hf", "host": ""}
check("disabled", MC.validate(cfg(False, TEL)) == (None, "Mail-Call: disabled"))
check("no key -> BBS gone", MC.validate(cfg(True, {}))[1] ==
      "Mail-Call: chosen BBS no longer in BBS List")
check("host must match", MC.find_entry(cfg(True, dict(TEL, host="x"))) is None)
check("Telnet needs no RF acceptance", MC.validate(cfg(True, TEL)) == (BL[0], ""))
check("RF without acceptance blocked", MC.validate(cfg(True, HF))[1] ==
      "Mail-Call: RF responsibility not accepted")
check("RF with current acceptance ok",
      MC.validate(cfg(True, HF, MC.RESPONSIBILITY_VERSION)) == (BL[1], ""))

# ── status text ──
check("status local", MC.status_text(datetime(2026, 12, 12, 20, 0),
      datetime(2026, 12, 12, 16, 55), {}) ==
      "Next Mail-Call: 20:00 Local  (in 3h 05m)")
check("status UTC, past slot clamps to 0", MC.status_text(
      datetime(2026, 12, 12, 8, 0), datetime(2026, 12, 12, 9, 0),
      {"time_zone": "utc"}) == "Next Mail-Call: 08:00 UTC  (in 0h 00m)")

# ── the Qt scheduler still behaves (fake clock, offscreen) ──
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sandbox = tempfile.mkdtemp(prefix="qtc-mailcall-")
os.environ["XDG_DATA_HOME"] = sandbox
os.environ["APPDATA"] = sandbox
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import main_window as M

check("Settings points at the same version",
      M.SettingsDialog.MAILCALL_RESPONSIBILITY_VERSION == MC.RESPONSIBILITY_VERSION)

conf = cfg(True, TEL)
conf["mail_call"]["schedule_mode"] = "twice"
busy = [False]
s = M.MailCallScheduler(lambda: conf, lambda: busy[0])
clock = [datetime(2026, 12, 12, 9, 0)]       # launched after the 08:00 slot
s._now = lambda: clock[0]
fired, skipped, status = [], [], []
s.sig_fire.connect(lambda e: fired.append(e))
s.sig_skipped.connect(lambda r: skipped.append(r))
s.sig_status.connect(lambda t: status.append(t))
s.start(); s.stop()                          # drive _tick by hand
check("missed 08:00 is not caught up", s._next_fire == datetime(2026, 12, 12, 20, 0)
      and fired == [])
check("status shows next slot", status[-1].startswith("Next Mail-Call: 20:00 Local"))
clock[0] = datetime(2026, 12, 12, 20, 0, 10); s._tick()
check("fires once at 20:00", fired == [BL[0]])
s._tick()
check("no double fire", len(fired) == 1 and
      s._next_fire == datetime(2026, 12, 13, 8, 0))
busy[0] = True
clock[0] = datetime(2026, 12, 13, 8, 0, 5); s._tick()
check("busy -> skipped, not fired", len(fired) == 1 and skipped)
conf["mail_call"]["enabled"] = False; s._tick()
check("disabled shows in status", status[-1] == "Mail-Call: disabled"
      and s._next_fire is None)

sys.exit(1 if failures else 0)
