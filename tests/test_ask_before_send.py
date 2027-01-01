"""The "send now?" question at the end of a connect (2026-12-31): asked
once, "Do not ask again" counts only with Yes, and a Terminal-view session
never sends by itself. Real pop-up, throwaway data folder, fake worker."""
import os, sys, json, tempfile, types
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sandbox = tempfile.mkdtemp(prefix="qtc-ask-")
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
sent, ended, asked, has_box = [], [], [], []
w._on_send_outbox = lambda: sent.append(1)
w._auto_disconnect_if_done = lambda: ended.append(1)
w._start_bulletin_stage = lambda: None
w._begin_bulletin_check = lambda subs: None
w._auto_category_update_due = lambda: False
w.config.setdefault("user", {})["home_bbs"] = "N0CALL.#X.ST.USA.NOAM"
HOME, OTHER = {"callsign": "N0CALL-1"}, {"callsign": "N0OTH-7"}
w.worker = types.SimpleNamespace(session=object(), bbs_entry=HOME)
w.db.queue_outgoing(to_call="N0CALL", subject="t", body="x")
SHOT = sys.argv[1] if len(sys.argv) > 1 else None


def run(step, answer=None, tick=False, terminal=False, mailcall=False):
    """Run one connect ending; answer the pop-up like a user, if it shows."""
    for seen in (sent, ended, asked, has_box):
        seen.clear()
    w._mc_session_owned, w._login_only_connect = mailcall, terminal
    w._sr_active = False

    def look():
        box = app.activeModalWidget()
        # Each pop-up once: on a Mac, Escape takes 100 ms to close it.
        if not isinstance(box, QMessageBox) or box.property("answered"):
            return
        box.setProperty("answered", True)
        asked.append(box.text())
        if len(asked) > 5:
            sys.stdout.flush(); os._exit(3)
        has_box.append(box.checkBox() is not None)
        if box.checkBox():
            box.checkBox().setChecked(tick)
        if SHOT:
            box.grab().save(SHOT + ("-home.png" if box.checkBox() else "-other.png"))
        if answer == "esc":
            QTest.keyClick(box, Qt.Key.Key_Escape)
        else:
            QTest.mouseClick(box.button(answer or QMessageBox.StandardButton.No),
                             Qt.MouseButton.LeftButton)
    t = QTimer(); t.timeout.connect(look); t.start(20)
    step()
    t.stop()
    return len(sent), len(asked), len(ended)


Y, N = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No
saved = lambda: json.load(open(CFG._CONFIG_PATH)).get("app", {}).get("ask_before_send", True)
got_mail = lambda: w._on_download_done(1)

check("asks by default; Yes sends", run(w._prompt_outbox, Y) == (1, 1, 0))
check("No: not sent, session ends", run(w._prompt_outbox, N) == (0, 1, 1))
r = run(got_mail, N)
check("after new mail, No is asked only once", r == (0, 1, 1), r)
r = run(got_mail, Y)
check("after new mail, Yes sends once", r == (1, 1, 0), r)
check("ticked + No changes nothing",
      run(w._prompt_outbox, N, tick=True) == (0, 1, 1) and saved() is True)
check("ticked + Escape changes nothing",
      run(w._prompt_outbox, "esc", tick=True) == (0, 1, 1) and saved() is True)
check("Mail-Call sends without asking",
      run(w._prompt_outbox, mailcall=True) == (1, 0, 0))
check("ticked + Yes sends and is saved",
      run(w._prompt_outbox, Y, tick=True) == (1, 1, 0) and saved() is False)
check("next connect sends without asking", run(got_mail) == (1, 0, 0))
check("the log says why", "Asking is off in Settings" in w.debug_view.toPlainText()
      if hasattr(w.debug_view, "toPlainText") else True)
r = run(w._prompt_outbox, N, terminal=True)
check("a Terminal-view session still asks", r[0] == 0 and r[1] == 1, r)

# ── Which BBS (asking is off here) ──
w.worker.bbs_entry = OTHER
r = run(got_mail, N, tick=True)
check("not the Home BBS: asks even with asking off", r == (0, 1, 1), r)
check("it names the BBS and says it isn't Home",
      "Send to N0OTH-7 now?" in asked[0]
      and "not your Home BBS (N0CALL)" in asked[0], asked)
check("no Do not ask again there", has_box == [False])
check("Yes sends", run(got_mail, Y) == (1, 1, 0) and saved() is False)
check("Mail-Call still sends without asking",
      run(w._prompt_outbox, mailcall=True) == (1, 0, 0))
home, w.config["user"]["home_bbs"] = w.config["user"]["home_bbs"], ""
check("no Home BBS set: asking off is honored", run(got_mail) == (1, 0, 0))
w.config["user"]["home_bbs"] = home
w.worker.bbs_entry = HOME
w._get_active_bbs_entry = lambda: OTHER      # toolbar changed mid-session
check("goes by the live connection, not the toolbar",
      run(w._prompt_outbox) == (1, 0, 0))

# ── Settings → App ──
d = M.SettingsDialog(w.config)
check("Settings shows it off", not d.chk_ask_send.isChecked())
d.chk_ask_send.setChecked(True)
w.config["app"]["ask_before_send"] = True
check("turned back on: asks again", run(w._prompt_outbox, N) == (0, 1, 1))
check("Home BBS: named, with the box", "Send to N0CALL-1 now?" in asked[0]
      and "not your Home" not in asked[0] and has_box == [True], asked)
w.config["app"]["ask_before_send"] = "junk"
check("an odd saved value asks", run(w._prompt_outbox, N)[1] == 1)
w.config["app"].pop("ask_before_send")
check("missing (an older config) asks, and Settings shows it on",
      run(w._prompt_outbox, N)[1] == 1
      and M.SettingsDialog(w.config).chk_ask_send.isChecked())

cfg = {"user": {"callsign": "N0CALL", "home_bbs": "N0CALL.ST.USA.NOAM"},
       "app": {}, "bbs_list": []}
d = M.SettingsDialog(cfg)
d.chk_ask_send.setChecked(False)
d._on_accept()
check("OK in Settings keeps the choice", d._cfg["app"]["ask_before_send"] is False)
if len(sys.argv) > 2:
    d = M.SettingsDialog(cfg); d.resize(820, 760); d.show()
    d._tabs.setCurrentIndex(d._tabs.count() - 1); app.processEvents()
    d.grab().save(sys.argv[2])
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
