"""The status bar shows the link's speed and S/N while connected.

Found 2026-12-19 while checking the manual: the label had never shown.
_on_log waited for a "[BITRATE]" tag that no transport ever wrote; the
modems' lines arrive as "[RX-CMD] BITRATE (1)  566 bps TX" and
"[RX-CMD] SN 25.6". The same miss left the bulletin download estimate
at 0 bps.

The lines below are copied from Bill's on-air debug logs:
VARA FM 12-06, VARA HF 12-06, Data2G 12-12.

Builds the real MainWindow offscreen in a throwaway data folder.
"""
import os, sys, json, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_FONTDIR",
                          os.path.join(os.environ.get("WINDIR", r"C:\Windows"),
                                       "Fonts"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sandbox = tempfile.mkdtemp(prefix="qtc-linkstats-")
cfg_path = os.path.join(sandbox, "config.json")
json.dump({
    "user": {"callsign": "N0CALL", "home_bbs": ""},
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
CFG._CONFIG_PATH = cfg_path
CFG._CONFIG_BAK  = cfg_path + ".bak"
from transport import parse_link_stat, format_link_stats
from PyQt6.QtWidgets import QApplication
app = QApplication([])

fails = total = 0
def check(name, cond, detail=""):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}" +
          (f"   {detail}" if detail and not cond else ""))


# --- the parser (transport.py, Qt-free) ---
check("1 VARA FM BITRATE line",
      parse_link_stat("BITRATE (1)  566 bps TX") == ("bps", 566))
check("2 VARA HF BITRATE line",
      parse_link_stat("BITRATE (5)  177 bps RX") == ("bps", 177))
check("3 Data2G BITRATE line, two-digit level",
      parse_link_stat("BITRATE (10)  884 bps RX") == ("bps", 884))
check("4 SN with a decimal",
      parse_link_stat("SN 25.6") == ("sn", 25.6))
check("5 negative SN (weak HF)",
      parse_link_stat("SN -3.5") == ("sn", -3.5))
check("6 other command lines are not stats",
      all(parse_link_stat(s) is None for s in
          ("OK", "IAMALIVE", "PTT ON", "BUFFER 120", "CONNECTED KC9MTP KC9MTP-1 500",
           "UNENCRYPTED LINK", "SNOOZE 3")))
check("7 formatting",
      format_link_stats({"bps": 566, "sn": 25.6}) == "566 bps  ·  S/N 25.6 dB",
      format_link_stats({"bps": 566, "sn": 25.6}))

# --- the window ---
w = M.MainWindow()
w.show()
app.processEvents()
lbl = w._vara_info_label

check("8 hidden before any link", not lbl.isVisibleTo(w))

w._on_log("[RX-CMD] BITRATE (1)  566 bps TX")
check("9 a BITRATE line shows the speed",
      lbl.isVisibleTo(w) and lbl.text() == "566 bps", repr(lbl.text()))

w._on_log("[RX-CMD] SN 25.6")
check("10 an SN line adds S/N and keeps the speed",
      lbl.text() == "566 bps  ·  S/N 25.6 dB", repr(lbl.text()))

w._on_log("[RX-CMD] BITRATE (10)  884 bps RX")
check("11 a new speed replaces the old, S/N stays",
      lbl.text() == "884 bps  ·  S/N 25.6 dB", repr(lbl.text()))
check("12 the bulletin estimate gets the speed",
      w._last_link_bps == 884, str(w._last_link_bps))

w._on_log("[RX] SN 99 is not a modem line")
w._on_log("[RX-CMD] IAMALIVE")
check("13 BBS text and heartbeats leave it alone",
      lbl.text() == "884 bps  ·  S/N 25.6 dB", repr(lbl.text()))

w._on_disconnected()
app.processEvents()
check("14 disconnect hides and clears it",
      not lbl.isVisibleTo(w) and lbl.text() == "" and w._link_stats == {})

w._on_log("[RX-CMD] SN 12.0")
check("15 next link starts fresh (no old speed)",
      lbl.text() == "S/N 12.0 dB", repr(lbl.text()))

w.close()
w.deleteLater()
app.processEvents()
print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
