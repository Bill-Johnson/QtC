"""Bulletin management fixes found while writing manual ch. 12 (2026-12-20).

1. Settings → Bulletins → Reset bulletin check state did nothing when the
   BBS List entry had an SSID (the usual case). Tombstones are stored as
   MYCALL@N0BBS-1 and the first-check flag as bulletins_seen@N0BBS-1, but
   the reset looked for '%@N0BBS' and bulletins_seen@N0BBS only.
2. "Skip Bulletins This Session" was permanent (tombstones), so the label
   misled. Now "Skip These Bulletins" with a tooltip.
3. ✓ Mark All Read (button, M, Ctrl+Shift+M) in a bulletin folder marked
   the Inbox. Now: a category folder marks that category, 📋 Bulletins
   marks every bulletin; the button shows in bulletin folders.
4. The reset dialog said "2 newest per category"; the first check keeps
   2 or 3 depending on the link.
Fictional callsigns only.
"""
import os, sys, tempfile, types
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
from PyQt6.QtWidgets import QApplication, QDialogButtonBox
app = QApplication([])
import main_window as mw
import database
from database import (MessageDatabase, bulletin_home_base,
                      forget_bulletins_seen)

fails = total = 0


def check(name, cond, detail=""):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}" +
          (f"   {detail}" if detail and not cond else ""))


def bull(num, cat, to=None):
    return types.SimpleNamespace(
        msg_number=num, to_call=to or cat, at_bbs="USA", from_call="N0XYZ",
        date="2026-12-20", subject=f"test {num}", body="x", size=10,
        msg_type="B")


tmp = tempfile.mkdtemp()
db = MessageDatabase(tmp)

# ── 1. reset: tombstones under any SSID, not other calls ────────────
check("base: hierarchical", bulletin_home_base("n0bbs.#nwin.in.usa.noam") == "N0BBS")
check("base: SSID", bulletin_home_base("N0BBS-1") == "N0BBS")
check("base: blank", bulletin_home_base("  ") == "")

db.add_bulletin_tombstones_batch([bull(1, "WX"), bull(2, "WX")], "N0CALL@N0BBS-1")
db.add_bulletin_tombstones_batch([bull(3, "WX")], "N0CALL@N0BBS")
db.add_bulletin_tombstones_batch([bull(4, "WX")], "N0CALL@N0BBS-4")
db.add_bulletin_tombstones_batch([bull(5, "WX")], "N0CALL@N0BBSX-1")   # other BBS
db.add_bulletin_tombstones_batch([bull(6, "WX")], "N0CALL@K0OTHR-1")   # other BBS
n = db.clear_bulletin_tombstones_for_bbs("N0BBS.#NWIN.IN.USA.NOAM")
check("reset clears home tombstones under every SSID", n == 4, f"cleared {n}")
check("reset keeps other BBS (prefix lookalike)",
      db.bulletin_tombstone_exists(5, "N0CALL@N0BBSX-1"))
check("reset keeps other BBS",
      db.bulletin_tombstone_exists(6, "N0CALL@K0OTHR-1"))
check("SSID tombstone really gone",
      not db.bulletin_tombstone_exists(1, "N0CALL@N0BBS-1"))
check("blank Home BBS clears nothing", db.clear_bulletin_tombstones_for_bbs("") == 0)

visited = {"bulletins_seen@N0BBS-1": True, "bulletins_seen@N0BBS-4": True,
           "bulletins_seen@N0BBSX-1": True, "bulletins_seen@K0OTHR": True,
           "N0CALL@N0BBS-1": True}
removed = forget_bulletins_seen(visited, "N0BBS")
check("flags removed under every SSID", removed == 2, f"removed {removed}")
check("other flags kept",
      set(visited) == {"bulletins_seen@N0BBSX-1", "bulletins_seen@K0OTHR",
                       "N0CALL@N0BBS-1"}, str(visited))
check("forget: blank home is a no-op", forget_bulletins_seen(visited, "") == 0)

