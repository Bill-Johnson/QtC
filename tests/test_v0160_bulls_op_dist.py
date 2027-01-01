"""0.16.0 edits (Bill, 2026-11-29), offline:

  A. Bulletin @DISTRIBUTION — `sb CAT@DIST` from either the To field
     (CAT@DIST, CAT @ DIST) or To CAT + the @ field DIST. Personal mail
     keeps `sp CALL @ BBS`.
  B. Per-BBS page limit (OP) — entry_page_limit / migrate_page_limits;
     Telnet is always 0; the OP record is kept per logged-in user.
  C. Settings → Bulletins → Refresh now — the worker's LC-only session
     (login, LC, hang up; no OP / LM), and MainWindow's dispatch.
"""
import os, sys, types
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import QApplication
app = QApplication.instance() or QApplication([])

import bbs_session as bs
import main_window as mw
import session_runner as SR  # the session engine moved here (refactor step 3)

fails = []
def check(name, cond, extra=""):
    print(("  ok   " if cond else "  FAIL ") + name + (f"  {extra!r}" if extra else ""))
    if not cond:
        fails.append(name)

# ── A. @DISTRIBUTION ────────────────────────────────────────────────
class FakeTransport:
    host, port = "fake", 0
    def __init__(self): self.sent = []
    def send(self, text): self.sent.append(text)
    def read_until(self, prompt, timeout=None):
        p = prompt.lower()
        if p == "itle":   return "Enter Title (only):"
        if p == "essage": return "Enter Message Text (end with /ex or ctrl/z)"
        return "Message: 123 Bid:  123_N0CALL Size: 10\r\nde N0CALL>"
    def read_until_any(self, markers, timeout=None):
        # The title prompt is what this BBS always answers SP/SB with.
        return self.read_until(markers[0], timeout), markers[0]

def first_cmd(to, at, kind):
    t = FakeTransport()
    s = bs.BBSSession(t, "N0CALL")
    s.log_cb = None
    try:
        s.send_message(to, "subj", "body", kind, at)
    except Exception:
        pass
    return t.sent[0] if t.sent else None

print("A. bulletin @DISTRIBUTION")
for to, at, want in [
        ("SITREP@USA", "",      "sb SITREP@USA"),
        ("sitrep @ usa", "",    "sb SITREP@USA"),
        ("SITREP",     "USA",   "sb SITREP@USA"),
        ("SITREP",     "@usa",  "sb SITREP@USA"),
        ("SITREP",     "",      "sb SITREP"),
        ("SITREP@WW",  "USA",   "sb SITREP@WW"),     # To field wins
]:
    got = first_cmd(to, at, "B")
    check(f"B To={to!r} @={at!r} -> {want}", got == want, got)
got = first_cmd("N0CALL", "N0BBS.#NIN.IN.USA.NOAM", "P")
check("personal still `sp CALL @ BBS`",
      got == "sp N0CALL @ N0BBS.#NIN.IN.USA.NOAM", got)

# ── B. per-BBS OP ───────────────────────────────────────────────────
print("B. per-BBS page limit")
cfg = {"app": {"page_limit": 25}}
epl = mw.entry_page_limit
check("entry without a value uses the default", epl(cfg, {"transport": "vara_fm"}) == 25)
check("entry value wins", epl(cfg, {"transport": "vara_hf", "page_limit": 10}) == 10)
check("0 = no paging kept", epl(cfg, {"transport": "direwolf", "page_limit": 0}) == 0)
check("Telnet is always 0", epl(cfg, {"transport": "telnet", "page_limit": 30}) == 0)
check("toolbar telnet (no entry value) is 0", epl(cfg, {"transport": "telnet"}) == 0)
check("junk value falls back", epl(cfg, {"transport": "vara_hf", "page_limit": "x"}) == 25)
check("bool is not a page limit", epl(cfg, {"transport": "vara_hf", "page_limit": True}) == 25)
check("no app section -> 20", epl({}, {}) == 20)

cfg = {"app": {"page_limit": 15}, "bbs_list": [
    {"callsign": "N0BBS-1", "transport": "vara_hf"},
    {"callsign": "N0BBS-1", "transport": "telnet"},
    {"callsign": "N0BBS-2", "transport": "direwolf", "page_limit": 40},
]}
n = mw.migrate_page_limits(cfg)
check("migration filled the two entries without one", n == 2, n)
check("RF entry got the old global value", cfg["bbs_list"][0]["page_limit"] == 15)
check("Telnet entry got 0", cfg["bbs_list"][1]["page_limit"] == 0)
check("existing value untouched", cfg["bbs_list"][2]["page_limit"] == 40)
check("migration runs once", mw.migrate_page_limits(cfg) == 0)

