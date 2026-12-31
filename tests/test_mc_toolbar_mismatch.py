"""A Mail-Call run must not depend on what the toolbar was left on.

Bill, 2026-12-23: the busy check read the modem of whatever BBS the
toolbar was on, and hand edits in the toolbar (callsign, mode, bandwidth,
Telnet host) went into the unattended call. Real MainWindow against
stand-in modems on localhost; _on_connect is recorded, never run.
"""
import os, sys, json, socket, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-mc-toolbar-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox
os.makedirs(os.path.join(sandbox, "qtc"))


class Modem:
    """Reports its busy state to each new client, as VARA HF does."""
    def __init__(self, busy, delay=0.0):
        self.busy, self.delay = busy, delay
        self.keep = []
        while True:
            a, b = socket.socket(), socket.socket()
            a.bind(("127.0.0.1", 0))
            self.port = a.getsockname()[1]
            try:
                b.bind(("127.0.0.1", self.port + 1))
                break
            except OSError:
                a.close(); b.close()
        for s, cmd in ((a, True), (b, False)):
            s.listen(5)
            threading.Thread(target=self._run, args=(s, cmd),
                             daemon=True).start()

    def _run(self, srv, cmd):
        while True:
            c, _ = srv.accept()
            self.keep.append(c)
            if cmd and self.busy:
                time.sleep(self.delay)
                c.sendall(b"BUSY ON\r")


busy, free = Modem(True, delay=0.4), Modem(False)
dead = socket.socket(); dead.bind(("127.0.0.1", 0))   # bound, not listening


def vara(call, port, transport="vara_hf", bw="500"):
    return {"name": call, "callsign": call, "transport": transport,
            "freq": "", "bw": bw, "host": "", "vara_host": "127.0.0.1",
            "vara_cmd_port": port}


ON_BUSY = vara("N0BBS-1", busy.port)
ON_FREE = vara("N0BBS-2", free.port, "data2g")
NO_BW   = vara("N0BBS-3", free.port, "data2g", bw="")
ON_DEAD = vara("N0BBS-4", dead.getsockname()[1])
TELNET  = {"name": "T", "callsign": "N0BBS-5", "transport": "telnet",
           "host": "home.example", "telnet_port": 8010}
PACKET  = {"name": "P", "callsign": "N0BBS-6", "transport": "direwolf",
           "host": "127.0.0.1", "agw_port": 8000, "agw_radio_port": 0}
LIST = [ON_BUSY, ON_FREE, NO_BW, ON_DEAD, TELNET, PACKET]
json.dump({"user": {"callsign": "N0CALL", "home_bbs": "N0BBS"}, "app": {},
           "ptt": {}, "bulletins": {}, "bbs_list": LIST,
           "mail_call": {"enabled": True, "schedule_mode": "custom",
                         "custom_times": []}},
          open(os.path.join(sandbox, "qtc", "config.json"), "w"))

import main_window as M
app = M.QApplication([])
M.MainWindow.MC_LISTEN_SECS = 1
M.MainWindow.MC_LINK_WAIT_SECS = 2
w = M.MainWindow()
calls, log = [], []
w._on_connect = lambda: calls.append(w._get_active_bbs_entry())
real_log = w._on_log
w._on_log = lambda line: (log.append(line), real_log(line))
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {detail}"))


def spin(secs, until=lambda: False):
    end = time.time() + secs
    while time.time() < end and not until():
        app.processEvents()
        time.sleep(0.01)


def run(entry, toolbar, edit=None, during=None):
    """Fire a slot; returns the call made, or None if it held off."""
    w._mc_end_retry()
    w.btn_connect.setEnabled(True)
    w.bbs_combo.setCurrentIndex(LIST.index(toolbar))
    spin(0.7)
    if edit:
        edit()
    calls.clear(); log.clear()
    w._mc_handle_fire(entry)
    if during:
        spin(0.3); during()
    spin(5, lambda: calls or w._mc_retry_pending or w._mc_active_entry is None)
    return calls[0] if calls else None


def same(got, saved):
    return got is not None and all(
        got.get(k) == saved[k] for k in saved if k != "name")


check("toolbar on a clear modem, own modem busy: holds off",
      run(ON_BUSY, ON_FREE) is None and w._mc_retry_pending, calls)
check("  and the wait is the normal busy retry",
      any("channel busy (try 1/5)" in l for l in log), log)
check("toolbar on Telnet, own modem busy: holds off",
      run(ON_BUSY, TELNET) is None and w._mc_retry_pending, calls)
check("toolbar on a busy modem, own modem clear: calls",
      same(run(ON_FREE, ON_BUSY), ON_FREE), calls)
check("toolbar already right, busy: holds off",
      run(ON_BUSY, ON_BUSY) is None and w._mc_retry_pending, calls)
w._mc_retry_deadline = M.datetime.now()
w.bbs_combo.setCurrentIndex(LIST.index(ON_FREE)); log.clear()
spin(6, lambda: calls or any("try 2/5" in l for l in log))
check("a retry checks its own modem too",
      not calls and any("channel busy (try 2/5)" in l for l in log), log)

check("typed callsign is not called",
      same(run(ON_FREE, ON_FREE, lambda: w.call_edit.setText("W1WRONG")),
           ON_FREE), calls)
check("changed bandwidth is not used",
      same(run(ON_FREE, ON_FREE, lambda: w.bw_combo.setCurrentText("2300")),
           ON_FREE), calls)
