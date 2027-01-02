# QtC v1.1.0-dev — mailcall.py  (built 2027-01-01)
# QtC — A multi-modem BBS mail client for amateur radio.
# Connects to LinBPQ/BPQ32 nodes over RF modems, packet, and Telnet.
#
# Copyright (C) 2025-2027 Bill Johnson, KC9MTP
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""Mail-Call !!! schedule rules: when the next check fires, and whether it may.

Moved out of main_window.py's MailCallScheduler on 2026-12-12 (refactor
step 2; see CLAUDE.md, "Core modules vs main_window.py"). Qt-free and
stateless: every function takes the config (or its "mail_call" part) and
returns an answer. The QTimer, signals and the busy check stay in
main_window.MailCallScheduler, which calls these.

Rules kept from the scheduler's design contract:
  - Missed slot on launch: NEVER catch up; the next slot is always > now.
  - A fire needs the chosen BBS still in bbs_list, and for RF entries the
    current Mail-Call responsibility acceptance.
"""
from datetime import datetime, timedelta

from transport import bbs_entry_key, find_bbs_entry

# The RF responsibility text version. Bump ONLY for a change an operator who
# already accepted must see again: validate() stops RF Mail-Call until the
# current version is accepted, so a bump silently disables scheduled sessions
# until the user reopens Settings (the v0.15.0 §97.221 line did not bump it
# for that reason). SettingsDialog.MAILCALL_RESPONSIBILITY_VERSION points here.
RESPONSIBILITY_VERSION = 1


# "Every N minutes", for a sysop's own BBS over Telnet only (see own_bbs).
# Each divides the hour, so the slots fall at the same minutes every hour.
MINUTE_CHOICES = (10, 15, 20, 30, 60)


def mail_call_cfg(cfg: dict) -> dict:
    return (cfg or {}).get("mail_call", {}) or {}


def now(mc: dict) -> datetime:
    """The clock Mail-Call slots are set in: UTC or local, per the setting."""
    if mc.get("time_zone", "local") == "utc":
        return datetime.utcnow()
    return datetime.now()


def slots_for_day(day_date, mc: dict) -> list:
    """Sorted [datetime] slots for the given calendar day."""
    mode  = mc.get("schedule_mode", "twice")
    times = []
    if   mode == "once":   times = [(8, 0)]
    elif mode == "twice":  times = [(8, 0), (20, 0)]
    elif mode == "thrice": times = [(6, 0), (14, 0), (22, 0)]
    elif mode == "every":
        n = max(2, int(mc.get("every_n_hours", 4)))
        times = [(h, 0) for h in range(0, 24, n)]
    elif mode == "minutes":
        n = mc.get("every_n_minutes")
        n = n if n in MINUTE_CHOICES else 60
        times = [(h, m) for h in range(24) for m in range(0, 60, n)]
    elif mode == "custom":
        for s in mc.get("custom_times", []) or []:
            try:
                h, m = s.split(":")
                times.append((int(h), int(m)))
            except (ValueError, AttributeError):
                continue
    times.sort()
    return [datetime(day_date.year, day_date.month, day_date.day, h, m)
            for h, m in times]


def next_fire(mc: dict, after: datetime):
    """First slot strictly after `after`, scanning today + tomorrow + +2d.
    None when the schedule has no slots at all."""
    for offset in range(3):
        day = (after + timedelta(days=offset)).date()
        for s in slots_for_day(day, mc):
            if s > after:
                return s
    return None


def find_entry(cfg: dict):
    """The bbs_list entry Mail-Call is set to, or None if it's gone."""
    entries = (cfg or {}).get("bbs_list", [])
    i = find_bbs_entry(entries, mail_call_cfg(cfg).get("bbs_key"))
    return entries[i] if i >= 0 else None


def entry_key(entry: dict) -> dict:
    """What "mail_call" -> "bbs_key" holds: which bbs_list entry to use."""
    return bbs_entry_key(entry)


def _base(call: str) -> str:
    return (call or "").strip().upper().split(".")[0].split("-")[0]


def home_entries(cfg: dict) -> list:
    """Every bbs_list entry for the Home BBS: all the ways to reach it."""
    home = _base(((cfg or {}).get("user") or {}).get("home_bbs"))
    return [e for e in (cfg or {}).get("bbs_list", [])
            if home and _base(e.get("callsign")) == home]


def chosen_home_entry(cfg: dict):
    """The Home BBS entry the user CHOSE as the Mail-Call Connection, or
    None. It counts with Mail-Call off too.

    Settings has always saved a bbs_key on every OK, the first match when
    nobody picked one, so the key alone proves nothing. "bbs_chosen" says
    so since 1.1 (picked, or showing on the Mail-Call tab at OK). Before
    that, a key that isn't the first match was picked."""
    mc, ways = mail_call_cfg(cfg), home_entries(cfg)
    entry = find_entry(cfg)
    at = next((i for i, e in enumerate(ways) if e is entry), -1)
    if at > 0 or (at == 0 and (mc.get("enabled") or mc.get("bbs_chosen"))):
        return entry
    return None


def own_bbs(callsign: str, entry: dict) -> bool:
    """True when entry is the user's own BBS over Telnet: no radio, nobody
    else's sysop, so checks may be minutes apart (Bill, 2026-12-31).
    Everything else keeps the 2-hour minimum. SSIDs don't matter."""
    return bool(entry and entry.get("transport") == "telnet"
                and _base(callsign)
                and _base(callsign) == _base(entry.get("callsign")))


