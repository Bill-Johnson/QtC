"""Pop-ups make sense without their title, which macOS never shows
(2026-12-31). PTT alerts share the connection-error pop-up and must keep
their own words: "the radio may still be transmitting" is not a connection
problem. Throwaway data folder; nothing on the air.
"""
import ast, os, sys, json, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sandbox = tempfile.mkdtemp(prefix="qtc-popups-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
os.makedirs(os.path.join(sandbox, "qtc"))
json.dump({
    "user": {"callsign": "N0CALL", "name": "Pat", "home_bbs": "N0BBS"},
    "app": {"page_limit": 20}, "mail_call": {"enabled": False},
    "bulletins": {"check_on_connect": False, "subscriptions": []},
    "bbs_list": [{"name": "T", "callsign": "N0BBS-1", "transport": "telnet",
                  "host": "127.0.0.1", "telnet_port": 8010}],
}, open(os.path.join(sandbox, "qtc", "config.json"), "w"))

import main_window as M
from PyQt6.QtWidgets import QApplication
app = QApplication([])
fails = 0


def check(name, ok, extra=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + (f"  {extra}" if extra else ""))


shown = []
for kind in ("critical", "warning", "information"):
    setattr(M.QMessageBox, kind,
            staticmethod(lambda parent, title, text, *a, **k: shown.append(text)))

# 1. Connection error, through the real handler
w = M.MainWindow()
w._on_error("timed out")
check("connection error says what it is",
      shown == ["QtC had a connection problem:\n\ntimed out"], shown)
shown.clear()

# 2. Every alert text ptt.py can send stays word for word
src = open(os.path.join(ROOT, "ptt.py"), encoding="utf-8").read()
alerts = []
for node in ast.walk(ast.parse(src)):
    if (isinstance(node, ast.Assign) and isinstance(node.value, ast.JoinedStr)
            and getattr(node.targets[0], "id", "") == "msg"):
        alerts.append("".join(v.value if isinstance(v, ast.Constant) else "X"
                              for v in node.value.values))
check("found ptt.py's alerts", len(alerts) >= 3, len(alerts))
check("one is the CAT 'could not unkey'",
      any(a.startswith("X could not unkey the radio") for a in alerts))
for a in alerts + ["PTT port '/dev/x' did not open: busy.",
                   "PTT: could not reach flrig at h:1: refused."]:
    check("PTT alert unchanged", M.error_popup_text(a) == a, a[:60])

# 3. Settings
dlg = M.SettingsDialog(w.config, w)
dlg._bull_refresh_failed("timed out")
check("category refresh says what failed",
      shown == ["The category list couldn't be refreshed:\n\ntimed out"], shown)
shown.clear()
dlg._bull_refresh_failed(None)
check("cancelled refresh stays quiet", shown == [])
dlg.e_callsign.setText("")
dlg._on_accept()
check("blank callsign names the tab",
      len(shown) == 1 and "My Station tab" in shown[0], shown)

# 4. Already running
check("Mac: Dock", "in the Dock" in M.already_running_text("darwin"))
for plat in ("linux", "win32"):
    check(f"{plat}: taskbar", "on your taskbar" in M.already_running_text(plat))

print("FAILED" if fails else "ALL PASS", fails, flush=True)
os._exit(1 if fails else 0)
