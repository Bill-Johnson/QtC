"""Compose signature (2026-12-31): in the text when Compose opens, above a
reply's quote, never added to a draft again. Throwaway data folder."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sandbox = tempfile.mkdtemp(prefix="qtc-sig-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog
import main_window as M
from bbs_session import opening_text
app = QApplication([])
app.setStyle("Fusion")
assert str(M._APP_DIR).startswith(sandbox)
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


SIG = "73, Bob N0CALL"
check("text: new", opening_text(SIG) == "\n\n73, Bob N0CALL")
check("text: reply", opening_text(SIG, "a\nb") ==
      "\n\n73, Bob N0CALL\n\n--- Original ---\n> a\n> b")
check("text: no signature is as before", opening_text("", "a") ==
      "\n\n--- Original ---\n> a" and opening_text("") == "")
check("text: blank counts as none, stray spaces go",
      opening_text(" \n ") == "" and opening_text("\n73  \nBob \n") == "\n\n73\nBob")

w = M.MainWindow()
w.show()
seen = {}


def fake_exec(d):
    """The user types a line at the cursor and presses OK."""
    seen["body"], seen["asks"] = d.body_edit.toPlainText(), d._has_unsaved_work()
    if not d.to_edit.text():
        d.to_edit.setText("N0BBB"); d.subject_edit.setText("s")
    QTest.keyClicks(d.body_edit, "Hello")
    return QDialog.DialogCode.Accepted


M.ComposeDialog.exec = fake_exec
reply = {"from_call": "N0BBB", "subject": "s", "body": "orig"}
cfg = w.config.setdefault("app", {})
w._run_compose()
check("none set: an empty message", seen["body"] == "")
cfg["signature"] = SIG
w._run_compose()
check("typing starts above it",
      w.db.get_outbox()[-1]["body"] == "Hello\n\n73, Bob N0CALL",
      w.db.get_outbox()[-1])
check("closing an untouched message does not ask to save", seen["asks"] is False)
w._run_compose(reply_to=reply)
check("reply: above the quote", w.db.get_outbox()[-1]["body"] ==
      "Hello\n\n73, Bob N0CALL\n\n--- Original ---\n> orig")
w._run_compose(reply_to=dict(reply, body=""))
check("reply to a bulletin: signature, no quote", seen["body"] == "\n\n" + SIG)
cfg["signature_on_replies"] = False
w._run_compose(reply_to=reply)
check("replies off: only the quote", seen["body"] == "\n\n--- Original ---\n> orig")
w._run_compose()
check("replies off: new messages still have it", seen["body"].endswith(SIG))
w._run_compose(draft={"id": 1, "to_call": "N0BBB", "subject": "s", "body": "as saved"})
check("a draft is left as it was saved", seen["body"] == "as saved")

base = {"user": {"callsign": "N0CALL", "name": "Bob",
                 "home_bbs": "N0CALL.ST.USA.NOAM"}, "app": {}, "bbs_list": []}
d = M.SettingsDialog(base)
check("Settings: empty at first, with a hint, replies on",
      d.e_signature.toPlainText() == "" and d.chk_sig_replies.isChecked()
      and d.e_signature.placeholderText() == SIG)
d.e_signature.setPlainText(SIG + "\n\n")
d.chk_sig_replies.setChecked(False)
d._on_accept()
check("Settings: OK keeps both", (d._cfg["app"]["signature"],
      d._cfg["app"]["signature_on_replies"]) == (SIG, False), d._cfg["app"])
check("Settings: shown again", M.SettingsDialog(d._cfg).e_signature.toPlainText() == SIG)
if len(sys.argv) > 1:
    d = M.SettingsDialog(base); d.resize(900, 880); d.show()
    d._tabs.setCurrentIndex(d._tabs.count() - 1); app.processEvents()
    d.grab().save(sys.argv[1])
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
