"""Which connection Bulletins > Refresh now uses (Bill, 2026-12-31).

Toolbar if it's on the Home BBS, then the Mail-Call Connection the user
chose (Mail-Call may be off), then the only entry, else ask. It took the
first entry in the list, which nobody can reorder. Real MainWindow and
Settings window; _on_connect is recorded, never run.
"""
import copy, json, os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-refresh-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
os.makedirs(os.path.join(sandbox, "qtc"))


def hf(name, call, freq):
    return {"name": name, "callsign": call, "transport": "vara_hf",
            "freq": freq, "bw": "500", "host": "", "vara_host": "127.0.0.1",
            "vara_cmd_port": 8300}


OTHER = hf("Other", "N0XYZ-1", "7.1")
H80, H40 = hf("Home 80", "N0BBS-1", "3.587"), hf("Home 40", "N0BBS-1", "7.101")
TEL = {"name": "Home net", "callsign": "N0BBS-1", "transport": "telnet",
       "host": "192.168.1.50", "telnet_port": 8010}
LIST = [OTHER, H80, H40, TEL]
json.dump({"user": {"callsign": "N0CALL", "name": "Pat",
                    "home_bbs": "N0BBS.ST.USA.NOAM"},
           "app": {}, "ptt": {}, "bulletins": {}, "bbs_list": LIST,
           "visited_bbs": {"N0CALL@N0BBS-1": True}},
          open(os.path.join(sandbox, "qtc", "config.json"), "w"))

import main_window as M
import mailcall as MC
app = M.QApplication([])
app.setStyle("Fusion")
assert str(M._APP_DIR).startswith(sandbox)
for n in ("information", "warning", "critical"):
    setattr(M.QMessageBox, n, staticmethod(lambda *a, **k: None))
w = M.MainWindow()
w._mc_scheduler.stop()
BASE = copy.deepcopy(w.config)
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


asked, answer, called = [], [None], []


def get_item(parent, title, text, labels, *a):
    asked.append(labels)
    if answer[0] is None:
        return "", False
    return labels[answer[0]], True


M.QInputDialog.getItem = staticmethod(get_item)
w._on_connect = lambda: called.append(w._get_active_bbs_entry()["name"])


def refresh(toolbar, entries=LIST, **mc):
    """(entry called, labels asked about, failures)"""
    w.config = copy.deepcopy(BASE)
    w.config["bbs_list"] = copy.deepcopy(entries)
    w.config["mail_call"] = mc
    w._reload_bbs_combo()
    w.bbs_combo.setCurrentIndex(entries.index(toolbar))
    w._on_combo_changed(w.bbs_combo.currentIndex())
    asked.clear(); called.clear()
    failed = []
    w.bull_refresh_categories(lambda *a: None, lambda *a: None, failed.append)
    return called[:], asked[:], failed


key = MC.entry_key
got = refresh(H40, enabled=True, bbs_key=key(TEL))
check("1. toolbar on the Home BBS: that one", got[:2] == (["Home 40"], []), got)
got = refresh(OTHER, enabled=True, bbs_key=key(TEL))
check("2. else the Mail-Call Connection", got[:2] == (["Home net"], []), got)
got = refresh(OTHER, enabled=False, bbs_key=key(TEL))
check("2. also with Mail-Call off", got[:2] == (["Home net"], []), got)
got = refresh(OTHER, enabled=False, bbs_key=key(H80), bbs_chosen=True)
check("2. also when they picked the first one", got[:2] == (["Home 80"], []), got)
got = refresh(OTHER, entries=[OTHER, H80])
check("3. only one way there: no question", got[:2] == (["Home 80"], []), got)

answer[0] = 2
got = refresh(OTHER)
check("3. several, none chosen: asks, uses the answer",
      got[0] == ["Home net"] and len(got[1]) == 1 and len(got[1][0]) == 3, got)
check("   two bands on one modem can be told apart",
      len(set(got[1][0])) == 3 and "3.587 MHz" in got[1][0][0], got[1])
