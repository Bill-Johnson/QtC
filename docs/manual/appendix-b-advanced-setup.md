# Appendix B. Advanced setup

None of this is needed to get on the air. Come back to it when you need one of these
things.

## B.1 The modem on another computer

Many hams run their modem on a separate PC in the shack. QtC can use any of its modems
(VARA, Direwolf, SoundModem and the rest) on any computer on your home network.

1. Find that PC's network address. On it, open **Settings → Network & internet**. Click
   **Ethernet**, or **Wi-Fi** and then the network you're connected to. Look for **IPv4
   address**, for example `192.168.1.50`.
2. In QtC, edit the BBS entry (**Settings → 📡 BBS List → ✏ Edit**) and put that address
   in **Host** instead of `127.0.0.1`. Leave the port as it is.
3. On the modem's PC, make sure Windows treats your home network as **Private**, not
   **Public**. On the same page, under **Network profile type**, pick **Private
   network**. SoundModem's firewall rule (and often other modems') blocks Public
   networks, and QtC then can't reach the modem.
4. If Windows Firewall asks about the modem program, click **Allow access**.

flrig and rigctld (B.4) can run on another computer the same way: put its address in the
PTT tab's **Host**.

## B.2 Telnet passwords in the system keyring

QtC normally keeps Telnet passwords in its own settings file, which only your account can
read. To keep them in the operating system's password store instead (the Windows
Credential Manager, or the keyring on Linux), tick **Store Telnet passwords in the system
keyring** in **Settings → ⚙️ App**.

Either way, Telnet sends the password unencrypted over the internet, so use one you
don't use anywhere else.

## B.3 Tuning the page limit (OP)

A busy BBS can send a long list in one go. On a slow radio link that ties up the channel
for minutes. The **page limit** makes the BBS stop every so many lines and wait; QtC then
decides whether to carry on.

Each BBS entry has its own **Page limit (OP)** (**Settings → 📡 BBS List → ✏ Edit**):

- **About 20** is right for slow links: HF, and 300 or 1200 baud packet. New entries
  start at 20.
- **Higher, or `off`**, suits fast links such as VARA FM.
- **Telnet** entries never page; QtC sets that for you.

QtC tells the BBS the page limit on your first connect, and again every 30 days or after
you change it. The starting value for new entries is **Settings → ⚙️ App → Default page
limit (OP)**.

## B.4 CAT PTT: flrig and rigctld

Many newer radios with a built-in USB sound card (IC-705, X6100 and others) are keyed by a
command over CAT. QtC doesn't open the CAT port itself. It asks **flrig** or Hamlib's
**rigctld** to key the radio, so your logger or other programs can keep sharing the
radio.

### Through flrig

1. Start **flrig** with the radio connected, and set flrig to key the radio over **CAT**
   (its PTT setting).
2. In QtC, **Settings → 🎙️ PTT**: **PTT Mode:** **CAT via flrig**. **Host:**
   `127.0.0.1`, **Port:** **12345** (flrig's default).
3. **🔴 Test PTT**. The radio keys for one second, and flrig's PTT button lights.

### Through Hamlib rigctld

1. Start rigctld for your radio, e.g. `rigctld -m <model> -r COM8 -s 115200`.
   `rigctl -l` lists the model numbers.
2. In QtC, **Settings → 🎙️ PTT**: **PTT Mode:** **CAT via Hamlib rigctld**. **Host:**
   `127.0.0.1`, **Port:** **4532**.
3. **🔴 Test PTT**.

Keying over CAT takes a moment longer than a COM port line (about 0.2 s through flrig).
VARA handles that fine. This is for VARA HF, which has no PTT setting of its own. For
VARA FM, use VARA FM's own PTT setting instead (Chapter 6).

## B.5 Saving a BBS from the toolbar

You can type a BBS's details straight into the toolbar (**Call:**, and for Telnet **IP:**
and **Port:**) and click **💾** to save them as a new BBS List entry.

## B.6 Linux: giving VARA a COM port under Wine or CrossOver

On Linux, VARA runs under Wine or CrossOver. Its PTT setting (**VARA FM → Settings → PTT**,
and VARA Terminal's) only lets you pick a **COM** port from a list, but Linux names your
interface something like `/dev/ttyUSB0`. You have to tell Wine which COM port is which
device.

You only need this if VARA FM or VARA Terminal keys the radio. With **VARA HF**, or with
VARA FM set to **VOX** and QtC keying the radio (Chapter 6), QtC opens the Linux port
directly and Wine never needs to see it.

1. **Find the interface's permanent name.** Run `ls -l /dev/serial/by-id/` with it plugged
   in. Use that long name, not `/dev/ttyUSB0`: the number can change when you plug things in
   a different order.
2. **Check you're allowed to use it.** Run `groups`. It should list `dialout` (Fedora,
   Debian, Ubuntu) or `uucp` (Arch). If not, run `sudo usermod -aG dialout $USER`, then
   log out and back in.
3. **Pick a COM number** of 16 or less that nothing else uses, for example **COM5**. VARA's
   list doesn't go higher than 16.
4. **Make a file** called `varaport.reg` with your device's name in it. Don't call it
   `com5.reg`: Windows keeps names like COM5 for ports, so Wine can't open a file with that
   name.

   ```
   REGEDIT4

   [HKEY_LOCAL_MACHINE\Software\Wine\Ports]
   "COM5"="/dev/serial/by-id/usb-Silicon_Labs_CP2102N_USB_to_UART_Bridge_Controller_xxxx-if00-port0"
   ```

5. **Load it into Wine:**
   - **Wine:** in the folder with the file, run `wine regedit /S varaport.reg`. It prints
     nothing if it worked.
   - **CrossOver:** copy `varaport.reg` into the bottle's `drive_c` folder, then run
     `/opt/cxoffice/bin/wine --bottle <your bottle> regedit /S 'C:\varaport.reg'`.
     (CrossOver's `wine reg add` command refuses Linux paths, so use the file.)
6. **Restart Wine.** Close every Windows program in that Wine prefix or bottle (for
   Wine, `wineserver -k` makes sure). Wine only reads the port list when it starts.
7. In **VARA FM → Settings → PTT**, choose **COM**, **COM5**, and the pin your interface
   uses (**RTS** for a Digirig). Then use VARA FM's own test, or just connect.