# _maybe_set_page_length: right value, right record key
SR.save_config = lambda c: None
class OPSession:
    def __init__(self): self.sent = []; self.page_length = 0
    def set_page_length(self, n): self.sent.append(n); return "confirmed"

def op_run(entry, cfg):
    w = types.SimpleNamespace(config=cfg, bbs_entry=entry, session=OPSession(),
                              sig_log=types.SimpleNamespace(emit=lambda *_: None),
                              OP_REFRESH_DAYS=30)
    mw.SessionWorker._maybe_set_page_length(w, "N0CALL@N0BBS-1")
    return w.session.sent

cfg = {"app": {"page_limit": 20}}
check("RF entry sends its own OP", op_run({"transport": "vara_fm", "page_limit": 30}, cfg) == [30])
check("record kept under the callsign", "N0CALL@N0BBS-1" in cfg["bbs_paging"])
check("same value again is not resent",
      op_run({"transport": "vara_fm", "page_limit": 30}, cfg) == [])
check("changed value is resent next connect",
      op_run({"transport": "vara_fm", "page_limit": 20}, cfg) == [20])
tel = {"transport": "telnet", "telnet_user": "kn0call", "page_limit": 20}
check("Telnet sends OP 0", op_run(tel, cfg) == [0])
check("Telnet record kept under the Telnet username",
      cfg["bbs_paging"].get("KN0CALL@N0BBS-1", {}).get("value") == 0, cfg["bbs_paging"])
check("RF record not overwritten by Telnet",
      cfg["bbs_paging"]["N0CALL@N0BBS-1"]["value"] == 20)
check("RF after Telnet is not resent",
      op_run({"transport": "vara_fm", "page_limit": 20}, cfg) == [])

# ── C1. worker: LC-only session ─────────────────────────────────────
print("C. Refresh now")
calls = []
class LCSession:
    new_user = False
    def __init__(self, ok=True):
        self.ok = ok
        self.transport = types.SimpleNamespace(
            flush_input=lambda: None, set_terminal_mode=lambda on: None)
    def connect_and_login(self): calls.append("login"); return self.ok
    def abandon_login(self):     calls.append("abandon")
    def list_categories(self):   calls.append("lc"); return [("ALL", 3), ("WX", 1)]
    def check_mail(self, **k):   calls.append("lm"); raise AssertionError("LM sent")
    def set_page_length(self, n): calls.append("op"); return "confirmed"
    def logout(self, skip_bye=False): calls.append("bye")

class FakeDB:
    def __init__(self): self.notes = []
    def create_system_message(self, *a): self.notes.append(a)

def worker(sess):
    w = mw.SessionWorker({"user": {"callsign": "N0CALL", "home_bbs": "N0BBS"},
                          "bulletins": {}}, {"callsign": "N0BBS-1",
                          "transport": "telnet"}, FakeDB())
    w._make_session = lambda: sess
    got = {"connected": 0, "ready": [], "disc": 0, "err": []}
    w.sig_connected.connect(lambda: got.__setitem__("connected", got["connected"] + 1))
    w.sig_categories_ready.connect(lambda c, o: got["ready"].append(c))
    w.sig_disconnected.connect(lambda: got.__setitem__("disc", got["disc"] + 1))
    w.sig_error.connect(lambda m: got["err"].append(m))
    w.sig_log.connect(lambda m: None)
    return w, got

calls.clear()
w, got = worker(LCSession())
w._run_connect_lc()
check("login, LC, bye — nothing else", calls == ["login", "lc", "bye"], calls)
check("categories reported", got["ready"] == [[("ALL", 3), ("WX", 1)]], got["ready"])
check("connected + disconnected signalled", got["connected"] == 1 and got["disc"] == 1, got)
check("categories + timestamp saved",
      w.config["bulletins"]["auto_category_update"]["known_categories"] == [["ALL", 3], ["WX", 1]]
      and w.config["bulletins"]["auto_category_update"]["last_lc_at"])

calls.clear()
w, got = worker(LCSession())
w.lc_cancel = True
w._run_connect_lc()
check("cancelled: login then bye, no LC", calls == ["login", "bye"], calls)
check("cancelled: no categories", got["ready"] == [])

calls.clear()
w, got = worker(LCSession(ok=False))
w._run_connect_lc()
check("login failure: error, no LC, link closed (2026-12-19)",
      calls == ["login", "abandon"] and got["err"], (calls, got["err"]))

