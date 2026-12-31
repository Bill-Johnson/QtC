# BUILD_MAC.md — Building the QtC macOS app
<!-- Copyright (C) 2025-2026 Bill Johnson, KC9MTP -->

Builds `QtC.app` on macOS with PyInstaller, straight from a git clone of
the repo. Mirrors [BUILD_WINDOWS.md](BUILD_WINDOWS.md) — read that first if
something here is unclear, most of the reasoning (why a venv, why
`--clean`, why the splash is regenerated) is the same on both platforms.

**Throughout this doc, the build folder is the repo itself: `~/Build/QtC/`.**
Any folder works; if you use another one, read it in place of `~/Build/QtC/`
below. Nothing is copied by hand. Every command below shows the folder you
must be in before running it. Commands are for the default macOS shell
(`zsh`, Terminal.app).

---

## Prerequisites (one-time setup)

Python 3.10 or newer and Xcode Command Line Tools (for `git` and
`iconutil`, both preinstalled on a normal Mac). The release app is built
with **Python 3.13** via Homebrew (`brew install python@3.13`); the
commands below say `python3.13`.

**Use a virtual environment.** macOS ships its own Python, and Homebrew
may have several more. A venv pins the build to one Python and keeps its
packages out of the system/Homebrew site-packages.

If `~/Build/QtC/` does not exist yet, clone it:

**Be at:** `~/Build/` (make the folder first if it isn't there: `mkdir -p ~/Build`)
```
git clone https://github.com/Bill-Johnson/QtC.git
cd ~/Build/QtC
```

A fresh clone is on `main`, the latest release. That is the branch to
build. `dev` (the test snapshot) builds the same way.

Create the venv and install the build modules into it (one-time, or
whenever `requirements.txt` changes):

**Be at:** `~/Build/QtC/`
```
python3.13 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install pyinstaller pillow pyqt6 pyserial keyring
```

---

## Step 1 — Get the latest source

**Be at:** `~/Build/QtC/`
```
git checkout main
git pull origin main
git status --short
```

`git status --short` should print nothing — if it lists changed files, ask
before going on.

---

## Step 2 — Quit QtC

If QtC is running on this Mac, quit it. PyInstaller cannot replace
`dist/QtC.app` while the app in it is open.

---

## Step 3 — Activate the venv

**Be at:** `~/Build/QtC/`
```
source .venv/bin/activate
```
Every command below in this doc assumes the venv is active (the prompt
shows `(.venv)`). If a step says "module not found", this was skipped.

---

## Step 4 — Generate the splash PNG

**Be at:** `~/Build/QtC/`
```
python3 make_splash.py
```

Writes `qtc_splash.png` with the version from `main_window.py`, so it always
matches the build.

---

## Step 5 — Regenerate the icon (only if `qtc_icon.icns` is missing)

The repo already contains `qtc_icon.icns`. Only do this if it's missing or
stale (the artwork in `make_splash.py`'s `make_icon()` changed). It reuses
the same drawing code the splash uses, rendered at the sizes `iconutil`
expects, then packed into one `.icns` with macOS's own `iconutil`:

**Be at:** `~/Build/QtC/`
```
python3 - <<'EOF'
import os
from make_splash import make_icon
iconset = "qtc_icon.iconset"
os.makedirs(iconset, exist_ok=True)
specs = [(16,"icon_16x16.png"),(32,"icon_16x16@2x.png"),(32,"icon_32x32.png"),
         (64,"icon_32x32@2x.png"),(128,"icon_128x128.png"),(256,"icon_128x128@2x.png"),
         (256,"icon_256x256.png"),(512,"icon_256x256@2x.png"),(512,"icon_512x512.png"),
         (1024,"icon_512x512@2x.png")]
for size, name in specs:
    make_icon(size).save(os.path.join(iconset, name))
EOF
iconutil -c icns qtc_icon.iconset -o qtc_icon.icns
rm -rf qtc_icon.iconset
```

---

## Step 6 — Run PyInstaller

**Be at:** `~/Build/QtC/`
```
python3 -m PyInstaller --clean --noconfirm QtC_mac.spec
```

If a module QtC needs is missing from the venv, the build stops at once
with **"QtC build stopped: not installed in this Python"** and prints the
exact `pip install` command for it. Run that command, then this step again.

`--clean` throws away the previous build's leftovers; `--noconfirm` replaces
the old `dist/QtC.app` without asking. Result:
```
~/Build/QtC/build/          ← intermediate files, ignore
~/Build/QtC/dist/QtC/       ← raw one-folder build, ignore (used by the step below)
~/Build/QtC/dist/QtC.app/   ← the app bundle — this is what you ship
```
All three are ignored by git.

Note: the app is **not code-signed with an Apple Developer ID** (only
PyInstaller's ad-hoc signature, needed so the Mach-O loads at all on
Apple Silicon). That's fine for local use and for sharing with other QtC
testers, but see Gatekeeper note in Step 8.

Note: this builds for **the kind of Mac that runs the build**: Apple
Silicon (`arm64`) or Intel (`x86_64`). The steps are the same on both, but
one Mac doesn't make the other's app. GitHub builds and tests both, each on
its own kind of Mac (`.github/workflows/mac-build.yml`), so you don't need
to own both.

---

## Step 7 — Zip it

**Be at:** `~/Build/QtC/`
```
ditto -c -k --sequesterRsrc --keepParent dist/QtC.app "dist/QtC-X.Y.Z-macos-$(uname -m).zip"
```

Use the version being built in place of `X.Y.Z`. `$(uname -m)` fills in
`arm64` on Apple Silicon or `x86_64` on Intel. **Use `ditto`, not the
Finder's "Compress" or `zip`** — `ditto` preserves the `.app` bundle's
resource forks and ad-hoc signature; a plain `zip` can silently break the
signature and give an "app is damaged" Gatekeeper error on another Mac.
Only the release build's zip goes up to GitHub.

---

## Step 8 — Put the splash back

**Be at:** `~/Build/QtC/`
```
git checkout -- qtc_splash.png
git status --short
```

Step 4 rewrote a tracked file. This puts it back so the repo stays clean;
the app already has its own copy. `git status --short` should print nothing.

---

## Step 9 — Test the app

```
open dist/QtC.app
```

Verify:
- [ ] Splash shows once, icon in Dock
- [ ] Settings opens (and the radio does not key); PTT tab lists the serial ports
- [ ] Telnet connect works (if a local node is available)
- [ ] VARA connect keys the radio (if VARA is running)
- [ ] Direwolf / SoundModem connect works (if a modem is running)
- [ ] Config persists in `~/.local/share/qtc/config.json` after close and
      reopen (QtC treats macOS the same as Linux for this — see
      `_get_app_dir()` in `main_window.py` — not `~/Library/Application
      Support/`)
- [ ] On a *different* Mac that downloaded the zip: clear Gatekeeper's
      "unidentified developer" warning on first launch, since the app
      isn't notarized. On **macOS 15 (Sequoia) and later**, a plain
      double-click only offers Done / Move to Trash — click **Done**,
      then **System Settings → Privacy & Security → Open Anyway**
      (confirm once more with Touch ID or your password). On **macOS 14
      and earlier**, right-click the app → **Open** still works.

Upload the `arm64` and `x86_64` zips to the existing GitHub Release as
separate assets. Do not create a separate release.

---

## Troubleshooting

**"Unable to find QtC_mac.spec"**
You are not in `~/Build/QtC/`. Redo Step 1.

**"QtC build stopped: not installed in this Python"**
The venv is missing a module. Run the `pip install` line it prints (venv
must be active — Step 3).

**"No module named PyInstaller"**
The venv isn't active, or Prerequisites weren't done in it. Redo Step 3.

**"QtC.app" is damaged and can't be opened / move to Trash**
The zip was made with something other than `ditto` (Step 7), which
stripped the ad-hoc signature, or the Mac that unzipped it quarantined a
plain-zip copy. Rezip with `ditto` and re-download.

**App icon or splash missing at runtime (app runs but plain window)**
`qtc_icon.svg` / `qtc_splash.png` / `VERSION` didn't make it into
`dist/QtC.app/Contents/Resources/`. Check `QtC_mac.spec`'s `datas` list,
and that `--clean` was used so no stale build was reused.

**App crashes immediately on launch / no window appears**
Run the binary directly from a terminal so you can see the traceback:

**Be at:** `~/Build/QtC/`
```
./dist/QtC.app/Contents/MacOS/QtC
```

**"Failed to execute script" error**
Missing hidden import. Add the module to `hiddenimports` in
`QtC_mac.spec` and rerun Step 6 (`--clean` already clears the old build).

**Keyring box in Settings says no system keyring was found**
Should not happen on macOS (Keychain is always present). If it does,
confirm `keyring.backends.macOS` is still listed in `QtC_mac.spec`'s
`hiddenimports` and rerun Step 6.

---

## Differences from the Windows build

`QtC_mac.spec` is a separate file from `QtC.spec`, not the same spec on
every platform the way the Windows build note describes. The differences
that forced a separate file:
- Icon format: `.icns` (built in Step 5) instead of `.ico`, and a
  `BUNDLE()` step that wraps the PyInstaller `COLLECT()` output into
  `QtC.app`, which `QtC.spec` has no equivalent of.
- Keyring backend: `keyring.backends.macOS` (Keychain) instead of
  `keyring.backends.Windows` / `win32ctypes` — macOS needs neither
  `win32ctypes` nor its hidden imports.
- `serial.tools.list_ports_posix` instead of
  `serial.tools.list_ports_windows`.
- `BUNDLE()`'s `info_plist` sets `CFBundleShortVersionString` from
  `main_window.py`'s `APP_VERSION` (read as text, the same way
  `make_splash.py`'s `app_version()` does), so Finder's Get Info and
  **About QtC** always show the version actually built — `QtC.spec` has
  no equivalent since a Windows exe has no Info.plist.

Everything else (datas, excludes, the no-bootloader-splash reasoning, the
`_needed` module pre-check) is identical in intent to `QtC.spec` — see
`BUILD_WINDOWS.md` for why each of those exists.

---

*73 de KC9MTP — Bill Johnson — Valparaiso, IN*