got = refresh(OTHER, enabled=False, bbs_key=key(H80))
check("3. a key Settings saved by itself is not a choice: asks", len(got[1]) == 1, got)
answer[0] = None
got = refresh(OTHER)
check("   Cancel: nothing called, no error box", got[0] == [] and got[2] == [None], got)
check("   and the toolbar didn't move", w.bbs_combo.currentData()["name"] == "Other")
got = refresh(OTHER, entries=[OTHER], enabled=True, bbs_key=key(TEL))
check("Home BBS not in the list: says so", not got[0]
      and "isn't in the BBS List" in got[2][0], got)
got = refresh(OTHER, entries=[OTHER, H80, H40], enabled=True, bbs_key=key(TEL))
check("the chosen entry was deleted: asks", len(got[1]) == 1, got)


def busy(*a):
    w.btn_connect.setEnabled(False)
    return a[3][0], True


M.QInputDialog.getItem = staticmethod(busy)
got = refresh(OTHER)
w.btn_connect.setEnabled(True)
check("Mail-Call started while the question was up: doesn't connect",
      got[0] == [] and "another session" in got[2][0], got)


# ── What Settings saves ──
def ok(mc, act=lambda d: None):
    cfg = copy.deepcopy(BASE)
    cfg["mail_call"] = mc
    d = M.SettingsDialog(cfg)
    act(d)
    d._on_accept()
    return d._cfg


def pick(i):
    def act(d):
        d.combo_mc_connection.setCurrentIndex(i)
        d.combo_mc_connection.activated.emit(i)     # what a click sends
    return act


name = lambda cfg: (MC.chosen_home_entry(cfg) or {}).get("name")
cfg = ok({})
check("Settings OK without touching Mail-Call: nothing chosen",
      name(cfg) is None and cfg["mail_call"]["bbs_key"], cfg["mail_call"])
cfg = ok(cfg["mail_call"])
check("...and not after a second OK", name(cfg) is None)
cfg = ok({}, pick(0))
check("the first one picked, Mail-Call off: chosen", name(cfg) == "Home 80")
check("...and kept by later OKs", name(ok(cfg["mail_call"])) == "Home 80")
check("another one picked: chosen", name(ok({}, pick(2))) == "Home net")
look = lambda d: d._tabs.setCurrentWidget(d._tab_mailcall)
cfg = ok({"enabled": False, "bbs_key": key(H80), "bbs_chosen": False}, look)
check("Mail-Call tab opened, then OK: what it shows is chosen",
      name(cfg) == "Home 80" and not cfg["mail_call"]["enabled"], cfg["mail_call"])
got = refresh(OTHER, **cfg["mail_call"])
check("...and Refresh now uses it without asking", got[:2] == (["Home 80"], []), got)
check("only the other tabs opened: not chosen", name(ok({}, lambda d: [
    d._tabs.setCurrentIndex(i) for i in range(d._tabs.count())
    if d._tabs.widget(i) is not d._tab_mailcall])) is None)
cfg = ok({"enabled": True, "bbs_key": key(H80),
          "responsibility_accepted_rf_version": MC.RESPONSIBILITY_VERSION})
check("Mail-Call on: its connection counts", cfg["mail_call"]["enabled"] is True
      and name(cfg) == "Home 80", cfg["mail_call"])


# ── Picked, then Refresh now in the same window, before OK ──
def in_window(i, toolbar=OTHER, **mc):
    refresh(toolbar, **mc)          # sets up config and toolbar
    w._lc_refresh = None
    asked.clear(); called.clear()
    d = M.SettingsDialog(w.config, parent=w)
    if i is not None:
        pick(i)(d)
    d._bull_fetch_categories()
    return called[:], asked[:]


M.QInputDialog.getItem = staticmethod(get_item)
answer[0] = None
first = {"enabled": False, "bbs_key": key(H80), "bbs_chosen": False}
got = in_window(None, **first)
check("same window, nothing picked: asks", got[0] == [] and len(got[1]) == 1, got)
got = in_window(0, **first)
check("same window, showing entry picked again: used, no question",
      got == (["Home 80"], []), got)
got = in_window(2, enabled=True, bbs_key=key(H80))
check("same window, a new pick beats the saved one",
      got == (["Home net"], []), got)
got = in_window(2, toolbar=H40, **first)
check("same window: the toolbar's Home entry still comes first",
      got == (["Home 40"], []), got)
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
