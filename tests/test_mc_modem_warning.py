"""Mail-Call "modem not running" warning stands out (2026-12-23).

Turning Mail-Call on with the modem closed shows this right after the
"Settings Saved" window. It must use the red warning colors in light and
dark, name the modem, address, BBS and next run, and show once.
Throwaway data folder; nothing on the air. QTC_SHOT_DIR=<folder> saves
a picture of each theme.
"""
import os, sys, json, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-mc-warn-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
os.makedirs(os.path.join(sandbox, "qtc"))
json.dump({
    "user": {"callsign": "N0CALL", "name": "Pat", "home_bbs": "N0BBS"},
    "app": {"page_limit": 20},
    "mail_call": {"enabled": False},
    "bulletins": {"check_on_connect": False, "subscriptions": []},
    "bbs_list": [{"name": "HF", "callsign": "N0BBS-1",
                  "transport": "vara_hf", "bw": "500"}],
}, open(os.path.join(sandbox, "qtc", "config.json"), "w"))

import main_window as M
import transport as T
from PyQt6.QtWidgets import QApplication, QMessageBox
app = QApplication([])
T.VaraControl.open = lambda self, gen=None: False
fails = 0


def check(name, ok):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name)


w = M.MainWindow()
w._vara_link_soon = lambda: None
for dark, bg in ((False, "#fde4e4"), (True, "#3a1414")):
    w.config.setdefault("app", {})["dark_mode"] = dark
    box = w._mc_modem_warning_box("VARA HF", "127.0.0.1:8300", "N0BBS-1", " at 20:00")
    tag = "dark" if dark else "light"
    check(f"{tag}: red warning background", bg in box.styleSheet())
    check(f"{tag}: warning icon", box.icon() == QMessageBox.Icon.Warning)
    for part in ("VARA HF is not running", "127.0.0.1:8300", "N0BBS-1", "at 20:00"):
        check(f"{tag}: says {part!r}", part in box.text())
    if os.environ.get("QTC_SHOT_DIR"):
        box.show(); app.processEvents()
        box.grab().save(os.path.join(os.environ["QTC_SHOT_DIR"], f"warn_{tag}.png"))
        box.hide()

box = w._mc_modem_warning_box("VARA HF", "h:1", "<b>X</b>", "")
check("callsign is escaped", "<b><b>X</b></b>" not in box.text())

# The text, not windowTitle(): macOS ignores message box titles, so there
# it is always "" (first run on a Mac, 2026-12-31).
shown = []
M.QMessageBox.exec = lambda self: shown.append(self.text())
w._mc_scheduler._validate = lambda: (w.config["bbs_list"][0], None)
mc = {"enabled": True, "schedule_mode": "twice"}
w.config["mail_call"] = mc
w._mc_check_modem_after_save({"enabled": False})
check("turning Mail-Call on, modem down: shown once",
      len(shown) == 1 and "VARA HF is not running" in shown[0])
w._mc_check_modem_after_save(dict(mc))
check("nothing changed on the tab: stays quiet", len(shown) == 1)
w._modem_not_running = lambda e: None
w._mc_check_modem_after_save({"enabled": False})
check("modem running: stays quiet", len(shown) == 1)
print("FAILED" if fails else "ALL PASS", fails, flush=True)
os._exit(1 if fails else 0)
