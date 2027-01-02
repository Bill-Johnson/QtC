"""YAPP downloads over Telnet (2027-01-01). They never worked: LinBPQ's
ordinary Telnet port keeps QtC's 2-byte replies until a line ending comes,
puts an LF after every CR, and QtC dropped 255 and the two bytes after it.

The pretend port below follows LinBPQ's TelnetV6.c (InnerProcessData server
mode, TelSendPacket) and BBSUtilities.c (ProcessYAPPMessage)."""
import os, random, socket, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from bbs_session import BBSSession
from transport import TelnetTransport

fails = 0
def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   ({detail})" if detail != "" and not ok else ""))

PROMPT = b"de N0BBS>\r"

class Port:
    """fbb=True: LinBPQ's FBB port, which changes nothing either way."""
    def __init__(self, files, fbb=False, step=0, cut=None):
        self.files, self.fbb, self.step, self.cut = files, fbb, step, cut
        self.got = []               # what reached the BBS
        self.srv = socket.create_server(("127.0.0.1", 0))
        self.port = self.srv.getsockname()[1]
        threading.Thread(target=self.run, daemon=True).start()

    def say(self, data):
        if not self.fbb:
            data = data.replace(b"\r", b"\r\n")
        step = self.step or len(data)       # step: TCP cuts it anywhere
        for i in range(0, len(data), step):
            self.c.sendall(data[i:i + step])

    def pieces(self):
        """What the port passes on to the BBS, a piece at a time."""
        buf = b""
        while True:
            d = self.c.recv(4096)
            if not d:
                return
            if self.fbb:
                yield d
                continue
            buf += d
            while True:
                lf, cr = buf.find(b"\n"), buf.find(b"\r")
                if lf < 0 and cr >= 0:
                    lf = cr + 1
                if lf < 0:
                    break                   # keeps it, as LinBPQ does
                piece, buf = buf[:lf], buf[lf + 1:]
                yield piece

    def run(self):
        self.c, _ = self.srv.accept()
        self.c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.c.sendall(b"\xff\xfb\x03\xff\xfb\x01user:")
        state = "user"
        try:
            for p in self.pieces():
                line = p.strip()
                if state == "user":
                    self.c.sendall(b"password:"); state = "pass"
                elif state == "pass":
                    self.say(b"[BPQ-6.0.24.52-IHJM$]\rHello\r" + PROMPT); state = "cmd"
                elif state == "cmd":
                    self.got.append(p)
                    if line.startswith(b"yapp "):
                        self.name = line[5:].decode()
                        if self.name in self.files:
                            self.data = self.files[self.name]
                            self.say(b"\x05\x01"); state = "yapp"
                            continue
                        self.say(b"File " + line[5:] + b" not found\r" + PROMPT)
                    else:
                        self.say(b"OK\r" + PROMPT)
                elif state == "yapp":
                    self.got.append(p)
                    if p == b"\x06\x01":
                        h = self.name.encode() + b"\0" + str(len(self.data)).encode() + b"\0"
                        self.say(b"\x01" + bytes([len(h)]) + h)
                    elif p == b"\x06\x02":
                        for i in range(0, len(self.data), 234):
                            b = self.data[i:i + 234]
                            if self.cut is not None and i >= self.cut:
                                self.c.close(); return
                            self.say(b"\x02" + bytes([len(b)]) + b)
                        self.say(b"\x03\x01")
                    elif p == b"\x06\x03":
                        self.say(b"\x04\x01")
                    elif p == b"\x06\x04":
                        state = "cmd"
                    else:
                        self.say(b"Unexpected message during YAPP Transfer. Transfer canncelled\r" + PROMPT)
                        state = "cmd"
        except OSError:
            pass

def login(port):
    t = TelnetTransport("127.0.0.1", port.port)
    s = BBSSession(t, "N0CALL", "pw", telnet_user="N0CALL")
    # The 3 s wait for stray text after each file isn't under test here.
    tail = s._read_post_yapp_tail
    s._read_post_yapp_tail = lambda silence=None: tail(silence=0.2)
    try:
        ok = s.connect_and_login()
    except Exception as e:
        ok = repr(e)
    assert ok is True, ok
    port.got.clear()
    return s

rnd = random.Random(7)
FILES = {
    "every.bin": bytes(range(256)) * 12,
    "random.zip": bytes(rnd.randrange(256) for _ in range(20000)),
    "nasty.bin": b"\xff\xfd\x01\xff\xff\xfb\x03\r\r\n\n\r\n\r\0\r" * 60 + b"\r",
    "dos.txt": b"LINE ONE\r\nLINE TWO\r\n" * 30,
    "b13.bin": b"x" * 234 + b"y" * 13,       # a block length that is a CR
    "b10.bin": b"x" * 234 + b"\r" * 10,
    "one.bin": b"\r",
}
def downloads(fbb, step):
    kind = "FBB port" if fbb else "ordinary port"
    port = Port(FILES, fbb, step)
    began = time.time()
    s = login(port)
    took = time.time() - began
    check(f"{kind}: login doesn't sit out a timer", took < 6, f"{took:.1f} s")
    d = tempfile.mkdtemp()
    for name, data in FILES.items():
        if step and len(data) > 5000:
            continue
        try:
            path, n = s.download_file(name, d)
            got = open(path, "rb").read()
        except Exception as e:
            got = repr(e)
        check(f"{kind}{', bytes in bits' if step else ''}: {name} arrives exactly",
              got == data, got if isinstance(got, str) else f"{len(got)} of {len(data)}")
    check("...knows the BBS sent no prompt after it", s.download_prompt_missing is True)
    check("...only the four YAPP replies went to the BBS",
          [g for g in port.got if not g.startswith(b"yapp")][:4]
          == [b"\x06\x01", b"\x06\x02", b"\x06\x03", b"\x06\x04"], port.got[:6])
    try:
        s.download_file("nosuch.txt", d); err = ""
    except Exception as e:
        err = str(e)
    check("...a file that isn't there: the BBS's words", "nosuch.txt not found" in err, err)
    check("...and text works again after it", s.transport._binary is False
          and "OK" in (s.transport.send("v"), s.transport.read_until("de N0BBS>", 5))[1])
    s.transport.disconnect()

def cut():
    port = Port(FILES, cut=468)
    s = login(port); d = tempfile.mkdtemp()
    try:
        s.download_file("every.bin", d); err = ""
    except Exception as e:
        err = str(e)
    check("link lost halfway: an error, and no half file saved", err and os.listdir(d) == [], err)
    check("...binary mode is off", s.transport._binary is False)
    s.transport.disconnect()

# side by side: nearly all of the time is waiting
def run(f, *a):
    try:
        f(*a)
    except Exception as e:
        check(f"{f.__name__}{a} ran to the end", False, repr(e))
jobs = [threading.Thread(target=run, args=a) for a in
        [(downloads, fbb, step) for fbb in (False, True) for step in (0, 7)] + [(cut,)]]
for t in jobs: t.start()
for t in jobs: t.join()
print("FAILURES:", fails or "none")
sys.exit(bool(fails))
