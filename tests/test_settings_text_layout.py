"""Settings: the PTT tab names the real maximum-TX time, and nothing on the
Bulletins tab overlaps at the dialog's smallest size (both found while
retaking the v1 screenshots, 2026-12-30)."""
import os, sys, json, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-settext-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
import main_window as M
from ptt import MAX_TX_S
from PyQt6.QtWidgets import QApplication, QTabWidget, QLabel
import config as CFG
CFG._CONFIG_PATH = os.path.join(sandbox, "config.json")
CFG._CONFIG_BAK = CFG._CONFIG_PATH + ".bak"
cfg = {"user": {"callsign": "N0CALL", "home_bbs": "N0CALL.ST.USA.NOAM"},
       "app": {"data_dir": os.path.join(sandbox, "data")}, "bbs_list": [],
       "bulletins": {"check_on_connect": True, "subscriptions": ["WX"]}}
json.dump(cfg, open(CFG._CONFIG_PATH, "w"))
app = QApplication([])
app.setStyle("Fusion")
fails = 0


def check(name, cond, detail=""):
    global fails
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}   {'' if cond else detail}")


d = M.SettingsDialog(cfg)
tabs = d.findChild(QTabWidget)
d.show()
# By name: its position changes when tabs are added or moved.
ptt_tab = next(tabs.widget(i) for i in range(tabs.count())
               if "PTT" in tabs.tabText(i))
for mode in ("flrig", "rigctld"):
    d.ptt_mode.setCurrentIndex(d._PTT_MODES.index(mode))
    app.processEvents()
    text = " ".join(q.text() for q in ptt_tab.findChildren(QLabel))
    check(f"PTT tab, {mode}: says {MAX_TX_S:.0f} seconds",
          f"{MAX_TX_S:.0f} seconds" in text, text[-300:])
tabs.setCurrentWidget(d._tab_bulletins)
d.resize(d.minimumSize())
for _ in range(5):
    app.processEvents()
kids = [c for c in d._tab_bulletins.children()
        if c.isWidgetType() and c.isVisible()]
over = [(type(a).__name__, type(b).__name__) for i, a in enumerate(kids)
        for b in kids[i + 1:] if a.geometry().intersects(b.geometry())]
check(f"Bulletins tab at {d.width()}x{d.height()}: nothing overlaps",
      len(kids) > 5 and not over, str(over))
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
