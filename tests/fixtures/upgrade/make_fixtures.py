"""Make the upgrade-test fixtures from an OLD QtC release (v1 #3).

Not part of run_all. Run it once per release you want covered, from the
QtC/ folder:

    git archive v0.15.0-beta | tar -x -C /tmp/qtc-0.15.0
    python3 tests/fixtures/upgrade/make_fixtures.py /tmp/qtc-0.15.0 0.15.0

It imports THAT release's main_window.py in a throwaway data folder,
starts its MainWindow (its own start-up migrations run), opens its
Settings dialog and presses OK, exactly as a user would. What that
version saves is the fixture:

    tests/fixtures/upgrade/<version>/config.json
    tests/fixtures/upgrade/<version>/messages.sql   (sqlite3 dump)

The database is made by that release's own init_db, then every table
gets a few rows with a value in every column. Fictional calls only
(N0CALL, N0BBS, W1XYZ, K0ABC); no real logins, hosts or LAN details.
tests/test_upgrade.py loads these with the CURRENT code.
"""
import os, sys, json, sqlite3, tempfile

old_tree, version = os.path.abspath(sys.argv[1]), sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, version)
os.makedirs(out, exist_ok=True)

sandbox = tempfile.mkdtemp(prefix=f"qtc-fixture-{version}-")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["XDG_DATA_HOME"] = sandbox
os.environ["APPDATA"] = sandbox
os.chdir(old_tree)
sys.path.insert(0, old_tree)

pre_016 = tuple(int(x) for x in version.split(".")) < (0, 16, 0)

user = {"callsign": "N0CALL", "name": "Pat", "qth": "Anytown, ST",
        "zip": "12345", "home_bbs": "N0BBS.#NIN.IN.USA.NOAM"}
telnet = {"name": "N0BBS Telnet", "callsign": "N0BBS", "transport": "telnet",
          "host": "bbs.example.net", "telnet_port": 8010,
          "notes": "fixture telnet"}
if pre_016:
    # 0.15: one Telnet login for the station, under My Station.
    user.update(telnet_user="KN0CALL", password="fixture-pw")
else:
    telnet.update(telnet_user="KN0CALL", password="fixture-pw")
bbs_list = [
    {"name": "N0BBS HF", "callsign": "N0BBS-1", "transport": "vara_hf",
     "bw": "2300", "freq": "7.1032", "notes": "fixture hf"},
    {"name": "N0BBS FM", "callsign": "N0BBS-1", "transport": "vara_fm",
     "bw": "wide", "freq": "145.050", "notes": "fixture fm"},
    telnet,
    {"name": "W1XYZ packet", "callsign": "W1XYZ-1", "transport": "direwolf",
     "agw_port": 8000, "agw_radio_port": 0, "freq": "145.010",
     "notes": "fixture direwolf"},
    {"name": "K0ABC SM", "callsign": "K0ABC-7", "transport": "soundmodem",
     "host": "127.0.0.1", "agw_port": 8100, "agw_radio_port": 1,
     "notes": "fixture soundmodem"},
]
if not pre_016:
    for e, pl in zip(bbs_list, (15, 30, 0, 10, 25)):
        e["page_limit"] = pl

cfg = {
    "user": user,
    "bbs_list": bbs_list,
    "vara": {"hf_host": "127.0.0.1", "hf_cmd_port": 8300, "hf_data_port": 8301,
             "fm_host": "127.0.0.1", "fm_cmd_port": 8400, "fm_data_port": 8401},
    "ptt": {"mode": "serial", "port": "/dev/ttyUSB0", "signal": "dtr"},
    "app": {"auto_check_mail": True, "download_prompt": True,
            "max_message_size_kb": 75, "data_dir": "data",
            "text_codec": "cp437", "page_limit": 15, "font_size": 12,
            "dark_mode": True, "last_bbs_index": 2},
    "mail_call": {"enabled": True, "time_zone": "local",
                  "schedule_mode": "custom", "every_n_hours": 6,
                  "custom_times": ["07:15", "19:45"],
                  "bbs_key": {"callsign": "N0BBS", "transport": "telnet",
                              "host": "bbs.example.net"},
                  "responsibility_accepted_rf_version": 1},
    "bulletins": {"check_on_connect": True, "subscriptions": ["WX", "SITREP"],
                  "auto_category_update": {
                      "last_lc_at": "2026-11-01T10:00:00Z",
                      "known_categories": [["WX", 4], ["SITREP", 2],
                                           ["ARES", 7]]}},
    "visited_bbs": {"N0CALL@N0BBS-1": True, "N0CALL@W1XYZ-1": True},
    "bbs_paging": {"N0CALL@N0BBS-1": {"value": 20,
                                      "set_at": "2026-11-20T12:00:00Z"}},
}
qtc_dir = os.path.join(sandbox, "qtc")
os.makedirs(qtc_dir, exist_ok=True)
with open(os.path.join(qtc_dir, "config.json"), "w") as f:
    json.dump(cfg, f, indent=4)

import main_window as M
import config as CFG  # settings storage moved here (refactor step 1)
assert os.path.dirname(CFG._CONFIG_PATH) == qtc_dir, CFG._CONFIG_PATH
from PyQt6.QtWidgets import QApplication, QMessageBox
app = QApplication([])
# Answer any confirm box the way a user saving their settings would.
for name in ("question", "warning", "information", "critical"):
    setattr(QMessageBox, name, staticmethod(
        lambda *a, **k: QMessageBox.StandardButton.Yes))

w = M.MainWindow()
dlg = M.SettingsDialog(w.config, parent=w)
dlg._on_accept()
saved = dlg.get_config()
M.save_config(saved)
with open(os.path.join(out, "config.json"), "w") as f:
    json.dump(saved, f, indent=4, sort_keys=True)

# Every table the old init_db made: rows with a value in every column.
db_file = w.db._db_file
w.close()
con = sqlite3.connect(db_file)
tables = [r[0] for r in con.execute(
    "SELECT name FROM sqlite_master WHERE type='table' "
    "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
for t in tables:
    cols = con.execute(f"PRAGMA table_info({t})").fetchall()
    for i in range(1, 4):
        vals = {}
        for _cid, col, ctype, _nn, _dflt, pk in cols:
            ctype = (ctype or "").upper()
            if pk and "INT" in ctype:
                vals[col] = 100 * len(t) + i
            elif "INT" in ctype:
                vals[col] = i
            elif "DATE" in ctype or "TIME" in ctype or col.endswith("_at"):
                vals[col] = f"2026-11-{10 + i:02d} 08:3{i}:00"
            elif col in ("callsign", "from_call", "to_call", "mycall_bbs"):
                vals[col] = ["N0CALL", "W1XYZ", "K0ABC"][i - 1] + \
                    ("@N0BBS-1" if col == "mycall_bbs" else "")
            else:
                vals[col] = f"{t}.{col} #{i} — fixture ✓"
        con.execute(
            f"INSERT INTO {t} ({','.join(vals)}) "
            f"VALUES ({','.join('?' * len(vals))})", list(vals.values()))
con.commit()
with open(os.path.join(out, "messages.sql"), "w", encoding="utf-8") as f:
    for line in con.iterdump():
        f.write(line + "\n")
con.close()
print(f"wrote {out}: tables {tables}")
