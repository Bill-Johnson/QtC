# Appendix D. Where QtC keeps your data

Everything QtC saves is on your own computer, in one folder. Nothing is stored online.
You only need this appendix to back up, move to another computer, or fix a problem.

## D.1 Find the folder

- **Windows:** `%APPDATA%\qtc\`. Type `%APPDATA%\qtc` in the File Explorer address bar and
  press **Enter**.
- **Linux / Pi:** `~/.local/share/qtc/`. It's hidden: in most file managers, **Ctrl+H** shows
  hidden folders.

![The qtc folder in File Explorer, with QtC closed](images/D.1_File_Explorer.png)

## D.2 What's in it

| File or folder | What it holds |
|---|---|
| `data\messages.db` | All your messages: Inbox, Drafts, Outbox, Sent, bulletins and notifications. Your Address Book is in here too. |
| `config.json` | Your settings and BBS List. |
| `config.json.bak` | The settings as they were before the last save. QtC makes it by itself. |
| `downloads\` | Files you downloaded from a BBS (Chapter 15), unless you picked another folder. |
| `window_state.json` | Window sizes and column widths. |
| `qtc.lock` | There while QtC is running. It stops a second copy from starting. |

On Linux, QtC's program files are in the same folder. Leave those alone.

Two things are kept elsewhere:

- **Debug logs** go where you choose when you save them. QtC suggests your home folder.
- **Telnet passwords** are in `config.json`, unless you turned on the system keyring
  (Appendix B.2).

**Keep this folder private.** `config.json` can hold your Telnet passwords as plain text, and
`messages.db` holds all your mail. Don't post either one online or attach it to a problem
report.

## D.3 Back it up

1. **Close QtC.** A copy made while QtC is saving something may be damaged.
2. Copy the whole `qtc` folder to a USB stick or another drive.

If you only want the essentials, copy `config.json` and `data\messages.db`.

Good times to do it: before a big upgrade, before you work on the computer, and now and
then if you'd hate to lose your mail. Deleting a message in QtC is permanent, so a backup is
the only way to get it back.

## D.4 Restore, or move to a new computer

1. Install QtC on the new computer and start it once, so it makes its folder. Then close it.
2. Copy `config.json` from your backup into the `qtc` folder, and `messages.db` into the
   `data` folder inside it. Replace the files that are there.
3. If you want your downloaded files too, copy the `downloads` folder.
4. Start QtC. Your mail, Address Book and BBS List should be there.

This works between Windows and Linux too. Then check a few things that belong to the
computer, not to QtC:

- **PTT port.** It may have a different name now (**Settings → 🎙️ PTT**).
- **The modem.** Its settings aren't part of QtC. Install it and set it up again (Chapter 5).
- **Telnet passwords,** if you used the system keyring: they stay on the old computer, so
  type them in again.
- **Data directory.** If you had changed it in **Settings → ⚙️ App**, set it for the new
  computer. Your `messages.db` is in that folder, not in `data`.

**Use one computer at a time.** Two copies of QtC don't share mail with each other. A message
you download on one won't appear on the other.

## D.5 If the settings file gets damaged

A power cut or a failing disk can damage a file. QtC checks `config.json` each time it
starts. If it can't be read, QtC goes back to `config.json.bak` by itself and tells you. If
that copy is no good either, QtC starts with default settings. Your messages aren't affected.

QtC keeps the damaged file as `config.json.corrupt-` followed by the date and time. Once
everything looks right, you can delete it.

## D.6 Start fresh

**Forget the window sizes only:** close QtC and delete `window_state.json`. This helps if a
window opens at an awkward size.

**Start over completely:** close QtC. Then find the folder shown in D.1 and rename the `qtc`
folder to `qtc-old`. On Linux, also open the folder you unpacked when you installed QtC
(`QtC-<version>-beta`) and run `./install.sh` from there. It reinstalls everything fresh. QtC
then starts like new. If you change your mind, you still have the old folder.

**Uninstalling** is in Chapter 2. On Linux, the uninstaller saves copies of your settings and
messages in your home folder, and moves your `downloads` folder there too.
