"""The toolbar changes only when the user changes it (2026-12-31).

A missed connect, Settings > OK, the BBS List window and Bulletins >
Refresh now must all leave it as it was, hand edits included. Real
MainWindow, dialogs and workers; every address is a closed port on
localhost, so each connect misses at once.
"""
import copy, json, os, socket, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-toolbar-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
os.makedirs(os.path.join(sandbox, "qtc"))
closed = socket.socket()
closed.bind(("127.0.0.1", 0))           # bound, not listening
PORT = closed.getsockname()[1]


def vara(call, transport, bw):
    return {"name": call, "callsign": call, "transport": transport,
            "freq": "", "bw": bw, "host": "", "vara_host": "127.0.0.1",
            "vara_cmd_port": PORT}


def telnet(call):
    return {"name": call, "callsign": call, "transport": "telnet",
            "host": "127.0.0.1", "telnet_port": PORT,
            "telnet_user": "user", "password": "pw"}


LIST = [telnet("N0HOM-1"), vara("N0BBS-2", "vara_hf", "500"),
        telnet("N0BBS-3"),
        {"name": "P", "callsign": "N0BBS-4", "transport": "direwolf",
         "host": "127.0.0.1", "agw_port": PORT, "agw_radio_port": 0}]
json.dump({"user": {"callsign": "N0CALL", "name": "Pat", "home_bbs": "N0HOM"},
           "app": {}, "ptt": {}, "bulletins": {}, "bbs_list": LIST},
          open(os.path.join(sandbox, "qtc", "config.json"), "w"))

import main_window as M
app = M.QApplication([])
assert str(M._APP_DIR).startswith(sandbox)
popups = []
for n in ("information", "warning", "critical"):
    setattr(M.QMessageBox, n,
            staticmethod(lambda *a, **k: popups.append(str(a[2]))))
w = M.MainWindow()
w._mc_scheduler.stop()
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


def spin(secs, until=lambda: False):
    end = time.time() + secs
    while time.time() < end and not until():
        app.processEvents()
        time.sleep(0.01)


def save(cls, run, edit=lambda d: None):
    """Open a dialog the real way, change something, press OK."""
    real = cls.exec
    cls.exec = lambda self: (edit(self), self._on_accept(),
                             M.QDialog.DialogCode.Accepted)[2]
    run()
    cls.exec = real
    popups.clear()


settings = lambda edit=lambda d: None: save(M.SettingsDialog, w._on_settings, edit)
bbs_list = lambda edit=lambda d: None: save(M.BBSListDialog, w._on_bbs_list, edit)

for i in (1, 2, 3):
    w.bbs_combo.setCurrentIndex(i)
    was = w._toolbar_state()
    popups.clear()
    w._on_connect()
    spin(15, lambda: popups and w.btn_connect.isEnabled())
    check(f"missed {LIST[i]['transport']} connect: toolbar stays",
          popups and w._toolbar_state() == was, (popups, w._toolbar_state()))


def by_hand():
    w.bbs_combo.setCurrentIndex(0)
    w.bbs_combo.setCurrentIndex(1)
    w.call_edit.setText("N0NEW-3")
    w.bw_combo.setCurrentText("2300")
    return w._toolbar_state()


for name, dialog in (("Settings", settings), ("BBS List", bbs_list)):
    was = by_hand()
    dialog()
    check(f"{name} OK: call and bandwidth changed by hand stay",
          w._toolbar_state() == was, w._toolbar_state())
    was = by_hand()
    w.mode_combo.setCurrentText("VARA FM")
    was = w._toolbar_state()
    dialog()
    check(f"{name} OK: mode changed by hand stays",
          w._toolbar_state() == was, w._toolbar_state())
    w.bbs_combo.setCurrentIndex(2)
    w.host_edit.setText("other.example")
    was = w._toolbar_state()
    dialog()
    check(f"{name} OK: Telnet address changed by hand stays",
          w._toolbar_state() == was, w._toolbar_state())

by_hand()


def new_call(d):
    e = next(e for e in d._cfg["bbs_list"] if e["callsign"] == "N0BBS-2")
    e["callsign"] = "N0BBS-9"


keep = copy.deepcopy(w.config["bbs_list"])
bbs_list(new_call)
check("the entry itself was changed: the saved one shows",
      w.call_edit.text() == "N0BBS-9" and w.bw_combo.currentText() == "500",
      w._toolbar_state())
w.config["bbs_list"] = keep
w._reload_bbs_combo()


def refresh(setup=lambda: None):
    """Toolbar on N0BBS-2 with hand edits, then Refresh now (it misses)."""
    was = by_hand()
    w.config["app"]["last_bbs_index"] = 1
    setup()
    ended, during = [], []
    w.bull_refresh_categories(
        lambda *a: during.append(w.bbs_combo.currentIndex()),
        lambda c: ended.append("done"), lambda msg: ended.append(msg))
    spin(15, lambda: ended)
    spin(3, lambda: w._mc_toolbar_before is None)
    return was, during, ended


was, during, ended = refresh()
check("Refresh now calls the Home BBS", during == [0] and ended, (during, ended))
check("...and the toolbar goes back, hand edits too",
      w._toolbar_state() == was, w._toolbar_state())
check("...and it isn't the BBS for the next start",
      w.config["app"]["last_bbs_index"] == 1, w.config["app"])


def mail_call_between_tries():
    w._mc_active_entry = w.config["bbs_list"][3]


was, during, ended = refresh(mail_call_between_tries)
check("same between two Mail-Call tries",
      during == [0] and w._toolbar_state() == was, w._toolbar_state())

real = w._on_connect
w._on_connect = lambda: None            # refused before it began
was, during, ended = refresh()
w._on_connect = real
check("connect refused: toolbar goes back", ended == [None]
      and w._toolbar_state() == was, (ended, w._toolbar_state()))
w.bbs_combo.setCurrentIndex(2)
w._on_connect()
spin(15, lambda: w.btn_connect.isEnabled())
check("a normal connect is remembered for the next start",
      w.config["app"]["last_bbs_index"] == 2, w.config["app"])
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
