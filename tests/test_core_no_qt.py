"""Core modules stay Qt-free (CLAUDE.md, "Core modules vs main_window.py").

Each core module is imported in a fresh Python with PyQt6 blocked. If one of
them (or anything it imports) reaches for PyQt6, this fails. Keeps the core
reusable by a future headless, Pi or phone front end.
"""
import os, subprocess, sys

QTC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = ["transport", "bbs_session", "database", "ptt", "credentials",
        "config", "mailcall", "session_runner"]
if os.path.exists(os.path.join(QTC, "nts.py")):
    CORE.append("nts")

PROBE = r"""
import sys, importlib.abc
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name == "PyQt6" or name.startswith("PyQt6."):
            raise ImportError("PyQt6 is blocked in core modules")
        return None
sys.meta_path.insert(0, Block())
sys.path.insert(0, sys.argv[1])
import importlib
importlib.import_module(sys.argv[2])
"""

failures = 0
for mod in CORE:
    # A sandboxed data folder: importing config creates the QtC data dir.
    env = dict(os.environ, XDG_DATA_HOME=os.path.join(
        os.environ.get("TMPDIR", "/tmp"), "qtc-core-no-qt"),
        APPDATA=os.path.join(os.environ.get("TMPDIR", "/tmp"),
                             "qtc-core-no-qt"))
    r = subprocess.run([sys.executable, "-c", PROBE, QTC, mod],
                       capture_output=True, text=True, env=env)
    ok = r.returncode == 0
    print(("PASS " if ok else "FAIL ") + f"{mod} imports without PyQt6"
          + ("" if ok else "\n     " + r.stderr.strip().splitlines()[-1]))
    failures += (not ok)

sys.exit(1 if failures else 0)
