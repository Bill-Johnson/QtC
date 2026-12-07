# BUILD_WINDOWS.md — Building the QtC Windows exe
<!-- Copyright (C) 2025-2026 Bill Johnson, KC9MTP -->

Builds `QtC.exe` on Windows with PyInstaller, straight from a git clone of
the repo, and zips it for the GitHub Release.

**Throughout this doc, the build folder is the repo itself: `C:\Build\QtC\`.**
Any folder works; if you use another one, read it in place of `C:\Build\QtC\` below.
Nothing is copied by hand. Every command below shows the folder you must be
in before running it. Commands are for **PowerShell**.

---

## Prerequisites (one-time setup)

Python 3.10 or newer and Git for Windows. The release exe is built with
**Python 3.13**; the commands below say `py -3.13`.

**Use the same Python for every step.** Many PCs have more than one Python
(another program may have installed its own), and plain `pip` and
`python` can point at different ones. Then the modules go into one Python
and the build runs in the other. The `py` launcher, which comes with Python
for Windows, picks the version by number and avoids that. List what is installed:
```
py -0p
```
If you use a version other than 3.13, put its number in place of `3.13` in
every command below. Then install the build modules into that Python:
```
py -3.13 -m pip install pyinstaller pillow pyqt6 pyserial keyring
```

If `C:\Build\QtC\` does not exist yet, clone it:

**Be at:** `C:\Build\` (make the folder first if it isn't there: `mkdir C:\Build`)
```
git clone https://github.com/Bill-Johnson/QtC.git
cd C:\Build\QtC
```

A fresh clone is on `main`, the latest release. That is the branch to
build. `dev` (the test snapshot) builds the same way; `windows` is kept
identical to `main` for older instructions.

---

## Step 1 — Get the latest source

**Be at:** `C:\Build\QtC\`
```
git checkout main
git pull origin main
git status --short
```

`git status --short` should print nothing — if it lists changed files, ask
before going on.

Check the spec is a current one (0.16.0 or later):
```
Select-String -Path QtC.spec -SimpleMatch "Bootloader splash intentionally NOT used"
```
If that prints nothing, the source is older than 0.16.0. Before 0.16.0
only the `windows` branch had a working spec: `main`'s gave a stuck
double splash and broke CAT PTT through flrig.

(Work not yet pushed to GitHub can be brought over as a git bundle instead
of `git pull` — Claude does that over SSH.)

---

## Step 2 — Close QtC

If QtC is running on this machine, close it. PyInstaller cannot replace
`dist\QtC\` while the exe in it is open.

---

## Step 3 — Generate the splash PNG

**Be at:** `C:\Build\QtC\`
```
py -3.13 make_splash.py
```

Writes `qtc_splash.png` with the version from `main_window.py`, so it always
matches the build.

---

## Step 4 — Run PyInstaller

**Be at:** `C:\Build\QtC\`
```
py -3.13 -m PyInstaller --clean --noconfirm QtC.spec
```

If a module QtC needs is missing from that Python, the build stops at
once with **"QtC build stopped: not installed in this Python"** and prints
the exact `pip install` command for it. Run that command, then this step again.

`--clean` throws away the previous build's leftovers; `--noconfirm` replaces
the old `dist\QtC\` without asking. Result:
```
C:\Build\QtC\build\           ← intermediate files, ignore
C:\Build\QtC\dist\QtC\        ← the folder that gets zipped
C:\Build\QtC\dist\QtC\QtC.exe
```
Both folders are ignored by git.

---

## Step 5 — Zip it

**Be at:** `C:\Build\QtC\`
```
Compress-Archive -Path dist\QtC -DestinationPath dist\QtC-X.Y.Z-beta-windows.zip -Force
```

Use the version being built in place of `X.Y.Z`. The zip lands next to the
`QtC` folder, in `C:\Build\QtC\dist\`, and contains one top-level `QtC\`
folder with the exe and everything it needs. Make a zip on every build, so
the latest exe is always ready to hand over. Only the release build's zip
goes up to GitHub.

---

## Step 6 — Put the splash back

**Be at:** `C:\Build\QtC\`
```
git checkout -- qtc_splash.png
git status --short
```

Step 3 rewrote a tracked file. This puts it back so the repo stays clean;
the exe already has its own copy. `git status --short` should print nothing.

---

## Step 7 — Test the exe

Double-click `C:\Build\QtC\dist\QtC\QtC.exe`.

Verify:
- [ ] Splash shows once, icon in title bar and taskbar
- [ ] Settings opens (and the radio does not key); PTT tab lists the COM ports
- [ ] Telnet connect works (if a local node is available)
- [ ] VARA connect keys the radio (if VARA is running)
- [ ] Direwolf / SoundModem connect works (if a modem is running)
- [ ] Config persists in `%APPDATA%\qtc\config.json` after close and reopen
- [ ] SmartScreen popup — click "More info" → "Run anyway"

Upload `C:\Build\QtC\dist\QtC-X.Y.Z-beta-windows.zip` to the existing GitHub
Release as its second asset. Do not create a separate release.

---

## Troubleshooting

**"Unable to find QtC.spec"**
You are not in `C:\Build\QtC\`. Redo Step 1.

**"QtC build stopped: not installed in this Python"**
The build is running in a Python that lacks QtC's modules. Run the
`-m pip install` line it prints, or run Step 4 with the Python you
installed them into (`py -0p` lists them).

**"No module named PyInstaller"**
Same cause: wrong Python, or Prerequisites not done for this one.

**"PermissionError" / "Access is denied" removing dist\QtC**
QtC is still running. Close it (Step 2) and rerun Step 4.

**App icon or splash missing at runtime (exe runs but plain window)**
Data files landed inside `dist\QtC\_internal\` instead of next to the exe.
This is a PyInstaller 6 layout issue — tell Claude and we'll patch the spec
or the runtime `sys._MEIPASS` lookup.

**App crashes immediately on launch**
Run the exe from a console so you can see the traceback:

**Be at:** `C:\Build\QtC\dist\QtC\`
```
.\QtC.exe
```

**"Failed to execute script" error**
Missing hidden import. Add the module to `hiddenimports` in `QtC.spec` and
rerun Step 4 (`--clean` already clears the old build).

**PyQt6 platform plugin error**
```
py -3.13 -m pip install pyinstaller --upgrade
```
Then rerun Step 4.

**Antivirus flags the exe**
Expected for unsigned executables. Add a Windows Security exclusion or
submit to Microsoft at https://www.microsoft.com/en-us/wdsi/filesubmission

---

## Branch Notes

Since 0.16.0, `QtC.spec` and this doc are the same on `main`, `dev` and
`windows`, so any of them builds the same exe. `windows` is kept for
older instructions and tools that still check it out.

After every new `main` release, merge it into `windows` so the two stay
identical:

**Be at:** the repo on the Linux machine (`~/vara_bbs_client/QtC`)
```
git checkout windows
git merge main
git push origin windows
```

Then build from Step 1.

---

## Appendix A — Regenerating qtc_icon.ico (one-time)

The repo already contains `qtc_icon.ico`. Only do this if it's missing.

**Be at:** `C:\Build\QtC\`

```
py -3.13 -c "
from PIL import Image, ImageDraw, ImageFont
import io
def make(size):
    img = Image.new('RGBA',(size,size),(0,0,0,0))
    d = ImageDraw.Draw(img)
    m = max(1,int(size*0.03))
    d.ellipse([m,m,size-m-1,size-m-1],fill=(26,42,26,255),outline=(58,90,58,255),width=max(1,size//64))
    cx,cy=int(size*0.67),int(size*0.50)
    g,gm,gd=(0,255,136,255),(0,255,136,165),(0,255,136,89)
    for r,col,w in [(int(size*0.12),g,max(2,size//20)),(int(size*0.20),gm,max(1,size//28)),(int(size*0.29),gd,max(1,size//40))]:
        d.arc([cx-r,cy-r,cx+r,cy+r],start=-60,end=60,fill=col,width=w)
    fs=max(6,int(size*0.28))
    try: font=ImageFont.truetype('arialbd.ttf',fs)
    except:
        try: font=ImageFont.truetype('arial.ttf',fs)
        except: font=ImageFont.load_default()
    bb=d.textbbox((0,0),'QtC',font=font)
    d.text((int(size*0.10),(size-(bb[3]-bb[1]))//2-bb[1]),'QtC',fill=g,font=font)
    return img
imgs=[make(s) for s in [256,128,64,48,32,16]]
buf=io.BytesIO()
imgs[0].save(buf,format='ICO',append_images=imgs[1:])
open('qtc_icon.ico','wb').write(buf.getvalue())
print('qtc_icon.ico written OK')
"
```

---

*73 de KC9MTP — Bill Johnson — Valparaiso, IN*
