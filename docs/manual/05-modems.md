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
Notepad (Windows) or a text editor (Linux). A `#` at the start of a line turns that line
off. The two examples below are based on TheModernHam's Direwolf guide (Appendix E),
with the lines QtC needs added. Use the HF one **or** the VHF one, not both.

**First, find your sound card and PTT port:**

- **Windows:** start `direwolf.exe` once and close it. It lists your audio devices with
  a number each; put the input (microphone) and output (speaker) numbers on the
  `ADEVICE` line, for example `ADEVICE 2 3`. Your interface's COM port is in **Device
  Manager → Ports (COM & LPT)**.
- **Linux:** run `arecord -l` and note the card and device numbers: card 1, device 0 is
  `ADEVICE plughw:1,0`. The PTT port is usually `/dev/ttyUSB0` (Appendix B shows a name
  that doesn't change). Your user needs to be in the `dialout` and `audio` groups.
- **PTT signal:** a Digirig uses `RTS`; some interfaces need `DTR` or `RTS DTR`.

**VHF/UHF FM, 1200 baud:**

```
ADEVICE   2 3              # Windows: input and output numbers
#ADEVICE  plughw:1,0       # Linux: use this one instead
ACHANNELS 1
CHANNEL   0
MYCALL    N0CALL           # your callsign
MODEM     1200
PTT       COM3 RTS         # Linux: PTT /dev/ttyUSB0 RTS
AGWPORT   8000             # QtC connects here

TXDELAY   25
TXTAIL    15
DWAIT     0
RETRY     5
FRACK     3
MAXFRAME  7
EMAXFRAME 14
PACLEN    128
MAXV22    0
FULLDUP   OFF
```

**HF, 300 baud:**

```
ADEVICE   2 3              # Windows: input and output numbers
#ADEVICE  plughw:1,0       # Linux: use this one instead
ACHANNELS 1
CHANNEL   0
MYCALL    N0CALL           # your callsign
MODEM     300 1600:1800 7@30 /4 D
PTT       COM3 RTS         # Linux: PTT /dev/ttyUSB0 RTS
AGWPORT   8000             # QtC connects here

TXDELAY   50
TXTAIL    30
DWAIT     0
PERSIST   60
SLOTTIME  20
RETRY     10
FRACK     5
MAXFRAME  1
EMAXFRAME 1
PACLEN    64
MAXV22    0
FULLDUP   OFF
```

What the lines mean, briefly:

- **`MODEM 300 1600:1800 7@30 /4 D`** is the usual HF packet modem, set up to be easy on
  older computers. TheModernHam's guide also gives `MODEM 300 1600:1800 6@30 /1 E`, which
  decodes slightly better but uses much more CPU.
- **`PTT`**: for packet, **Direwolf keys the radio**, not QtC. Leave QtC's
  **Settings → 🎙️ PTT** at **None**. VOX is too slow for connected packet; use a PTT
  line if your interface has one.
- **`MAXV22 0`** matters. Without it, Direwolf tries the newer AX.25 v2.2 first; most
  BBSes answer only v2.0, and after that fallback Direwolf can reset the link in the
  middle of a session. If that happens, QtC stops and tells you so.
- **`TXDELAY` / `TXTAIL`**: if the BBS doesn't seem to hear the start or end of your
  packets, raise both by about 10 (up to 50).
- **`PACLEN`, `MAXFRAME`, `FRACK`, `RETRY`**: smaller, fewer and more patient on HF,
  where the link is slow and noisy.
- Leave out any `PBEACON` or iGate lines from Direwolf's sample file: QtC doesn't need
  them.

**Audio levels:** set the computer's speaker (transmit) level so the radio's ALC barely
moves. Direwolf reports the receive level of each packet it hears; aim for about 50.
Some real lines from a BBS's Direwolf window (callsigns changed to N0CALL):

```
N0CALL audio level = 19(4/3)     __|||____    too low: turn the sender's audio up
N0CALL audio level = 61(13/13)   _||||||__    good
N0CALL audio level = 98(30/18)   _||||||__    on the high side: turn it down a little
```

The first number is the one to watch. Well under 30, or close to 100 and above, is
worth fixing. To check your own transmit level, ask someone running Direwolf (often the
sysop) what level they see from you.

Save the file, then start Direwolf: double-click `direwolf.exe` on Windows, or run
`direwolf -c direwolf.conf` on Linux. When it's ready, its
window says it is waiting for an **AGW client** on port **8000**.

**In QtC**, the BBS entry's **Transport** is **Direwolf**, **Host** `127.0.0.1`, **AGW
Port** **8000**, **Channel** **0** (Chapter 4).

**Test it:** with Direwolf running, click **⚡ Connect** in QtC. Direwolf's window shows
the connect request going out.

---

## 5.3 Packet with SoundModem or QtSoundModem

UZ7HO's **SoundModem** (Windows) and **QtSoundModem** (Linux and Windows, by G8BPQ) are
free packet modems with a window you set up by mouse.

**In SoundModem or QtSoundModem** (the two look much the same):

1. **Settings → Devices** opens the **Settings** window. Under **Sound Card**, pick your
   interface for **Output device** and **Input device**. Under **Server setup**, leave
   **AGWPE Server Port** at **8000** and tick its **Enabled**. Under **PTT Port**, set
   **Select PTT port** to your interface's COM port. Click **OK**.
2. **Modem A:** in the main window, the **A:** list picks the modem. Choose **AFSK AX.25
   1200bd** for VHF/UHF FM, or a 300 baud modem for HF.

**Tip:** on a slower computer, tick **Stop Waterfall on Minimize** in the same Settings
window. The waterfall then stops drawing while the window is minimized, which saves
processing power. `[CHECK: the same box in UZ7HO's SoundModem]`

![SoundModem's Settings window, set up for a Digirig on COM13](images/SoundModem_Settings_Digirig.png)

![SoundModem's main window, with modem A set to AFSK AX.25 1200bd](images/SoundModem_launched.png)

As with Direwolf, **the modem keys the radio**: leave QtC's **Settings → 🎙️ PTT** at
**None**.

**In QtC**, the BBS entry's **Transport** is **(Qt)SoundModem**, **Host** `127.0.0.1`,
**AGW Port** **8000**, **Channel** **0** (Modem A).

**QtSoundModem** (Linux shown):

![QtSoundModem's Settings window, set up for a SignaLink on HF. This one uses AGWPE port 8777, not 8000, and PTT None because the SignaLink keys by VOX.](images/QtSoundModem_Settings_HF_Signalink.png)

![QtSoundModem's main window, with modem A set to AFSK AX.25 300bd for HF. The title bar shows its AGW and KISS ports (8777 and 8105 here).](images/QtSoundModem_Launch.png)

![QtSoundModem's monitor while it hears packets on HF](images/QtSoundModem_Raw_Monitor.png)

**Use the same AGW port in QtC as in the modem.** The usual one is **8000**, but if you
change it (as in the QtSoundModem shots), put the same number in the BBS entry's **AGW
Port**. QtSoundModem shows its ports in its title bar.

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

![A Telnet login in the Terminal view: QtC types the username and password, the node puts it through to the BBS, and the BBS prompt comes back](images/Telnet_Login_Pi-BBS.png)

## Next

Radio users: Chapter 6, keying the radio. Telnet users: skip to Chapter 7.
