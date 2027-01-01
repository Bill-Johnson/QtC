"""The "saved to outbox" pop-up (2026-12-31): same for a new message, a
reply and an opened draft, and "Do not show this again" leaves only the
status line. Real pop-up, throwaway data folder; nothing on the air."""
import os, sys, json, tempfile, types
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sandbox = tempfile.mkdtemp(prefix="qtc-queued-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMessageBox
import main_window as M
import config as CFG
app = QApplication([])
app.setStyle("Fusion")
assert str(M._APP_DIR).startswith(sandbox)
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


w = M.MainWindow()
w.show()
app.processEvents()
# Compose itself is covered elsewhere: here it is always finished with OK.
w._run_compose = lambda reply_to=None, draft=None: {"to_call": "N0BBB"}
w.db.save_to_inbox(types.SimpleNamespace(
    msg_number=1, date="31-Dec", msg_type="P", status="N", to_call="N0CALL",
    from_call="N0BBB", subject="hi", body="x", size=1, downloaded=True), "A")
draft_id = w.db.save_draft("N0BBB", "d", "x")
SHOT = sys.argv[1] if len(sys.argv) > 1 else None


def run(step, tick=False):
    """Run one step, press OK on the pop-up if there is one."""
    w.status_label.setText("")
    shown = []

    def look():
        box = app.activeModalWidget()
        if isinstance(box, QMessageBox) and not box.property("answered"):
            box.setProperty("answered", True)
            shown.append(box.text())
            if len(shown) > 5:
                sys.stdout.flush(); os._exit(3)
            box.checkBox().setChecked(tick)
            if SHOT and tick:
                box.grab().save(SHOT)
            QTest.mouseClick(box.button(QMessageBox.StandardButton.Ok),
                             Qt.MouseButton.LeftButton)
    t = QTimer(); t.timeout.connect(look); t.start(20)
    step()
    t.stop()
    return shown, w.status_label.text()


def reply():
    w._current_row_id, w._current_row_folder = w.db.get_inbox()[0]["id"], "inbox"
    w._on_reply()


def open_draft():
    w._current_row_id, w._current_row_folder = draft_id, "drafts"
    w._on_reply()


steps = {"new message": w._on_new_message, "reply": reply, "draft": open_draft}
for name, step in steps.items():
    shown, status = run(step)
    check(f"{name}: one pop-up, names the call",
          len(shown) == 1 and "N0BBB saved to outbox" in shown[0], shown)
light = w.conn_light.styleSheet()
w._set_status("Connecting…", connecting=True)
amber = w.conn_light.styleSheet()
shown, _ = run(w._on_new_message, tick=True)
check("ticked: shown this last time", len(shown) == 1)
check("the connection light is left alone",
      w.conn_light.styleSheet() == amber != light)
check("saved", json.load(open(CFG._CONFIG_PATH))["app"]["show_queued_note"] is False)
for name, step in steps.items():
    shown, status = run(step)
    check(f"{name}: no pop-up, status line says it",
          not shown and "N0BBB saved to outbox" in status, (shown, status))
d = M.SettingsDialog(w.config)
check("Settings shows it off", not d.chk_queued_note.isChecked())
check("the send question is a separate setting", d.chk_ask_send.isChecked())
w.config["app"]["show_queued_note"] = True
check("turned back on: shown again", len(run(w._on_new_message)[0]) == 1)
cfg = {"user": {"callsign": "N0CALL", "home_bbs": "N0CALL.ST.USA.NOAM"},
       "app": {}, "bbs_list": []}
d = M.SettingsDialog(cfg)
check("on by default", d.chk_queued_note.isChecked())
d.chk_queued_note.setChecked(False)
d._on_accept()
check("OK in Settings keeps the choice", d._cfg["app"]["show_queued_note"] is False)
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
