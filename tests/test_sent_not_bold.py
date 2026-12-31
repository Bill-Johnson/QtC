"""Sent messages never show as new (bold + blue dot).

Bill, 2026-12-12: every row in the Sent folder was bold with a blue
"new" dot, and stayed that way after being clicked. It confused a user.
Cause: the sent table has no "read" column, so rd.get("read", 0) was
always 0 = unread. Search results had the same problem for Sent, Outbox
and Drafts rows.

Builds the real MainWindow offscreen against a throwaway config and
database: an unread Inbox message must still be bold, Sent rows must not
be, in the folder and in search results.
"""
import os, sys, json, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sandbox = tempfile.mkdtemp(prefix="qtc-sentbold-")
cfg_path = os.path.join(sandbox, "config.json")
json.dump({
    "user": {"callsign": "N0CALL", "home_bbs": "N0CALL.ST.USA.NOAM"},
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
CFG._CONFIG_PATH = cfg_path                     # never touch the real one
CFG._CONFIG_BAK  = cfg_path + ".bak"
from bbs_session import BBSMessage
from PyQt6.QtWidgets import QApplication
app = QApplication([])

fails = total = 0


def check(name, cond, detail=""):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}" +
          (f"   {detail}" if detail and not cond else ""))


w = M.MainWindow()
w.show()
app.processEvents()
db = w.db
mv = w.mail_view
t = mv.msg_table

db.save_to_inbox(BBSMessage(101, "P", "N", "N0CALL", "N0CALL", "K9ABC",
                            "12-Dec", 40, "zebra inbox", "hello zebra"),
                 "N0CALL-1")
for subj in ("zebra sent one", "zebra sent two"):
    db.queue_outgoing("K9ABC", subj, "body zebra")
for row in db.get_outbox():
    db.mark_sent(row["id"])
db.queue_outgoing("K9XYZ", "zebra outbox", "body", send_now=False)
db.save_draft("K9XYZ", "zebra draft", "body")


def rows():
    """[(subject, bold, dot)] for the table as shown."""
    out = []
    for r in range(t.rowCount()):
        s = t.item(r, 2)
        d = t.item(r, 0)
        out.append((s.text() if s else "", bool(s and s.font().bold()),
                    d.text() if d else ""))
    return out


# Sent folder
mv.folder_tree.setCurrentItem(mv._fs) if hasattr(mv, "folder_tree") else None
w._refresh_folder("sent")
app.processEvents()
sent = rows()
check("Sent folder shows both sent rows", len(sent) == 2, sent)
check("Sent rows not bold", sent and not any(b for _, b, _ in sent), sent)
check("Sent rows have no new dot", sent and all(d == "" for _, _, d in sent), sent)

# Inbox still marks unread
w._refresh_folder("inbox")
app.processEvents()
inbox = rows()
check("Inbox unread row still bold", inbox and inbox[0][1], inbox)
check("Inbox unread row still has the dot", inbox and inbox[0][2] == "●", inbox)

# Search results across all folders
all_rows = {"inbox": db.get_inbox(), "outbox": db.get_outbox(),
            "sent": db.get_sent(), "drafts": db.get_drafts(),
            "notifications": [], "bulletins": []}
mv.run_search("zebra", "All folders", all_rows)
app.processEvents()
found = {s: (b, d) for s, b, d in rows()}
check("search found all five", len(found) == 5, found)
check("search: inbox row bold", found.get("zebra inbox", (False,))[0], found)
for s in ("zebra sent one", "zebra sent two", "zebra outbox", "zebra draft"):
    check(f"search: '{s}' not bold, no dot",
          s in found and not found[s][0] and found[s][1] == "", found.get(s))

w.close()
app.processEvents()
print(f"\n{total - fails}/{total} passed")
print("FAILURES: none" if not fails else f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
