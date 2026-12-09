"""LC parser — replays a real LinBPQ LC answer from a beta user (calls replaced).

LinBPQ packs LC in 10-char cells ("%-6s %-3d"). A 3-digit count runs
straight into the next name ("TECH   104TECHNI 4"), and the old regex
dropped both neighbours: TECH, TECHNI, WSPR, WW, 50MHZ, 7SPLIT, 425DX...
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
from bbs_session import parse_lc

RAW = (
 "425DX  2  425DXN 2  50MHZ  1257SPLIT 2  ACARS  14 AGCW   6  AIS    10 ALL    19 AMSAT  80 \r\n"
 "APRS   1  ARES   1  ARISS  4  ARNR   4  ARRL   1  ATV    2  AX25   2  BBS    3  BKG    1  \r\n"
 "BPQ    7  BPQREP 4  CHESS  29 COOK   27 CW     5  DARC   1  CALLA  1  DX     52 DXNEWS 6  \r\n"
 "EHAM   7  EME    1  EMGSVC 30 FPAC   1  FWD    1  HDTV   1  IARU   2  IBM    1  INFO   59 \r\n"
 "JNOS2  3  KEP    5  KEPS   2  CALLBB 1  LETTER 3  LOG    36 LORA   4  MESH   1  NEWS   65 \r\n"
 "NTS    3  OPDX   2  PACKET 4  PAREDN 2  CALLCC 1  POTA   5  PROP   1  SISMOS 41 SOTA   5  \r\n"
 "SPCL   2  SPIDER 1  SSTV   2  STORM  2  SYSOP  6  TCPIP  1  TECH   104TECHNI 4  TODAY  31 \r\n"
 "TODOS  1  TREK   18 TROP   1  WIA    5  WILDLF 12 WSPR   179WW     2  XR     1  YOTA   2  \r\n"
 "\r\nde N0CALL>")

failures = 0
def check(name, ok):
    global failures
    print(("PASS " if ok else "FAIL ") + name)
    failures += (not ok)

got = dict(parse_lc(RAW))
for cat, n in [("TECH", 104), ("TECHNI", 4), ("WSPR", 179), ("WW", 2),
               ("50MHZ", 125), ("7SPLIT", 2), ("425DX", 2), ("425DXN", 2),
               ("ACARS", 14), ("BBS", 3), ("TCPIP", 1), ("YOTA", 2), ("ALL", 19)]:
    check(f"{cat} = {n}", got.get(cat) == n)
# 72 cells; BBS is a real category and must be kept
check("all 72 categories", len(got) == 72)
check("prompt not parsed", "N0CALL" not in got and "DE" not in got)
check("old short form", parse_lc("ALL    3  BDN    2  EWN    2") ==
      [("ALL", 3), ("BDN", 2), ("EWN", 2)])

sys.exit(1 if failures else 0)
