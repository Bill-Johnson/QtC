# QtC — BBS Client for Amateur Radio  
**Development branch `dev`** · Linux · Windows 11 · Raspberry Pi

> ⚠️ **You are on the `dev` branch.** New work for testers and developers lands here
> first, **before a release**. It may break, and settings it adds may change.
> For the stable release, use the [`main` branch](https://github.com/Bill-Johnson/QtC/tree/main)
> or the [Releases page](https://github.com/Bill-Johnson/QtC/releases).
> There are no downloads for `-dev` builds — **run it from a git clone** ([below](#get-the-dev-branch-run-from-a-git-clone)).
>
> **Right now `dev` is 1.1.0-dev: work toward the next release, 1.1.** It is 1.0.0 plus
> the changes below. The full list is at the top of [VERSION](VERSION).

> *QTC — Q-code for "I have messages for you."*

QtC is a modern desktop BBS client for amateur radio operators.  
It connects to LinBPQ / BPQ32 nodes via **VARA HF**, **VARA FM**, **AX.25 packet**  
(through Direwolf or UZ7HO SoundModem / QtSoundModem), **Telnet**, and the emerging  
open-source modems **Data2G**, **Mercury** and **VardeFM**. It handles mail download,  
bulletin subscriptions, compose, send, address book, and a clean three-pane GUI.

Developed by **Bill Johnson KC9MTP** — Valparaiso, Indiana.

### New on dev since 1.0

- **Messages are listed by date**, newest first, whichever BBS they came from. Click a column header to sort by it, and again to reverse
- **BBS List** has its own window, **File → BBS List**, with a search box (it was a Settings tab)
- **Sending the Outbox:** the question names the BBS you're on, and you can turn it off with **Do not ask again**. QtC still asks on a BBS that isn't your Home BBS. The "saved to outbox" pop-up can be turned off too
- **Signature** for new messages and replies, in **Settings → App**
- **Mail-Call for sysops:** check your own BBS over Telnet as often as every 10 minutes
- **Move to Drafts** takes a message back out of the Outbox to fix or hold it
- **Right-click a message** to reply. Reply now fills in **@ Home BBS** from your Address Book
- **Settings → App** is grouped by kind of setting
- **macOS:** QtC can be built as a Mac app ([BUILD_MAC.md](BUILD_MAC.md)), contributed by K1PDX
- **[CONTRIBUTING.md](CONTRIBUTING.md):** how to report bugs, test, and send a pull request
- The splash screen and icon generator draws full-size lettering on computers without the usual Linux or Windows fonts, such as a Mac

### New in 1.0

- **User Manual:** 18 chapters and six appendices with screenshots, starting from what a BBS is. A PDF comes with QtC (**Help → User Manual**), and the latest is on the [wiki](https://github.com/Bill-Johnson/QtC/wiki)
- **Help menu:** User Manual, What's New, Report a Problem, and a refreshed About box
- **Bulletins:** the first connect to your Home BBS lists its categories, even with "Check for new bulletins on connect" off (nothing downloads). The list is re-checked every 10 days instead of 30. Bulletins come only from the Home BBS; with no Home BBS set there are none. **Reset bulletin check state** now works when the BBS entry has an SSID (the usual case), and **Mark All Read** in a bulletin folder marks the bulletins, not your Inbox
- **Status bar** shows link speed and S/N during VARA HF / FM and Data2G sessions (it never worked before)
- **PTT:** the maximum-transmit safety release now covers COM-port PTT too, at 35 s for every kind of PTT; a saved PTT port that isn't plugged in is kept instead of being switched or blanked
- **Login:** Cancel stops a login at once, a failed login closes the radio link, and QtC tells you when the far end connects but never answers
- **Windows:** no more 4–8 s freeze at start-up and on Settings → OK while VARA is closed
- **Mail-Call:** a run always uses its BBS exactly as saved, and checks that BBS's own modem for a busy frequency before calling. The toolbar goes back to where you left it, clicking Connect between tries starts your own session, and two entries for the same BBS on one modem can be told apart
- **Search** marks every match in the message in the same color; **Get File via YAPP** remembers the last folder
- **Outbox:** with two messages to the same callsign waiting, a failed first send no longer gets the wrong one marked as sent
- **First visit to a BBS** over Telnet no longer stalls after your name; QtC sends your QTH, zip and Home BBS (the ones filled in) when the BBS offers those commands, over radio too
- **Reply on bulletins** (button, R, Ctrl+R): a personal message to the bulletin's sender, like `SR` on the BBS, with nothing quoted
- **Subject** stops at 59 characters, all the BBS keeps of a typed title; longer ones used to lose their end without a word
- **Telnet** says when the username or password was refused, in Terminal view too, and Send / Receive waits until you are logged in. A changed password kept in the system keyring now always replaces the old one
- **Settings → OK** keeps the BBS you had picked in the toolbar
- **Tab** onto the message list highlights the top message, so you can see where you are
- **Terminal view** shows the BBS's opening lines on radio connects made from Mail view
- Refresh now no longer errors when pressed while a session is hanging up; the Sent folder never shows rows as new; the folder pane fits its longest label
- **SECURITY.md:** how to report a security problem privately

### Fixed in 0.16.2

- **BBSes with a plain `>` prompt** (no `de CALL>`) whose Telnet ends lines with CR LF: every command after login, including the bulletin category list, waited 30 seconds and then gave up. They now work.

### Fixed in 0.16.1

- **Bulletin categories with 100 or more bulletins** (and the category listed right after them) were missing from Settings → Bulletins, as were categories whose names start with a digit (425DX, 50MHZ). Click **🔄 Refresh now** after upgrading and tick the ones you want.

### New in 0.16.0

- **🔄 Refresh now** (Settings → Bulletins) works any time: it connects to your Home BBS, fetches the category list and hangs up
- **Page limit per BBS** — slow HF BBSes can page at 20 lines while fast ones send more; Telnet never pages
- **Bulletins to a distribution area** — `SITREP@USA` in To, or To `SITREP` with `USA` in the @ field
- **Drafts folder**, and Compose checks To / Subject before the window closes
- **Telnet logins per BBS**, with an optional system keyring for the passwords
- **CAT PTT for VARA** through flrig or Hamlib rigctld — for radios keyed over CAT (X6100, IC-705 …)
- **Emerging modems** — Data2G, Mercury and VardeFM, right beside VARA in the Mode list
- Remembered window sizes, one copy of QtC at a time, and a round of security fixes

Everything that changed, and when, is in **[VERSION](VERSION)**. Upgrading keeps all your mail, contacts and settings.

---

## Get the dev branch (run from a git clone)

You need **git**, **Python 3.10+**, **PyQt6** and **pyserial** (and **keyring** if you want the optional password keyring). Nothing is
installed system-wide — QtC runs from the folder you clone.

> **Note `-b dev`** in the clone command. Without it you get `main`, the release.

### Linux / Raspberry Pi

Install what QtC needs (once):

```bash
# Fedora
sudo dnf install git python3-pyqt6 python3-pyserial python3-keyring

# Ubuntu / Debian / Raspberry Pi OS
sudo apt install git python3-pyqt6 python3-pyserial python3-keyring
```

Clone and run (in a terminal):

```bash
cd ~
git clone -b dev https://github.com/Bill-Johnson/QtC.git QtC-dev
cd ~/QtC-dev
python3 main_window.py
```

**Update** to the newest dev code later:

```bash
cd ~/QtC-dev
git pull
python3 main_window.py
```

**Keep dev testing out of your real mailbox (recommended).** Start it with its
own data folder; your normal QtC settings and mail in `~/.local/share/qtc` are
not touched:

```bash
cd ~/QtC-dev
XDG_DATA_HOME=~/qtc-dev-data python3 main_window.py
```

### Windows 11

1. Install **Python 3.12** from [python.org](https://www.python.org/downloads/) —
   on the first installer screen tick **"Add python.exe to PATH"**.
2. Install **Git for Windows** from [git-scm.com](https://git-scm.com/download/win) — the defaults are fine.
3. Open **PowerShell** (Start → type *PowerShell*). These commands are for
   PowerShell, not the old Command Prompt.

```powershell
cd $HOME
git clone -b dev https://github.com/Bill-Johnson/QtC.git QtC-dev
cd $HOME\QtC-dev
py -m pip install -r requirements.txt
py main_window.py
```

**Update** to the newest dev code later (PowerShell):

```powershell
cd $HOME\QtC-dev
git pull
py main_window.py
```

**Keep dev testing out of your real mailbox (recommended).** In PowerShell, this
gives the dev copy its own data folder for that window only; your normal QtC in
`%APPDATA%\qtc` is not touched:

```powershell
cd $HOME\QtC-dev
$env:APPDATA = "$HOME\qtc-dev-data"
py main_window.py
```

**Reporting a problem:** open an [Issue](https://github.com/Bill-Johnson/QtC/issues)
with your OS, the modem and its version, what you did, and the Debug view text
(**View → Debug View**, or F4) around the problem. Please remove passwords before posting.

---

## Screenshots

*Screenshots use made-up mail and callsigns.*

![Inbox](screenshots/1_Inbox_v0.16.png)

*Three-pane inbox — folder tree (Inbox, Drafts, Outbox, Sent, Notifications, Bulletins), message list and preview; the toolbar carries the BBS, Mode, Abort and the View dropdown*

![Bulletin folders](screenshots/2_Bulletins_v1.0.png)

*Bulletins — one folder per category you subscribe to; the header shows the category and its distribution (WX@USA)*

![Drafts](screenshots/3_Drafts_v0.16.png)

*Drafts — messages you closed with Save Draft; Open Draft finishes one and sends it to the Outbox*

![Compose a bulletin](screenshots/4_Compose_Bulletin_v0.16.png)

*Compose — a bulletin to SITREP with USA in the @ field goes out as `sb SITREP@USA`*

![Address Book](screenshots/5_Address_Book_v0.16.png)

*Address Book — hierarchical-address aware contacts, auto-fills in Compose*

![BBS List](screenshots/6_BBS_List_v0.16.png)

*File → BBS List — VARA HF, VARA FM, Telnet, Direwolf, (Qt)SoundModem, Data2G and Mercury entries*

![BBS entry](screenshots/7_BBS_Entry_v0.16.png)

*BBS List → Edit — each entry has its own modem Host / Command port and its own page limit (OP)*

![Bulletin subscriptions](screenshots/8_Bulletin_Subs_v1.0.png)

*Settings → Bulletins — the category list from your Home BBS with counts; tick the ones you want, or Refresh now*

![CAT PTT](screenshots/9_PTT_CAT_v1.0.png)

*Settings → PTT — CAT via flrig (or Hamlib rigctld), beside None and COM port RTS / DTR*

![Mail-Call !!!](screenshots/10_Mail-Call_v0.16.png)

*Mail-Call !!! — scheduled Home-BBS sessions (once, twice or three times daily, every N hours, or custom times)*

![App settings](screenshots/11_App_Settings_v0.16.png)

*Settings → App — font, character set (UTF-8, CP437, CP850), default page limit and the optional password keyring*

![YAPP file download](screenshots/12_YAPP_Download.png)

*YAPP file download over AX.25 packet through Direwolf — pull files from the BBS files area, per the WA7MBL protocol*

![Mercury session in the Terminal view](screenshots/13_Mercury_Terminal.png)

*Terminal view during a Mercury session at BW500 — the BBS listing and a message coming in*

![Data2G's window during a session](screenshots/14_Data2G_Modem.png)

*Data2G's window during a QtC session — each burst's mode and SNR as the link moves between QPSK, 16-QAM and 64-QAM*

![Keyboard shortcuts](screenshots/15_Keyboard_Shortcuts.png)

*Help → Keyboard Shortcuts (F1) — drive QtC entirely from the keyboard*

---

## Features

### Transports
- **VARA HF** — RF mail and file transfer with busy-channel detection, PTT keying, and live link stats (bitrate, SN, bandwidth) in the status bar
- **VARA FM** — packet-voice frequencies; same UI as HF. Narrow / Wide is set in VARA FM itself
- **AX.25 packet** — 300 baud HF and 1200 baud VHF through **Direwolf** or **UZ7HO SoundModem / QtSoundModem**, using the modem's AGW port
- **Telnet** — LAN / internet nodes; auto-disconnects after the mail check completes. Each Telnet BBS entry holds its own username and password (a login saved in My Station by an older QtC is moved into your Telnet entries automatically). With no login saved, connect from Terminal view and type it yourself. Telnet sends your login unencrypted, so use a password you don't use anywhere else. Passwords are kept in QtC's settings file (readable only by your account), or in the system keyring if you turn that on in Settings → App
- **Emerging modems** — **Data2G**, **Mercury** and **VardeFM**, open-source modems that use VARA's control scheme, so each is simply another choice in the Mode and Transport drop-downs. Each BBS entry keeps its own modem, Host / Command port and timing, and QtC names the modem in the toolbar, the BBS List and the status line. A modem only talks to the same modem at the other station, not to VARA — so the BBS must run the same modem. See [Emerging Modems Setup](#emerging-modems-setup) and [dev_notes.txt](dev_notes.txt)
- **Modem on another computer** — any modem (VARA HF / FM, Direwolf, SoundModem, Data2G, Mercury, VardeFM) can run on a different computer on your network. Put that computer's address in the BBS entry's **Host**, for example `192.168.1.50` instead of `127.0.0.1`. Many operators keep SoundModem or VARA on a separate Windows PC
- **PTT** — RTS or DTR on a serial port (both lines set low before QtC opens the port, so opening it does not key the radio), or **CAT PTT** through flrig or Hamlib rigctld, with a 35-second maximum-transmit safety release for every kind of PTT. This is mainly for VARA HF / FM, which leave keying to the client. The emerging modems key the radio themselves but can use QtC's PTT instead if you prefer. Packet modems always key the radio themselves

### Mail
- **Bounded mail check** — every listing is limited by something you control, never by how busy the BBS is: `LM` lists your own mailbox, `L> CATEGORY` lists one page of each bulletin category you subscribe to, and `OP` sets the BBS page length so a long listing pauses instead of streaming. Each BBS List entry has its own page limit (20 by default; keep it low on slow HF, raise it or turn it off on faster links; Telnet BBSes never page). Only personal mail addressed to your callsign is auto-downloaded — never sysop chatter or system traffic
- **Auto-download** of new personal mail when you connect from Mail view. Connecting from Terminal or Debug view logs in and stops there — you drive
- **Compose & reply** — personal (P) and bulletin (B) message types. Send a bulletin to a distribution area by putting it in the To field (`SITREP@USA`) or in the @ field (To `SITREP`, @ `USA`). LinBPQ keeps only the first 6 characters of a bulletin category. A missing callsign or subject is caught before the window closes, so nothing you typed is lost
- **📝 Drafts folder** — close a message you are not ready to send and QtC asks **Save Draft / Discard / Cancel**. Drafts stay on your computer and never go to the BBS; open one later (**Open Draft** or double-click), finish it, and OK moves it to the Outbox
- **Outbox queue** — stage messages offline; everything queued goes out together on your next **Send / Receive**, with each message's size shown in the list
- **Hierarchical addressing (HA)** — full support for routed addresses (e.g. `N0CALL.#REGION.ST.USA.NOAM`) in My Station, the address book, and Compose

### Bulletins
- Subscribe by category (SITREP, EWN, WX, BDN, …); browse in the folder tree
- **Category list straight from the BBS** — QtC runs the node's `LC` command on your first Home BBS connect and every 10 days after, and shows every category it carries, with message counts, as a checkable list; pick subscriptions from what the BBS actually offers instead of typing names blind. **🔄 Refresh now** updates it on demand: it connects to your Home BBS, fetches the list and hangs up (or, if you are already connected there, just fetches it)
- **New-category alerts** — QtC remembers the known category set and drops a 🔔 Notifications entry whenever a brand-new category appears on your BBS
- **Selection dialog with size estimates** — prune before pulling over slow RF
- **First-visit backlog management** — only the newest few bulletins per category are kept on a new install (2 on VARA HF and packet, 3 on the roomier VARA FM / Telnet paths); skipped bulletins are tombstoned and never reappear
- 120-day tombstone cleanup on every launch

### Notifications
- **🔔 Notifications folder** — QtC-generated alerts (such as a new bulletin category) land in their own folder instead of mixing into your Inbox
- Real radio mail and app notifications are counted and marked-read separately, so an app alert never inflates your unread-mail badge

### Mail-Call !!! — scheduled unattended sessions
- Once daily, twice daily, three-times daily, every N hours, or custom times (Local or UTC)
- Auto-connects at slot times — no human in the loop
- Skips selection dialogs, auto-pulls all new bulletins, auto-sends queued outbox
- 2-hour minimum guardrail; refuses to enable until your Home BBS has been visited at least once so the first unattended fire isn't a giant backlog
- Over RF, an acceptance dialog spells out what running a radio on a timer means. **Check §97.221 before you enable it** — unattended automatic operation is limited to certain segments, and QtC cannot see your dial frequency, so verifying it is yours to do

### YAPP file transfer (RF)
- Pull files from the BBS files area using the WA7MBL YAPP protocol over any RF modem: VARA HF / FM, AX.25 packet, Data2G, Mercury and VardeFM
- Stall-watchdog tuned for weak HF — no premature aborts at 61 bps
- A file download cannot be stopped once it starts — the BBS has already committed the whole file to the link — so over RF QtC asks before the radio keys
- Files saved to `~/.local/share/qtc/downloads/` (Linux / macOS) or `%APPDATA%\qtc\downloads\` (Windows) by default

### Address Book
- HA-aware contact list — callsign, name, city/state, Home BBS
- Auto-fill in Compose; use-count ranked dropdown
- One-click *+save to address book* link in the Compose dialog

### UI / UX
- Three-pane main window — folder tree, message list, preview pane
- Folder badges — Inbox (N new), Drafts (N), Outbox (N), Bulletins (N new), Notifications (N new)
- **Keyboard-driven navigation** — Tab/Shift+Tab cycles folders → message list → reading pane; Enter opens the body, Esc returns to the list; F2/F3/F4 switch Mail/Terminal/Debug; single-key list actions (N new, R reply, D/Del delete, F search, M mark-all-read) plus Ctrl shortcuts that work anywhere. **Help → Keyboard Shortcuts (F1)** shows the full cheat sheet
- **Character-set selector** — decode BBS content as UTF-8 (default), CP437 (DOS graphics), or CP850 (DOS Latin-1) in Settings → App, so box-drawing / line-art bulletins render correctly
- **⏹ Abort button** — stop a mail or bulletin download that QtC is running and return the BBS to its command prompt with the BBS's own `A` command. You stay connected. It is greyed out during a YAPP file transfer, which cannot be stopped, and in Terminal view, where the **A** quick button does the same job
- **View dropdown** — switch between Mail, Terminal and Debug from the toolbar, or with F2 / F3 / F4
- **Message search** — real-time filter with scope dropdown and amber highlight in preview
- **Multi-select delete** — Ctrl+click or Shift+click to act on multiple messages or bulletins
- **Mark All Read** — one-click bulk read in the inbox
- **Terminal view** — clean dumb terminal for manual BBS commands, with a YAPP file-download button and quick buttons for the common commands. Enter on an empty line sends a bare carriage return, which is how you answer the BBS's page prompt when a listing stops at the OP limit
- **Debug view** — verbose session log with a *Save Log…* export for capturing RF transfer traces. The log is only written when you save it, so save before you close QtC
- **Dark mode** — full Fusion dark palette, toggled in Settings → App
- **Remembers your window sizes** — the main window, the Mail view dividers, the From / Date / Size column widths (draggable) and each dialog open the way you last left them. Kept in `window_state.json` beside `config.json`
- **One copy at a time** — starting QtC while it is already running says so and closes, so two copies can't fight over the radio or the mail database
- Adjustable message font with live preview
- Splash screen during launch

### Cross-platform
- Linux, Windows 11, macOS, Raspberry Pi OS (see the Pi notes below)
- Windows ships as a standalone `.exe`, macOS as a standalone `.app` — no Python required for either

---

## Requirements

- Python 3.10 or newer (3.12 recommended)
- PyQt6
- pyserial (for PTT)
- keyring (optional — only for Settings → App "Store Telnet passwords in the system keyring"; the installers add it)
- For VARA: the VARA HF and/or VARA FM modem (registered or trial) — *run natively on Windows; run under Wine or CrossOver on Linux / Pi* — and a VOX, serial (RTS/DTR) or CAT PTT interface. CAT PTT needs **flrig** or Hamlib **rigctld** running
- For packet: Direwolf, UZ7HO SoundModem (Windows) or QtSoundModem (Linux / Pi)
- For the emerging modems: Data2G, Mercury or VardeFM, from each project's GitHub page (see [dev_notes.txt](dev_notes.txt))
- USB Soundcard — Signalink, Rigblaster, Digirig

---

## Installation (release builds)

### Raspberry Pi 4 / 5 (Raspberry Pi OS Bookworm)

> **Use the 64-bit Raspberry Pi OS.** On 32-bit Raspberry Pi OS, PyQt6 is only available as
> the older apt package (6.4), and QtC has not been tested on it. Not sure which you
> have? `dpkg --print-architecture` prints `arm64` on 64-bit and `armhf` on 32-bit
> (`uname -m` alone can say `aarch64` on either). QtC has not been tested on a Pi yet —
> reports are welcome.

```bash
sudo apt install python3-pyqt6 python3-pyserial python3-keyring
tar -xzf QtC-<version>.tar.gz
cd QtC-<version>
./install.sh
```

If `./install.sh` reports **"Permission denied"** (or `sudo ./install.sh` says **"command not found"**), the script lost its executable bit during the file copy — common when files are transferred via FAT/exFAT USB sticks, `scp` without `-p`, or pasted into a new file in an editor. Restore it with:

```bash
chmod +x install.sh uninstall.sh
./install.sh
```

Once installed, launch QtC from your applications menu or type `qtc` in a terminal.

**Pi notes:**
- VARA HF does not run natively on Pi — most Pi users have the best luck with Pi-Apps and Winetricks
- For a pure Telnet setup (LAN node), no VARA or PTT needed
- PTT serial ports: `/dev/ttyUSB0`, `/dev/ttyACM0`, etc.
- Serial port permission error? Run: `sudo usermod -aG dialout $USER` then log out and back in

---

### Linux (Fedora / Ubuntu / Debian)

```bash
tar -xzf QtC-<version>.tar.gz
cd QtC-<version>
./install.sh
```

If `./install.sh` reports **"Permission denied"** (or `sudo ./install.sh` says **"command not found"**), the script lost its executable bit during the file copy — common when files are transferred via FAT/exFAT USB sticks, `scp` without `-p`, or pasted into a new file in an editor. Restore it with:

```bash
chmod +x install.sh uninstall.sh
./install.sh
```

The installer checks the six Python source files, regenerates the splash image with `make_splash.py`, installs dependencies, and places a `qtc` launcher in `~/.local/bin/`. Config and messages are preserved on reinstall.

To run manually without installing:
```bash
pip install -r requirements.txt --break-system-packages
python3 main_window.py
```

Package manager alternatives:
```bash
# Fedora
sudo dnf install python3-pyqt6 python3-pyserial python3-keyring

# Ubuntu / Debian
sudo apt install python3-pyqt6 python3-pyserial python3-keyring
```

---

### Windows 11

QtC ships as a standalone exe — **no Python required**.

#### Step 1 — Download

From the [Releases page](https://github.com/Bill-Johnson/QtC/releases), download
`QtC-<version>-windows.zip`.

#### Step 2 — Extract

Right-click `QtC-<version>-windows.zip` → **Extract All**.
Result: a `QtC\` folder containing `QtC.exe` and supporting files.

#### Step 3 — Run

Double-click **`QtC.exe`** inside the extracted folder.

If Windows shows *"Windows protected your PC"* — click **More info** → **Run anyway**.
This is expected for unsigned executables and only appears once.

**Windows notes:**
- VARA, Direwolf or SoundModem must be running before you click Connect in QtC
- Windows Firewall may ask to allow QtC on ports 8300/8301 — click **Allow access**
- SoundModem on a separate Windows PC: set that PC's network to **Private** — SoundModem's firewall rule blocks Public networks, and QtC then cannot reach its AGW port
- PTT serial ports show as `COM3`, `COM4`, etc. — select yours in **Settings → PTT**
- Config and messages are stored in `%APPDATA%\qtc\` and preserved across updates

#### Running from source (advanced)

If you prefer to run from Python directly, `install.ps1` is still included in the
Linux/Mac `.tar.gz` release. Requires Python 3.10+, PyQt6, and pyserial.

---

### macOS

QtC ships as a standalone app — **no Python required**. There is one download for
**Apple Silicon** Macs and one for **Intel** Macs.

#### Step 1 — Download

From the [Releases page](https://github.com/Bill-Johnson/QtC/releases), download
the zip for your Mac:

| Your Mac | Download |
|---|---|
| Apple Silicon (M1 or newer) | `QtC-<version>-macos-arm64.zip` |
| Intel | `QtC-<version>-macos-x86_64.zip` |

Not sure which you have? Open the Apple menu → **About This Mac**. An Apple Silicon Mac
shows **Chip: Apple M…**; an Intel Mac shows **Processor: … Intel …**.

#### Step 2 — Extract

Double-click the zip in Finder.
Result: `QtC.app`.

#### Step 3 — Run

QtC isn't notarized with an Apple Developer ID, so Gatekeeper blocks the first
launch — expect this once, not every time.

- **macOS 15 (Sequoia) and later:** double-click `QtC.app` — the dialog that
  appears only offers **Done** / **Move to Trash**; click **Done**. Then open
  **System Settings → Privacy & Security**, scroll to the Security section,
  and click **Open Anyway** next to the QtC warning. Confirm **Open Anyway**
  again (Touch ID or your password) in the dialog that follows.
- **macOS 14 and earlier:** right-click `QtC.app` → **Open**, then choose
  **Open** in the dialog that follows.

After this first launch, double-clicking works normally.

**macOS notes:**
- VARA, Direwolf or SoundModem must be running before you click Connect in QtC
- PTT serial ports show as `/dev/cu.usbserial-*` or `/dev/cu.usbmodem*` — select yours
  in **Settings → PTT**
- Config and messages are stored in `~/.local/share/qtc/` (same as Linux) and preserved
  across updates
- VARA runs under Wine / CrossOver on macOS, same as on Linux

#### Running from source (advanced)

If you prefer to run from Python directly, the Linux/Mac `.tar.gz` release runs the same
way as on Linux: `pip install -r requirements.txt` then `python3 main_window.py`.
`install.sh` is written for Linux package managers and is not needed on macOS.

---

## First-Time Setup

1. Open **File → Settings → My Station** — enter callsign, name, QTH, and Home BBS
2. Go to the **PTT** tab — for VARA, select the serial port and signal (RTS recommended for Digirig), or **CAT via flrig / rigctld** for a radio keyed over CAT. Click **OK**
3. Open **File → BBS List** — add your BBS with its transport (VARA HF, VARA FM, Direwolf, (Qt)SoundModem, Telnet, or an emerging modem). A Telnet BBS gets its username and password here. Each entry also has a **Page limit (OP)**: keep it around 20 on slow HF, raise it (or 0 for off) on fast links
4. Click **OK**, then select your BBS from the dropdown, and click **⚡ Connect**
5. After your first connect to your Home BBS, open **Settings → Bulletins** — QtC has already pulled the category list off the node. Tick the ones you want (SITREP, WX, …); **🔄 Refresh now** fetches a fresh list any time — it connects, gets the list and hangs up

On your first connection QtC will ask whether to download all personal messages or new only. After that, only new messages (PN) are fetched automatically — keeping sessions short and efficient over slow RF links.

---

## VARA Setup

- VARA can run on the same computer as QtC or on another one: each VARA BBS entry has its own **Host** and **Command port** (default `127.0.0.1` and **8300**; the data port is the command port + 1, **8301**)
- Set your callsign in VARA to match the callsign in QtC Settings
- Set VARA's PTT setting to **None** — QtC keys the radio via RTS/DTR directly, or over CAT (see below)
- **VARA FM:** pick Narrow or Wide in VARA FM's own settings. VARA FM does not take that from a client, so QtC doesn't send it

---

## CAT PTT Setup

For VARA HF / FM with a radio that is keyed over CAT. The emerging modems key the radio
themselves, but can use this too if you prefer. Packet modems always key the radio themselves.

**flrig**
1. Start **flrig** with the radio connected, and set flrig to key the radio over **CAT** (its PTT setting)
2. **Settings → PTT** → PTT Mode **CAT via flrig** — Host `127.0.0.1`, Port **12345** (flrig's default)
3. **🔴 Test PTT** — the radio keys for 1 second, and flrig's PTT button lights

**Hamlib rigctld**
1. Start rigctld for your radio, e.g. `rigctld -m <model> -r /dev/ttyUSB0 -s 115200`
   (Windows: `-r COM8`). `rigctl -l` lists the model numbers
2. **Settings → PTT** → PTT Mode **CAT via Hamlib rigctld** — Host `127.0.0.1`, Port **4532**
3. **🔴 Test PTT**

- flrig / rigctld can run on another computer — put its address in **Host**
- QtC asks flrig / rigctld to key; it never opens the CAT port itself, so a logger or another
  program that also talks to flrig keeps working
- Keying over CAT takes about 0.2 s through flrig (RTS is instant). VARA handled that fine on the air
- **Safety:** QtC checks that the radio really unkeyed, and warns you if it did not. If the radio
  is keyed for more than **35 seconds** without a PTT OFF from VARA, QtC releases it and tells you

---

## Packet Setup (Direwolf / SoundModem)

- Start the modem before you click Connect. QtC talks to its **AGW port** — Direwolf's `AGWPORT` (8000 by default), or the AGW port set in SoundModem's settings. Put the same number in the BBS entry
- **Host** is `127.0.0.1` when the modem runs on the same computer as QtC, or that computer's address on your network
- **Channel** is Direwolf's `CHANNEL` number, or the SoundModem modem (A = 0). Leave it at **0** for one radio
- The modem keys the radio — set PTT in Direwolf's or SoundModem's own settings. QtC can't key for packet: the AGW port gives it no PTT signal. Leave Settings → PTT at *None*
- **Direwolf: put `MAXV22 0` in `direwolf.conf`** (then restart Direwolf). Without it Direwolf tries AX.25 v2.2 first; most BBSes answer v2.0 only, and after that fall-back Direwolf can reset the link in the middle of a session. QtC then stops and says so. QtSoundModem / SoundModem only use v2.0 and need nothing

---

## Emerging Modems Setup

1. **File → BBS List → Add/Edit** — Transport **Mercury**, **Data2G** or **VardeFM**;
   **Host** `127.0.0.1` (or the computer running the modem); **Command port** = the
   modem's command port (8300 by default for all three — use a different one if you
   run two modems on one computer). The data port is always the next number
2. **PTT** — usually the modem keys the radio: set PTT in the modem and leave Settings → PTT at *None*. QtC's PTT (RTS / DTR or CAT) also works with these modems if you would rather key from QtC — use one or the other, not both
   - **Data2G:** its **Rig** switch must be **on** for any PTT except VOX — with Rig off it never keys, even with RTS selected
   - **Mercury:** PTT is *none* unless you start it with `-P serial -A /dev/ttyUSB0` (or Hamlib) — or use VOX
3. Start the modem **before** you click Connect
4. The station at the other end must run the **same modem** — these do not talk to VARA, or to each other

**Using more than one modem:** give each its own Command port (for example
Data2G on 8310, Mercury on 8320) and make a BBS entry for each one. Picking
the entry picks the modem, and its name shows in the toolbar **Mode** list,
the BBS List **Type** column and the status line.

Measured settings, levels, timings and known quirks for each modem are in
**[dev_notes.txt](dev_notes.txt)**.

---

## Data Storage

| Platform | Path |
|---|---|
| Linux / Pi / macOS — database | `~/.local/share/qtc/data/messages.db` |
| Linux / Pi / macOS — config | `~/.local/share/qtc/config.json` |
| Windows — database | `%APPDATA%\qtc\data\messages.db` |
| Windows — config | `%APPDATA%\qtc\config.json` |

Both files are preserved when you reinstall or upgrade. `config.json` is saved safely (a
crash can't leave it half written) and the previous copy is kept as `config.json.bak`.

**To force a full bulletin re-download:**
```bash
sqlite3 ~/.local/share/qtc/data/messages.db "DELETE FROM bulletin_tombstones; DELETE FROM bulletins;"
```

---

## Source Files

| File | Purpose |
|---|---|
| `main_window.py` | GUI — PyQt6 main window, toolbar, mail view, terminal, dialogs, Mail-Call scheduler |
| `bbs_session.py` | BBS login, mail check, message download / send, YAPP file transfer |
| `transport.py` | VARA HF / FM and the emerging modems, AGW packet (Direwolf / SoundModem), and Telnet transports (single-reader pattern) |
| `ptt.py` | PTT control via serial RTS/DTR, or CAT via flrig / Hamlib rigctld |
| `credentials.py` | Telnet logins: one per BBS entry, stored in the settings file or the system keyring |
| `database.py` | SQLite — inbox, drafts, outbox, sent, bulletins, watermarks, contacts |
| `make_splash.py` | Pillow generator for `qtc_splash.png` — version-stamped at install/build time |

---

## Known Limitations

- No frequency control yet — set the frequency on your radio by hand (CAT is used for **PTT** only; tuning the radio to each BBS's frequency is planned)
- **Emerging modems:** Data2G and Mercury have passed full mail sessions on HF, and VardeFM on FM. **Modem73** is not supported (it has no connected mode yet)
- **CAT PTT:** flrig tested on the air on Windows 11 and Linux, rigctld on Linux (Xiegu X6100). Other radios — reports welcome
- **Raspberry Pi:** not yet tested on a Pi; use 64-bit Raspberry Pi OS
- YAPP **upload** not yet implemented (download only)
- YAPP over **Telnet** is unreliable — use an RF modem for file transfer
- A YAPP file download cannot be stopped once it has started
- Windows exe and macOS app available as separate release assets — no Python required (see releases page). The macOS app comes in separate Apple Silicon and Intel downloads and is not notarized — see the macOS install section above for the Gatekeeper steps
- `install.ps1` remains available for users who prefer running from source

---

## Version history

Every release and what changed in it is in **[VERSION](VERSION)**,
newest first. This README describes what QtC does today; VERSION is
the only place that records how it got here.

---

*73 de KC9MTP — Bill Johnson — Valparaiso, IN*  
*GPL-3 — https://github.com/Bill-Johnson/QtC*