# ── C1b. LC with no full answer keeps the saved list (R1 2026-12-06) ─
class LCNoAnswer(LCSession):
    def list_categories(self): calls.append("lc"); return None

calls.clear()
w, got = worker(LCNoAnswer())
auto = w.config["bulletins"].setdefault("auto_category_update", {})
auto["known_categories"] = [["ALL", 1], ["WX", 35]]
auto["last_lc_at"] = "2026-12-01T00:00:00Z"
_saved = []
_orig_save = SR.save_config
SR.save_config = lambda c: _saved.append(1)
try:
    w._run_connect_lc()
finally:
    SR.save_config = _orig_save
check("no answer: known list kept",
      auto["known_categories"] == [["ALL", 1], ["WX", 35]], auto)
check("no answer: last_lc_at not reset",
      auto["last_lc_at"] == "2026-12-01T00:00:00Z", auto)
check("no answer: config not saved", _saved == [], _saved)
check("no answer: old list handed on, still hangs up",
      got["ready"] == [[("ALL", 1), ("WX", 35)]] and calls[-1] == "bye",
      (got["ready"], calls))

# session level: aborted / timed-out LC read -> None; a real empty -> []
import bbs_session as _bs
def _lc_with(state, raw):
    s = _bs.BBSSession.__new__(_bs.BBSSession)
    s._send = lambda *_: None
    s._log = lambda *_: None
    s.end_listing = lambda: None
    s._expect_paged = lambda *a, **k: (raw, state)
    return _bs.BBSSession.list_categories(s)
check("session: abort -> None", _lc_with("abort", "") is None)
check("session: timeout -> None", _lc_with("timeout", "ALL 1") is None)
check("session: prompt, none posted -> []",
      _lc_with("prompt", "\r\nde N0CALL>") == [])
check("session: prompt -> pairs",
      _lc_with("prompt", "ALL    1  WX     35 \r\nde N0CALL>")
      == [("ALL", 1), ("WX", 35)])

# ── C2. MainWindow.bull_refresh_categories dispatch ─────────────────
def stand_in(connected=False, home_ok=True, btn_enabled=True,
             entries=(), current=0, home="N0BBS.#NIN.IN.USA.NOAM",
             connect_refuses=False):
    s = types.SimpleNamespace()
    s.config = {"user": {"home_bbs": home}, "bbs_list": list(entries)}
    s._lc_refresh = None
    s._lc_only_pending = False
    s._lc_only_session = False
    s._signing_off = False
    s._logged_in = connected
    s.lc_sent = []
    s.worker = (types.SimpleNamespace(
                    session=object(),
                    do_list_categories=lambda **k: s.lc_sent.append(k))
                if connected else None)
    s._is_home_bbs = lambda: home_ok
    s._get_active_bbs_entry = lambda: {"callsign": "W1XYZ-1"}
    enabled = {"v": btn_enabled}
    s.btn_connect = types.SimpleNamespace(isEnabled=lambda: enabled["v"])
    items = list(entries)
    s.bbs_combo = types.SimpleNamespace(
        count=lambda: len(items), itemData=lambda i: items[i],
        currentIndex=lambda: current,
        setCurrentIndex=lambda i: setattr(s, "picked", i))
    s.picked = None
    # Putting the toolbar back: tests/test_toolbar_keeps_choice.py
    s._mc_toolbar_before = s._mc_toolbar_set = None
    s._toolbar_state = lambda: {"picked": s.picked}
    s._mc_put_toolbar_back = lambda: None
    def _on_connect():
        s.connect_pending_flag = s._lc_only_pending
        if not connect_refuses:
            enabled["v"] = False
    s._on_connect = _on_connect
    s._refresh_entry_index = types.MethodType(mw.MainWindow._refresh_entry_index, s)
    s._ask_home_entry = lambda ways: ways[0]   # see test_refresh_connection.py
    return s

def run(s):
    out = {"status": [], "done": [], "fail": []}
    mw.MainWindow.bull_refresh_categories(
        s, lambda t, c: out["status"].append((t, c)),
        lambda c: out["done"].append(c), lambda m: out["fail"].append(m))
    return out

E = [{"callsign": "W1XYZ-1", "transport": "vara_hf"},
     {"callsign": "N0BBS-1", "transport": "vara_fm"},
     {"callsign": "N0BBS-1", "transport": "telnet"}]

s = stand_in(connected=True)
o = run(s)
check("connected to Home: LC straight away", s.lc_sent and not o["fail"], o)
check("…and it stays connected (no connect started)", s.picked is None)

