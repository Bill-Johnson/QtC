# 5. Set up your modem

QtC doesn't make the radio sounds itself. A separate **modem program** does that, and
QtC talks to it over a network port on your computer. So for RF connections by radio,
there are three pieces, in this order:

```
QtC  ⇄  modem program  ⇄  sound card interface  ⇄  radio
```

Read only the section for your modem. **Telnet users** need no modem: go to 5.4.

Two rules for every modem:

- **Start the modem before you click ⚡ Connect.** QtC can't start it for you.
- **Use your own callsign in the modem**, the same as in **Settings → 👤 My Station**.

Setting audio levels is the modem's job, not QtC's. Each modem's own guide covers it;
the short version is in Chapter 16.

**Modem on a different PC?** Any of these modems can run on another computer on your
network. See Appendix B.1.

---

## 5.1 VARA HF and VARA FM

VARA is a Windows program by EA5HVK: <https://rosmodem.wordpress.com/>. VARA HF and
VARA FM are separate downloads. Both run unregistered, but more slowly; a license key
unlocks full speed.

![VARA HF's main window, idle](images/VaraHF_4.9.3.png)

![VARA FM's main window, idle](images/VaraFM_4.4.3.png)

**In VARA:**

1. **Settings → VARA Setup**: enter your **Callsign** (and **Registration Key**, if you
   have one). Leave the **TCP Ports** at **8300** (Command) and **8301** (Data). In VARA
   FM, this is also where you pick **FM System**: **NARROW** or **WIDE**.

   ![VARA HF's VARA Setup window](images/VaraHF_Settings.png)

   ![VARA FM's VARA Setup window](images/VaraFM_Settings.png)
2. **Settings → SoundCard**: pick your interface's sound card for **Device Input** and
   **Device Output**, for example **USB PnP Sound Device** for a Digirig. Set the
   **Drive level** here too, using **Tune**.

   ![VARA HF's SoundCard window](images/VaraHF_Soundcard.png)

   ![VARA FM's SoundCard window](images/VaraFM_Soundcard.png)
3. **PTT**: VARA HF has no PTT setting; QtC keys the radio for it. VARA FM has its own
   (**Settings → PTT**). Chapter 6 explains which program keys the radio, so that only
   one of them does.

**In QtC**, the BBS entry's **Host** is `127.0.0.1` and **Command port** is **8300**
(Chapter 4).

**VARA FM:** use the **FM System** (Narrow or Wide) the BBS uses.

**Test it:** start VARA, then in QtC pick the BBS and click **⚡ Connect** (Chapter 7).
VARA's window should show it calling the BBS.

---

## 5.2 Packet with Direwolf

Direwolf is a free packet modem by WB2OSZ: <https://github.com/wb2osz/direwolf>. It
handles 1200 baud (VHF/UHF FM) and 300 baud (HF) packet. On Windows, download the zip
from its Releases page and extract it; on Linux, install it from your package manager.

Direwolf reads its settings from a text file, `direwolf.conf`, in its folder. Open it in
Notepad and make sure these lines are there (a `#` at the start of a line turns it off):

```
ADEVICE  USB                 # part of your sound card's name; see Direwolf's guide
CHANNEL  0
MYCALL   N0CALL              # your callsign
MODEM    1200                # 1200 for VHF/UHF FM, 300 for HF
PTT      COM3 RTS            # your interface's COM port; Digirig = RTS
AGWPORT  8000
MAXV22   0
```

`[CHECK: ADEVICE example on Windows — Direwolf lists device numbers at startup]`

- **`PTT`**: for packet, **Direwolf keys the radio**, not QtC. Leave QtC's
  **Settings → 🎙️ PTT** at **None**.

  `[SHOT: direwolf.conf with the PTT line]`
- **`MAXV22 0`** matters. Without it, Direwolf tries the newer AX.25 v2.2 first; most
  HF BBSes answer only v2.0, and after that fallback Direwolf can reset the link in the
  middle of a session. If that happens, QtC stops and tells you so.

Save the file, then start Direwolf (double-click `direwolf.exe`). When it's ready, its
window says it is waiting for an **AGW client** on port **8000**.

**In QtC**, the BBS entry's **Transport** is **Direwolf**, **Host** `127.0.0.1`, **AGW
Port** **8000**, **Channel** **0** (Chapter 4).

**Test it:** with Direwolf running, click **⚡ Connect** in QtC. Direwolf's window shows
the connect request going out.

---

## 5.3 Packet with SoundModem or QtSoundModem

UZ7HO's **SoundModem** (Windows) and **QtSoundModem** (Linux and Windows, by G8BPQ) are
free packet modems with a window you set up by mouse.

**In SoundModem** `[CHECK: menu names against SoundModem / QtSoundModem]`:

1. **Settings → Devices**: pick your sound card for input and output. Set the **PTT
   port** to your interface's COM port (Digirig: RTS). Tick **AGWPE Server Port**
   **Enabled** and leave it at **8000**.
2. **Settings → Modems**: for **Modem A**, choose **1200 bd** for VHF/UHF FM, or **300
   bd** for HF.

As with Direwolf, **the modem keys the radio**: leave QtC's **Settings → 🎙️ PTT** at
**None**.

**In QtC**, the BBS entry's **Transport** is **(Qt)SoundModem**, **Host** `127.0.0.1`,
**AGW Port** **8000**, **Channel** **0** (Modem A).

`[SHOT: SoundModem and QtSoundModem settings]`

---

## 5.4 Telnet

Telnet reaches the BBS over the internet. There's no modem, no radio and no PTT, which
makes it the easiest way to try QtC and learn your way around a BBS.

You need three things from the sysop: the **host** (internet address), the **port**, and
a **username and password**. Put them in the BBS entry (Chapter 4).

What happens when you connect:

1. QtC logs in with your username and password.
2. Many BPQ systems put you at the **node** first: the switchboard in front of the BBS.
   QtC types `bbs` for you to step into the BBS.
3. On some systems the port goes straight into the BBS. Then the BBS answers that `bbs`
   with **Invalid Command**. That's harmless and expected: the sysop decides where Telnet
   logins land.

**Test it:** pick the Telnet BBS and click **⚡ Connect**.

`[SHOT: a working Telnet connect, as an example]`

## Next

Radio users: Chapter 6, keying the radio. Telnet users: skip to Chapter 7.
