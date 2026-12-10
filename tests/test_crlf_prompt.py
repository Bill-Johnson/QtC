"""A BBS whose bare '>' prompt comes after CR LF still works.

0.16.1: a beta tester's LinBPQ (Telnet, over the LAN from Windows) ends
its lines with CR LF and uses a bare '>' prompt, no "de CALL>". The
login saw 'K5BBS-1 BBS\\r\\n>' and set the prompt to '\\r>', which that
BBS never sends. LC then waited its full 30 s on an answer that had
already arrived, said "LC not answered (timeout)", and the category list
never updated. Every later command would have done the same.

Now the prompt is taken as the BBS sent it. Calls here are made up.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
import bbs_session as bs

fails = 0
def check(name, cond, extra=""):
    global fails
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   {extra}" if extra and not cond else ""))

# What the login saw (from the tester's debug log, calls changed).
CRLF_BANNER = ("MYNODE:N0CALL-7} Connected to BBS\r\n"
               "[BPQ-6.0.25.40-B12FWIHJM$]\r\nN0CALL-1 BBS\r\n>")
CR_BANNER   = "MYNODE:N0CALL-7} Connected to BBS\r[BPQ-6.0.25.40-B12FWIHJM$]\rN0CALL-1 BBS\r>"
LC_ANSWER = ("AGCW   2  ALL    9  AMSAT  2  APRS   1  ARNR   1  AX25   1  BPQ    1  BPQREP 1  CHESS  1  \r\n"
             "COOK   1  CW     1  DATA2G 2  DX     1  DXNEWS 1  EMGSVC 1  EQUAKE 1  HERMES 1  \r\n"
             "HUMOR  1  INFO   4  KEP    1  NEWS   18 PAREDN 1  \r\n"
             "PIC    21 POTA   2  SITREP 2  SOLAR  4  SOTA   2  SPACWX 2  SPCL   2  SYSOP  1  TCPIP  1  \r\n"
             "TECH   9  TODAY  1  WW     1  WX     11 \r\n\r\n>")

# 1. bare_prompt picks the form the BBS used.
check("CR LF banner -> '\\n>'", bs.bare_prompt(CRLF_BANNER) == "\n>",
      repr(bs.bare_prompt(CRLF_BANNER)))
check("CR banner -> '\\r>' (unchanged for usual LinBPQ)",
      bs.bare_prompt(CR_BANNER) == "\r>", repr(bs.bare_prompt(CR_BANNER)))
check("LF-only banner -> '\\n>'", bs.bare_prompt("BBS\n>") == "\n>")
check("chosen prompt is found in the LC answer",
      bs.bare_prompt(CRLF_BANNER) in LC_ANSWER)


class FakeBBS:
    """Answers each command with a scripted reply. read_until / any match
    the way the real transports do: substring of what has arrived."""
    def __init__(self, replies): self.replies, self.buf, self.sent = dict(replies), "", []
    def send(self, data):
        self.sent.append(data)
        self.buf += self.replies.get(data, "")
    def read_until(self, expected, timeout=15):
        got, self.buf = self.buf, ""
        self.timed_out = expected not in got
        return got
    def read_until_any(self, markers, timeout=10):
        got, self.buf = self.buf, ""
        hits = [(got.find(m), m) for m in markers if m in got]
        return got, (min(hits)[1] if hits else None)
    def read_all_pending(self, settle_time=0.5): return ""
    def abort_requested(self): return False


# 2. LC end to end with the prompt the login now picks.
for label, banner in (("CR LF BBS", CRLF_BANNER), ("CR BBS", CR_BANNER)):
    nl = "\r\n" if "\r\n" in banner else "\r"
    tr = FakeBBS({"lc": LC_ANSWER.replace("\r\n", nl)})
    s = bs.BBSSession(tr, "N0CALL", password="pw")
    s._log = lambda *a: None
    s.PROMPT_BBS = bs.bare_prompt(banner)
    cats = s.list_categories()
    check(f"{label}: LC answered (not a timeout)", cats is not None)
    d = dict(cats or [])
    check(f"{label}: TECH=9, PIC=21, NEWS=18, WX=11",
          (d.get("TECH"), d.get("PIC"), d.get("NEWS"), d.get("WX")) == (9, 21, 18, 11),
          repr(d))

print("\nALL PASS" if not fails else f"\n{fails} FAILED")
sys.exit(1 if fails else 0)