check("changed mode is not used",
      same(run(ON_FREE, ON_FREE,
               lambda: w.mode_combo.setCurrentText("VARA FM")), ON_FREE), calls)
got = run(NO_BW, NO_BW, lambda: w.bw_combo.setCurrentText("2300"))
check("no bandwidth saved: the modem's default",
      got and got["bw"] == M.VARA_MODEMS["data2g"]["bw_default"], got)
check("retyped Telnet host is not used",
      same(run(TELNET, TELNET,
               lambda: w.host_edit.setText("wrong.example")), TELNET), calls)
check("packet: typed callsign is not called",
      same(run(PACKET, PACKET, lambda: w.call_edit.setText("W1WRONG")),
           PACKET), calls)

check("toolbar changed while listening: still its own BBS",
      same(run(ON_FREE, TELNET, during=lambda: w.bbs_combo.setCurrentIndex(
          LIST.index(ON_BUSY))), ON_FREE), calls)
got = run(ON_FREE, TELNET, during=lambda: w.btn_connect.setEnabled(False))
check("Connect clicked while listening: Mail-Call steps aside",
      got is None and w._mc_active_entry is None
      and not w._mc_session_owned, calls)
w.btn_connect.setEnabled(True)
check("modem not running: goes on to the connect, which reports it",
      same(run(ON_DEAD, TELNET), ON_DEAD), calls)
gone = dict(ON_FREE, callsign="N7GONE")
check("BBS no longer in the list: skipped, slot released",
      run(gone, TELNET) is None and w._mc_active_entry is None
      and not w._mc_session_owned)

run(ON_BUSY, ON_BUSY)
w._mc_tries_used = w.MC_MAX_TRIES - 1
w._mc_retry_deadline = M.datetime.now(); log.clear()
spin(6, lambda: any("try 5/5" in l for l in log)); spin(0.2)
check("last try busy: stops there, promises no retry",
      not calls and w._mc_active_entry is None and not w._mc_retry_pending
      and not w._mc_session_owned
      and any("(try 5/5) — that was the last try" in l for l in log)
      and not any("retry in" in l for l in log), log)

# ── Where the toolbar ends up (someone stepped away and came back) ──
def bar():
    e = w._get_active_bbs_entry()
    return e["callsign"], e["transport"], e.get("bw")


def finish(secs=1.2):
    """The session that _on_connect would have run connects and ends."""
    w.btn_connect.setEnabled(False)
    w._logged_in = True; w._mc_end_retry(); spin(0.7)
    during = bar()
    w._logged_in = False; w._on_disconnected(); spin(secs)
    return during


run(ON_FREE, PACKET)
check("during the session the toolbar shows the BBS in use",
      finish()[0] == "N0BBS-2")
check("after the run it is back where it was left", bar()[0] == "N0BBS-6", bar())
run(ON_FREE, NO_BW, lambda: (w.call_edit.setText("N7TYPED"),
                             w.bw_combo.setCurrentText("2300")))
finish()
check("typed callsign and bandwidth come back too",
      bar() == ("N7TYPED", "data2g", "2300"), bar())
run(ON_FREE, TELNET, lambda: w.host_edit.setText("typed.example"))
finish()
check("typed Telnet host comes back too",
      w._get_active_bbs_entry()["host"] == "typed.example", bar())
run(ON_FREE, PACKET)
w.bbs_combo.setCurrentIndex(LIST.index(TELNET)); finish()
check("changed by the user meanwhile: left alone", bar()[0] == "N0BBS-5", bar())
run(ON_BUSY, PACKET)
check("busy: back at once for the 3-minute wait",
      w._mc_retry_pending and bar()[0] == "N0BBS-6", bar())
run(ON_FREE, PACKET)
w.btn_connect.setEnabled(False)
w._mc_handle_connect_failure("no answer"); spin(0.7)
held = bar()[0]
w.btn_connect.setEnabled(True); spin(0.7)
check("connect failed: back once the modem has recovered",
      held == "N0BBS-2" and bar()[0] == "N0BBS-6", (held, bar()))

# ── Connect clicked during the wait: the real _on_connect, no worker ──
class NoWorker:
    def __init__(self, cfg, entry, db): self.entry = entry
    def __getattr__(self, n):
        return type("S", (), {"connect": lambda *a: None,
                              "__call__": lambda *a, **k: None})()


run(ON_BUSY, PACKET)
M.SessionWorker = NoWorker
del w._on_connect
w.btn_connect.click(); spin(0.2)
check("Connect during the wait calls the BBS shown",
      w.worker.entry["callsign"] == "N0BBS-6")
check("  as the user's own session, with the run dropped",
      w._mc_active_entry is None and not w._mc_session_owned
      and not w._mc_retry_pending)
check("  and it is remembered for the next start",
      w.config["app"]["last_bbs_index"] == LIST.index(PACKET))
w._on_disconnected(); spin(0.2)
w._mc_handle_fire(ON_FREE)
spin(4, lambda: not w.btn_connect.isEnabled())
check("Mail-Call's own connect still counts as Mail-Call's",
      w.worker.entry["callsign"] == "N0BBS-2" and w._mc_session_owned
      and w.config["app"]["last_bbs_index"] == LIST.index(PACKET))
print("FAILED" if fails else "ALL PASS", fails, flush=True)
os._exit(1 if fails else 0)
