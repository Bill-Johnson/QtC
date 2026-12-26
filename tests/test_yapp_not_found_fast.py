"""YAPP 'file not found' is reported at once (R1/R2, 2026-12-06).

On air (VARA FM and VARA HF, flrig and rigctld) every `yapp nosuchfile.txt`
took ~22 s to show its error. The BBS's VARA log proved the whole reply
("File ... not found" + prompt) was delivered and acked in one frame.
Cause: the YAPP receiver read the prompt to spot the refusal, then
download_file()'s clean-up waited for ANOTHER prompt and sat out its 20 s
silence timer. A fake VARA plays the reply through the shipping
VaraTransport + BBSSession.
"""
import os, sys, threading, time, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)

src = open(os.path.join(HERE, "test_vara_link_lost.py"), encoding="utf-8").read()
ns = {"__file__": os.path.join(HERE, "test_vara_link_lost.py")}
exec(compile(src.split("# ── 1. Link dies")[0], ns["__file__"], "exec"), ns)
FakeVara, make = ns["FakeVara"], ns["make"]

fails = 0
def check(name, cond, extra=""):
    global fails
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f"   {extra}" if extra and not cond else ""))

vara = FakeVara()
t, s, log = make(vara)
r = {}
th = threading.Thread(target=lambda: r.setdefault("ok", s.connect_and_login()),
                      daemon=True)
th.start()
vara.ready.wait(15); time.sleep(0.5)
vara.send_data("[BPQ-6.0.25.36-IHJM$]\rde N0CALL>")
th.join(30)
check("fake login works", r.get("ok") is True, r)

def dl():
    try:
        s.download_file("nosuchfile.txt", tempfile.mkdtemp())
    except Exception as e:
        r["err"] = str(e)
th = threading.Thread(target=dl, daemon=True); th.start()
time.sleep(1.0)
t1 = time.time()
vara.send_data("File nosuchfile.txt not found\r\rde N0CALL>")
th.join(40)
took = time.time() - t1
check("error comes at once (not after a 20 s wait)", took < 3, f"{took:.1f}s")
check("error carries the BBS's words",
      "File nosuchfile.txt not found" in r.get("err", ""), r.get("err"))
check("the BBS prompt is shown after it", "[RX] de N0CALL>" in log, log[-5:])
check("terminal mode back on", getattr(t, "_terminal_mode", True) is True)
vara.close()
print(f"\nFAILURES: {fails or 'none'}")
sys.exit(1 if fails else 0)
