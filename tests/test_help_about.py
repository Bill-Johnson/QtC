"""Help menu + About box (v1 list #7, Bill 2026-12-14).

Builds the real MainWindow offscreen in a sandbox and checks:
  - Help menu order: User Manual, Keyboard Shortcuts, What's New,
    Report a Problem, About QtC
  - each link item opens the right GitHub URL (browser only, mocked here)
  - the About box shows Bill's wording, version and build date
  - BUILD_DATE matches main_window.py's header "(built …)" date
"""
import os, sys, json, re, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

sandbox = tempfile.mkdtemp(prefix="qtc-help-")
cfg_path = os.path.join(sandbox, "config.json")
json.dump({
    "user": {"callsign": "N0CALL", "name": "Test", "home_bbs": ""},
    "app": {"data_dir": os.path.join(sandbox, "data")},
    "mail_call": {"enabled": False},
    "bulletins": {"check_on_connect": False, "subscriptions": []},
    "bbs_list": [],
}, open(cfg_path, "w"))
os.environ["XDG_DATA_HOME"] = sandbox
os.environ["APPDATA"] = sandbox

import main_window as M
import config as CFG  # settings storage moved here (refactor step 1)
CFG._CONFIG_PATH = cfg_path
CFG._CONFIG_BAK = cfg_path + ".bak"
from PyQt6.QtWidgets import QApplication, QDialog
app = QApplication([])

fails = []
def check(label, cond, extra=""):
    print(("  ok   " if cond else "  FAIL ") + label + (f"  {extra}" if extra else ""))
    if not cond:
        fails.append(label)

opened = []
M.QDesktopServices.openUrl = staticmethod(lambda url: opened.append(url.toString()) or True)
QDialog.exec = lambda self: 0          # never block on a modal

w = M.MainWindow()
help_menu = next(a.menu() for a in w.menuBar().actions() if a.text() == "&Help")
items = [a.text() for a in help_menu.actions() if not a.isSeparator()]
check("Help menu order", items == ["📖  User &Manual", "⌨  &Keyboard Shortcuts",
      "What's &New", "&Report a Problem", "&About QtC"], items)
check("F1 still opens Keyboard Shortcuts",
      any(a.text() == "⌨  &Keyboard Shortcuts" and a.shortcut().toString() == "F1"
          for a in help_menu.actions()))

by_text = {a.text(): a for a in help_menu.actions()}
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QLabel, QPushButton

# ── User Manual dialog ──
check("manual link is the GitHub wiki", M.HELP_MANUAL_URL == "https://github.com/Bill-Johnson/QtC/wiki")
real_find = M.MainWindow.__dict__["_find_manual_pdf"]
def manual_dialog(pdf):
    M.MainWindow._find_manual_pdf = staticmethod(lambda: pdf)
    by_text["📖  User &Manual"].trigger()
    d = w._manual_dlg
    return d, [l.text() for l in d.findChildren(QLabel)], \
           {b.text(): b for b in d.findChildren(QPushButton)}
d, labels, buttons = manual_dialog(None)
check("no PDF: only the latest-version line",
      labels[0] == "You can find the latest version of the User Manual here:"
      and not any("PDF" in t for t in labels) and "Open PDF" not in buttons, labels)
link = [t for t in labels if "href" in t]
check("no PDF: wiki link shown", len(link) == 1 and M.HELP_MANUAL_URL in link[0], link)
opened.clear()
d.findChildren(QLabel)[-1].linkActivated.emit(M.HELP_MANUAL_URL)
check("clicking the link opens the wiki", opened == [M.HELP_MANUAL_URL], opened)

fake_pdf = os.path.join(sandbox, M.MANUAL_PDF_NAME)
open(fake_pdf, "wb").write(b"%PDF-1.4\n")
d, labels, buttons = manual_dialog(fake_pdf)
check("PDF: Bill's two lines, PDF first",
      labels[0] == "You can find a PDF copy of the User Manual here:"
      and fake_pdf in labels
      and "Or you can find the latest version here:" in labels
      and labels.index(fake_pdf) < labels.index("Or you can find the latest version here:"), labels)
opened.clear()
buttons["Open PDF"].click()
check("Open PDF opens the local file", opened == [QUrl.fromLocalFile(fake_pdf).toString()], opened)

# The real finder: nothing in the dev tree / sandbox -> None; a PDF in the
# data folder (= the Linux install folder) -> found.
M.MainWindow._find_manual_pdf = real_find
check("PDF name", M.MANUAL_PDF_NAME == "QtC-User-Manual.pdf")
in_tree = os.path.join(HERE, M.MANUAL_PDF_NAME)
if not os.path.exists(in_tree):
    check("real finder: no PDF anywhere -> None", real_find() is None, real_find())
app_pdf = os.path.join(M._APP_DIR, M.MANUAL_PDF_NAME)
open(app_pdf, "wb").write(b"%PDF-1.4\n")
check("real finder: PDF in the install/data folder is found",
      real_find() in (app_pdf, in_tree), real_find())
os.remove(app_pdf)

for label, url in [("What's &New", M.whats_new_url()),
                   ("&Report a Problem", M.HELP_ISSUES_URL)]:
    opened.clear()
    by_text[label].trigger()
    check(f"{label} opens {url}", opened == [url], opened)
check("links point at the QtC repo on GitHub",
      all(u.startswith("https://github.com/Bill-Johnson/QtC/")
          for u in (M.HELP_MANUAL_URL, M.HELP_RELEASE_URL, M.HELP_DEV_NEWS_URL,
                    M.HELP_ISSUES_URL)))
check("What's New on a -dev build -> dev VERSION",
      M.whats_new_url("1.0.0-dev") == M.HELP_DEV_NEWS_URL
      and M.HELP_DEV_NEWS_URL.endswith("/blob/dev/VERSION"), M.whats_new_url("1.0.0-dev"))
check("What's New on a release -> latest release",
      M.whats_new_url("1.0.0") == M.HELP_RELEASE_URL
      and M.whats_new_url("0.16.2-beta") == M.HELP_RELEASE_URL)

by_text["&About QtC"].trigger()
dlg = w._about_dlg
text = " ".join(l.text() for l in dlg.findChildren(QLabel))
for want in [f"QtC {M.APP_VERSION}", f"built {M.BUILD_DATE}",
             "A BBS mail client for LinBPQ / BPQ32 and other BBSes.",
             "Compatible with: VARA HF, VARA FM, AX.25 packet",
             "(Direwolf, QtSoundModem), and Telnet.",
             "Emerging modems tested: Data2G, Mercury, VardeFM.",
             "© 2025–2026 Bill Johnson, KC9MTP",
             "Free software under the GNU GPL v3. No warranty."]:
    check(f"About shows: {want}", want in text)
buttons = sorted(b.text() for b in dlg.findChildren(QPushButton))
check("About buttons are About Qt + Close", buttons == ["About Qt", "Close"], buttons)
check("About box has the icon", any(l.pixmap() is not None and not l.pixmap().isNull()
      for l in dlg.findChildren(QLabel)) or QApplication.windowIcon().isNull())

head = open(os.path.join(HERE, "main_window.py"), encoding="utf-8").readline()
m = re.search(r"\(built (\d{4}-\d{2}-\d{2})\)", head)
check("BUILD_DATE matches the header's built date",
      m is not None and m.group(1) == M.BUILD_DATE, (head.strip(), M.BUILD_DATE))

w.close()
print(f"\n{'FAILURES: ' + ', '.join(fails) if fails else 'FAILURES: none'}")
sys.exit(1 if fails else 0)