s = stand_in(connected=True, home_ok=False)
o = run(s)
check("connected elsewhere: refused with a reason",
      o["fail"] and "not your Home BBS" in o["fail"][0] and not s.lc_sent, o)

s = stand_in(entries=E, current=0)
o = run(s)
check("not connected: calls the Home entry picked", s.picked == 1, s.picked)
check("…connect is flagged LC-only", s.connect_pending_flag is True)
check("…status says connecting, Cancel offered",
      o["status"] and o["status"][-1][1] is True and "N0BBS-1" in o["status"][-1][0], o)

s = stand_in(entries=E, current=2)
run(s)
check("toolbar's current Home entry wins (Telnet)", s.picked == 2, s.picked)

s = stand_in(entries=E[:1])
o = run(s)
check("Home not in BBS List: refused", o["fail"] and "isn't in the BBS List" in o["fail"][0], o)

s = stand_in(entries=E, home="")
o = run(s)
check("no Home BBS set: refused", o["fail"] and "My Station" in o["fail"][0], o)

s = stand_in(entries=E, btn_enabled=False)
o = run(s)
check("busy connecting: refused", o["fail"] and "busy" in o["fail"][0], o)

s = stand_in(entries=E, connect_refuses=True)
o = run(s)
check("_on_connect refused (e.g. no Telnet login): quiet fail, state cleared",
      o["fail"] == [None] and s._lc_refresh is None and not s._lc_only_pending, o)

s = stand_in(connected=True)
s._lc_refresh = {"on_fail": None}
o = run(s)
check("second press while running: refused", o["fail"] and "already" in o["fail"][0], o)

# v1 #1 (2026-12-06, G7): Refresh now pressed in the ~3 s between LC done
# and the hang-up queued an LC that ran after the link was gone.
s = stand_in(connected=True)
s._lc_only_session = True          # Refresh now's own link, LC finished
o = run(s)
check("v1#1 press during Refresh now's hang-up: refused, no LC queued",
      o["fail"] and "hanging up" in o["fail"][0] and not s.lc_sent, o)
s = stand_in(connected=True)
s._signing_off = True              # any session hanging up
o = run(s)
check("v1#1 press while any session hangs up: refused, no LC queued",
      o["fail"] and "hanging up" in o["fail"][0] and not s.lc_sent, o)
check("v1#1 …and the refusal leaves no refresh marked running",
      s._lc_refresh is None)

# The flags are set where the hang-up starts and cleared when it ends.
def flag_host():
    h = types.SimpleNamespace(_signing_off=False, _lc_only_session=False,
                              _logged_in=True, _mc_session_owned=False,
                              _login_only_connect=False)
    h.worker = types.SimpleNamespace(session=object(),
                                     do_disconnect=lambda: None,
                                     cancel_connect=lambda: False)
    h._set_status = lambda *a, **k: None
    h._on_disconnect = lambda: None
    return h
_qt = mw.QTimer
mw.QTimer = types.SimpleNamespace(singleShot=lambda ms, f: None)
h = flag_host()
mw.MainWindow._auto_disconnect_if_done(h)
check("v1#1 auto hang-up sets signing-off before its 800 ms wait",
      h._signing_off is True)
mw.QTimer = _qt
h = flag_host()
mw.MainWindow._on_disconnect(h)
check("v1#1 Disconnect sets signing-off", h._signing_off is True)
h = flag_host(); h._logged_in = False
h.worker.cancel_connect = lambda: True
mw.MainWindow._on_disconnect(h)
check("v1#1 cancelling a connect is not a sign-off",
      h._signing_off is False)
src = open(mw.__file__, encoding="utf-8").read()
for fn in ("def _on_disconnected(self):", "def _on_error(self, msg: str):"):
    body = src.split(fn, 1)[1].split("\n    def ", 1)[0]
    check(f"v1#1 {fn.split('(')[0][4:]} clears both flags",
          "self._lc_only_session = False" in body
          and "self._signing_off     = False" in body)

# ── D. Drafts / Outbox time column (2026-11-29) ─────────────────────
print("D. short local time")
from datetime import datetime, timezone
utc = datetime(2026, 11, 29, 18, 17, 5, tzinfo=timezone.utc)
want = utc.astimezone().strftime("%d-%b %H:%M")
check("UTC stamp shown as local '29-Nov HH:MM'",
      mw.short_local_time("2026-11-29 18:17:05") == want, mw.short_local_time("2026-11-29 18:17:05"))
check("empty stays empty", mw.short_local_time(None) == "" and mw.short_local_time("") == "")
check("unparsable kept (cut to 16)", mw.short_local_time("not a timestamp at all") == "not a timestamp ")

print()
print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
