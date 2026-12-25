# Appendix C. Emerging modems

**Data2G**, **Mercury** and **VardeFM** are newer, free, open-source modems. QtC works with
all three, and you set them up much like VARA. More stations are using them all the time.
They're also still changing, sometimes from one month to the next, so expect an update now
and then.

If you're new to BBSes, start with whichever modem your BBS's sysop recommends, and come
back here when a BBS you use offers one of these.

| Modem | For | Radio | Where to get it |
|---|---|---|---|
| **Data2G** | HF | SSB (USB) | <https://github.com/arodland/Data2G/releases> |
| **Mercury** | HF | SSB (USB) | <https://github.com/Rhizomatica/mercury/releases> |
| **VardeFM** | VHF/UHF | FM | <https://github.com/notepid/vardeFM/releases> |

QtC has passed full mail sessions on the air with each of them.

## C.1 Both ends must match

This is the most common reason these modems don't connect:

- **The same modem.** Data2G only talks to Data2G, Mercury to Mercury, and VardeFM to
  VardeFM. None of them can talk to VARA.
- **A version that works with the BBS's version.** A new release can change the signal on
  the air, so that it no longer works with the one before. The call may go unanswered, or
  it may connect and then pass no data.

So **ask the sysop which modem and which version the BBS runs**, and use the same one.
Before you update, read the modem's release notes and check with the sysop. Newest isn't
always right here: the right version is the one the BBS has.

## C.2 Set up the BBS entry in QtC

1. Open **Settings → 📡 BBS List** and click **➕ Add**.
2. Fill in **Name:** and **Callsign:** as for any BBS (Chapter 4).
3. **Transport:** pick **Data2G**, **Mercury** or **VardeFM**.
4. **Bandwidth:** **500** or **2300** for Data2G and Mercury. Use what the sysop tells you.
   For VardeFM the box is gray, because VardeFM sets its own width (C.5).
5. **Host:** `127.0.0.1` when the modem runs on this computer.
6. **Command port:** **8300**, unless you changed it in the modem (C.6).
7. Click **OK**, then **OK** again to save Settings.

![The Transport list, with Mercury, Data2G and VardeFM](images/C.2_Modems_Dropdown.png)

![A BBS entry set up for Data2G](images/C.2_Data2G_Selected.png)

**Who keys the radio?** Usually the modem does. Set PTT in the modem and leave QtC's
**Settings → 🎙️ PTT** at **None (VOX / disabled)**. QtC can key the radio instead, the same
way it does for VARA HF (Chapter 6), but then turn PTT off in the modem. Use one or the
other, never both.

**Every time:** turn on the radio, start the modem, then click **⚡ Connect** in QtC.

## C.3 Data2G

**Install it.** On Windows, download the **setup** file, or the **portable** zip if you'd
rather not install anything. On Linux, download the **AppImage** and make it executable.
Start the program with the window, **Data2G-GUI**.

**Version 1 is on its way.** Data2G's official version 1 is expected around New Year 2027. Until
then, the downloads are beta versions. When it comes out, ask your BBS's sysop before you
update, so both ends still match (C.1).

**Set it up.** Click **Settings…** in Data2G's window:

1. On the **Station** tab, enter your callsign.
2. On the **Radio** tab, choose your interface's sound card as **Input** and
   **Output**.
3. Still on the **Radio** tab, tell it how to key the radio (table below).
4. Click **Test PTT (0.5 s)**. The radio should key for half a second.
5. Click **OK**.

