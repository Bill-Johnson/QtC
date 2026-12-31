"""File → BBS List… (its own window since 2026-12-23, was a Settings tab).

- menu order, tab gone from Settings, search, add / edit / remove, Cancel
- the toolbar and Mail-Call follow an edited entry; Mail-Call is turned
  off, never moved, when its entry is removed or can't be used
- keyring passwords survive, and nothing else in the config is touched
Offscreen, throwaway config, fake keyring backend.
"""
import os, sys, json, copy, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-bbslist-")
os.environ["XDG_DATA_HOME"] = sandbox

fails = []
def check(name, cond, extra=""):
    print(("  ok   " if cond else "  FAIL ") + name + (f"  {extra!r}" if not cond else ""))
    if not cond: fails.append(name)

import credentials as C
import mailcall as MC
class FakeKR:
    priority = 5
    def __init__(self): self.store = {}
    def get_keyring(self): return self
    def get_password(self, s, k): return self.store.get((s, k))
    def set_password(self, s, k, p): self.store[(s, k)] = p
    def delete_password(self, s, k): self.store.pop((s, k), None)
kr = FakeKR(); C._backend = kr

# ── the Mail-Call rule, no Qt ─────────────────────────────────────
A = {"callsign": "N0BBS-1", "transport": "telnet", "host": "a.example", "name": "A"}
B = {"callsign": "N0BBS-1", "transport": "vara_hf", "host": "", "name": "B"}
X = {"callsign": "N8NEW-1", "transport": "telnet", "host": "x.example", "name": "X"}
def cfg_for(new, key=A, on=True, rf=0):
    return {"user": {"home_bbs": "N0BBS.#X.ST.USA.NOAM"}, "bbs_list": new,
            "mail_call": {"enabled": on, "bbs_key": MC.entry_key(key),
                          "responsibility_accepted_rf_version": rf}}
def follow(new, origins, **k):
    c = cfg_for(new, **k)
    return MC.follow_list_edit(c, [A, B, X], origins), c["mail_call"], c
why, mc, c = follow([dict(A, host="new.example"), B, X], [0, 1, 2])
check("host edited: Mail-Call follows and stays on",
      not why and mc["enabled"] and MC.find_entry(c)["host"] == "new.example", (why, mc))
why, mc, c = follow([B, A, X], [1, 0, 2])
check("reordered: same entry", not why and MC.find_entry(c)["name"] == "A")
why, mc, c = follow([B, X], [1, 2])
check("its entry removed: OFF, not moved to the RF entry",
      "removed" in why and mc["enabled"] is False, (why, mc))
why, mc, c = follow([A, B], [0, 1])
check("another entry removed: untouched", not why and mc["enabled"])
why, mc, c = follow([dict(A, callsign="N9NEW-1"), B, X], [0, 1, 2])
check("no longer the Home BBS: OFF", "Home BBS" in why and not mc["enabled"], why)
why, mc, c = follow([dict(A, transport="vara_hf"), B, X], [0, 1, 2])
check("Telnet -> RF, not accepted: OFF", "RF responsibility" in why and not mc["enabled"], why)
why, mc, c = follow([dict(A, transport="vara_hf"), B, X], [0, 1, 2], rf=MC.RESPONSIBILITY_VERSION)
check("Telnet -> RF, accepted: stays on", not why and mc["enabled"])
why, mc, c = follow([B, X], [1, 2], on=False)
check("Mail-Call off already: nothing said", not why)

# ── the window ────────────────────────────────────────────────────
cfg_path = os.path.join(sandbox, "config.json")
def tel(name, call, host, pw):
    return {"name": name, "callsign": call, "transport": "telnet", "host": host,
            "telnet_port": 8010, "telnet_user": "n0call", "password": pw,
            "page_limit": 0, "notes": "", "login_id": name.lower()}
base = {"user": {"callsign": "N0CALL", "home_bbs": "N0BBS.#X.ST.USA.NOAM"},
        "app": {"data_dir": os.path.join(sandbox, "data"), "page_limit": 30,
                "use_keyring": True, "last_bbs_index": 2},
        "mail_call": {"enabled": False},
        "bulletins": {"check_on_connect": False, "subscriptions": []},
        "bbs_list": [tel("Home", "N0BBS-1", "home.example", "pw1"),
                     {"name": "Hill", "callsign": "N8NEW-1", "transport": "vara_hf",
                      "freq": "7.102", "bw": "500", "notes": "evenings", "page_limit": 20},
                     tel("Club", "N9NEW-1", "club.example", "pw2")]}
C.store_passwords(base, True)
base["mail_call"].update(bbs_key=MC.entry_key(base["bbs_list"][0]))
json.dump(base, open(cfg_path, "w"))

