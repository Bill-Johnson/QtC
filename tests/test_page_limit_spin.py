"""D5 (2026-12-06): typing "15" into a Page limit box gave 150, and the
Down arrow could not get from 10 to 0 (off). Both boxes use PageLimitSpin."""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt
app = QApplication.instance() or QApplication(sys.argv)
import main_window as mw

fails = 0
def check(name, ok, got=None):
    global fails
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"  (got {got!r})"))
    fails += 0 if ok else 1

def typed(sp, text, commit=True):
    sp.setFocus(); sp.lineEdit().selectAll()
    QTest.keyClicks(sp.lineEdit(), text)
    if commit:
        QTest.keyClick(sp, Qt.Key.Key_Return)
    return sp.value()

d = mw._BBSEntryDialog(parent=None, default_page_limit=20)
for sp, where in ((d.spin_page_limit, "BBS entry"),):
    for t, want in (("15", 15), ("25", 25), ("5", 10), ("9", 10),
                    ("0", 0), ("100", 100), ("10", 10)):
        check(f"{where}: typed {t} -> {want}", typed(sp, t) == want, sp.value())
    check(f"{where}: typed 12, not committed, value() -> 12",
          typed(sp, "12", commit=False) == 12, sp.value())
    check(f"{where}: typed 3, not committed, value() -> 10",
          typed(sp, "3", commit=False) == 10, sp.value())
    sp.setValue(10); QTest.keyClick(sp, Qt.Key.Key_Down)
    check(f"{where}: 10 + Down -> 0 (off)", sp.value() == 0, sp.value())
    QTest.keyClick(sp, Qt.Key.Key_Up)
    check(f"{where}: 0 + Up -> 10", sp.value() == 10, sp.value())
    QTest.keyClick(sp, Qt.Key.Key_Up)
    check(f"{where}: 10 + Up -> 11", sp.value() == 11, sp.value())
    sp.setValue(7)
    check(f"{where}: setValue(7) -> 10", sp.value() == 10, sp.value())

src = open(mw.__file__, encoding="utf-8").read()
check("Settings > App default box is a PageLimitSpin",
      "self.spin_page_limit = PageLimitSpin()" in src
      and src.count("PageLimitSpin()") == 2, src.count("PageLimitSpin()"))

print(f"\nFAILURES: {fails if fails else 'none'}")
sys.exit(1 if fails else 0)
