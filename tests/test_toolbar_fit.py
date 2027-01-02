"""Everything in the toolbar shows at QtC's smallest window (2026-12-31).

One row needed 1305 px; QtC opens at 1120 and can be 920, where Qt hid
Disconnect behind a small ». Now two rows, and no Abort button: a typed
`a` stops a download instead. Real MainWindow, throwaway folder.
"""
import json, os, sys, tempfile, types
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-fit-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
os.makedirs(os.path.join(sandbox, "qtc"))


def entry(name, transport, **k):
    return dict({"name": name, "callsign": "N0CALL-10", "transport": transport,
                 "host": "192.168.100.150", "telnet_port": 18010,
                 "bw": "", "freq": "7.1"}, **k)


LIST = [entry("A long name for a Telnet BBS", "telnet"),
        entry("HF", "vara_hf", bw="2300"), entry("FM", "vara_fm", bw="NARROW"),
        entry("Packet", "direwolf"), entry("SM", "soundmodem")]
json.dump({"user": {"callsign": "N0CALL", "home_bbs": "N0CALL"}, "app": {"dark_mode": len(sys.argv) > 3},
           "ptt": {}, "bulletins": {}, "bbs_list": LIST},
          open(os.path.join(sandbox, "qtc", "config.json"), "w"))
import main_window as M
from PyQt6.QtCore import QPoint
app = M.QApplication([])
app.setStyle("Fusion")
if len(sys.argv) > 2:       # the desktop's font size, for trying others
    f = app.font(); f.setPointSize(int(sys.argv[2])); app.setFont(f)
assert str(M._APP_DIR).startswith(sandbox)
if len(sys.argv) > 3:
    M._apply_dark_palette(app)
w = M.MainWindow()
w._mc_scheduler.stop()
w.show()
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


def spin(n=8):
    for _ in range(n):
        app.processEvents()


def missing():
    """What the user can't see, or can see only part of."""
    out = []
    for n in ("bbs_combo", "btn_bbs_list", "view_combo", "btn_connect",
              "btn_disconnect", "conn_light", "conn_label"):
        b = getattr(w, n)
        right = b.mapTo(w, QPoint(b.width(), 0)).x()
        if not b.isVisible() or right > w.width():
            out.append(n)
    shown = w.bbs_combo.shown_text(w.bbs_combo.width() - 30)
    if not shown.endswith(w.bbs_combo.currentData(w.bbs_combo.PARTS)[2]):
        out.append("the transport")
    return out


LONG = "Connected to N0CALL-10 and then a great deal more text " * 4
for e in LIST:
    w.bbs_combo.setCurrentIndex(LIST.index(e))
    for status in ("Ready", LONG):
        w._set_status(status, connected=True)
        w.resize(w.minimumWidth(), w.minimumHeight())
        spin()
        check(f"{e['transport']}, {'long' if status is LONG else 'short'} "
              "status: all shows", w.width() == 920 and not missing(),
              (w.width(), missing()))
check("the whole status text is kept, only its drawing is shortened",
      w.conn_label.text() == LONG)
for width in (920, 1120, 1600):
    w.resize(width, 620)
    spots, rows = set(), set()
    for i in range(len(LIST)):
        w.bbs_combo.setCurrentIndex(i); spin()
        at = {n: getattr(w, n).mapTo(w, QPoint(0, 0)) for n in
              ("bbs_combo", "btn_connect", "btn_disconnect", "view_combo")}
        spots.add((at["btn_connect"].x(), at["btn_disconnect"].x()))
        rows.add(at["bbs_combo"].y() < at["view_combo"].y()
                 and abs(at["bbs_combo"].y() - at["btn_connect"].y()) < 6)
    end = at["btn_disconnect"].x() + w.btn_disconnect.width()
    check(f"{width} px: Connect and Disconnect stay put at the right end",
          len(spots) == 1 and width - end < 12, (spots, end))
    check(f"{width} px: connecting on the top row, the view list below",
          rows == {True}, rows)

# ── Typed `a` in Terminal view, where there's no button ──
aborts, sent = [], []
w.worker = types.SimpleNamespace(
    session=object(), do_abort=lambda: aborts.append(1),
    do_terminal_send=sent.append)
w._on_terminal_cmd("a")
check("nothing downloading: `a` goes to the BBS", sent == ["a"] and not aborts)
w._on_progress("downloading", 2, 5, "message 12")
w._on_terminal_cmd("L")
check("any other command is still sent", sent == ["a", "L"] and not aborts)
w._on_terminal_cmd(" A ")
check("downloading: `a` stops it, and isn't sent as well",
      aborts == [1] and sent == ["a", "L"] and not w._mail_downloading)
w._on_progress("downloading", 3, 5, "message 13")
quick = [b for b in w.terminal.findChildren(M.QPushButton) if b.text() == "A"]
quick[0].click()
check("the A quick button stops it too", aborts == [1, 1] and sent == ["a", "L"])
w._on_progress("sending", 1, 2, "to N0XYZ")
w._on_terminal_cmd("a")
check("sending: `a` is an ordinary command", sent[-1] == "a" and aborts == [1, 1])
if len(sys.argv) > 1:
    w._on_progress("done", 0, 0, "")
    for i, width in enumerate((920, 1120)):
        w.bbs_combo.setCurrentIndex(i)
        w.btn_connect.setEnabled(not i)
        w.btn_disconnect.setEnabled(bool(i))
        w._set_status("Connected to N0CALL-10" if i else "Ready — not connected",
                      connected=bool(i))
        w.resize(width, 620); spin()
        w.grab().save(f"{sys.argv[1]}{i}.png")
print("FAILURES:", fails or "none")
sys.stdout.flush()
os._exit(1 if fails else 0)
