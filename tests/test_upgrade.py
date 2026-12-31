"""Upgrade test (v1 #3, Bill 2026-12-06): an old install's config.json and
messages.db load in the CURRENT code with every setting, message and
contact kept.

The fixtures in tests/fixtures/upgrade/<version>/ were saved by that
release's own code (MainWindow start-up + Settings → OK, and its own
init_db); tests/fixtures/upgrade/make_fixtures.py says how. For each one,
in its own throwaway data folder (the real ~/.local/share/qtc is never
touched), this:

  1. starts the current MainWindow on the old files,
  2. checks every old setting is still there with its old value, apart
     from the migrations a release made on purpose (listed in EXPECTED),
  3. opens Settings and presses OK with no changes, and checks that loses
     nothing either (the dialog rewrites the whole config),
  4. checks every old row in every table is still there, column for
     column, and that each Mail view folder and the address book list it.

Each version runs in its own process (one MainWindow, one data folder).
"""
import os, sys, json, shutil, sqlite3, subprocess, tempfile
from datetime import datetime, timezone

# A Windows console (cp1252) can't print the ── / → / ✓ in the output;
# show them as ? there instead of stopping the test.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures", "upgrade")
VERSIONS = sorted(d for d in os.listdir(FIX)
                  if os.path.isdir(os.path.join(FIX, d)))

if len(sys.argv) == 1:
    # Parent: one child process per fixture version.
    bad = []
    for v in VERSIONS:
        print(f"── from {v} ──", flush=True)
        r = subprocess.run([sys.executable, __file__, v])
        if r.returncode:
            bad.append(v)
    print(f"\n{len(VERSIONS) - len(bad)}/{len(VERSIONS)} versions upgrade "
          f"cleanly" + (f"; FAILED: {bad}" if bad else ""))
    print("FAILURES: " + (", ".join(bad) if bad else "none"))
    sys.exit(1 if bad else 0)

# ── Child: one version ─────────────────────────────────────────────────
version = sys.argv[1]
src = os.path.join(FIX, version)
pre_016 = tuple(int(x) for x in version.split(".")) < (0, 16, 0)

sandbox = tempfile.mkdtemp(prefix=f"qtc-upgrade-{version}-")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["XDG_DATA_HOME"] = sandbox
os.environ["APPDATA"] = sandbox
sys.path.insert(0, os.path.dirname(HERE))

qtc_dir = os.path.join(sandbox, "qtc")
data_dir = os.path.join(qtc_dir, "data")
os.makedirs(data_dir)
shutil.copy(os.path.join(src, "config.json"), qtc_dir)
old_cfg = json.load(open(os.path.join(src, "config.json"), encoding="utf-8"))

# Rebuild the old messages.db from its dump. Tombstones are dated today:
# init_db trims ones older than 120 days (on purpose), and a fixed date
# in the fixture would make this test fail by itself next spring.
db_file = os.path.join(data_dir, "messages.db")
con = sqlite3.connect(db_file)
con.executescript(open(os.path.join(src, "messages.sql"),
                       encoding="utf-8").read())
now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
con.execute("UPDATE bulletin_tombstones SET deleted_at=?", (now,))
con.commit()
old_rows = {}
for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' "
                        "AND name NOT LIKE 'sqlite_%'").fetchall():
    cols = [c[1] for c in con.execute(f"PRAGMA table_info({t})")]
    old_rows[t] = (cols, con.execute(
        f"SELECT {','.join(cols)} FROM {t}").fetchall())
con.close()

import main_window as M
import config as CFG  # settings storage moved here (refactor step 1)
assert os.path.dirname(CFG._CONFIG_PATH) == qtc_dir, CFG._CONFIG_PATH
from PyQt6.QtWidgets import QApplication, QMessageBox
app = QApplication([])
popups = []
for name in ("question", "warning", "information", "critical"):
    setattr(QMessageBox, name, staticmethod(
        lambda *a, _n=name, **k: (popups.append((_n, a[1:3])),
                                  QMessageBox.StandardButton.Yes)[1]))

fails = []
def check(name, cond, extra=""):
    print(("  ok   " if cond else "  FAIL ") + name +
          (f"  {extra!r}" if extra and not cond else ""))
    if not cond:
        fails.append(name)


def leaves(d, path=()):
    """Every leaf value as {path tuple: value}; list items by index."""
    if isinstance(d, dict):
        out = {}
        for k, v in d.items():
            out.update(leaves(v, path + (k,)))
        return out or {path: {}}
    if isinstance(d, list) and d and all(isinstance(x, dict) for x in d):
        out = {}
        for i, v in enumerate(d):
            out.update(leaves(v, path + (i,)))
        return out
    return {path: d}


def get(d, path):
    for p in path:
        try:
            d = d[p]
        except (KeyError, IndexError, TypeError):
            return KeyError
    return d


