"""VARA-protocol connect: fail fast when the modem isn't running, and let
Disconnect stop a connect that is still under way (2026-12-02).

Before: a refused command port was retried 12 times, 3 s apart (36 s),
the 8 s "VARA reset" pause slept on the GUI thread, and Disconnect only
queued behind the connect. Now:
  * nothing listening -> a clear "isn't answering ... running?" error in
    about PORT_RETRY_SHORT seconds
  * right after a session the GUI widens the window (PORT_RETRY_RESET),
    so a modem that is still resetting is still reached
  * cancel_connect() stops the reset wait, the port retries, or the
    modem's calling (ABORT sent) and connect() raises ConnectCancelled
  * once linked, cancel_connect() says no (use disconnect())
  * SessionWorker.cancel_connect() only claims VARA-protocol entries
"""
import os, sys, socket, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
from transport import VaraTransport, ConnectCancelled

fails = 0
total = 0
def check(name, cond):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}")


def free_port_pair():
    """A command port with nothing listening (and its data port)."""
    while True:
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        p = s.getsockname()[1]
        s.close()
        if p < 65000:
            return p


class Modem:
    """Answers OK to everything; CONNECT only gets PTT ON unless
    answer_connect; ABORT gets DISCONNECTED and is recorded."""
    def __init__(self, cmd_port=0, answer_connect=False):
        self.answer_connect = answer_connect
        self.lines = []
        self.ls = []
        for p in (cmd_port, cmd_port + 1 if cmd_port else 0):
            l = socket.socket()
            l.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            l.bind(("127.0.0.1", p))
            l.listen(4)
            self.ls.append(l)
        self.cmd_port = self.ls[0].getsockname()[1]
        self.data_port = self.ls[1].getsockname()[1]
        threading.Thread(target=self._cmd, daemon=True).start()
        threading.Thread(target=self._data, daemon=True).start()

    def _data(self):
        try:
            self._keep, _ = self.ls[1].accept()
        except OSError:
            pass

    def _cmd(self):
        try:
            c, _ = self.ls[0].accept()
        except OSError:
            return
        buf = b""
        while True:
            try:
                b = c.recv(1024)
            except OSError:
                return
            if not b:
                return
            buf += b
            while b"\r" in buf:
                line, buf = buf.split(b"\r", 1)
                txt = line.decode().strip()
                self.lines.append(txt)
                w = txt.split(" ")[0]
                try:     # QtC may hang up first; that's fine here
                    c.sendall(b"OK\r")
                    if w == "CONNECT":
                        c.sendall(b"PTT ON\r")
                        if self.answer_connect:
                            p = txt.split()
                            c.sendall(f"PTT OFF\rCONNECTED {p[1]} {p[2]} 500\r".encode())
                    if w == "ABORT":
                        c.sendall(b"PTT OFF\rDISCONNECTED\r")
                except OSError:
                    return

    def close(self):
        for l in self.ls:
            l.close()


def make(cmd_port, data_port=None, timeout=30):
    t = VaraTransport("127.0.0.1", cmd_port, data_port or cmd_port + 1,
                      "N0CALL", "N0BBS-1", timeout=timeout, bandwidth="500")
    t.logs = []
    t._log = lambda d, s: t.logs.append((d, s))
    return t


# 1. Nothing listening: clear error, fast
port = free_port_pair()
t = make(port)
t0 = time.time()
try:
    t.connect()
    err = ""
except ConnectCancelled:
    err = "cancelled?"
except ConnectionError as e:
    err = str(e)
took = time.time() - t0
check(f"modem not running: fails in {took:.1f} s (< 4 s, was 36 s)", took < 4)
check("modem not running: says it isn't answering and asks if it's running",
      "isn't answering" in err and "running?" in err)
check("modem not running: names host:port", f"127.0.0.1:{port}" in err)
check("modem not running: _modem_reached stays False", not t._modem_reached)

# 2. Right after a session: a modem that comes back within the window
port = free_port_pair()
t = make(port)
t.port_retry_secs = VaraTransport.PORT_RETRY_RESET
holder = {}
threading.Timer(2.5, lambda: holder.setdefault(
    "m", Modem(cmd_port=port, answer_connect=True))).start()
try:
    t.connect()
    ok = t.connected
except ConnectionError as e:
    ok = False
    print("   ", e)
check("reset window: modem back after 2.5 s is still reached and links", ok)
check("reset window: _modem_reached True", t._modem_reached)
t.abort()
holder["m"].close()

# 3. Cancel during the port retries
port = free_port_pair()
t = make(port)
t.port_retry_secs = VaraTransport.PORT_RETRY_RESET
threading.Timer(0.5, t.cancel_connect).start()
t0 = time.time()
try:
    t.connect()
    kind = "connected"
except ConnectCancelled:
    kind = "cancelled"
except ConnectionError as e:
    kind = f"error: {e}"
took = time.time() - t0
check(f"cancel during port retries: ConnectCancelled ({kind})", kind == "cancelled")
# Windows takes about 2 s to refuse a closed local port, and the cancel is
# seen when that attempt returns.
limit = 3 if sys.platform == "win32" else 2
check(f"cancel during port retries: within {limit} s ({took:.1f} s)", took < limit)

