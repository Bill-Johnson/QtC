# QtC_mac.spec — PyInstaller build spec for QtC macOS app
# Copyright (C) 2025-2027 Bill Johnson, KC9MTP
#
# Usage (run from the repo folder, in a shell — see BUILD_MAC.md):
#   python3 -m PyInstaller --clean --noconfirm QtC_mac.spec
#
# Mirrors QtC.spec (the Windows build) but targets a macOS .app bundle:
# icns icon instead of ico, the macOS keyring backend instead of the
# Windows Credential Manager one, and a BUNDLE() step that wraps the
# COLLECT() output into QtC.app. CFBundleShortVersionString is read from
# main_window.py's APP_VERSION, so Finder and About QtC always agree with
# the splash screen.
#
# Output: dist/QtC.app  (and dist/QtC/ with the raw one-folder build)

import os
import re
import sys
import importlib.util
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Stop here if a module QtC needs is missing from the Python running this
# build. PyInstaller itself only WARNS about a missing hidden import and
# still makes an app, which then fails at run time (no PTT, no keyring).
# Usual cause: two Pythons on the Mac, and pip installed into the other one.
_needed = ['PyQt6', 'serial', 'keyring']
_missing = [m for m in _needed if importlib.util.find_spec(m) is None]
if _missing:
    raise SystemExit(
        '\n*** QtC build stopped: not installed in this Python: '
        + ', '.join(_missing)
        + '\n*** This Python: ' + sys.executable
        + '\n*** Fix:  "' + sys.executable + '" -m pip install '
          'pyinstaller pillow pyqt6 pyserial keyring\n')


def _app_version() -> str:
    """Read APP_VERSION = "X.Y.Z" from main_window.py without importing it
    (importing would need PyQt6 already set up). Same approach as
    make_splash.py's app_version(). Falls back to "0.0.0" so a build never
    stops over this, but the version shown in Finder/About would be wrong —
    worth noticing.

    PyInstaller execs spec files without __file__, so this reads
    'main_window.py' relative to the current directory — same assumption
    pathex=['.'] below makes: run PyInstaller from the repo folder."""
    try:
        with open('main_window.py', encoding='utf-8') as f:
            for line in f:
                m = re.search(r'APP_VERSION\s*=\s*["\']([^"\']+)["\']', line)
                if m:
                    return m.group(1)
    except OSError:
        pass
    return '0.0.0'


APP_VERSION = _app_version()

block_cipher = None

a = Analysis(
    ['main_window.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        # Bundle the SVG icon and splash PNG alongside the executable
        ('qtc_icon.svg', '.'),
        ('qtc_splash.png', '.'),
        # Version history — the changelog lives here now, not in the READMEs
        ('VERSION', '.'),
    ] + (
        # PDF copy of the User Manual (Help -> User Manual), once the
        # release has one. Optional so builds before v1 still work.
        [('QtC-User-Manual.pdf', '.')]
        if os.path.isfile('QtC-User-Manual.pdf') else []
    ),
    hiddenimports=[
        # pyserial is imported lazily inside ptt.py functions — must be explicit
        'serial',
        'serial.tools',
        'serial.tools.list_ports',
        'serial.tools.list_ports_posix',
        # PyQt6 platform plugin — required for windowed app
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
        # macOS Keychain backend; keyring finds its backends through
        # importlib.metadata entry points, which needs 'email'.
        'keyring',
        'keyring.backends',
        'keyring.backends.macOS',
        'keyring.backends.chainer',
        'keyring.backends.fail',
        'keyring.backends.null',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Trim unused heavy modules to keep app size down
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
    upx=False,
    console=False,           # no console window (GUI app)
    disable_windowed_traceback=False,
    # target_arch=None builds for whatever Python ran this build — a
    # single-arch Homebrew Python makes a single-arch exe. 'universal2'
    # needs PyInstaller run under a universal2 Python (python.org
    # installer, not Homebrew) with every dependency available as
    # universal2 too. Apple Silicon and Intel are built separately.
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='QtC',              # raw one-folder build: dist/QtC/
)

app = BUNDLE(
    coll,
    name='QtC.app',
    icon='qtc_icon.icns',    # requires qtc_icon.icns in same directory
    bundle_identifier='com.kc9mtp.qtc',
    info_plist={
        'NSPrincipalClass': 'NSApplication',
        'NSHighResolutionCapable': 'True',
        'CFBundleName': 'QtC',
        'CFBundleDisplayName': 'QtC',
        'NSHumanReadableCopyright': 'Copyright (C) 2025-2027 Bill Johnson, KC9MTP',
        # Shown in Finder's Get Info and by About QtC. CFBundleShortVersionString
        # keeps the "-dev" suffix (e.g. "1.1.0-dev") so the dev-build banner
        # doesn't look like a numbered release; CFBundleVersion is numeric-only
        # since macOS parses it when comparing build numbers.
        'CFBundleShortVersionString': APP_VERSION,
        'CFBundleVersion': re.sub(r'[^0-9.]', '', APP_VERSION) or '0.0.0',
    },
)
