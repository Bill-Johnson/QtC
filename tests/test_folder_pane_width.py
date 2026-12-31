"""The folder pane fits its labels and can be dragged wider.

Bill, 2026-12-19: "Notifications (3 ..." was always cut off, even full
screen. The pane had a hard 185 px maximum, so no window size or divider
drag could show the whole label. Now the cap is only a drag limit
(FOLDER_MAX_W) and the pane's minimum follows its longest label.

Builds the real MainWindow offscreen in a throwaway data folder.
"""
import os, sys, json, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
if sys.platform == "win32":
    # Offscreen Qt on Windows has no fonts of its own ("Qt no longer ships
    # fonts"): it measured placeholder boxes, 434 px for one label (HP,
    # 2026-12-19). The real app uses the system's; give the test them too.
    os.environ.setdefault("QT_QPA_FONTDIR",
                          os.path.join(os.environ.get("WINDIR", r"C:\Windows"),
                                       "Fonts"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sandbox = tempfile.mkdtemp(prefix="qtc-folders-")
cfg_path = os.path.join(sandbox, "config.json")
json.dump({
    "user": {"callsign": "N0CALL", "home_bbs": ""},
    "app": {"data_dir": os.path.join(sandbox, "data")},
    "mail_call": {"enabled": False},
    "bulletins": {"check_on_connect": False, "subscriptions": []},
    "bbs_list": [{"name": "Test", "callsign": "N0CALL-1",
                  "transport": "telnet", "host": "127.0.0.1",
                  "telnet_port": 8010}],
}, open(cfg_path, "w"))
os.environ["XDG_DATA_HOME"] = sandbox
os.environ["APPDATA"] = sandbox
import main_window as M
import config as CFG  # settings storage moved here (refactor step 1)
CFG._CONFIG_PATH = cfg_path
CFG._CONFIG_BAK  = cfg_path + ".bak"
from PyQt6.QtWidgets import QApplication
app = QApplication([])
# The offscreen default font is small enough that the old 185 px pane
# happened to fit. A desktop-sized font is what showed the bug.
_f = app.font(); _f.setPointSize(13); app.setFont(_f)

fails = total = 0
def check(name, cond, detail=""):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}" +
          (f"   {detail}" if detail and not cond else ""))


w = M.MainWindow()
w.resize(1600, 900)
w.show()
app.processEvents()
mv = w.mail_view
t = mv.folder_tree


def fits():
    """Every label's full text fits the pane: the tree's own measure of
    column 0 is no wider than what the viewport shows."""
    app.processEvents()
    return t.sizeHintForColumn(0) <= t.viewport().width(), \
        f"needs {t.sizeHintForColumn(0)}, shows {t.viewport().width()}"


# 1. The screenshot case: 3 new notifications.
mv.update_folder_counts(unread=0, pending=0, notifications=3)
ok, why = fits()
check("1 'Notifications (3 new)' fits in full", ok, why)
check("1 ...the pane is wider than the old 185 px cap", t.width() > 185,
      f"{t.width()} px")

# 2. Bigger counts everywhere still fit.
mv.update_folder_counts(unread=128, pending=12, sent=4321,
                        notifications=257, drafts=9)
ok, why = fits()
check("2 large counts in every folder fit", ok, why)

# 3. Bulletin categories (indented children) fit too.
mv.update_bulletin_categories([
    {"category": "SITREP", "total": 37, "unread": 37},
    {"category": "WX", "total": 35, "unread": 12},
    {"category": "HERMES", "total": 3, "unread": 0}])
ok, why = fits()
check("3 bulletin categories with counts fit", ok, why)

# 4. An old saved layout from before the fix (pane at 185 px) still
#    comes back wide enough: the minimum wins over the saved size.
mv.update_folder_counts(unread=0, pending=0, notifications=3)
mv._split_h.setSizes([185, 1400])
ok, why = fits()
check("4 an old 185 px saved divider is widened to fit", ok, why)

# 5. The user can drag the divider well past the old cap...
mv._split_h.setSizes([380, 1200])
app.processEvents()
check("5 divider drags out to ~380 px", mv._split_h.sizes()[0] >= 370,
      str(mv._split_h.sizes()))

# 6. ...but not past FOLDER_MAX_W.
mv._split_h.setSizes([900, 700])
app.processEvents()
check("6 never wider than FOLDER_MAX_W",
      mv._split_h.sizes()[0] <= M.MailView.FOLDER_MAX_W,
      str(mv._split_h.sizes()))

# 7. Counts going back to zero don't snap a pane the user widened.
mv._split_h.setSizes([380, 1200])
mv.update_folder_counts(unread=0, pending=0, notifications=0)
app.processEvents()
check("7 counts clearing keeps the user's wider pane",
      mv._split_h.sizes()[0] >= 370, str(mv._split_h.sizes()))

# 8. Plain labels keep the old floor.
check("8 minimum never below FOLDER_MIN_W",
      t.minimumWidth() >= M.MailView.FOLDER_MIN_W, str(t.minimumWidth()))

w.close()
w.deleteLater()
app.processEvents()
print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