# Reset through the real Settings handler (QMessageBoxes stubbed).
saved = []
mw.save_config = lambda cfg: saved.append(True)
class FakeBox:
    class Icon: Warning = 0
    class ButtonRole: AcceptRole = 0; RejectRole = 1
    texts = []
    def __init__(self, *a): self._btn = None
    def setIcon(self, *a): pass
    def setWindowTitle(self, *a): pass
    def setText(self, t): FakeBox.texts.append(t)
    def addButton(self, text, role):
        b = object()
        if role == 0: self._btn = b
        return b
    def exec(self): pass
    def clickedButton(self): return self._btn
    information = staticmethod(lambda *a: FakeBox.texts.append(a[2]))
    critical = staticmethod(lambda *a: FakeBox.texts.append(a[2]))
mw.QMessageBox = FakeBox
db.add_bulletin_tombstones_batch([bull(7, "WX")], "N0CALL@N0BBS-1")
parent = types.SimpleNamespace(
    config={"visited_bbs": {"bulletins_seen@N0BBS-1": True}}, db=db)
fake = types.SimpleNamespace(
    _cfg={"user": {"home_bbs": "N0BBS.#NWIN.IN.USA.NOAM"},
          "visited_bbs": {"bulletins_seen@N0BBS-1": True}},
    parent=lambda: parent)
mw.SettingsDialog._bull_reset_clicked(fake)
check("handler: live flag cleared", parent.config["visited_bbs"] == {})
check("handler: dialog snapshot flag cleared", fake._cfg["visited_bbs"] == {})
check("handler: tombstone cleared",
      not db.bulletin_tombstone_exists(7, "N0CALL@N0BBS-1"))
check("handler: config saved", bool(saved))
check("#4 wording: 2 or 3", any("newest 2 or 3" in t for t in FakeBox.texts)
      and not any("2 newest per category" in t for t in FakeBox.texts))
check("handler reports flag cleared",
      any("First-connect flag cleared" in t for t in FakeBox.texts))

# ── 2. Skip button label ────────────────────────────────────────────
dlg = mw.BulletinSelectDialog({"WX": [bull(10, "WX")]})
labels = {b.text(): b for b in dlg.findChildren(QDialogButtonBox)[0].buttons()}
check("skip label", "⏭  Skip These Bulletins" in labels, str(list(labels)))
check("no 'This Session'", not any("This Session" in t for t in labels))
skip = labels.get("⏭  Skip These Bulletins")
check("skip tooltip names Reset", skip is not None and "Reset" in skip.toolTip())

# ── 3. Mark All Read in bulletin folders ────────────────────────────
for i, cat in ((20, "WX"), (21, "WX"), (22, "TECH")):
    db.save_bulletin(bull(i, cat), "N0CALL@N0BBS-1")
def unread():
    return {c["category"]: c["unread"] for c in db.get_bulletin_categories()}
check("start: all unread", unread() == {"WX": 2, "TECH": 1}, str(unread()))

calls = []
win = types.SimpleNamespace(
    db=db, _current_folder="bulletin:WX",
    _refresh_folder=lambda f: calls.append(("refresh", f)),
    _update_folder_counts=lambda: calls.append(("counts",)))
inbox_marked = []
db_mark_inbox = db.mark_all_read
db.mark_all_read = lambda: inbox_marked.append(True)
mw.MainWindow._on_mark_all_read(win)
check("category folder marks only that category",
      unread() == {"WX": 0, "TECH": 1}, str(unread()))
check("category folder doesn't touch Inbox", not inbox_marked)
check("category folder refreshes itself", ("refresh", "bulletin:WX") in calls)

win._current_folder = "bulletins"
mw.MainWindow._on_mark_all_read(win)
check("📋 Bulletins marks every bulletin", unread() == {"WX": 0, "TECH": 0})
check("still no Inbox marking", not inbox_marked)

win._current_folder = "inbox"
mw.MainWindow._on_mark_all_read(win)
check("Inbox still marks the Inbox", inbox_marked == [True])
db.mark_all_read = db_mark_inbox

# Button visible in bulletin folders (MailView.load_folder sets it).
src = open(mw.__file__, encoding="utf-8").read()
check("button shown in bulletin folders",
      'folder == "inbox" or is_notif or is_bulletin' in src)

print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