def telnet_idx(cfg):
    return [i for i, e in enumerate(cfg["bbs_list"])
            if e.get("transport") == "telnet"]


# Migrations a release made on purpose: path -> where it went.
EXPECTED = {}
if pre_016:
    # 0.16: My Station's Telnet login moved into each Telnet entry.
    for k in ("telnet_user", "password"):
        EXPECTED[("user", k)] = "moved into the Telnet entries"


def compare(label, old, new):
    lost, changed = [], []
    for path, v in leaves(old).items():
        if path in EXPECTED:
            continue
        nv = get(new, path)
        if nv is KeyError:
            lost.append("/".join(map(str, path)))
        elif nv != v:
            changed.append(("/".join(map(str, path)), v, nv))
    check(f"{label}: no setting lost", not lost, lost)
    check(f"{label}: no setting changed", not changed, changed)


# ── 1. Start-up on the old files ───────────────────────────────────────
w = M.MainWindow()
check("MainWindow starts on the old files", True)
check("config.json was not treated as damaged",
      CFG._CONFIG_RECOVERY is None, CFG._CONFIG_RECOVERY)
on_disk = json.load(open(CFG._CONFIG_PATH, encoding="utf-8"))
check("what start-up saved matches what it uses", on_disk == w.config)

# ── 2. Settings kept ───────────────────────────────────────────────────
compare("start-up", old_cfg, w.config)
if pre_016:
    old_u = old_cfg["user"]
    for i in telnet_idx(w.config):
        e = w.config["bbs_list"][i]
        check(f"0.16 migration: Telnet entry {e.get('callsign')} got the "
              f"old My Station login",
              e.get("telnet_user") == old_u["telnet_user"]
              and e.get("password") == old_u["password"], e)
    check("0.16 migration: login gone from My Station",
          "telnet_user" not in w.config["user"]
          and "password" not in w.config["user"], w.config["user"])
    want_pl = old_cfg["app"]["page_limit"]
    for e in w.config["bbs_list"]:
        want = 0 if e.get("transport") == "telnet" else want_pl
        check(f"0.16 migration: {e.get('name')} page limit = {want}",
              e.get("page_limit") == want, e.get("page_limit"))
check("no error box at start-up",
      not [p for p in popups if p[0] in ("warning", "critical")], popups)

# ── 3. Settings → OK with no changes loses nothing ─────────────────────
before = json.loads(json.dumps(w.config))
dlg = M.SettingsDialog(w.config, parent=w)
dlg._on_accept()
after = dlg.get_config()
compare("Settings → OK", before, after)
compare("Settings → OK vs the old file", old_cfg, after)

# ── 3b. A saved PTT port that isn't plugged in survives Settings → OK
# (2026-12-17: it was replaced by the first port found, or blanked). The
# fixture's /dev/ttyUSB0 exists on some PCs and not others, so check a
# port that never exists, the same everywhere.
from unittest import mock
import ptt as _ptt
cfg_np = json.loads(json.dumps(w.config))
cfg_np["ptt"].update(mode="com", port="COM99-NOT-PLUGGED-IN")
for found in ([], ["COM3", "/dev/ttyUSB7"]):
    with mock.patch.object(_ptt, "list_serial_ports", lambda f=found: list(f)):
        d2 = M.SettingsDialog(cfg_np, parent=w)
        got = d2._ptt_cfg_from_dialog()["port"]
    check(f"unplugged PTT port kept by Settings → OK "
          f"({'no' if not found else 'other'} ports found)",
          got == "COM99-NOT-PLUGGED-IN", got)
    d2.deleteLater()

# ── 4. Every old row kept ──────────────────────────────────────────────
con = sqlite3.connect(w.db._db_file)
for t, (cols, rows) in sorted(old_rows.items()):
    have = set(con.execute(f"SELECT {','.join(cols)} FROM {t}").fetchall())
    missing = [r for r in rows if tuple(r) not in have]
    check(f"table {t}: all {len(rows)} old rows kept, every column",
          not missing, missing[:2])
con.close()

def n(t):
    return len(old_rows[t][1]) if t in old_rows else 0

for folder, table in (("inbox", "inbox"), ("outbox", "outbox"),
                      ("sent", "sent"), ("drafts", "drafts"),
                      ("bulletins", "bulletins")):
    try:
        w._refresh_folder(folder)
        listed = w.mail_view.msg_table.rowCount()
        ok = True
    except Exception as e:
        ok, listed = False, repr(e)
    check(f"Mail view lists the old {folder} ({n(table)} rows)",
          ok and listed == n(table), listed)
contacts = w.cdb.get_all()
check(f"address book lists all {n('contacts')} old contacts",
      len(contacts) == n("contacts"), len(contacts))

w.close()
shutil.rmtree(sandbox, ignore_errors=True)
print(f"FAILURES: {', '.join(fails) if fails else 'none'}")
sys.exit(1 if fails else 0)