def _minutes_not_allowed(cfg: dict, entry: dict) -> bool:
    return (mail_call_cfg(cfg).get("schedule_mode") == "minutes"
            and not own_bbs((cfg.get("user") or {}).get("callsign"), entry))


def follow_list_edit(cfg: dict, old_list: list, origins: list) -> str:
    """The BBS List was edited: keep Mail-Call on the entry it was set to.

    cfg already holds the new bbs_list. origins[i] is the old position of
    new entry i (None = new). An edited entry gets its new key. If that
    entry is gone or can't be used, Mail-Call is turned OFF and the reason
    is returned: an unattended session never moves to another BBS, modem
    or radio by itself."""
    mc = cfg.get("mail_call") or {}
    old = find_entry({"mail_call": mc, "bbs_list": old_list})
    if old is None:
        return ""
    at = next(i for i, e in enumerate(old_list) if e is old)
    why = ""
    if at not in origins:
        why = "The BBS entry it used was removed."
    else:
        new = cfg["bbs_list"][origins.index(at)]
        mc["bbs_key"] = entry_key(new)
        if _base(new.get("callsign")) != _base(
                (cfg.get("user") or {}).get("home_bbs")):
            why = "The BBS entry it used is no longer your Home BBS."
        elif (new.get("transport") != "telnet"
                and int(mc.get("responsibility_accepted_rf_version", 0))
                < RESPONSIBILITY_VERSION):
            why = ("The BBS entry it used now goes over the radio, and the "
                   "RF responsibility text has not been accepted yet.")
        elif _minutes_not_allowed(cfg, new):
            why = ("Its schedule is minutes apart, which is only for your "
                   "own BBS over Telnet.")
    if not why or not mc.get("enabled"):
        return ""
    mc["enabled"] = False
    return why


def validate(cfg: dict):
    """(entry, error_text). entry is None when Mail-Call cannot fire now,
    and error_text says why, for the status line."""
    mc = mail_call_cfg(cfg)
    if not mc.get("enabled"):
        return None, "Mail-Call: disabled"
    entry = find_entry(cfg)
    if entry is None:
        return None, "Mail-Call: chosen BBS no longer in BBS List"
    # Only RF requires responsibility acceptance — Telnet has no RF
    # safety surface, so Telnet fires are not gated on it.
    if entry.get("transport") != "telnet":
        if int(mc.get("responsibility_accepted_rf_version", 0)) \
                < RESPONSIBILITY_VERSION:
            return None, "Mail-Call: RF responsibility not accepted"
    # Settings only offers it where it's allowed; this is for a config that
    # changed since.
    if _minutes_not_allowed(cfg, entry):
        return None, "Mail-Call: minutes apart is only for your own BBS over Telnet"
    return entry, ""


def status_text(next_at: datetime, now_at: datetime, mc: dict) -> str:
    """'Next Mail-Call: 20:00 Local  (in 3h 05m)'."""
    secs  = max(0, int((next_at - now_at).total_seconds()))
    h, m  = divmod(secs // 60, 60)
    tz_lbl = "UTC" if mc.get("time_zone", "local") == "utc" else "Local"
    return f"Next Mail-Call: {next_at.strftime('%H:%M')} {tz_lbl}  (in {h}h {m:02d}m)"


# ── The countdown in the main window ─────────────────────────────────
# "small": the line in the status bar, as always. "large": a block in the
# toolbar. Small is the default: checks minutes apart would otherwise keep a
# bright countdown running all day (Bill, 2027-01-01).
INDICATORS = ("small", "large")

# Under this, the large one turns amber. Not for checks minutes apart, which
# would be amber most of the time.
SOON_SECS = 5 * 60

# validate()'s reasons, short enough for the toolbar. The tooltip has the
# whole text.
_SHORT_PROBLEM = (("no longer in BBS List", "BBS not in BBS List"),
                  ("responsibility", "RF text not accepted"),
                  ("minutes apart", "Check the schedule"))


def indicator(cfg: dict) -> str:
    """Which countdown to show; anything unknown is the small one."""
    v = mail_call_cfg(cfg).get("indicator")
    return v if v in INDICATORS else "small"


def large_parts(cfg: dict, next_at, now_at, running: str = "",
                retry: tuple = None):
    """What the large countdown shows: (kind, small line, big line), or None
    for nothing (Mail-Call off, or no next time).

    kind: "ok", "soon", "run", "retry" or "bad".
    running: the callsign a Mail-Call session is busy with, if any.
    retry: (tries used, most tries, seconds left) between tries."""
    mc = mail_call_cfg(cfg)
    if not mc.get("enabled"):
        return None
    if retry:
        used, most, secs = retry
        m, s = divmod(max(0, int(secs)), 60)
        return "retry", f"Mail-Call: {used} of {most} tries used", f"again in {m}:{s:02d}"
    if running:
        return "run", "Mail-Call", f"Checking {running}…"
    _entry, err = validate(cfg)
    if err:
        short = next((t for k, t in _SHORT_PROBLEM if k in err), "See Settings")
        return "bad", "Mail-Call can't run", short
    if next_at is None:
        return None
    secs = max(0, int((next_at - now_at).total_seconds()))
    h, m = divmod(secs // 60, 60)
    left = (f"in {h}h {m:02d}m" if h else f"in {m} min" if m
            else "in under 1 min")
    tz = " UTC" if mc.get("time_zone", "local") == "utc" else ""
    soon = secs < SOON_SECS and mc.get("schedule_mode") != "minutes"
    return ("soon" if soon else "ok", "Next Mail-Call",
            f"{next_at.strftime('%H:%M')}{tz} · {left}")
