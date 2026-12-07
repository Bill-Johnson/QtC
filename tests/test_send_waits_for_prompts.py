"""A message send waits for each BBS prompt before typing (2026-12-04).

Bill's rule: read the BBS's answer, then type - like a person, because
LinBPQ was built for hand typing. The timing audit found send_message
went ahead without its prompts:
  * no "Enter Title" -> it sent a bare Enter after the timer, even when
    the BBS had already refused the SP and was back at its prompt
  * no "Enter Message Text" -> it sent the whole body anyway
  * VARA had no wait-until-sent, so the 60 s wait for "Message nnn" ran
    while the body was still in VARA's buffer

Checks:
  * BBS refuses SP (answers with its prompt): fail, nothing more typed
  * no title prompt at all: one bare Enter (LinBPQ's cancel), then fail
  * no body prompt: no body, no /EX, no `b`; the link is dropped and
    SendAbandoned raised (LinBPQ drops an unfinished message on hang-up)
  * normal send still works and waits for the modem to empty its buffer
  * VaraTransport.wait_until_sent ends on BUFFER 0, not on time
"""
import os, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
import bbs_session as bs
from transport import VaraTransport, VARA_MODEMS

fails = 0
total = 0
def check(name, cond, detail=""):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f"  ({detail})" if detail and not cond else ""))

TITLE  = "Enter Title (only):\r"
BODY   = "Enter Message Text (end with /ex or ctrl/z)\r"
SAVED  = "Message: 123 Bid:  123_N0CALL Size: 10\r\nde N0CALL>"
PROMPT = "de N0CALL>"


class ScriptedBBS:
    """Answers each send from a script. `answers` maps the first word of
    what QtC typed to the BBS's reply ("" = silence)."""
    host, port = "fake", 0
    def __init__(self, on_cmd, on_title, on_ex=SAVED):
        self.on_cmd, self.on_title, self.on_ex = on_cmd, on_title, on_ex
        self.sent, self.pending, self.disconnected = [], "", False
        self.stage = "cmd"
    def send(self, text):
        self.sent.append(text)
        if self.stage == "cmd":
            self.pending, self.stage = self.on_cmd, "title"
        elif self.stage == "title":
            self.pending, self.stage = self.on_title, "body"
        elif text == "/EX":
            self.pending = self.on_ex
    def _take(self):
        got, self.pending = self.pending, ""
        return got
    def read_until(self, prompt, timeout=None): return self._take()
    def read_until_any(self, markers, timeout=None):
        got = self._take()
        return got, next((m for m in markers if m.lower() in got.lower()), None)
    def disconnect(self): self.disconnected = True
    def flush_input(self): pass


def send(tr):
    s = bs.BBSSession(tr, "N0CALL")
    s._log = lambda *a: None
    s.PROMPT_BBS = PROMPT
    try:
        return s.send_message("N0XYZ", "hello", "line one\nline two", "P"), None
    except bs.SendAbandoned as e:
        return None, e


# 1. BBS refuses the SP and is back at its prompt
tr = ScriptedBBS(on_cmd="Invalid Call\r\nde N0CALL>", on_title="")
ok, err = send(tr)
check("refused SP: send fails", ok is False)
check("refused SP: nothing typed after the SP", tr.sent == ["sp N0XYZ"], tr.sent)

# 2. No answer at all to SP
tr = ScriptedBBS(on_cmd="", on_title="")
ok, err = send(tr)
check("no title prompt: send fails", ok is False)
check("no title prompt: only LinBPQ's cancel (a bare Enter) follows",
      tr.sent == ["sp N0XYZ", ""], tr.sent)

# 3. Title prompt, but no body prompt
tr = ScriptedBBS(on_cmd=TITLE, on_title="")
ok, err = send(tr)
check("no body prompt: SendAbandoned raised", err is not None, ok)
check("no body prompt: body, /EX and b never typed",
      tr.sent == ["sp N0XYZ", "hello"], tr.sent)
check("no body prompt: link dropped", tr.disconnected)
check("no body prompt: message stays in the Outbox (said so)",
      err is not None and "Outbox" in str(err), str(err))

# 4. Normal send
tr = ScriptedBBS(on_cmd=TITLE, on_title=BODY)
ok, err = send(tr)
check("normal send: confirmed", ok is True, (ok, err, tr.sent))
check("normal send: body then /EX", tr.sent[-3:] == ["line one", "line two", "/EX"],
      tr.sent)

# 5. VaraTransport.wait_until_sent follows BUFFER reports
t = VaraTransport("127.0.0.1", 1, 2, "N0CALL", "N0BBS",
                  profile=VARA_MODEMS["vara_hf"])
t._log = lambda d, s: None
t.connected = True
t._buffer_seen = True
t._buffer_empty_since_send = False
t._buffer = 500
def drain():
    for left in (400, 250, 80, 0):
        time.sleep(0.3)
        with t._cmd_lock:
            t._buffer = left
            if left == 0:
                t._buffer_empty_since_send = True
threading.Thread(target=drain, daemon=True).start()
t0 = time.time()
r = t.wait_until_sent(stall_secs=5)
dt = time.time() - t0
check("VARA wait_until_sent: True once BUFFER reaches 0", r is True)
check("VARA wait_until_sent: waited for the drain (~1.2 s)", 1.0 <= dt < 3, f"{dt:.1f}s")

t._buffer_empty_since_send = False
t._buffer = 300
t0 = time.time()
r = t.wait_until_sent(stall_secs=0.8)
check("VARA wait_until_sent: stuck buffer gives up on no progress",
      r is False and time.time() - t0 < 2.5)

t._buffer_seen = False
check("VARA wait_until_sent: modem that never reports BUFFER -> at once",
      t.wait_until_sent(stall_secs=5) is True)

t._buffer_seen = True
t.connected = False
check("VARA wait_until_sent: link gone -> False", t.wait_until_sent() is False)

print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
