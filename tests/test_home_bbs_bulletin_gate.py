"""Bulletins run on the Home BBS only — never "anywhere".

Bill's rule since bulletins were added: LC and the `L> CATEGORY` sweep
run only on the Home BBS. Bulletin dedup is per BBS (msg number + BBS),
so on any other BBS every bulletin looks new and is downloaded again,
and it costs shared airtime.

Bug found 2026-12-13 (while writing the manual): with Home BBS BLANK,
_is_home_bbs() returned True ("allow bulletins anywhere", from v0.9.6),
so a user with "Check for new bulletins on connect" ticked got LC on
whatever BBS they connected to, and the full sweep on every BBS if any
category was ticked. Blank must mean NOT home.

Section 6 (v1 #9, Bill 2026-12-08): the first Home BBS connect runs one
LC even with "Check for new bulletins on connect" off; never again with
the box off; nothing downloads.

Also checks the Settings → Bulletins tab greys out (and says why) while
the Home BBS is blank, following My Station as typed.
Fictional callsigns only.
"""
import os, sys, types
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))   # the QtC/ directory
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import main_window as mw

fails = total = 0


def check(name, cond, detail=""):
    global fails, total
    total += 1
    fails += not cond
    print(f"{'PASS' if cond else 'FAIL'}  {name}" +
          (f"   {detail}" if detail and not cond else ""))


# Run QTimer.singleShot callbacks at once so the worker calls are seen.
mw.QTimer = types.SimpleNamespace(singleShot=lambda _ms, f: f())


def stand_in(home, connected_call="W1XYZ-1", subs=("WX",), last_lc=None,
             box=True):
    s = types.SimpleNamespace()
    s.LC_REFRESH_DAYS = mw.MainWindow.LC_REFRESH_DAYS
    s._post_lc_action = None
    s.config = {"user": {"home_bbs": home},
                "bulletins": {"check_on_connect": box,
                              "subscriptions": list(subs),
                              "auto_category_update":
                                  {"last_lc_at": last_lc}}}
    s._get_active_bbs_entry = lambda: {"callsign": connected_call}
    s._mc_session_owned = False
    s.sent = []
    s.worker = types.SimpleNamespace(
        do_list_categories=lambda **k: s.sent.append("LC"),
        do_check_bulletins=lambda subs, **k: s.sent.append("L>"))
    s._set_status = lambda *a, **k: None
    s._prompt_outbox = lambda: s.sent.append("outbox")
    for name in ("_is_home_bbs", "_auto_category_update_due",
                 "_start_bulletin_stage", "_begin_bulletin_check"):
        setattr(s, name, types.MethodType(getattr(mw.MainWindow, name), s))
    return s


# ── 1. _is_home_bbs() ───────────────────────────────────────────────
check("1a blank Home BBS is NOT home",
      stand_in("")._is_home_bbs() is False)
check("1b spaces-only Home BBS is NOT home",
      stand_in("   ")._is_home_bbs() is False)
check("1c matching base call is home",
      stand_in("W1XYZ.#REG.ST.USA.NOAM")._is_home_bbs() is True)
check("1d other BBS is not home",
      stand_in("N0BBS.#REG.ST.USA.NOAM")._is_home_bbs() is False)

# ── 2. Connect flow: blank Home BBS sends neither LC nor L> ─────────
s = stand_in("")                       # LC due (never run), WX ticked
s._start_bulletin_stage()
check("2a blank Home BBS: no LC, no L>, straight to outbox",
      s.sent == ["outbox"], s.sent)

s = stand_in("", subs=())              # LC-only case (nothing ticked)
s._start_bulletin_stage()
check("2b blank Home BBS, nothing ticked: no LC either",
      s.sent == ["outbox"], s.sent)

# ── 3. Home BBS set: unchanged behaviour ────────────────────────────
s = stand_in("W1XYZ.#REG.ST.USA.NOAM", last_lc="2099-01-01T00:00:00")
s._start_bulletin_stage()
check("3a on the Home BBS, LC not due: the L> sweep runs",
      s.sent == ["L>"], s.sent)

