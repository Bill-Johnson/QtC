"""Right-click on a message, Reply filling @ Home BBS from the Address
Book, and the grouped App tab (2026-12-31). Throwaway data folder."""
import os, sys, tempfile, types
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sandbox = tempfile.mkdtemp(prefix="qtc-rmenu-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PyQt6.QtCore import Qt, QTimer, QPoint
from PyQt6.QtGui import QContextMenuEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QGroupBox, QLabel
import main_window as M
app = QApplication([])
app.setStyle("Fusion")
assert str(M._APP_DIR).startswith(sandbox)
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


w = M.MainWindow()
w.resize(1100, 750)
w.show()
app.processEvents()
db, mv = w.db, w.mail_view
mk = lambda n, frm: types.SimpleNamespace(
    msg_number=n, date="31-Dec", msg_type="P", status="N", to_call="N0CALL",
    from_call=frm, subject=f"s{n}", body="x", size=1, downloaded=True)
db.save_to_inbox(mk(1, "N0AAA"), "A")
db.save_to_inbox(mk(2, "N0BBB"), "A")
w.cdb.save(callsign="N0AAA", name="A", qth="", home_bbs="N0BBS.#X.ST.USA.NOAM")


# ── @ Home BBS ──
def compose(frm):
    d = M.ComposeDialog(reply_to={"from_call": frm, "subject": "s", "body": "x"},
                        contacts_db=w.cdb)
    return d.to_edit.text(), d.at_bbs_edit.text(), d.save_link.isHidden()


check("reply to someone in the Address Book fills @ Home BBS",
      compose("N0AAA") == ("N0AAA", "N0BBS.#X.ST.USA.NOAM", True), compose("N0AAA"))
check("reply to anyone else leaves it blank and offers to save them",
      compose("N0BBB") == ("N0BBB", "", False), compose("N0BBB"))


# ── Right-click ──
def right_click(y_row, pick=True):
    """Press on a row and open its menu, as a mouse does. Returns the menu's
    entries, or None if there was no menu."""
    vp = mv.msg_table.viewport()
    pos = (QPoint(60, vp.height() - 5) if y_row is None else
           mv.msg_table.visualItemRect(mv.msg_table.item(y_row, 1)).center())
    seen = []

    def look():
        menu = app.activePopupWidget()
        if menu:
            seen.append([a.text() for a in menu.actions()])
            if pick:
                QTest.mouseClick(menu, Qt.MouseButton.LeftButton,
                                 pos=menu.actionGeometry(menu.actions()[0]).center())
            else:
                menu.close()
    QTest.mousePress(vp, Qt.MouseButton.RightButton, pos=pos)
    t = QTimer(); t.setSingleShot(True); t.timeout.connect(look); t.start(60)
    app.sendEvent(vp, QContextMenuEvent(QContextMenuEvent.Reason.Mouse, pos,
                                        vp.mapToGlobal(pos)))
    t.stop()
    QTest.mouseRelease(vp, Qt.MouseButton.RightButton, pos=pos)
    app.processEvents()
    return seen[0] if seen else None


opened = []
w._run_compose = lambda reply_to=None, draft=None: opened.append(
    (reply_to or draft)["subject"])
w._refresh_folder("inbox")
target = mv.msg_table.item(1, 2).text()
menu = right_click(1)
check("Inbox: one entry, Reply", menu and len(menu) == 1 and "Reply" in menu[0], menu)
check("it answers the message under the mouse", opened == [target], opened)
opened.clear()
right_click(0, pick=False)
check("closing the menu does nothing", opened == [])
check("empty part of the list: no menu", right_click(None) is None)

db.save_draft("N0BBB", "dr", "x")
w._refresh_folder("drafts")
menu = right_click(0)
check("Drafts: Open Draft", menu and "Open Draft" in menu[0] and opened == ["dr"], menu)
db.queue_outgoing(to_call="N0BBB", subject="ob", body="x")
w._refresh_folder("outbox")
menu = right_click(0)
check("Outbox: Move to Drafts", menu and "Move to Drafts" in menu[0]
      and not db.get_outbox() and len(db.get_drafts()) == 2, menu)
db.queue_outgoing(to_call="N0BBB", subject="sent", body="x")
db.mark_sent(db.get_outbox()[0]["id"])
w._refresh_folder("sent")
check("Sent: nothing to answer, no menu", right_click(0) is None)

# ── App tab ──
d = M.SettingsDialog(w.config)
d.show()
d._tabs.setCurrentIndex(next(i for i in range(d._tabs.count())
                             if "App" in d._tabs.tabText(i)))
page = d._tabs.currentWidget()
box_of = {}
for b in page.findChildren(QGroupBox):
    for name in ("chk_dark_mode", "spin_font", "chk_ask_send", "chk_queued_note",
                 "combo_codec", "spin_page_limit", "e_data_dir", "chk_keyring"):
        if b.isAncestorOf(getattr(d, name)):
            box_of[name] = b.title()
check("every App setting is in its group", box_of == {
    "chk_dark_mode": "Appearance", "spin_font": "Appearance",
    "chk_ask_send": "Sending mail", "chk_queued_note": "Sending mail",
    "combo_codec": "BBS text", "spin_page_limit": "BBS text",
    "e_data_dir": "Storage and passwords",
    "chk_keyring": "Storage and passwords"}, box_of)
for size, name in ((d.minimumSize(), "small"), (d.sizeHint().expandedTo(M.QSize(900, 880)), "normal")):
    d.resize(size)
    for _ in range(5):
        app.processEvents()
    cut = [q.text()[:30] for q in page.findChildren(QLabel)
           if q.wordWrap() and q.height() < q.heightForWidth(q.width())]
    inner = page.widget()
    print(f"      {name} {d.width()}x{d.height()}: content {inner.height()} in "
          f"{page.viewport().height()} px")
    check(f"{name} window: no note is cut off, nothing runs off the side", not cut
          and inner.width() <= page.viewport().width(), cut)
    if len(sys.argv) > 1:
        d.grab().save(f"{sys.argv[1]}-{name}.png")
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
