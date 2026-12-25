# 2. Install QtC

Download QtC from the **Releases** page: <https://github.com/Bill-Johnson/QtC/releases>.
Each release has a Windows zip and a Linux/Pi tarball.

## Windows 11

QtC for Windows is a ready-to-run program. You don't need to install Python or anything
else.

1. On the Releases page, under the newest release, click
   `QtC-<version>-beta-windows.zip` to download it.
2. In **File Explorer**, open **Downloads**, right-click the zip and choose
   **Extract All…**, then **Extract**. You get a `QtC` folder with `QtC.exe` in it.

   ![The Extract All window, with the folder to extract to and the Extract button](images/2_Extract_All.png)

3. Move that `QtC` folder wherever you like to keep programs, for example your
   **Documents** folder or a `C:\Radio` folder.
4. Double-click **QtC.exe**.
5. The first time, Windows may say **"Windows protected your PC"**. Click **More info**,
   then **Run anyway**. This appears because QtC isn't signed with a paid certificate.
   It only appears once.

   ![Windows protected your PC: click More info](images/2_SmartScreen_More_Info.png)

   ![After More info: check that the App line says QtC.exe, then click Run anyway](images/2_SmartScreen_Run_Anyway.png)

6. If **Windows Firewall** asks about QtC, click **Allow access**. QtC needs to reach your
   modem program, even when the modem runs on the same computer.

**Tip:** right-click **QtC.exe** → **Show more options** → **Send to** →
**Desktop (create shortcut)** to put QtC on your desktop.

## Linux (Fedora, Ubuntu, Debian)

1. Download `QtC-<version>-beta.tar.gz` from the Releases page.
2. Open a terminal in the folder you downloaded it to, and run:

   ```bash
   tar -xzf QtC-<version>-beta.tar.gz
   cd QtC-<version>-beta
   ./install.sh
   ```

3. Start QtC from your applications menu, or type `qtc` in a terminal.

The installer installs what QtC needs and adds the `qtc` command. If it says
**Permission denied**, the files lost their "run" setting on the way (common after a USB
stick copy). Fix it and run it again:

```bash
chmod +x install.sh uninstall.sh
./install.sh
```

## Raspberry Pi

Use the **64-bit** Raspberry Pi OS. To check, run `dpkg --print-architecture`: it prints
`arm64` on 64-bit and `armhf` on 32-bit. Then:

```bash
sudo apt install python3-pyqt6 python3-pyserial python3-keyring
tar -xzf QtC-<version>-beta.tar.gz
cd QtC-<version>-beta
./install.sh
```

VARA doesn't run natively on a Pi. Packet (Direwolf or QtSoundModem) and Telnet work well.

## Upgrading

After downloading the newest version, install it the same way you did the first time.
Your mail, settings, and address book will be saved: they live in a separate data folder,
not in the program folder.

- **Windows:** extract the new zip and use its `QtC.exe`. You can delete the old `QtC`
  folder once the new one runs. Your data stays in `%APPDATA%\qtc\`.
- **Linux / Pi:** run the new `./install.sh`. Your data stays in `~/.local/share/qtc/`.

Appendix D lists exactly what is kept where, and how to back it up.

## Uninstalling

- **Windows:** close QtC and delete the `QtC` folder (and any desktop shortcut). To remove
  your mail and settings too, delete `%APPDATA%\qtc\`: type `%APPDATA%` in the File
  Explorer address bar to find it.
- **Linux / Pi:** run `./uninstall.sh` from the folder you installed from, and answer `y`.
  It removes QtC and its data folder, but first saves copies of your settings and mail to
  `~/qtc_config_backup.json` and `~/qtc_messages_backup.db`, and moves any files you
  downloaded from a BBS to `~/qtc_downloads_backup`. Delete those too if you don't want to
  keep them.

## Only one copy at a time

If QtC is already running and you start it again, a warning says so, and no second copy
opens. Click **OK** to close the warning. Two copies would fight over the radio and the
mail. Look for the open window, or check the taskbar.

![The "QtC is already running" warning](images/QtC_Running_Warning.png)