s = stand_in("W1XYZ.#REG.ST.USA.NOAM")
s._start_bulletin_stage()
check("3b on the Home BBS, LC due: LC runs first",
      s.sent == ["LC"], s.sent)

import datetime as _dt
def _ago(days):
    return (_dt.datetime.utcnow() - _dt.timedelta(days=days)
            ).strftime("%Y-%m-%dT%H:%M:%S")
check("3d LC re-check is 10 days (Bill 12-08: bulls expire ~30 days)",
      mw.MainWindow.LC_REFRESH_DAYS == 10)
check("3e LC not due 9 days after the last one",
      not stand_in("W1XYZ", last_lc=_ago(9))._auto_category_update_due())
check("3f LC due 11 days after the last one",
      stand_in("W1XYZ", last_lc=_ago(11))._auto_category_update_due())

s = stand_in("N0BBS.#REG.ST.USA.NOAM")
s._start_bulletin_stage()
check("3c Home BBS set, connected elsewhere: no LC, no L>",
      s.sent == ["outbox"], s.sent)

# ── 4. Settings → Bulletins tab greys out without a Home BBS ────────
def dlg_for(home):
    cfg = {"user": {"callsign": "N0CALL", "name": "Pat", "home_bbs": home},
           "bbs_list": [], "app": {}, "ptt": {}, "mail_call": {},
           "bulletins": {"check_on_connect": True, "subscriptions": ["WX"]}}
    return mw.SettingsDialog(cfg)

d = dlg_for("")
check("4a blank: master switch greyed", not d.chk_bull_auto.isEnabled())
check("4b blank: category list greyed", not d.lst_bull_cats.isEnabled())
check("4c blank: reset box greyed", not d._bull_reset_box.isEnabled())
check("4d blank: the reason is shown",
      d.lbl_bull_no_home.isVisibleTo(d._tab_bulletins))
check("4e blank: tick mark kept, not cleared", d.chk_bull_auto.isChecked())

d.e_home_bbs.setText("W1XYZ.#REG.ST.USA.NOAM")   # typed in My Station
d._tabs.setCurrentWidget(d._tab_bulletins)
check("4f Home BBS typed, tab shown: enabled again",
      d.chk_bull_auto.isEnabled() and d.lst_bull_cats.isEnabled()
      and d._bull_reset_box.isEnabled())
check("4g Home BBS typed: reason hidden",
      not d.lbl_bull_no_home.isVisibleTo(d._tab_bulletins))

d = dlg_for("W1XYZ.#REG.ST.USA.NOAM")
check("4h Home BBS saved: enabled from the start",
      d.chk_bull_auto.isEnabled() and d.lst_bull_cats.isEnabled())
check("4i Home BBS saved: no reason shown",
      not d.lbl_bull_no_home.isVisibleTo(d._tab_bulletins))

check("4j Be kind box on the Bulletins tab (Bill 12-17)",
      "Be kind to your sysop" in d.lbl_bull_be_kind.text()
      and "Tick only the categories" in d.lbl_bull_be_kind.text())

# ── 5. Home BBS change clears the LC timer + old category list (12-13)
from PyQt6.QtWidgets import QWidget

def ok_with(old_home, new_home):
    parent = QWidget()
    parent.config = {"bulletins": {"auto_category_update": {
        "last_lc_at": "2026-12-10T12:00:00",
        "known_categories": [["WX", 3]]}}}
    cfg = {"user": {"callsign": "N0CALL", "name": "Pat",
                    "home_bbs": old_home},
           "bbs_list": [], "app": {}, "ptt": {}, "mail_call": {},
           "bulletins": {"check_on_connect": True, "subscriptions": ["WX"]}}
    d = mw.SettingsDialog(cfg, parent)
    d._confirm_odd_home_bbs = lambda problem: True
    d.e_home_bbs.setText(new_home)
    d._on_accept()
    return d._cfg["bulletins"]["auto_category_update"]

a = ok_with("W1XYZ.#REG.ST.USA.NOAM", "N0BBS.#REG.ST.USA.NOAM")
check("5a new Home BBS: LC timer cleared (LC on next connect)",
      a["last_lc_at"] is None, a)
