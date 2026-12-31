"""Settings > OK keeps the BBS the toolbar was on.

Bill, 2026-12-24: every OK rebuilt the toolbar's BBS list and left it on
the first entry, so the next Connect could call the wrong BBS. Real
MainWindow; SettingsDialog is a stand-in that returns an edited config.
"""
import copy, json, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-settings-toolbar-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
os.makedirs(os.path.join(sandbox, "qtc"))


def telnet(name, call, host):
    return {"name": name, "callsign": call, "transport": "telnet",
            "host": host, "telnet_port": 8010}


def packet(name, call, freq=""):
    return {"name": name, "callsign": call, "transport": "direwolf",
            "freq": freq, "host": "127.0.0.1", "agw_port": 8000,
            "agw_radio_port": 0}


A  = telnet("First", "N0BBS-1", "a.example")
B  = packet("Second", "N0BBS-2")
C  = packet("Third 80", "N0BBS-3", "3.596")
C2 = packet("Third 40", "N0BBS-3", "7.103")
LIST = [A, B, C, C2]
json.dump({"user": {"callsign": "N0CALL", "home_bbs": ""}, "app": {},
           "ptt": {}, "bulletins": {}, "bbs_list": LIST},
          open(os.path.join(sandbox, "qtc", "config.json"), "w"))

import main_window as M
app = M.QApplication([])
M.QMessageBox.information = staticmethod(lambda *a, **k: None)
w = M.MainWindow()
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


def settings_ok(new_list, on, accept=True):
    """Toolbar on `on`, then Settings saved with `new_list`."""
    w.config["bbs_list"] = copy.deepcopy(LIST)
    w._reload_bbs_combo()
    w.bbs_combo.setCurrentIndex(LIST.index(on))
    w._on_combo_changed(LIST.index(on))

    class Dlg:
        def __init__(self, cfg, parent=None):
            self.cfg = cfg
        def exec(self):
            # The worst case: the dialog edits the live config in place
            self.cfg["bbs_list"] = copy.deepcopy(new_list)
            return (M.QDialog.DialogCode.Accepted if accept
                    else M.QDialog.DialogCode.Rejected)
        def get_config(self):
            return self.cfg
    M.SettingsDialog = Dlg
    w._on_settings()
    return (w.bbs_combo.currentData() or {}).get("name")


def fields():
    if w.tb_stack.currentIndex() == 1:
        return w.telnet_call_edit.text()
    return w.call_edit.text()


for e in LIST:
    got = settings_ok(LIST, e)
    check(f"nothing changed: stays on {e['name']}",
          got == e["name"] and fields() == e["callsign"], (got, fields()))

got = settings_ok([C2, C, B, A], C)
check("list reordered: follows the entry", got == "Third 80", got)
got = settings_ok([B, C, C2], C)
check("another entry removed: follows the entry", got == "Third 80", got)
got = settings_ok([packet("New", "N0BBS-9")] + LIST, C2)
check("entry added above: follows the entry", got == "Third 40", got)

got = settings_ok([A, dict(B, callsign="N7NEW"), C, C2], B)
check("its callsign was edited: still on it, new callsign shown",
      got == "Second" and fields() == "N7NEW", (got, fields()))
got = settings_ok([A, telnet("Second", "N0BBS-2", "b.example"), C, C2], B)
check("changed to another connection type: still on it",
      got == "Second" and w.tb_stack.currentIndex() == 1, got)
got = settings_ok([A, B, dict(C, freq="3.580"), C2], C)
check("its frequency was edited: not its look-alike", got == "Third 80", got)

got = settings_ok([A, C, C2], B)
check("its entry was removed: first entry, fields match",
      got == "First" and fields() == "N0BBS-1", (got, fields()))
got = settings_ok([], B)
check("list emptied: no crash", got is None, got)

print("\nALL PASS" if not fails else f"\n{fails} FAILED")
sys.stdout.flush()
os._exit(1 if fails else 0)