import main_window as M
import config as CFG
CFG._CONFIG_PATH = cfg_path; CFG._CONFIG_BAK = cfg_path + ".bak"
from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog
app = QApplication([])
said = []
QMessageBox.information = staticmethod(lambda *a, **k: said.append(a[1]))
QMessageBox.warning = staticmethod(lambda *a, **k: said.append(a[1]))
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)

w = M.MainWindow()
acts = [a.text().replace("&", "") for a in w.menuBar().actions()[0].menu().actions()]
check("File menu: Settings, BBS List, Address Book",
      acts[:3] == ["Settings…", "BBS List…", "Address Book…"], acts)
s = M.SettingsDialog(w.config, parent=w)
tabs = [s._tabs.tabText(i) for i in range(s._tabs.count())]
check("Settings has no BBS List tab", len(tabs) == 5 and not any("BBS List" in t for t in tabs), tabs)
s.close()

check("starts on the last used BBS (Club)", w.bbs_combo.currentData()["name"] == "Club")
live = copy.deepcopy(w.config)
def names(d):
    return sorted(d.bbs_table.item(r, 1).text() for r in range(d.bbs_table.rowCount())
                  if not d.bbs_table.isRowHidden(r))
def pick(d, name):
    for r in range(d.bbs_table.rowCount()):
        if d.bbs_table.item(r, 1).text() == name:
            d.bbs_table.setCurrentCell(r, 0)
d = M.BBSListDialog(w.config, parent=w)
check("all entries listed", names(d) == ["Club", "Hill", "Home"], names(d))
for text, want in (("n9new", ["Club"]), ("7.102", ["Hill"]), ("EVENINGS", ["Hill"]),
                   ("telnet example", ["Club", "Home"]), ("zzz", []), ("", ["Club", "Hill", "Home"])):
    d.search_edit.setText(text)
    check(f"search {text!r}", names(d) == want, names(d))
pick(d, "Club"); d.search_edit.setText("hill")
check("row hidden by the search can't be edited or removed",
      d._bbs_selected_cfg_index() == -1 and not d.btn_bbs_del.isEnabled())
d.search_edit.setText("")
check("a new entry starts at Settings' default page limit", d._default_page_limit() == 30)
pick(d, "Home"); d._bbs_del()
check("removed in the window", names(d) == ["Club", "Hill"])
d.reject()
check("Cancel: live config untouched", w.config == live)

# Edit through the real entry dialog, remove one, save.
class Edit(M._BBSEntryDialog):
    def exec(self):
        self.edit(self); return QDialog.DialogCode.Accepted
real, M._BBSEntryDialog = M._BBSEntryDialog, Edit
w.config["bulletins"]["subscriptions"] = ["OLD"]
d = M.BBSListDialog(w.config, parent=w)
w.config["bulletins"]["subscriptions"] = ["WX"]     # a session writes meanwhile
seen = []
def edit(e):
    seen.append(e.e_bbs_pw.text()); e.e_name.setText("Club 2")
Edit.edit = staticmethod(edit)
pick(d, "Club"); d._bbs_edit()
check("editor shows the keyring password", seen == ["pw2"], seen)
pick(d, "Hill"); d._bbs_del()
d._on_accept(); w._apply_bbs_list(d)
saved = json.load(open(cfg_path))
check("saved to disk", [e["name"] for e in saved["bbs_list"]] == ["Home", "Club 2"])
check("no password written to config.json",
      not any(e.get("password") for e in saved["bbs_list"]), saved["bbs_list"])
check("keyring still has both", sorted(kr.store.values()) == ["pw1", "pw2"], kr.store)
check("login still works", C.resolve_telnet_login(w.config, w.config["bbs_list"][1])[1] == "pw2")
check("a change made meanwhile is kept", saved["bulletins"]["subscriptions"] == ["WX"])
check("toolbar still on the same BBS", w.bbs_combo.currentData()["name"] == "Club 2")
check("...and at the next start", saved["app"]["last_bbs_index"] == 1)
check("no message when Mail-Call isn't affected", said == [], said)

# Mail-Call on, its entry removed, through the window.
w.config["mail_call"]["enabled"] = True
d = M.BBSListDialog(w.config, parent=w)
pick(d, "Home"); d._bbs_del(); d._on_accept(); w._apply_bbs_list(d)
saved = json.load(open(cfg_path))
check("Mail-Call off, on disk, and said so",
      saved["mail_call"]["enabled"] is False and said == ["Mail-Call !!! turned off"], said)
check("removed entry's password left the keyring", list(kr.store.values()) == ["pw2"], kr.store)
d = M.BBSListDialog(w.config, parent=w)
pick(d, "Club 2"); d._bbs_del(); d._on_accept(); w._apply_bbs_list(d)
check("emptying the list is fine", w.bbs_combo.count() == 0)
M._BBSEntryDialog = real
w.close()

print(f"\n{'PASS' if not fails else 'FAIL'}: bbs list window ({len(fails)} failures)")
sys.exit(1 if fails else 0)
