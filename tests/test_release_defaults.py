"""Golden release defaults: what a NEW user starts with.

Checks the two places a first-run config comes from, never Bill's own
daily config (which he changes freely while testing):
  1. config.json in the repo  -> copied by install.sh on a fresh Linux
     install (and the tarball ships it)
  2. _write_default_config()  -> what QtC writes itself on first run when
     there is no config.json (the Windows exe, or a deleted file)

If a default is changed ON PURPOSE, change GOLDEN below in the same commit,
so the decision is written down. pack.sh runs this through run_all.py.
Throwaway temp dir; the real ~/.local/share/qtc is never touched.
"""
import os, sys, json, re, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import main_window as M
import config as CFG  # settings storage moved here (refactor step 1)

# Settings every new install must start with. Path -> expected value.
GOLDEN = {
    "bbs_list":           [],      # no BBS entries of ours
    "app.page_limit":     20,      # OP 20 for new RF entries
    "ptt.mode":           "none",  # never key a radio until set up
}
# Shipped config.json only (the first-run writer keeps a smaller set and
# relies on code defaults for the rest).
GOLDEN_SHIPPED = {
    "mail_call.enabled":                 False,  # opt-in RF airtime
    "bulletins.check_on_connect":        False,
    "bulletins.subscriptions":           [],
    "bulletins.auto_category_update.last_lc_at":       None,
    "bulletins.auto_category_update.known_categories": [],
    "visited_bbs":                        {},
    "bbs_paging":                         {},
}
# Off unless the user turns it on (keyring is opt-in); missing = off.
OFF_IF_PRESENT = ["app.use_keyring"]

fails = []
def check(name, cond, extra=""):
    print(("  ok   " if cond else "  FAIL ") + name + (f"  {extra!r}" if extra else ""))
    if not cond: fails.append(name)

_MISSING = object()
def get(cfg, path):
    cur = cfg
    for k in path.split("."):
        if not isinstance(cur, dict) or k not in cur:
            return _MISSING
        cur = cur[k]
    return cur

def walk(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, f"{p}.{k}" if p else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f"{p}[{i}]")
    else:
        yield p, o

LAN = re.compile(r"\b(10|192\.168|172\.(1[6-9]|2\d|3[01]))\.\d+\.\d+")
CALL = re.compile(r"KC9MTP", re.I)

def common(label, cfg):
    for path, want in GOLDEN.items():
        got = get(cfg, path)
        check(f"{label}: {path} == {want!r}", got == want, got)
    for path in OFF_IF_PRESENT:
        got = get(cfg, path)
        check(f"{label}: {path} off", got is _MISSING or got is False, got)
    for path, v in walk(cfg):
        if "password" in path.lower():
            check(f"{label}: {path} empty", v in ("", None), "<set>")
        if isinstance(v, str):
            check(f"{label}: {path} has no LAN address", not LAN.search(v), v)
            check(f"{label}: {path} has no personal call", not CALL.search(v), v)

# 1. The shipped file
shipped = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
common("shipped", shipped)
for path, want in GOLDEN_SHIPPED.items():
    got = get(shipped, path)
    check(f"shipped: {path} == {want!r}", got == want, got)
for k, v in (shipped.get("user") or {}).items():
    check(f"shipped: user.{k} blank", v in ("", None), v)

# 2. What QtC writes on first run
d = tempfile.mkdtemp(prefix="qtc-golden-")
CFG._CONFIG_PATH = os.path.join(d, "config.json")
CFG._CONFIG_BAK = CFG._CONFIG_PATH + ".bak"
first = M.load_config()
common("first-run", first)
# NOCALL / COM3 are ON PURPOSE (since v0.9.6): blank values crashed the
# Windows exe on build/start. Bill, 2026-12-06: do not change.
check("first-run: callsign placeholder NOCALL (Windows needs it)",
      get(first, "user.callsign") == "NOCALL", get(first, "user.callsign"))
check("first-run: PTT port placeholder COM3 (Windows needs it)",
      get(first, "ptt.port") == "COM3", get(first, "ptt.port"))
check("first-run: new entries get OP 20",
      M.entry_page_limit(first, {"transport": "vara_fm"}) == 20,
      M.entry_page_limit(first, {"transport": "vara_fm"}))

print("FAILURES:", ", ".join(fails) if fails else "none")
sys.exit(1 if fails else 0)