![Data2G's Station tab, with the callsign filled in](images/Data2G_Station.png)

| Your setup | **Radio** (under **Rig control**) | **Keyed by** |
|---|---|---|
| Radio controlled over CAT | your radio's model | **CAT** |
| Digirig or similar, no CAT | **None (no CAT)** | **RTS**, with its **Port** |
| SignaLink, or VOX | **None (no CAT)** | **None (VOX)** |

![Data2G's Radio tab, set up for a Digirig (RTS)](images/Data2G_Rig_Audio_PTT.png)

This is on Linux. On Windows, **Port** is a COM port, such as `COM5`.

![Data2G's main window during a session, transmitting](images/Data2G_Main_Window.png)

The bottom line shows your callsign and the command port Data2G is using (8310 here).

**Good to know:**

- **Turn the radio on before you start Data2G.** Data2G connects to the radio when it
  starts. If the radio was off, calls can look normal in QtC while nothing is transmitted.
  Restart Data2G to fix it.
- **Older versions look different.** These pictures are from version 1 Beta 4. In older
  ones the **Radio** tab is called **Rig**, and the ports are on the **Station** tab. Some also
  have a **Rig** switch, which must be **on** for any PTT except VOX.
- **An unanswered call** ends by itself after about a minute.
- **Speed and S/N** show in QtC's status bar during a session.

Data2G's own User's Guide, linked from its GitHub page, covers audio levels and
everything else.

## C.4 Mercury

**Which screen will you see?** Mercury looks different depending on how you run it. The
settings do the same job on both:

| | **Mercury app** | **Mercury web page** |
|---|---|---|
| Used on | Windows (also on Linux, if you install that version) | Linux and Raspberry Pi |
| Where you see it | its own window | your web browser |
| Where the settings are | the **Settings** menu | **Radio Controls**, on the right |

### Windows: the Mercury app

**Install it.** Download and run the **Setup** file, then start Mercury from the Start menu.

![Windows: the Mercury app](images/Mercury_Win_Main.png)

**Set it up** from the **Settings** menu:

![Windows: Mercury's Settings menu](images/Mercury_Win_Menu.png)

1. **Settings → Soundcards**: choose your interface's sound card as **Capture Device** and
   **Playback Device**. Click **Apply**, then **Close**.

   ![Windows: Soundcards](images/Mercury_Win_Soundcards.png)

2. **Settings → Radio Config**: fill in the **PTT Configuration** window (see **PTT for your
   setup** below). Click **Apply**, then **Close**.

   ![Windows: PTT Configuration, set up for CAT with a Xiegu X6100](images/Mercury_Win_PTT.png)

### Linux: the Mercury web page

**Install it.** On Debian 13 and 64-bit Raspberry Pi OS (Trixie) there are two ready-made
packages: **mercury** gives you the web page, and **mercury-ui** gives you the same app as on
Windows. On other Linux systems you build it yourself. Mercury's GitHub page has the steps.

**Start it** in a terminal, and leave the terminal open while you use QtC:

```
mercury -G
```

The **-G** turns on the web page. If you built Mercury yourself, go to its folder and type
`./mercury -G`.

**Open the page** in a web browser on the same computer:
<http://localhost:10000/mercury.html>

![Linux: the Mercury web page](images/Mercury_Web_Main.png)

**Set it up** under **Radio Controls**, on the right:

1. Choose your interface's sound card as **Capture Device** and **Playback Device**, then
   click the **Apply** below them. In the list, skip the names that start with
   **Monitor of**. The two outlined here are a SignaLink (**PCM2906C**) and a Digirig
   (**CM108**). The other pictures show a BBS with a special sound setup, so your names will
   be different.

   ![Linux: choosing the sound card on the web page](images/Mercury_Web_Soundcards.png)

2. Choose the **PTT Method** (see **PTT for your setup** below), then click the **Apply**
   below it.

   ![Linux: choosing the PTT Method on the web page](images/Mercury_Web_PTT.png)

The **Host** and **Port** at the bottom are for the web page only. They aren't the port QtC
uses.

### PTT for your setup

The choices have the same names in the app and on the web page:

| Your setup | **PTT Method** | Also fill in |
|---|---|---|
| Digirig or similar, no CAT | **Serial (RTS/DTR)** | **Device Path**: your port, and **PTT Line**: **RTS** |
| Radio controlled over CAT | **Hamlib** | **Device Path**: your port, **Hamlib Model**: your radio, and **Hamlib Baud Rate**: the same as in the radio |
| SignaLink, or VOX | **None** | nothing |

Your port is a COM port on Windows, such as `COM5`, and something like `/dev/ttyUSB0` on Linux.

Mercury starts out with PTT set to **None**. If the radio never keys, look there first.

### Transmit level

The app has a **TX gain** slider at the top of its window. On the web page it's
**TX Audio Level**. Set it so the radio's ALC barely moves, as you would for any digital mode.

![Linux: the TX Audio Level slider on the web page](images/Mercury_Web_Level.png)

### Is QtC talking to Mercury?

With QtC open and your Mercury BBS picked in its toolbar, look for **Client TCP Connected:
On** in the app, or **TCP Connected: On** on the web page. It means QtC has found Mercury.

**Good to know:**

- **Mercury can be slow to get going.** On a weak path it starts with very slow, sturdy
  signals, and one transmission can last up to 30 seconds. That's normal. It speeds up when
  the path allows.
- **Give it time.** Calling can take up to 5 minutes, and hanging up can take a while too.
  QtC waits for Mercury to finish.

## C.5 VardeFM

VardeFM is for FM radios, like VARA FM. It has no window of its own: you start it by typing
a command and leave that command window open while you use QtC. `[CHECK: still no window at v1]`

**Install it.** Download the archive for your computer and unzip it, for example to
`C:\VardeFM`. On Windows, open PowerShell or Command Prompt in that folder. On Linux, open a terminal there and
type `./vardefm` wherever the examples show `.\vardefm.exe`.

The first time you run it, Windows may warn about an unknown publisher. If you downloaded it
from the VardeFM page above, click **More info**, then **Run anyway**.

1. **Find your sound card and port:**

   ```
   .\vardefm.exe devices
   ```

2. **Test PTT.** This keys the radio for 2 seconds. Use your own port in place of `COM5`:

   ```
   .\vardefm.exe ptt-test --ptt rts:COM5
   ```

3. **Start the modem.** For `"USB"`, put any part of your sound card's name that no other
   sound card shares:

   ```
   .\vardefm.exe modem --audio-in "USB" --audio-out "USB" --ptt rts:COM5
   ```

| Your interface | `--ptt` |
|---|---|
| Digirig and other serial interfaces | `rts:COM5` (Linux: `rts:/dev/ttyUSB0`) |
| CM108 interfaces, AIOC | `cm108` |
| SignaLink, or VOX | `none` |

![Windows: the three steps, with VardeFM running and calling a BBS](images/C.5_VardeFM_Windows.png)

Here the port is **COM13**. The lines at the bottom are a call from QtC. VardeFM prints a line
each time it transmits or receives. Five **ConnectReq** lines and nothing after them mean the
BBS didn't answer.

**Good to know:**

- **Narrow or wide.** VardeFM starts in **narrow**, which works through any FM radio's
  microphone and speaker connections. **Wide** (`--mode wide`) needs a radio with a 9600 data
  port. Both stations must use the same one.
- **If the BBS misses the start of your transmissions**, add `--txdelay 0.3`. Some radios,
  handhelds especially, are slow to switch to transmit.

The `README.md` in the download is the full guide, including how to set audio levels.

## C.6 More than one modem

All of these modems use port **8300**, the same as VARA, so two of them can't run at once on
one computer until you change that. Either close one before you start the other, or give
each its own command port:

| Modem | Example port | Where to change it |
|---|---|---|
| VARA | 8300 | leave as it is |
| Data2G | 8310 | settings, **Computer** tab, **VARA command port** |
| Mercury app (Windows) | 8320 | **Settings → TCP Ports**, **ARQ base port**, click **Save**, then restart Mercury |
| Mercury web page (Linux) | 8320 | not on the web page: start it with `mercury -G -p 8320` |
| VardeFM | 8330 | add `--port 8330` when you start it |

![Data2G's Computer tab, with its command port changed](images/Data2G_Computer_Ports.png)

Here Data2G uses **8316**, so another modem can keep 8300. The numbers in the table are only
examples: any free port will do.

![Windows: the Mercury app's TCP Ports window](images/Mercury_Win_Ports.png)

Put the same number in that BBS entry's **Command port:**. The data port is always the next
number up, and QtC works it out for you.

Data2G and Mercury also share a second port, **8100**, that QtC doesn't use. To run both at
once, change it in one of them: **KISS port** in Data2G, or **Broadcast port** in the
Mercury app (on Linux, add `-b 8130` when you start it).

If a BBS offers more than one modem, make one BBS entry for each. Picking the entry then
picks the modem.

**Modem on another computer?** Appendix B.1 applies here too. Data2G and VardeFM also have to
be told to accept other computers: set **Listen address** to `0.0.0.0` in Data2G, or add
`--host 0.0.0.0` when you start VardeFM. These ports have no password, and anyone who can
reach them can transmit with your station, so only do this on a network you trust.

## C.7 If it doesn't work

| What you see | What to check |
|---|---|
| **… isn't answering on 127.0.0.1:8300** | The modem isn't running, or its port doesn't match the BBS entry's **Command port:**. |
| The radio doesn't key | PTT in the modem. Try the modem's own PTT test. For Data2G, also restart it with the radio already on. |
| The BBS never answers | Same modem? Matching version? Then the usual causes in Chapter 16. |
| It connects, but no mail or prompt arrives | Often mismatched versions (C.1). Otherwise a weak path, or audio levels set too high. |

**Tell the right people.** If the modem itself misbehaves, report it on that modem's GitHub
page. If QtC does, use **Help → Report a Problem**. Either way, say which modem and version
you have. Reports from real stations are how these modems get better.
