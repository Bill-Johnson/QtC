"""Reply on a bulletin (user report, 2026-12-27), and no Send / Receive while a
Terminal-view Telnet connect is still at the password prompt (Bill, same day).

Reply writes a Personal message to the bulletin's sender with no quote, as
SR does on LinBPQ. The Inbox message here shares the bulletin's database id
on purpose: Reply must answer the one on screen.
"""
import os, sys, json, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sandbox = tempfile.mkdtemp(prefix="qtc-bullreply-")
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
import config as CFG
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

from bbs_session import BBSSession
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt
from types import SimpleNamespace

db.save_to_inbox(BBSMessage(101, "P", "N", "N0CALL", "N0CALL", "K9ABC",
                            "12-Dec", 40, "inbox subject", "inbox body"),
                 "N0CALL-1")
db.save_bulletin(BBSMessage(202, "B", "F", "ARNR", "WW", "N0NEW",
                            "25-Dec", 40, "Newsline 2565", "a long bulletin"),
                 "N0CALL-1", "ARNR")
check("same id in both tables",
      db.get_inbox()[0]["id"] == db.get_bulletins()[0]["id"])

opened = []


def fake_exec(dlg):
    opened.append(dlg.get_values())
    return M.QDialog.DialogCode.Rejected


M.ComposeDialog.exec = fake_exec


def reply_from(folder, press):
    opened.clear()
    w._refresh_folder(folder)
    t.selectRow(0)
    app.processEvents()
    press()
    app.processEvents()
    return opened[0] if opened else None


click = mv.btn_reply.click
for folder in ("bulletins", "bulletin:ARNR"):
    v = reply_from(folder, click)
    check(f"{folder}: Reply button shows", mv.btn_reply.isVisible())
    check(f"{folder}: Personal to the sender, Re:, no quote",
          v == {"to_call": "N0NEW", "at_bbs": "", "subject": "Re: Newsline 2565",
                "body": "", "msg_type": "P"}, v)


def press_r():
    t.setFocus()
    QTest.keyClick(t, Qt.Key.Key_R)


v = reply_from("bulletins", press_r)
check("R works in Bulletins", v and v["to_call"] == "N0NEW", v)
v = reply_from("inbox", click)
check("Inbox Reply unchanged", v and v["to_call"] == "K9ABC"
      and "> inbox body" in v["body"], v)
w._refresh_folder("bulletins")
t.clearSelection()
check("New Message still hidden in Bulletins", not mv.btn_new.isVisible())
w._refresh_folder("notifications")
check("no Reply in Notifications", not mv.btn_reply.isVisible())


# Send / Receive at the Telnet password prompt
class Prompt:
    host, port, connected = "fake", 0, True
    def __init__(self): self.buf, self.sent = "\r\npassword:", []
    def peek_input(self): return self.buf
    def send(self, x): self.sent.append(x)


tr = Prompt()
s = BBSSession(tr, "N0CALL")
s._login_open = True
jobs, boxes = [], []
real_worker = w.worker
w.worker = SimpleNamespace(
    session=s, do_send=lambda *a, **k: jobs.append("send"),
    do_mail_check=lambda **k: jobs.append("lm"))
M.QMessageBox.warning = lambda *a, **k: boxes.append(a[1])
db.queue_outgoing("K9ABC", "hi", "x")
w._on_send_receive()
check("S/R at the password prompt: nothing sent", jobs == [] and tr.sent == [])
check("S/R at the password prompt: says why", boxes == ["Not Logged In"], boxes)
check("S/R at the password prompt: still in the Outbox, not stuck",
      len(db.get_pending_outbox()) == 1 and not w._sr_active)
tr.buf += "\r\nWelcome\r\nde N0CALL>"
w._on_send_receive()
check("logged in: S/R sends", jobs == ["send"], jobs)
w.worker = real_worker
w._sr_active = w._sending_batch = False

w.close()          # quitting with it open crashes Qt on the way out
app.processEvents()
print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
