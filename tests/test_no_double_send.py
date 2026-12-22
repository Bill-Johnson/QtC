#!/usr/bin/env python3
"""An Outbox message must go to the BBS once, however the sends overlap.

Seen on air 2026-11-18: the Mail view connect asked
"1 message(s) waiting in outbox — send now?", Yes started the send, and
a Send / Receive press three seconds later queued the same message again
— its row stays 'pending' until the BBS confirms it. The BBS stored it
twice. Offscreen, throwaway data folder, fake worker.
"""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_tmp = tempfile.mkdtemp(prefix="qtc-dblsend-")
os.environ["XDG_DATA_HOME"] = _tmp
os.environ["APPDATA"] = _tmp
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from PyQt6.QtWidgets import QApplication, QMessageBox
app = QApplication(sys.argv)
import main_window as mw
assert mw._APP_DIR.startswith(_tmp), mw._APP_DIR

fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"   [{extra}]" if extra and not cond else ""))
    if not cond:
        fails.append(name)

QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)


class _Sig:
    def emit(self, *a):
        pass


class FakeWorker:
    def __init__(self):
        self.session = object()
        self.sends = []
        self.mail_checks = 0
        self.sig_progress = _Sig()

    def do_send(self, to_call, subject, body, msg_type, at_bbs, index=1, total=1):
        self.sends.append((to_call, subject))

    def do_mail_check(self, new_only=True):
        self.mail_checks += 1


w = mw.MainWindow()
w._auto_disconnect_if_done = lambda: None
w.db.queue_outgoing(to_call="N0CALL", subject="Outbox test 1", body="hello", msg_type="P")


def fresh(auto_run=False):
    w.worker = FakeWorker()
    w._sr_active = False
    w._sending_batch = False
    w._auto_run_active = auto_run     # True = QtC drives (Mail view connect)
    w._mc_session_owned = False
    w._lc_refresh = None


_logged = []
_orig_dbg_append = w.debug_view.append
w.debug_view.append = lambda t, *a: (_logged.append(t), _orig_dbg_append(t, *a))


# ── 1. Mail view connect's "send now?" then Send / Receive while it is
#       sending. Since 2026-12-06 the press is ignored outright: QtC is
#       driving the session and hangs up by itself (G4).
fresh(auto_run=True)
w._on_send_outbox()                  # the connect flow, answered Yes
_logged.clear()
w._on_send_receive()                 # the press, 3 s later
check("message queued once", len(w.worker.sends) == 1, w.worker.sends)
check("press ignored, no S/R chain", not w._sr_active)
check("press logged as ignored",
      any("Connect is already checking mail — press ignored" in x
          for x in _logged), _logged)
w._on_send_result(True, "N0CALL")    # BBS confirms
check("no extra mail check", w.worker.mail_checks == 0, w.worker.mail_checks)
check("outbox empty, one in Sent",
      len(w.db.get_pending_outbox()) == 0 and len(w.db.get_sent()) == 1)

# ── 1b. Terminal-view session: the press still joins a running batch ─
w.db.queue_outgoing(to_call="N0CALL", subject="Outbox test 1b", body="hello", msg_type="P")
fresh(auto_run=False)
w._on_send_outbox()
w._on_send_receive()
check("terminal: message queued once", len(w.worker.sends) == 1, w.worker.sends)
check("terminal: Send / Receive joined the batch", w._sr_active)
w._on_send_result(True, "N0CALL")
check("terminal: then the mail check ran", w.worker.mail_checks == 1,
      w.worker.mail_checks)

# ── 1c. Mail view connect still running its LM (nothing queued): a press
#        must not start a second LM (2026-12-06, lm sent twice on Telnet)
fresh(auto_run=True)
_logged.clear()
w._on_send_receive()
check("connect run: no second LM", w.worker.mail_checks == 0, w.worker.mail_checks)
check("connect run: no S/R flag left", not w._sr_active)

# ── 1d. Mail-Call and Refresh now say who is busy ───────────────────
fresh(auto_run=True); w._mc_session_owned = True; _logged.clear()
w._on_send_receive()
check("Mail-Call press ignored + named",
      w.worker.mail_checks == 0 and
      any("Mail-Call is already checking mail" in x for x in _logged), _logged)
fresh(auto_run=True); w._lc_refresh = {}; _logged.clear()
w._on_send_receive()
check("Refresh now press ignored + named",
      w.worker.mail_checks == 0 and
      any("Refresh now is already fetching the category list" in x
          for x in _logged), _logged)
w._lc_refresh = None

# ── 2. Send / Receive first, then the Outbox button ──────────────────
w.db.queue_outgoing(to_call="N0CALL", subject="Outbox test 2", body="hello", msg_type="P")
fresh()
w._on_send_receive()
w._on_send_outbox()
check("S/R first, then Outbox: still once", len(w.worker.sends) == 1, w.worker.sends)
w._on_send_result(True, "N0CALL")
check("…mail check once", w.worker.mail_checks == 1, w.worker.mail_checks)

# ── 3. a link drop mid-send clears the flag ──────────────────────────
w.db.queue_outgoing(to_call="N0CALL", subject="Outbox test 3", body="hello", msg_type="P")
fresh()
w._auto_run_active = True
w._on_send_outbox()
w._on_disconnected()
check("drop clears the sending flag", w._sending_batch is False)
check("drop clears the QtC-driving flag", w._auto_run_active is False)
w.worker = FakeWorker()
w._on_send_outbox()
check("the next send goes out", len(w.worker.sends) == 1, w.worker.sends)

# ── 4. two messages to the SAME call: the right row is marked sent ───
#      (matched by the To call until 2026-12-21: first failed + second
#      sent = the first was marked sent and lost, the second went twice)
def two():
    for r in w.db.get_pending_outbox():
        w.db.mark_sent(r["id"])
    for s in ("Twin A", "Twin B"):
        w.db.queue_outgoing(to_call="N0CALL", subject=s, body="hello", msg_type="P")
    fresh()
    w._on_send_outbox()

def waiting():
    return [r["subject"] for r in w.db.get_pending_outbox()]

two()
order = [s for _to, s in w.worker.sends]
w._on_send_result(False, "N0CALL")
w._on_send_result(True, "N0CALL")
check("same call, first fails: the failed one stays", waiting() == order[:1], waiting())
two()
order = [s for _to, s in w.worker.sends]
w._on_send_result(True, "N0CALL")
w._on_send_result(False, "N0CALL")
check("same call, second fails: the failed one stays", waiting() == order[1:], waiting())
two()
w._on_send_result(True, "N0CALL")
w._on_send_result(True, "N0CALL")
check("same call, both sent: Outbox empty", waiting() == [], waiting())
two()
w._on_disconnected()
check("drop forgets the batch's rows", not getattr(w, "_send_rows", None))

print("FAILURES:", len(fails))
sys.exit(1 if fails else 0)
