"""Replay what a busy LinBPQ BBS really sent (LC, L> WX, R) through a real
Telnet session (v1 test plan, group L, captured 2026-12-29).

tests/fixtures/busy_bbs/ holds the text, with every call and place replaced
by a made-up one of the same length, so the columns are as the BBS sent
them; the bulletin's own text is made up. A small server on this PC plays
the BBS and sends each answer in awkward pieces, as a network does.
QtC's reading must equal a second reading made here without QtC's
patterns: LC in fixed 10-character cells, L> by column position.
"""
import os, re, socket, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))   # the QtC/ directory
from bbs_session import BBSSession
from transport import TelnetTransport

FIX = os.path.join(HERE, "fixtures", "busy_bbs")
def load(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return f.read().splitlines()
LC, LISTING, READ = load("lc.txt"), load("list_wx.txt"), load("read.txt")
PROMPT = "de N0BBS>"
ANSWERS = {
    "lc":      LC + [""],
    "l> wx":   LISTING,
    "r 33383": READ + ["", "[End of Message #33383 from N0TEST]"],
}

fails = 0
def check(name, ok, extra=""):
    global fails
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {name}"
          + (f"  {extra}" if extra and not ok else ""))


# The second reading, by position only.
want_lc = [(line[i:i + 7].strip(), int(line[i + 7:i + 10]))
           for line in LC for i in range(0, len(line), 10)
           if line[i:i + 10].strip()]
want_list = [(int(s[0:5]), s[7:13], s[14], s[15], int(s[16:24]),
              s[25:31].strip(), s[32:40].strip().lstrip("@"),
              s[40:47].strip(), s[47:].strip()) for s in LISTING]


def serve(srv, size):
    c, _ = srv.accept()
    c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    buf = b""
    while True:
        got = c.recv(1024)
        if not got:
            return
        buf += got
        while b"\r\n" in buf:
            cmd, buf = buf.split(b"\r\n", 1)
            lines = ANSWERS.get(cmd.decode().strip().lower(),
                                ["Invalid Command"])
            data = "".join(l + "\r\n" for l in lines + [PROMPT])[:-2].encode()
            for i in range(0, len(data), size):
                c.sendall(data[i:i + size])
                time.sleep(0.002)


for size in (37, 1460):      # small odd pieces, then a normal network's
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    threading.Thread(target=serve, args=(srv, size), daemon=True).start()
    t = TelnetTransport("127.0.0.1", srv.getsockname()[1])
    t.connect()
    s = BBSSession(t, "N0CALL")
    s._log = lambda *a: None
    s.PROMPT_BBS = PROMPT      # as learned at login

    cats = s.list_categories()
    check(f"[{size}] LC: all {len(want_lc)} categories and counts",
          cats == want_lc, f"{set(want_lc) ^ set(cats or [])}")

    msgs, parked = s.list_category("WX")
    got = [(m.msg_number, m.date, m.msg_type, m.status, m.size, m.to_call,
            m.at_bbs, m.from_call, m.subject) for m in msgs]
    check(f"[{size}] L>: all {len(want_list)} lines, every field",
          got == want_list,
          str([x for x in zip(got, want_list) if x[0] != x[1]][:2]))
    check(f"[{size}] L>: as many as LC counted",
          len(got) == dict(want_lc)["WX"] and not parked)

    body = s.download_message(33383, size_hint=4666)
    norm = re.sub(r"\r\n?", "\n", body).strip()
    check(f"[{size}] R: header removed, whole text kept",
          norm == "\n".join(READ[7:]).strip(), repr(norm[:200]))
    row = next(m for m in msgs if m.msg_number == 33383)
    check(f"[{size}] R: From, To and Title match the listing",
          READ[0] == f"From: {row.from_call}" and READ[1] == f"To: {row.to_call}"
          and READ[5] == f"Title: {row.subject}")
    t.disconnect()
    srv.close()

print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
