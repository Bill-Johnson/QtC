"""Outbox -> Drafts (2026-12-31): "Move to Drafts" is the Reply button's
job in the Outbox. Never while the message is going out. Real clicks,
throwaway data folder; nothing on the air."""
import os, sys, tempfile, types
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sandbox = tempfile.mkdtemp(prefix="qtc-mvdraft-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMessageBox
import main_window as M
app = QApplication([])
app.setStyle("Fusion")
assert str(M._APP_DIR).startswith(sandbox)
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


told = []
QMessageBox.information = staticmethod(lambda *a, **k: told.append(a[2]))
w = M.MainWindow()
w.resize(1100, 750)
w.show()
app.processEvents()
db, mv, btn = w.db, w.mail_view, w.mail_view.btn_reply
for s in ("one", "two", "three", "four"):
    db.queue_outgoing(to_call="N0BBB", subject=s, body=f"body {s}",
                      msg_type="B" if s == "two" else "P", at_bbs="N0CALL.ST")
subj = lambda rows: sorted(m["subject"] for m in rows)
row = lambda s: next(r for r in range(mv.msg_table.rowCount())
                     if mv.msg_table.item(r, 2).text() == s)


def click():
    QTest.mouseClick(btn, Qt.MouseButton.LeftButton)
    app.processEvents()


w._refresh_folder("outbox")
check("Outbox: button says Move to Drafts, off until one is selected",
      "Move to Drafts" in btn.text() and not btn.isEnabled())
mv.msg_table.setCurrentCell(row("two"), 1)
app.processEvents()
check("selected: button on", btn.isEnabled())
if len(sys.argv) > 1:
    w.grab().save(sys.argv[1])
click()
d = db.get_drafts()
check("moved, not copied", subj(d) == ["two"]
      and subj(db.get_outbox()) == ["four", "one", "three"])
check("nothing lost", (d[0]["to_call"], d[0]["at_bbs"], d[0]["body"],
                       d[0]["msg_type"]) == ("N0BBB", "N0CALL.ST", "body two", "B"), d)
check("Drafts shown, message selected, Open Draft ready",
      w._current_folder == "drafts" and mv.msg_table.currentRow() == 0
      and "Open Draft" in btn.text() and btn.isEnabled())
seen = []
w._run_compose = lambda reply_to=None, draft=None: seen.append(draft["subject"])
click()
check("one more click opens it", seen == ["two"], seen)

# ── Several at once ──
w._refresh_folder("outbox")
mv.msg_table.setCurrentCell(row("one"), 1)
mv.msg_table.selectAll()
sel = mv.msg_table.selectionModel()
r = row("four")
sel.select(mv.msg_table.model().index(r, 0),
           sel.SelectionFlag.Deselect | sel.SelectionFlag.Rows)
app.processEvents()
click()
check("several move together", subj(db.get_drafts()) == ["one", "three", "two"]
      and subj(db.get_outbox()) == ["four"], subj(db.get_outbox()))

# ── While it is being sent ──
db.queue_outgoing(to_call="N0BBB", subject="five", body="x")
ids = {m["subject"]: m["id"] for m in db.get_outbox()}
w._sending_batch, w._send_done, w._send_total = True, 0, 2
w._send_rows = [ids["four"], ids["five"]]
w._refresh_folder("outbox")
mv.msg_table.setCurrentCell(row("five"), 1)
app.processEvents()
click()
check("a message going out stays put, and QtC says so",
      subj(db.get_outbox()) == ["five", "four"] and len(told) == 1, told)
db.queue_outgoing(to_call="N0BBB", subject="six", body="x")
w._refresh_folder("outbox")
mv.msg_table.setCurrentCell(row("six"), 1)
app.processEvents()
click()
check("one queued after the send began can move",
      subj(db.get_outbox()) == ["five", "four"])
w._sending_batch = False
w._refresh_folder("outbox")
mv.msg_table.setCurrentCell(row("five"), 1)
app.processEvents()
click()
check("after a failed send it can move", subj(db.get_outbox()) == ["four"])

# ── Ids repeat across folders; search mixes them ──
db.save_to_inbox(types.SimpleNamespace(
    msg_number=1, date="31-Dec", msg_type="P", status="N", to_call="N0CALL",
    from_call="N0BBB", subject="mail", body="x", size=1, downloaded=True), "A")
mv._search_bar.setVisible(True)
mv._search_edit.setText("n0bbb")
app.processEvents()
mv.msg_table.setCurrentCell(row("mail"), 1)
app.processEvents()
check("search, Inbox row: Reply", "Reply" in btn.text() and btn.isEnabled())
mv.msg_table.setCurrentCell(row("four"), 1)
app.processEvents()
check("search, Outbox row: Move to Drafts", "Move to Drafts" in btn.text())
n = len(db.get_drafts())
click()
check("search: moves that one only", len(db.get_outbox()) == 0
      and len(db.get_drafts()) == n + 1 and len(db.get_inbox()) == 1)
check("already gone: nothing happens", db.move_to_drafts([ids["four"], 999]) == [])
w._refresh_folder("inbox")
check("Inbox: Reply again", "Reply" in btn.text())
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
