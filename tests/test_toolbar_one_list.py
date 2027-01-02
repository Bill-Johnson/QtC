"""The toolbar's one BBS list: name, call, transport (2026-12-31).

QtC adds the transport itself, so nobody has to put it in the name, and
Connect calls the entry exactly as saved. Real MainWindow, throwaway folder.
"""
import copy, json, os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-list-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
os.makedirs(os.path.join(sandbox, "qtc"))


def entry(transport, name="Home", call="N0CALL-1", **k):
    return dict({"name": name, "callsign": call, "transport": transport}, **k)


LIST = [entry("telnet", host="bbs.example.com", telnet_port=8010),
        entry("vara_hf", bw="2300", freq="7.1"), entry("vara_fm", bw="WIDE"),
        entry("direwolf", host="192.0.2.5", agw_port=8001, agw_radio_port=1),
        entry("soundmodem", "Club", "N0BBS-10"),
        entry("vardefm", "", "N0BBS-7", vara_host="192.0.2.6",
              vara_cmd_port=8330)]
json.dump({"user": {"callsign": "N0CALL", "home_bbs": "N0CALL"}, "app": {},
           "ptt": {}, "bulletins": {}, "bbs_list": LIST},
          open(os.path.join(sandbox, "qtc", "config.json"), "w"))
import main_window as M
from transport import bbs_entry_labels as labels, ready_bbs_entry as ready
app = M.QApplication([])
app.setStyle("Fusion")
assert str(M._APP_DIR).startswith(sandbox)
w = M.MainWindow()
w._mc_scheduler.stop()
c = w.bbs_combo
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


check("starts on the first BBS, not on nothing", c.currentIndex() == 0)
w._reload_bbs_combo()
check("   and after the list is refilled", c.currentIndex() == 0)
got = [c.itemText(i) for i in range(c.count())]
check("each says how it connects", got == [
    "Home  —  N0CALL-1  —  Telnet", "Home  —  N0CALL-1  —  VARA HF 2300",
    "Home  —  N0CALL-1  —  VARA FM WIDE", "Home  —  N0CALL-1  —  Direwolf",
    "Club  —  N0BBS-10  —  (Qt)SoundModem", "N0BBS-7  —  VardeFM"], got)
for i, e in enumerate(LIST):
    c.setCurrentIndex(i)
    a = w._get_active_bbs_entry()
    check(f"{e['transport']}: called exactly as saved",
          all(a[k] == e[k] for k in e), a)

# ── Look-alikes ──
hf = [entry("vara_hf", bw="500", freq=f) for f in ("7.1", "3.58")]
check("two bands: told apart by frequency", [x[2] for x in labels(hf)] ==
      ["VARA HF 500, 7.1 MHz", "VARA HF 500, 3.58 MHz"], labels(hf))
tn = [entry("telnet", host=h, telnet_port=8010)
      for h in ("192.0.2.1", "bbs.example.com")]
check("no frequency: told apart by address", [x[2] for x in labels(tn)] ==
      ["Telnet, 192.0.2.1:8010", "Telnet, bbs.example.com:8010"], labels(tn))
check("identical entries are fine", len(labels([hf[0], hf[0]])) == 2)

# ── Old or hand-edited entries ──
keep = copy.deepcopy(LIST[0])
ready(LIST[0])["callsign"] = "N7CHANGED"
check("the saved entry itself is never touched", LIST[0] == keep)
check("no bandwidth saved: the modem's default",
      ready(entry("vara_fm"))["bw"] == "NARROW")
check("another modem's bandwidth: the default too",
      ready(entry("vara_fm", bw="2300"))["bw"] == "NARROW")
check("packet has none", ready(entry("direwolf", bw="500"))["bw"] == "")
check("bad Telnet port", ready(entry("telnet", telnet_port="x"))["telnet_port"] == 8010)
check("Telnet with no call: the host's first word",
      ready(entry("telnet", call="", host="bbs.example.com"))["callsign"] == "BBS")
check("nothing picked", ready(None)["transport"] == "vara_hf"
      and ready(None)["callsign"] == "")

# ── Short of room ──
c.set_entries([entry("vara_hf", "A very long name for a BBS " * 3, bw="500")])
fm, tail = c.fontMetrics(), "N0CALL-1  —  VARA HF 500"
for px in (600, 400, 260):
    s = c.shown_text(px)
    check(f"{px} px: the name is cut, call and transport are not",
          s.endswith(tail) and "…" in s and fm.horizontalAdvance(s) <= px, s)
s = c.shown_text(90)
check("hardly any room: still the transport", s.endswith("500")
      and fm.horizontalAdvance(s) <= 90, s)

# ── Edit in the BBS List, then Connect: the new address is called ──
import socket, time
srv = socket.socket(); srv.bind(("127.0.0.1", 0)); srv.listen(1)
srv.settimeout(10)
M.QMessageBox.information = staticmethod(lambda *a, **k: None)
M.QMessageBox.critical = M.QMessageBox.warning = M.QMessageBox.information
w._reload_bbs_combo()
c.setCurrentIndex(0)


def edit(d):
    d._cfg["bbs_list"][0].update(
        name="Moved", host="127.0.0.1", telnet_port=srv.getsockname()[1],
        telnet_user="user", password="pw")
    d._on_accept()
    return M.QDialog.DialogCode.Accepted


M.BBSListDialog.exec = edit
w.btn_bbs_list.click()
check("edited: the list shows it", c.currentText() ==
      "Moved  —  N0CALL-1  —  Telnet", c.currentText())
w._on_connect()
try:
    peer = srv.accept()[0]
except OSError:
    peer = None
check("edited: Connect calls the new address", peer is not None)
if peer:
    peer.close()
end = time.time() + 15
while time.time() < end and not w.btn_connect.isEnabled():
    app.processEvents(); time.sleep(0.01)
w.worker = None

# ── The button, and an empty list ──
opened = []
w._on_bbs_list = lambda: opened.append(1)
w.btn_bbs_list.click()
check("BBS List… opens the BBS List window", opened == [1])
shown = []
M.QMessageBox.information = staticmethod(lambda *a, **k: shown.append(a[2]))
w.config["bbs_list"] = []
w._reload_bbs_combo()
w.show()
w.grab()
w._on_connect()
check("empty list: Connect says to add one", shown and "BBS List…" in shown[0]
      and getattr(w, "worker", None) is None and w.btn_connect.isEnabled(), shown)
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
