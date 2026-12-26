"""A view switch during an automated read must not flip [RX] streaming.

R3 on air, 2026-12-06 (Direwolf): Bill switched Mail -> Terminal view while
the Mail-view run was reading LM. The GUI turned streaming on mid-read, so
_expect_paged skipped logging what it had collected (it logs the whole
reply at the end only when streaming is off) and the streamed part started
mid-line: the first page of LM never showed in Terminal or Debug.
The GUI now uses set_view_streaming(), which waits while the worker holds
streaming off.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import transport as T
import bbs_session as bs

fails = 0
def check(name, cond, extra=""):
    global fails
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f"   {extra}" if extra and not cond else ""))

for cls in (T.TelnetTransport, T.VaraTransport, T.AGWTransport):
    t = cls.__new__(cls)
    t._terminal_mode = False
    n = cls.__name__
    t.set_terminal_mode(False)          # worker starts an automated read
    t.set_view_streaming(True)          # user flips to Terminal view
    check(f"{n}: view switch mid-read doesn't start streaming",
          t._terminal_mode is False)
    t.set_terminal_mode(True)           # worker done
    check(f"{n}: worker's release turns streaming on", t._terminal_mode)
    t.set_view_streaming(False)         # idle: Mail view
    check(f"{n}: idle view switch works (off)", t._terminal_mode is False)
    t.set_view_streaming(True)
    check(f"{n}: idle view switch works (on)", t._terminal_mode is True)

# End to end through _expect_paged: the reply collected before the switch
# is logged whole.
class FakeT:
    def __init__(self):
        self._terminal_mode = True
        self.chunks = [("1163 06-Dec PN 29 N0CALL first line\r\n", "de N0CALL>")]
    set_terminal_mode  = T.TelnetTransport.set_terminal_mode
    set_view_streaming = T.TelnetTransport.set_view_streaming
    def read_until_any(self, markers, timeout=None):
        self.set_view_streaming(True)   # the user switches view right now
        text, m = self.chunks.pop(0)
        return text + m, m
logged = []
s = bs.BBSSession.__new__(bs.BBSSession)
s.transport = FakeT()
s._log = lambda d, txt: logged.append((d, txt))
s._reply_wait = lambda t: 5
s.MAX_PAGES = 5
s.PAGE_MARKERS = []
s.transport.set_terminal_mode(False)
raw, state = bs.BBSSession._expect_paged(s, "de N0CALL>")
check("reply collected before the switch is still logged",
      any(d == "RX" and "first line" in txt for d, txt in logged), logged)

src = open(os.path.join(HERE, "..", "main_window.py"), encoding="utf-8").read()
i = src.index("def _set_transport_terminal_mode")
check("GUI view switch uses set_view_streaming",
      "set_view_streaming" in src[i:i + 600])

print(f"\nFAILURES: {fails or 'none'}")
sys.exit(1 if fails else 0)
