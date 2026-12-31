"""Get File via YAPP remembers the last folder picked (Bill 2026-12-22).

Drives the real dialog offscreen in a sandbox; nothing is transmitted.
"""
import os, sys, json, tempfile, types
os.environ["QT_QPA_PLATFORM"] = "offscreen"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

sandbox = tempfile.mkdtemp(prefix="qtc-dl-")
cfg_path = os.path.join(sandbox, "config.json")
json.dump({
    "user": {"callsign": "N0CALL", "name": "Test", "home_bbs": ""},
    "app": {"data_dir": os.path.join(sandbox, "data")},
    "mail_call": {"enabled": False},
    "bulletins": {"check_on_connect": False, "subscriptions": []},
    "bbs_list": [],
}, open(cfg_path, "w"))
os.environ["XDG_DATA_HOME"] = sandbox
os.environ["APPDATA"] = sandbox

import main_window as M
import config as CFG            # settings storage lives here on refactor
CFG._CONFIG_PATH = cfg_path; CFG._CONFIG_BAK = cfg_path + ".bak"
from PyQt6.QtWidgets import QApplication, QDialog, QLineEdit
app = QApplication([])

fails = []
def check(label, cond, extra=""):
    print(("  ok   " if cond else "  FAIL ") + label + (f"  {extra}" if extra else ""))
    if not cond:
        fails.append(label)

w = M.MainWindow()
sent = []
w.worker = types.SimpleNamespace(
    session=object(), do_yapp_download=lambda f, d: sent.append((f, d)))
w._get_active_bbs_entry = lambda: {"transport": "telnet"}   # no airtime box

def get_file(folder=None, ok=True):
    """Open the dialog, optionally change Save to, press OK or Cancel.
    Returns the folder the dialog offered."""
    offered = []
    def fake_exec(dlg):
        name, save = dlg.findChildren(QLineEdit)
        offered.append(save.text())
        name.setText("testfile1.txt")
        if folder is not None:
            save.setText(folder)
        return QDialog.DialogCode.Accepted if ok else QDialog.DialogCode.Rejected
    QDialog.exec = fake_exec
    w._on_get_file_clicked()
    return offered[0]

default = w._downloads_dir
mine = os.path.join(sandbox, "my files"); os.makedirs(mine)
other = os.path.join(sandbox, "other"); os.makedirs(other)
saved = lambda: json.load(open(cfg_path))["app"].get("download_dir")

check("first time offers QtC's own folder", get_file(mine) == default)
check("the download goes to the picked folder", sent[-1] == ("testfile1.txt", mine))
check("the pick is saved in config.json", saved() == mine, saved())
check("next time offers the picked folder", get_file(other, ok=False) == mine)
check("Cancel downloads nothing", len(sent) == 1)
check("Cancel doesn't change the saved folder", saved() == mine)

w.config = M.load_config()                 # what a restart reads
check("remembered after a restart", get_file(ok=False) == mine)

os.rmdir(mine)
check("folder gone -> QtC's own again", get_file(ok=False) == default)
os.makedirs(mine)
check("folder back -> offered again", get_file(ok=False) == mine)
get_file("")
check("blank Save to -> QtC's own", sent[-1][1] == default)

w.config["app"]["download_dir"] = mine
w.worker = None            # not connected; the Settings window hooks a real one
dlg = M.SettingsDialog(w.config, w)
dlg._on_accept()
check("Settings > OK keeps it", dlg.get_config()["app"].get("download_dir") == mine)

print("\nFAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
