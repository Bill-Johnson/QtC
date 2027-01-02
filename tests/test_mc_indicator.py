"""Mail-Call countdown: small in the status bar (default) or large in the
toolbar, picked on the Mail-Call tab (2027-01-01). Real MainWindow and
SettingsDialog, throwaway folder, nothing connects."""
import copy, json, os, sys, tempfile
from datetime import datetime, timedelta
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-mcind-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
os.makedirs(os.path.join(sandbox, "qtc"))
import mailcall
T = {"name": "Club", "callsign": "N0CALL-1", "transport": "telnet",
     "host": "127.0.0.1", "telnet_port": 9}
CFG = {"user": {"callsign": "N0CALL", "home_bbs": "N0CALL"}, "app": {},
       "ptt": {}, "bulletins": {}, "bbs_list": [T],
       "mail_call": {"enabled": True, "schedule_mode": "twice",
                     "bbs_key": mailcall.entry_key(T)}}
json.dump(CFG, open(os.path.join(sandbox, "qtc", "config.json"), "w"))
import main_window as M
from PyQt6.QtCore import QPoint
app = M.QApplication([])
app.setStyle("Fusion")
assert str(M._APP_DIR).startswith(sandbox)
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


# ── The rules ──
at = datetime(2027, 1, 1, 12, 0)


def parts(secs=7200, cfg=None, **k):
    return mailcall.large_parts(cfg or CFG, at + timedelta(seconds=secs), at, **k)


def mc(**k):
    c = copy.deepcopy(CFG)
    c["mail_call"].update(k)
    return c


check("no setting, or a wrong one: small",
      mailcall.indicator(CFG) == mailcall.indicator({})
      == mailcall.indicator(mc(indicator="huge")) == "small")
check("hours to go", parts(7500) == ("ok", "Next Mail-Call", "14:05 · in 2h 05m"), parts(7500))
check("UTC says so", "14:00 UTC" in parts(cfg=mc(time_zone="utc"))[2])
check("5 minutes is green, less is amber",
      parts(300)[0] == "ok" and parts(299)[0] == "soon")
check("the last minute", parts(30)[2].endswith("in under 1 min"), parts(30))
check("minutes apart: never amber",
      parts(30, mc(schedule_mode="minutes", every_n_minutes=10))[0] == "ok")
check("running", parts(running="N0CALL-1") == ("run", "Mail-Call", "Checking N0CALL-1…"))
check("between tries", parts(retry=(2, 5, 161)) ==
      ("retry", "Mail-Call: 2 of 5 tries used", "again in 2:41"))
check("off: nothing", parts(cfg=mc(enabled=False)) is None)
for c in (mc(bbs_key=None), dict(mc(), bbs_list=[dict(T, transport="vara_hf")]),
          dict(mc(schedule_mode="minutes"), user={"callsign": "N0XYZ"})):
    if c["bbs_list"][0]["transport"] == "vara_hf":
        c["mail_call"]["bbs_key"] = mailcall.entry_key(c["bbs_list"][0])
    p = parts(cfg=c)
    check(f"can't run, with a short reason: {p[2]}",
          p[0] == "bad" and p[2] != "See Settings", mailcall.validate(c))

# ── The window ──
w = M.MainWindow()
w._mc_scheduler._timer.stop()
w.show()


def spin():
    for _ in range(8):
        app.processEvents()


def showing():
    spin()
    return w._mc_status_label.isVisible(), w._mc_block.isVisible()


check("start: the small one only, and no timer for the other",
      showing() == (True, False) and not w._mc_block_timer.isActive(), showing())
boxes = []
M.QMessageBox.information = staticmethod(lambda *a, **k: boxes.append(a[1]))
warned = []
w._modem_not_running = lambda e: warned.append(e)


def settings(pick):
    """Settings, pick in the Mail-Call tab, OK."""
    def run(dlg):
        c = dlg.combo_mc_indicator
        before = c.currentData()
        c.setCurrentIndex(c.findData(pick))
        dlg._on_accept()
        settings.before = before
        return M.QDialog.DialogCode.Accepted
    M.SettingsDialog.exec = run
    w._on_settings()


settings("large")
check("Settings opened on small", settings.before == "small")
check("large: in the toolbar only, at once", showing() == (False, True), showing())
check("saved", json.load(open(M._config._CONFIG_PATH))["mail_call"]["indicator"] == "large")
warned.clear()
settings("small")
check("back to small at once", settings.before == "large" and showing() == (True, False), showing())
check("only the look changed: the modem isn't checked", warned == [])
settings("large")
w._on_combo_changed(0)

w._mc_session_owned, w._mc_active_entry = True, T
w._mc_update_block()
check("a run is going on", w._mc_block.parts[0] == "run")
w._mc_session_owned, w._mc_active_entry = False, None
w._mc_update_block()
check("run over: the countdown is back", w._mc_block.parts[0] in ("ok", "soon"))
w._mc_tries_used, w._mc_active_entry = 1, T
w._mc_schedule_retry(T)
check("waiting to try again, still only the large one",
      w._mc_block.parts[0] == "retry" and showing() == (False, True), w._mc_block.parts)
w._mc_end_retry()
check("retry over", w._mc_block.parts[0] in ("ok", "soon"), w._mc_block.parts)

settings("small")
w._mc_tries_used, w._mc_active_entry = 1, T
w._mc_schedule_retry(T)
check("small: the retry line", "retry 1/5" in w._mc_status_label.text())
w._mc_end_retry()
check("small: the retry line goes at once",
      w._mc_status_label.text().startswith("Next Mail-Call"), w._mc_status_label.text())
settings("large")

# Everything in the row still shows at the smallest window, in every state
w._set_status("Connected to N0CALL-1 and a lot more text " * 4, connected=True)
w._mc_block_timer.stop()
for dark in (False, True):
    if dark:                # as at start: dark first, then the window
        w.hide()
        M._apply_dark_palette(app)
        w = M.MainWindow()
        w._mc_scheduler._timer.stop()
        w._mc_block_timer.stop()
        w.show()
        w._mc_block_action.setVisible(True)
        w._set_status("Connected to N0CALL-1 and a lot more text " * 4, connected=True)
    for p in (parts(7500), parts(30, mc(time_zone="utc")), parts(running="KD0LONG-10"),
              parts(retry=(2, 5, 161)), parts(cfg=mc(bbs_key=None))):
        w._mc_block.show_parts(p)
        w.resize(w.minimumWidth(), w.minimumHeight())
        spin()
        v = w.view_combo
        right = v.mapTo(w, QPoint(v.width(), 0)).x()
        check(f"920 px, {'dark' if dark else 'light'}, {p[0]}: nothing pushed out",
              w.width() == 920 and v.isVisible() and right <= 920
              and w._mc_block.isVisible() and w.conn_label.width() > 150,
              (w.width(), right, w.conn_label.width()))
        want = (w._mc_block.DARK if dark else w._mc_block.LIGHT)[p[0]][0]
        check(f"  and the {'dark' if dark else 'light'} color",
              want in w._mc_block.styleSheet())
        if len(sys.argv) > 1:
            w.grab().save(f"{sys.argv[1]}{'dark' if dark else 'light'}-{p[0]}.png")

w.config["mail_call"]["enabled"] = False
w._mc_scheduler.refresh()
check("large and Mail-Call off: nothing anywhere", showing() == (False, False), showing())
w.config["mail_call"]["indicator"] = "small"
w._mc_update_status(w._mc_status_label.text())
check("small and off: says disabled, as always",
      showing() == (True, False) and w._mc_status_label.text() == "Mail-Call: disabled")
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
