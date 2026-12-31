"""Message list order (2026-12-31): newest first by date, whichever BBS a
message came from, and click a column header to sort by it. A BBS listing
date has no year ("31-Dec"), so the year is worked out. Real mouse clicks,
throwaway data folder; nothing on the air."""
import os, sys, tempfile, types
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-sort-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
from datetime import date
import database as DB
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt, QPoint
import main_window as M
app = QApplication([])
app.setStyle("Fusion")
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


# ── The year ──
day = lambda d, saved: DB.message_day({"date": d, "created_at": saved})
check("December mail saved in January is last year's",
      day("31-Dec", "2027-01-02 10:00:00") == date(2026, 12, 31))
check("same day", day("02-Jan", "2027-01-02 10:00:00") == date(2027, 1, 2))
check("BBS clock a day ahead over New Year",
      day("01-Jan", "2026-12-31 23:50:00") == date(2027, 1, 1))
check("29-Feb", day("29-Feb", "2028-03-01 00:00:00") == date(2028, 2, 29))
check("29-Feb seen in a normal year",
      day("29-Feb", "2027-01-05 00:00:00") == date(2024, 2, 29))
check("odd date falls back to the day it was saved",
      day("99-Foo", "2026-12-30 00:00:00") == date(2026, 12, 30))
check("nothing usable does not crash", DB.sort_messages([{}, {"date": None}]) != [])

# ── A real window with mail from two BBSes ──
cfg_dir = M._APP_DIR
assert str(cfg_dir).startswith(sandbox), cfg_dir
win = M.MainWindow()
win.resize(1100, 750)
win.show()
app.processEvents()
db, mv = win.db, win.mail_view


def add(num, bbs, d, frm, subj, size, saved, read=1):
    db.save_to_inbox(types.SimpleNamespace(
        msg_number=num, date=d, msg_type="P", status="N", to_call="N0CALL",
        from_call=frm, subject=subj, body="hi", size=size, downloaded=True),
        bbs)
    with db._conn() as c:
        c.execute("UPDATE inbox SET created_at=?, read=? "
                  "WHERE msg_number=? AND bbs_id=?", (saved, read, num, bbs))


add(9001, "A", "20-Dec", "N0AAA", "bravo",   100, "2026-12-20 12:00:00")
add(9002, "A", "31-Dec", "N0CCC", "Alpha",  2000, "2027-01-01 12:00:00", read=0)
add(9003, "A", "31-Dec", "N0AAA", "delta",    30, "2027-01-01 12:00:00")
add(12,   "B", "02-Jan", "N0BBB", "charlie", 400, "2027-01-02 12:00:00", read=0)
win._refresh_folder("inbox")
col = lambda c: [mv.msg_table.item(r, c).text()
                 for r in range(mv.msg_table.rowCount())]
hh = mv.msg_table.horizontalHeader()


def click(section):
    x = hh.sectionViewportPosition(section) + 8
    QTest.mouseClick(hh.viewport(), Qt.MouseButton.LeftButton,
                     pos=QPoint(x, hh.height() // 2))
    app.processEvents()


unread = lambda: db.get_unread_count()
check("default: newest first across BBSes and New Year",
      col(2) == ["charlie", "delta", "Alpha", "bravo"], col(2))
check("arrow on Date, newest first", hh.sortIndicatorSection() == 3
      and hh.sortIndicatorOrder() == Qt.SortOrder.DescendingOrder)
before = unread()
click(3)
check("click Date: oldest first",
      col(2) == ["bravo", "Alpha", "delta", "charlie"], col(2))
check("the click selects nothing and marks nothing read",
      mv.get_selected_ids() == [] and unread() == before == 2,
      f"{mv.get_selected_ids()} {unread()}")
click(1)
check("From: A to Z, newest first within a call",
      col(2) == ["delta", "bravo", "charlie", "Alpha"], col(2))
click(1)
check("From again: Z to A, still newest first within a call",
      col(2) == ["Alpha", "charlie", "delta", "bravo"], col(2))
click(2)
check("Subject ignores upper and lower case",
      col(2) == ["Alpha", "bravo", "charlie", "delta"], col(2))
click(4)
check("Size: by number, biggest first",
      col(4) == ["2000", "400", "100", "30"], col(4))
click(0)
check("first column: unread on top",
      col(2) == ["charlie", "Alpha", "delta", "bravo"], col(2))

# ── The open message stays open ──
mv.msg_table.setCurrentCell(1, 1)
app.processEvents()
check("opening Alpha marks it read", unread() == 1)
click(2)
r = mv.msg_table.currentRow()
check("sorting keeps Alpha selected and open",
      col(2)[r] == "Alpha" and len(mv.get_selected_ids()) == 1
      and "Alpha" in mv.preview_header.text())
check("and it is no longer shown as new", col(0)[r] == "", col(0))

# ── Other lists ──
for i, s in enumerate(("first", "second"), start=1):
    db.queue_outgoing(to_call="N0BBB", subject=s, body="x")
    with db._conn() as c:
        c.execute("UPDATE outbox SET created_at=? WHERE subject=?",
                  (f"2027-01-02 12:0{i}:00", s))
win._refresh_folder("outbox")
check("Outbox starts in sending order", col(2) == ["first", "second"], col(2))
click(0)
check("Outbox: first column does nothing", col(2) == ["first", "second"]
      and hh.sortIndicatorSection() == 3)
click(3)
check("Outbox can be turned around", col(2) == ["second", "first"], col(2))
check("sending order is not affected",
      [m["subject"] for m in db.get_pending_outbox()] == ["first", "second"])
win._refresh_folder("inbox")
check("Inbox kept its own order", hh.sortIndicatorSection() == 2)

mv._search_bar.setVisible(True)
mv._search_edit.setText("n0")
app.processEvents()
check("search: newest first",
      [s for s in col(2) if s in ("charlie", "delta", "Alpha", "bravo")]
      == ["charlie", "delta", "Alpha", "bravo"], col(2))
click(2)
check("search results sort too, and stay search results",
      col(2) == sorted(col(2), key=str.casefold) and len(col(2)) == 6, col(2))
mv._close_search()

# ── Remembered ──
win2 = M.MainWindow()
win2.show()
app.processEvents()
h2 = win2.mail_view.msg_table.horizontalHeader()
check("a restart remembers the Inbox order",
      h2.sortIndicatorSection() == 2
      and win2.mail_view.msg_table.item(0, 2).text() == "Alpha")
mv.restore_sort_state({"inbox": ["nope", True], "x": ["date", True],
                       "sent": "date", "drafts": ["date", 1]})
mv.restore_sort_state(None)
check("a damaged saved order is ignored",
      set(mv.sort_state()) <= set(mv._SORT_LISTS)
      and mv.sort_state()["inbox"] == ["subject", False]
      and "drafts" not in mv.sort_state())
if len(sys.argv) > 1:
    win._refresh_folder("inbox"); app.processEvents(); win.grab().save(sys.argv[1])
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