# 4. Cancel during the reset wait (no GUI sleep any more)
m = Modem(answer_connect=True)
t = make(m.cmd_port, m.data_port)
t.startup_wait = 10
threading.Timer(0.4, t.cancel_connect).start()
t0 = time.time()
try:
    t.connect()
    kind = "connected"
except ConnectCancelled:
    kind = "cancelled"
took = time.time() - t0
check(f"cancel during reset wait: stops in {took:.1f} s (< 2 s of 10)",
      kind == "cancelled" and took < 2)
check("cancel during reset wait: nothing sent to the modem", m.lines == [])
m.close()

# 5. Cancel while the modem is calling: ABORT goes out
m = Modem(answer_connect=False)
t = make(m.cmd_port, m.data_port)
threading.Timer(1.0, t.cancel_connect).start()
t0 = time.time()
try:
    t.connect()
    kind = "connected"
except ConnectCancelled:
    kind = "cancelled"
except ConnectionError as e:
    kind = f"error: {e}"
took = time.time() - t0
time.sleep(0.2)
check(f"cancel while calling: ConnectCancelled ({kind})", kind == "cancelled")
check("cancel while calling: ABORT sent so the modem stops calling",
      "ABORT" in m.lines)
check(f"cancel while calling: back within 4 s ({took:.1f} s)", took < 4)
check("cancel while calling: _modem_reached True (modem may need its reset)",
      t._modem_reached)
m.close()

# 6. Once linked, cancel_connect says no
m = Modem(answer_connect=True)
t = make(m.cmd_port, m.data_port)
t.connect()
check("linked: cancel_connect() returns False", t.cancel_connect() is False)
t.abort()
m.close()

# 7. SessionWorker.cancel_connect only claims VARA-protocol entries
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import tempfile
os.environ["XDG_DATA_HOME"] = tempfile.mkdtemp(prefix="qtc-cancel-test-")
os.environ["APPDATA"] = os.environ["XDG_DATA_HOME"]   # Windows
try:
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    import main_window as mw
    w = mw.SessionWorker({"user": {"callsign": "N0CALL"}},
                         {"transport": "vardefm", "callsign": "N0BBS-1"}, None)
    check("worker, VardeFM entry, no session yet: claims the cancel",
          w.cancel_connect() is True and w._cancel_requested)
    for tr in ("telnet", "direwolf"):
        w = mw.SessionWorker({"user": {"callsign": "N0CALL"}},
                             {"transport": tr, "callsign": "N0BBS-1"}, None)
        check(f"worker, {tr} entry: leaves it to do_disconnect",
              w.cancel_connect() is False)
    import types
    for tr, want in (("vara_hf", "VARA HF"), ("vara_fm", "VARA FM"),
                     ("mercury", "Mercury"), ("data2g", "Data2G"),
                     ("vardefm", "VardeFM"), ("telnet", "the modem")):
        fake = types.SimpleNamespace(
            _get_active_bbs_entry=lambda tr=tr: {"transport": tr})
        got = mw.MainWindow._active_modem_name(fake)
        check(f"status/log name for {tr}: '{got}'", got == want)
    from transport import VARA_MODEMS
    check("reset pause: none for any modem (VARA too since F15)",
          all(p.get("reset_wait", 0) == 0 for p in VARA_MODEMS.values()))
    logged = []
    fake = types.SimpleNamespace(
        debug_view=types.SimpleNamespace(append=lambda *a: logged.append(a[0])))
    os.environ.pop("QTC_MODEM_RESET_WAIT", None)
    check("_modem_reset_secs: 0 for VARA FM and VardeFM",
          mw.MainWindow._modem_reset_secs(fake, {"transport": "vara_fm"}) == 0
          and mw.MainWindow._modem_reset_secs(fake, {"transport": "vardefm"}) == 0)
    os.environ["QTC_MODEM_RESET_WAIT"] = "5"
    got = mw.MainWindow._modem_reset_secs(fake, {"transport": "vara_hf"}, note=True)
    check("QTC_MODEM_RESET_WAIT=5 sets a pause and says so in Debug",
          got == 5 and any("test override" in x for x in logged))
    os.environ["QTC_MODEM_RESET_WAIT"] = "junk"
    check("a bad override is ignored",
          mw.MainWindow._modem_reset_secs(fake, {"transport": "vara_hf"}) == 0)
    os.environ.pop("QTC_MODEM_RESET_WAIT", None)
    src = open(mw.__file__, encoding="utf-8").read()
    check("no hard-coded 'Linked to VARA' / 'Waiting for VARA' / 'VARA ready'",
          not any(x in src for x in ('"[SYS] Linked to VARA',
                                     "Waiting for VARA to reset",
                                     '"[SYS] VARA ready')))
except Exception as e:
    check(f"SessionWorker checks ran ({type(e).__name__}: {e})", False)

print()
print(f"{total - fails}/{total} passed")
print("FAILURES: none" if not fails else f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
