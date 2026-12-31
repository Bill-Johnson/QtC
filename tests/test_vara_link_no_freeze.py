"""No blocking VARA link on the GUI thread (2026-12-17).

On Windows a refused localhost connect waits out the 2 s timeout per
port (Linux refuses at once), so with VARA closed the window froze ~4 s
on Settings → OK, a BBS switch, a BW change and the end of a session,
and ~8 s at start-up (measured on the HP). Every idle open now goes
through the background re-link.

This builds the real MainWindow with a VARA entry, replaces
VaraControl.open with a stand-in that records which thread called it
(and "links" without touching the network), then drives each of those
paths and checks: never the GUI thread, and the BW still reaches VARA
once the link is up. Throwaway data folder; nothing on the air.
"""
import os, sys, json, tempfile, threading, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sandbox = tempfile.mkdtemp(prefix="qtc-vara-link-")
os.environ["XDG_DATA_HOME"] = sandbox
os.environ["APPDATA"] = sandbox
os.makedirs(os.path.join(sandbox, "qtc"))
cfg = {
    "user": {"callsign": "N0CALL", "name": "Pat", "home_bbs": ""},
    "app": {"page_limit": 20},
    "mail_call": {"enabled": False},
    "bulletins": {"check_on_connect": False, "subscriptions": []},
    "bbs_list": [
        {"name": "HF", "callsign": "N0BBS-1", "transport": "vara_hf", "bw": "500"},
        {"name": "FM", "callsign": "W1XYZ-1", "transport": "vara_fm", "bw": "WIDE"},
    ],
}
json.dump(cfg, open(os.path.join(sandbox, "qtc", "config.json"), "w"))

import main_window as M
import transport as T
from PyQt6.QtWidgets import QApplication
app = QApplication([])
MAIN = threading.main_thread()

calls = []          # (on_gui_thread, args)
bw_sent = []


def fake_open(self, gen=None):
    calls.append(threading.current_thread() is MAIN)
    if gen is not None and gen != self.gen:
        return False
    self._sock = object()            # "linked"
    return True


def fake_close(self):
    self._sock = None
    self._data_sock = None


T.VaraControl.open = fake_open
T.VaraControl.close = fake_close
T.VaraControl.set_bandwidth = lambda self, bw: bw_sent.append(bw) or True

fails = []
def check(name, cond, extra=""):
    print(("  ok   " if cond else "  FAIL ") + name +
          (f"  {extra!r}" if extra and not cond else ""))
    if not cond:
        fails.append(name)


def spin(secs):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.02)


w = M.MainWindow()
spin(3.0)
check("start-up: no open on the GUI thread", not any(calls), calls)
check("start-up: linked in the background", calls and w._vara_ctrl.is_open)
check("start-up: BW sent once linked", bw_sent, bw_sent)


def path(name, fn):
    w._vara_ctrl._sock = None        # VARA "went away"
    w._vara_was_linked = False
    calls.clear(); bw_sent.clear()
    t0 = time.monotonic()
    fn()
    took = time.monotonic() - t0
    spin(3.0)
    check(f"{name}: returns at once", took < 0.5, round(took, 2))
    check(f"{name}: no open on the GUI thread", not any(calls), calls)
    check(f"{name}: linked again in the background",
          calls and w._vara_ctrl.is_open, calls)
    check(f"{name}: BW sent once linked", bw_sent, bw_sent)


path("BBS switch", lambda: w.bbs_combo.setCurrentIndex(1))
path("Settings → OK (re-apply entry)",
     lambda: w._on_combo_changed(w.bbs_combo.currentIndex()))
path("BW change", lambda: w._vara_set_bw(w.bw_combo.currentText()))
path("end of a session", w._on_disconnected)
path("recovery after an error", lambda: w._vara_recover(w._vara_ctrl.gen))

w._vara_ctrl._sock = object()
w._vara_was_linked = True
bw_sent.clear()
w._vara_set_bw("2300")
check("already linked: BW change goes straight out", bw_sent == ["2300"], bw_sent)

w.close()
print("FAILURES: " + (", ".join(fails) if fails else "none"))
sys.stdout.flush()
os._exit(1 if fails else 0)
