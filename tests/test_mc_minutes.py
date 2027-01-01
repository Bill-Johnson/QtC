"""Mail-Call minutes apart (2026-12-31): only for the user's own BBS over
Telnet, everything else keeps the 2-hour minimum. Real Settings window,
scheduler and failure path; throwaway folder, nothing on the air."""
import os, sys, copy, tempfile, types
from datetime import datetime
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sandbox = tempfile.mkdtemp(prefix="qtc-mcmin-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main_window as M
import mailcall as MC
from PyQt6.QtWidgets import QApplication, QMessageBox
app = QApplication([])
app.setStyle("Fusion")
assert str(M._APP_DIR).startswith(sandbox)
for n in ("information", "warning"):
    setattr(QMessageBox, n, staticmethod(lambda *a, **k: None))
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


TEL = {"name": "Mine", "callsign": "N0CALL-1", "transport": "telnet",
       "host": "192.168.1.50", "telnet_port": 8010}
FM = {"name": "Mine FM", "callsign": "N0CALL-1", "transport": "vara_fm",
      "freq": "145.05", "bw": "NARROW", "host": ""}
CLUB = dict(TEL, name="Club", callsign="N0BBS-1")


def conf(entry, call="N0CALL", home="N0CALL.ST.USA.NOAM", **mc):
    return {"user": {"callsign": call, "name": "Bob", "home_bbs": home},
            "app": {}, "bulletins": {}, "ptt": {},
            "visited_bbs": {"N0CALL@N0CALL-1": True, "N0CALL@N0BBS-1": True},
            "bbs_list": copy.deepcopy([TEL, FM, CLUB]),
            "mail_call": dict({"enabled": True, "schedule_mode": "minutes",
                               "every_n_minutes": 10, "every_n_hours": 4,
                               "bbs_key": MC.entry_key(entry),
                               "responsibility_accepted_rf_version": 1}, **mc)}


# ── Rules ──
check("own BBS over Telnet, SSID ignored", MC.own_bbs("n0call-7", TEL))
check("not over radio, not someone else's, not without a call",
      not MC.own_bbs("N0CALL", FM) and not MC.own_bbs("N0CALL", CLUB)
      and not MC.own_bbs("", TEL) and not MC.own_bbs("N0CALL", None))
day = datetime(2026, 12, 31).date()
slots = lambda n: MC.slots_for_day(day, {"schedule_mode": "minutes",
                                         "every_n_minutes": n})
check("every 10 minutes = 144 a day", len(slots(10)) == 144
      and slots(10)[1] == datetime(2026, 12, 31, 0, 10))
check("an odd or tiny value becomes 60",
      len(slots(1)) == len(slots(0)) == len(slots("x")) == len(slots(None)) == 24)
check("every hour setting still floors at 2 hours", len(MC.slots_for_day(
    day, {"schedule_mode": "every", "every_n_hours": 1})) == 12)
check("allowed: runs", MC.validate(conf(TEL))[1] == "")
for e, c in ((FM, "N0CALL"), (CLUB, "N0CALL"), (TEL, "N0XYZ")):
    got = MC.validate(conf(e, call=c))
    check(f"{e['name']} as {c}: never runs", got[0] is None
          and "only for your own BBS" in got[1], got)
cfg = conf(TEL)
old = copy.deepcopy(cfg["bbs_list"])
cfg["bbs_list"][0] = dict(FM, freq="146.5")
why = MC.follow_list_edit(cfg, old, [0, 1, 2])
check("entry edited to radio: turned off, with the reason",
      "own BBS over Telnet" in why and cfg["mail_call"]["enabled"] is False, why)

# ── Settings ──
def tab(cfg):
    d = M.SettingsDialog(cfg)
    d.show()
    d._tabs.setCurrentWidget(d._tab_mailcall)
    app.processEvents()
    return d


pick = lambda d, name: d.combo_mc_connection.setCurrentIndex(next(
    i for i in range(d.combo_mc_connection.count())
    if d.combo_mc_connection.itemData(i)["name"] == name))
d = tab(conf(TEL))
check("own BBS: offered, and the saved choice shows",
      d._mc_minutes_wrap.isVisible() and d.rb_mc_minutes.isChecked()
      and d.combo_mc_minutes.currentData() == 10)
if len(sys.argv) > 1:
    d.resize(900, 880); app.processEvents(); d.grab().save(sys.argv[1])
d.combo_mc_minutes.setCurrentIndex(1)
d._on_accept()
mc = d._cfg["mail_call"]
check("saved", (mc["schedule_mode"], mc["every_n_minutes"], mc["enabled"])
      == ("minutes", 15, True), mc)
d = tab(conf(TEL))
pick(d, "Mine FM")
app.processEvents()
check("switched to radio: gone, back to every 2 hours",
      not d._mc_minutes_wrap.isVisible() and d.rb_mc_every.isChecked()
      and d.spin_mc_every.value() == 2)
d._on_accept()
check("and saved that way", d._cfg["mail_call"]["schedule_mode"] == "every")
d = tab(conf(CLUB, home="N0BBS.ST.USA.NOAM", schedule_mode="twice"))
check("someone else's BBS: not offered", not d._mc_minutes_wrap.isVisible())
d = tab(conf(TEL))
d.e_callsign.setText("N0XYZ")
d._on_accept()
check("My Station call changed, then OK: not saved as minutes",
      d._cfg["mail_call"]["schedule_mode"] == "every", d._cfg["mail_call"])

# ── Sleep ──
cfg = conf(TEL)
s = M.MailCallScheduler(lambda: cfg, lambda: False)
clock, fired = [datetime(2026, 12, 31, 1, 5)], []
s._now = lambda: clock[0]
s.sig_fire.connect(lambda e: fired.append(clock[0]))
s.start(); s.stop()
clock[0] = datetime(2026, 12, 31, 1, 10, 5); s._tick(); s._tick()
check("fires once at 01:10", len(fired) == 1
      and s._next_fire == datetime(2026, 12, 31, 1, 20))
clock[0] = datetime(2026, 12, 31, 9, 3); s._tick(); s._tick(); s._tick()
check("8 hours asleep: one check, then the next slot", len(fired) == 2
      and s._next_fire == datetime(2026, 12, 31, 9, 10), (fired, s._next_fire))

# ── BBS down ──
w = M.MainWindow()
w._mc_scheduler.stop()
w.config.update(conf(TEL))
retried = []
w._mc_schedule_retry = lambda e: retried.append(e)


def fail_connect():
    w._mc_active_entry, w._mc_tries_used = TEL, 1
    w._mc_slot_deadline = None
    w._mc_handle_connect_failure("refused")


fail_connect()
check("connect failed: waits for the next check", not retried
      and w._mc_active_entry is None)
w.config["mail_call"]["schedule_mode"] = "every"
fail_connect()
check("hours apart: still retries as before", len(retried) == 1)
w.worker = types.SimpleNamespace(bbs_entry=TEL, session=None)


def drop():
    w._mc_drop_noted = False       # a new connect clears this
    w._mc_notify_link_drop("lost")
    return len(w.db.get_notifications())


w.config["mail_call"]["schedule_mode"] = "minutes"
check("link keeps dropping: one notice", [drop(), drop(), drop()] == [1, 1, 1])
w.worker.session, w._mc_session_owned = object(), True
w._on_disconnect = lambda: None
w._auto_disconnect_if_done()       # a check that got through
check("dropped again after a good one: a new notice", drop() == 2)
w.config["mail_call"]["schedule_mode"] = "every"
check("hours apart: every drop is noted, as before", drop() == 3)
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
