"""A VARA-protocol modem that closes its sockets is a lost link (2026-12-04).

Before: when VARA (or Mercury / Data2G / VardeFM) stopped or crashed, its
command and data sockets closed, but QtC read a closed socket as "nothing
yet". `connected` stayed True, both reader threads spun at full CPU, reads
sat out their silence timers, and QtC then sent into a dead socket. Bill's
rule: the modem (here, its socket) says when the link is gone - not a timer.

Checks:
  * modem closes its command port while calling -> connect fails at once,
    naming the modem, not after the connect window
  * modem closes both ports mid-session -> connected drops, the GUI
    callback fires once, PTT is released, a blocked read raises at once
  * modem closes only the data port -> a blocked read raises at once,
    and the data reader thread ends instead of spinning
"""
import os, sys, socket, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
from transport import VaraTransport, VARA_MODEMS

fails = 0
total = 0
def check(name, cond, detail=""):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f"  ({detail})" if detail and not cond else ""))


class CrashyModem:
    """Answers OK to setup. On CONNECT: sends CONNECTED after `link_at` s
    (None = keeps calling with PTT chatter). The test calls crash() /
    close_data() to drop its sockets."""
    def __init__(self, link_at=0.2):
        self.link_at = link_at
        self.calling = False
        self.cmd = self.data = None
        self.ls = []
        for _ in range(2):
            l = socket.socket()
            l.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            l.bind(("127.0.0.1", 0))
            l.listen(4)
            self.ls.append(l)
        self.cmd_port = self.ls[0].getsockname()[1]
        self.data_port = self.ls[1].getsockname()[1]
        threading.Thread(target=self._accept_data, daemon=True).start()
        threading.Thread(target=self._accept_cmd, daemon=True).start()

    def _accept_data(self):
        try:
            self.data, _ = self.ls[1].accept()
        except OSError:
            pass

    def _accept_cmd(self):
        try:
            self.cmd, _ = self.ls[0].accept()
        except OSError:
            return
        buf = b""
        while True:
            try:
                b = self.cmd.recv(1024)
            except OSError:
                return
            if not b:
                return
            buf += b
            while b"\r" in buf:
                line, buf = buf.split(b"\r", 1)
                try:
                    self.cmd.sendall(b"OK\r")
                    if line.startswith(b"CONNECT"):
                        threading.Thread(target=self._call,
                                         daemon=True).start()
                except OSError:
                    return

    def _call(self):
        self.calling = True
        t0 = time.time()
        try:
            while self.link_at is None or time.time() - t0 < self.link_at:
                self.cmd.sendall(b"PTT ON\r")
                time.sleep(0.1)
            self.cmd.sendall(b"CONNECTED N0CALL N0BBS-1 500\r")
        except OSError:
            pass

    def crash(self):
        for s in (self.cmd, self.data):
            if s:
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                s.close()
        for l in self.ls:
            l.close()

    def close_data(self):
        if self.data:
            self.data.shutdown(socket.SHUT_RDWR)
            self.data.close()


class FakePTT:
    def __init__(self): self.state = []
    def tx(self): self.state.append("tx")
    def rx(self): self.state.append("rx")
    def close(self): pass


def make(m, key="vara_hf", timeout=30):
    t = VaraTransport("127.0.0.1", m.cmd_port, m.data_port, "N0CALL",
                      "N0BBS-1", timeout=timeout, bandwidth="500",
                      profile=dict(VARA_MODEMS[key], connect_timeout=timeout))
    t._log = lambda d, s: None
    return t


# 1. The modem goes away while calling
m = CrashyModem(link_at=None)
t = make(m)
def crash_once_calling():
    while not m.calling:
        time.sleep(0.05)
    time.sleep(0.5)
    m.crash()
threading.Thread(target=crash_once_calling, daemon=True).start()
t0 = time.time()
err = ""
try:
    t.connect()
except ConnectionError as e:
    err = str(e)
dt = time.time() - t0
check("crash while calling: connect fails", bool(err))
check("crash while calling: says the modem closed its connection",
      "closed its connection" in err and "VARA HF" in err, err)
check("crash while calling: at once, not after the 30 s window",
      dt < 5, f"{dt:.1f}s")


# 2. The modem goes away mid-session, for each VARA-protocol modem
for key in ("vara_hf", "vara_fm", "data2g"):
    m = CrashyModem(link_at=0.2)
    t = make(m, key)
    t.ptt = FakePTT()
    calls = []
    t._on_disconnected_cb = lambda: calls.append(time.time())
    t.connect()
    check(f"{key}: session up", t.connected)
    got = {}
    def blocked_read():
        t0 = time.time()
        try:
            t.read_until("de N0BBS>", timeout=60)
            got["err"] = None
        except ConnectionError as e:
            got["err"] = str(e)
        got["dt"] = time.time() - t0
    rt = threading.Thread(target=blocked_read, daemon=True)
    rt.start()
    time.sleep(0.5)
    m.crash()
    rt.join(10)
    check(f"{key}: link marked lost", not t.connected)
    check(f"{key}: GUI told exactly once", len(calls) == 1, calls)
    check(f"{key}: PTT released", t.ptt.state[-1:] == ["rx"], t.ptt.state)
    check(f"{key}: blocked read raises at once, not after 60 s",
          got.get("err") and got.get("dt", 99) < 4,
          f"{got}")
    check(f"{key}: reason names the modem",
          VARA_MODEMS[key]["name"] in (got.get("err") or ""), got.get("err"))


# 3. Only the data port closes
m = CrashyModem(link_at=0.2)
t = make(m)
t.connect()
got = {}
def blocked_read():
    t0 = time.time()
    try:
        t.read_until("de N0BBS>", timeout=60)
        got["err"] = None
    except ConnectionError as e:
        got["err"] = str(e)
    got["dt"] = time.time() - t0
rt = threading.Thread(target=blocked_read, daemon=True)
rt.start()
time.sleep(0.5)
m.close_data()
rt.join(10)
check("data port closed: blocked read raises at once",
      got.get("err") and "data connection" in got["err"]
      and got.get("dt", 99) < 4, f"{got}")
time.sleep(0.3)
check("data port closed: reader thread ended (no CPU spin)",
      t._data_thread is not None and not t._data_thread.is_alive())
t.abort()
m.crash()

print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
