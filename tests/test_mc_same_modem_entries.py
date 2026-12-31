"""Mail-Call uses the entry the user picked, not the first look-alike.

Two BBS List entries for the Home BBS on the same modem (80 m and 40 m)
had the same saved key, so the Connection list showed them alike and
Mail-Call always used the first (found 2026-12-23). Real SettingsDialog,
scheduler and connect step; throwaway folder, nothing on the air.
"""
import os, sys, json, copy, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-mc-same-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
os.makedirs(os.path.join(sandbox, "qtc"))


def hf(name, freq, bw):
    return {"name": name, "callsign": "N0BBS-1", "transport": "vara_hf",
            "freq": freq, "bw": bw, "host": "", "vara_host": "127.0.0.1",
            "vara_cmd_port": 8300, "page_limit": 20}


E80, E40 = hf("Home 80m", "3.587", "500"), hf("Home 40m", "7.101", "2300")
OTHER = dict(hf("Other", "7.1", "500"), callsign="N9BBS-1")
OLD_KEY = {"callsign": "N0BBS-1", "transport": "vara_hf", "host": ""}
CFG = {
    "user": {"callsign": "N0CALL", "name": "Pat", "home_bbs": "N0BBS"},
    "app": {"page_limit": 20}, "ptt": {}, "bulletins": {},
    "visited_bbs": {"N0CALL@N0BBS-1": True},
    "bbs_list": [OTHER, E80, E40],
    "mail_call": {"enabled": True, "time_zone": "local",
                  "schedule_mode": "twice", "every_n_hours": 4,
                  "custom_times": [], "bbs_key": OLD_KEY,
                  "responsibility_accepted_rf_version": 99},
}
json.dump(CFG, open(os.path.join(sandbox, "qtc", "config.json"), "w"))

import main_window as M
import transport as T
from PyQt6.QtWidgets import QApplication, QMessageBox
app = QApplication([])
T.VaraControl.open = lambda self, gen=None: False
for n in ("information", "warning"):
    setattr(QMessageBox, n, staticmethod(lambda *a, **k: None))
fails = 0


def check(name, ok):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name)


find, key = T.find_bbs_entry, T.bbs_entry_key
L = CFG["bbs_list"]
check("each entry finds itself", [find(L, key(e)) for e in L] == [0, 1, 2])
check("a key from an older QtC finds the first match", find(L, OLD_KEY) == 1)
check("no key / unknown BBS: nothing", find(L, {}) == find(L, None)
      == find(L, dict(OLD_KEY, callsign="N7ZZZ")) == -1)
check("renamed entry is still found",
      find([OTHER, E80, dict(E40, name="New name")], key(E40)) == 2)
check("entry with a new frequency is still found",
      find([OTHER, E80, dict(E40, freq="7.103")], key(E40)) == 2)
check("list reordered: still the picked one", find([E40, OTHER, E80], key(E40)) == 0)

CFG["mail_call"]["responsibility_accepted_rf_version"] = (
    M.SettingsDialog.MAILCALL_RESPONSIBILITY_VERSION)
json.dump(CFG, open(os.path.join(sandbox, "qtc", "config.json"), "w"))
w = M.MainWindow()
w._vara_link_soon = lambda: None
dlg = M.SettingsDialog(copy.deepcopy(w.config), w)
combo = dlg.combo_mc_connection
labels = [combo.itemText(i) for i in range(combo.count())]
check("both are listed, with name and frequency",
      len(labels) == 2 and "Home 80m — 3.587 MHz" in labels[0]
      and "Home 40m — 7.101 MHz" in labels[1])
combo.setCurrentIndex(1)
dlg._mc_refresh_availability()
check("refreshing the tab keeps the pick", combo.currentIndex() == 1)
dlg._on_accept()
saved = json.loads(json.dumps(dlg._cfg["mail_call"]))   # as on disk
check("OK saves the picked entry", saved["bbs_key"].get("name") == "Home 40m")

w.config["mail_call"] = saved
entry, err = w._mc_scheduler._validate()
check("the scheduler finds the picked entry",
      entry is not None and entry["name"] == "Home 40m")
dlg2 = M.SettingsDialog(copy.deepcopy(w.config), w)
check("reopening Settings shows the picked entry",
      dlg2.combo_mc_connection.currentData()["name"] == "Home 40m")

fired = []
w._on_connect = lambda: fired.append(w._get_active_bbs_entry())
w._mc_do_connect(entry)
check("a run calls with the picked entry (name and bandwidth)",
      [(e["name"], e["bw"]) for e in fired] == [("Home 40m", "2300")])
print("FAILED" if fails else "ALL PASS", fails, flush=True)
os._exit(1 if fails else 0)