check("5a2 new Home BBS: old category list cleared (no notice flood)",
      a["known_categories"] == [], a)
a = ok_with("W1XYZ.#REG.ST.USA.NOAM", "W1XYZ.#REG.ST.USA.NOAM")
check("5b same Home BBS: LC timer kept",
      a["last_lc_at"] == "2026-12-10T12:00:00", a)
check("5b2 same Home BBS: category list kept",
      a["known_categories"] == [["WX", 3]], a)
a = ok_with("W1XYZ", "W1XYZ.#REG.ST.USA.NOAM")
check("5c same base call, full address added: LC timer kept",
      a["last_lc_at"] == "2026-12-10T12:00:00", a)
a = ok_with("", "W1XYZ.#REG.ST.USA.NOAM")
check("5d first Home BBS set: LC timer cleared",
      a["last_lc_at"] is None, a)

# ── 6. v1 #9: first Home BBS connect runs one LC even with the box off
s = stand_in("W1XYZ.#REG.ST.USA.NOAM", box=False)
s._start_bulletin_stage()
check("6a box off, never listed: exactly one LC, no L> sweep",
      s.sent == ["LC"], s.sent)
check("6b box off: after the LC it goes on to the outbox, no download",
      s._post_lc_action == s._prompt_outbox, s._post_lc_action)
s = stand_in("W1XYZ.#REG.ST.USA.NOAM", box=False, subs=())
s._start_bulletin_stage()
check("6c box off, nothing ticked, never listed: one LC",
      s.sent == ["LC"], s.sent)
s = stand_in("W1XYZ.#REG.ST.USA.NOAM", box=False, last_lc=_ago(1))
s._start_bulletin_stage()
check("6d box off, already listed: no LC, straight to outbox",
      s.sent == ["outbox"], s.sent)
s = stand_in("W1XYZ.#REG.ST.USA.NOAM", box=False, last_lc=_ago(100))
s._start_bulletin_stage()
check("6e box off: no 10-day re-check (only the first LC)",
      s.sent == ["outbox"], s.sent)
s = stand_in("N0BBS.#REG.ST.USA.NOAM", box=False)
s._start_bulletin_stage()
check("6f box off, connected to another BBS: no LC",
      s.sent == ["outbox"], s.sent)
s = stand_in("", box=False)
s._start_bulletin_stage()
check("6g box off, blank Home BBS: no LC",
      s.sent == ["outbox"], s.sent)
s = stand_in("W1XYZ.#REG.ST.USA.NOAM", last_lc="garbage", box=False)
check("6h box off, any stored last_lc_at (even unreadable): no LC",
      s._auto_category_update_due() is False)


# The same first LC when the first connect finds new mail (the
# _on_download_done path), not only on the no-mail path.
def after_download(home, box, last_lc=None):
    s = stand_in(home, box=box, last_lc=last_lc)
    s._sr_active = False
    s.terminal = s.debug_view = types.SimpleNamespace(
        append=lambda *a, **k: None)
    s._refresh_folder = lambda *a: None
    s._update_folder_counts = lambda: None
    s.db = types.SimpleNamespace(get_pending_outbox=lambda: [])
    s._auto_disconnect_if_done = lambda: s.sent.append("outbox")
    s._on_download_done = types.MethodType(
        mw.MainWindow._on_download_done, s)
    s._on_download_done(2)
    return s.sent

r = after_download("W1XYZ.#REG.ST.USA.NOAM", box=False)
check("6i new mail on the first Home BBS connect, box off: one LC",
      r == ["LC"], r)
r = after_download("W1XYZ.#REG.ST.USA.NOAM", box=False, last_lc=_ago(1))
check("6j new mail, box off, already listed: no LC",
      r == ["outbox"], r)
r = after_download("N0BBS.#REG.ST.USA.NOAM", box=False)
check("6k new mail on another BBS, box off: no LC",
      r == ["outbox"], r)
r = after_download("W1XYZ.#REG.ST.USA.NOAM", box=True, last_lc=_ago(1))
check("6l new mail, box on + ticked, listed: the L> sweep as before",
      r == ["L>"], r)

print(f"\n{total - fails}/{total} passed")
sys.exit(1 if fails else 0)
