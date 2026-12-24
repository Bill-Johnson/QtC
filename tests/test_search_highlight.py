"""Search matches all show in amber, the first one too (2026-12-23).

QtC used to select the first match to scroll to it, and the system
selection color hid the amber: blue on Linux, pale gray-blue on Windows.
Checks the drawn pixels, and that a match far down still scrolls into
view. Throwaway data folder; nothing on the air.
"""
import os, sys, tempfile, collections
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sandbox = tempfile.mkdtemp(prefix="qtc-search-hl-")
os.environ["XDG_DATA_HOME"] = os.environ["APPDATA"] = sandbox

import main_window as M
from PyQt6.QtWidgets import QApplication
app = QApplication([])
fails = 0


def check(name, ok):
    global fails
    fails += not ok
    print(("PASS  " if ok else "FAIL  ") + name)


view = M.MailView()
view.resize(1000, 700)
view.show()
view._search_bar.setVisible(True)
body = view.preview_body


def show(term, text):
    view._search_edit.blockSignals(True)
    view._search_edit.setText(term)
    view._search_edit.blockSignals(False)
    view.show_preview({"from_call": "N0CALL", "to_call": "N0BBS",
                       "subject": "Test", "date": "23-Dec", "body": text},
                      "inbox")
    app.processEvents()


def colors():
    """Most common pixel color behind each highlighted match."""
    img = body.viewport().grab().toImage()
    out = []
    for sel in body.extraSelections():
        a = M.QTextCursor(sel.cursor); a.setPosition(sel.cursor.selectionStart())
        b = M.QTextCursor(sel.cursor); b.setPosition(sel.cursor.selectionEnd())
        ra, rb = body.cursorRect(a), body.cursorRect(b)
        dpr = img.devicePixelRatio()
        n = collections.Counter(
            img.pixelColor(int(x * dpr), int(y * dpr)).name()
            for x in range(ra.left() + 2, rb.left() - 2)
            for y in range(ra.top() + 2, ra.bottom() - 2))
        out.append(n.most_common(1)[0][0])
    return out


show("storm", "A storm here\nand a Storm there\n")
check("two matches found, any case", len(body.extraSelections()) == 2)
check("every match is amber", colors() == ["#ccaa00", "#ccaa00"])
show("storm", "Only one storm today\n")
check("a single match is amber", colors() == ["#ccaa00"])
check("nothing is left selected", not body.textCursor().hasSelection())

show("needle", "filler line\n" * 300 + "the needle is here\n")
r = body.cursorRect(body.extraSelections()[0].cursor)
check("a match far down is scrolled into view",
      body.verticalScrollBar().value() > 0
      and body.viewport().rect().contains(r.center()))

show("zebra", "no match in here\n")
check("no match: no highlight", not body.extraSelections())
print("FAILED" if fails else "ALL PASS", fails, flush=True)
os._exit(1 if fails else 0)
