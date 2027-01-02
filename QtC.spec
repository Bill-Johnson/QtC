# QtC.spec — PyInstaller build spec for QtC Windows exe
# Copyright (C) 2025-2027 Bill Johnson, KC9MTP
#
# Usage (run from the repo folder, in PowerShell — see BUILD_WINDOWS.md):
#   py -3.13 -m PyInstaller --clean --noconfirm QtC.spec
# Since 0.16.0 this spec is the same on every branch (main, dev, windows).
#
# Output: dist\QtC\QtC.exe  (one-folder build)
# Zip dist\QtC\ and upload as QtC-X.Y.Z-windows.zip to GitHub Releases.

import sys
import importlib.util
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Stop here if a module QtC needs is missing from the Python running this
# build. PyInstaller itself only WARNS about a missing hidden import and
# still makes an exe, which then fails at run time (no PTT, no keyring).
# Usual cause: two Pythons on the PC, and pip installed into the other one.
_needed = ['PyQt6', 'serial', 'keyring']
if sys.platform == 'win32':
    _needed.append('win32ctypes')       # keyring's Windows backend
_missing = [m for m in _needed if importlib.util.find_spec(m) is None]
if _missing:
    raise SystemExit(
        '\n*** QtC build stopped: not installed in this Python: '
        + ', '.join(_missing)
        + '\n*** This Python: ' + sys.executable
        + '\n*** Fix:  "' + sys.executable + '" -m pip install '
          'pyinstaller pillow pyqt6 pyserial keyring\n')

block_cipher = None

a = Analysis(
    ['main_window.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        # Bundle the SVG icon and splash PNG alongside the exe
        ('qtc_icon.svg', '.'),
        ('qtc_splash.png', '.'),
        # Version history — the changelog lives here now, not in the READMEs
        ('VERSION', '.'),
    ] + (
        # PDF copy of the User Manual (Help -> User Manual), once the
        # release has one. Optional so builds before v1 still work.
        [('QtC-User-Manual.pdf', '.')]
        if __import__('os').path.isfile('QtC-User-Manual.pdf') else []
    ),
    hiddenimports=[
        # pyserial is imported lazily inside ptt.py functions — must be explicit
        'serial',
        'serial.tools',
        'serial.tools.list_ports',
        'serial.tools.list_ports_windows',
        # PyQt6 platform plugin — required for windowed exe
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'PyQt6.QtWidgets',
        # Our own modules (co-located, not packages)
        'bbs_session',
        'transport',
        'database',
        'ptt',
        'credentials',
        'config',
        'mailcall',
        'session_runner',
        # Optional system keyring for Telnet passwords (credentials.py).
        # Windows Credential Manager backend; keyring finds its backends
        # through importlib.metadata entry points, which needs 'email'.
        'keyring',
        'keyring.backends',
        'keyring.backends.Windows',
        'keyring.backends.chainer',
        'keyring.backends.fail',
        'keyring.backends.null',
        'win32ctypes.core',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Trim unused heavy modules to keep exe size down
        'tkinter',
        'matplotlib',
        'numpy',
        'pandas',
        'scipy',
        'PIL',
        # NOT 'email', 'http' or 'urllib': keyring needs them
        # (importlib.metadata, jaraco.context). NOT 'html' either:
        # main_window.py escapes BBS text with html.escape. NOT 'xml' or
        # 'xmlrpc' either: CAT PTT through flrig uses xmlrpc.client,
        # which needs xml.parsers.expat.
        'test',
        'unittest',
        # Development / QA only — the --test-api control socket and its
        # client never ship. main_window.py says so if --test-api is used.
        'qtc_test_api',
        'qtc_ctl',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# Bootloader splash intentionally NOT used — it flashes briefly, then
# disappears for ~1-2s while Python boots, then the Qt QSplashScreen
# appears. That double-flash is more jarring than a single Qt splash
# that comes up once and stays until MainWindow is ready. See
# main_window.py:main() for the Qt splash logic.

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='QtC',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,               # UPX can trigger AV false positives — leave off
    console=False,           # no console window (GUI app)
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='qtc_icon.ico',     # requires qtc_icon.ico in same directory
    version_info=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='QtC',              # output folder: dist\QtC\
)
