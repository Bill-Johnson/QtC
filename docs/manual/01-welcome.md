# 1. Welcome to QtC

QtC reads and sends packet BBS mail. It connects to a BBS over the radio, or over the
internet with Telnet, brings down your personal mail and the bulletins you follow, sends
anything you've written, and hangs up. You read and write offline, in a window that works
like an ordinary email program.

QtC is free and open source (GPL-3). It runs on Windows 11, Linux and the Raspberry Pi.

## What is a packet BBS?

A BBS (bulletin board system) is a computer run by a ham, the **sysop**, that stores
messages. You connect to it by radio, leave mail for other hams, collect mail left for you,
and read public **bulletins**: news, weather, ARES/RACES updates, technical notes and more.
Most BBSes on the air today run **BPQ** (LinBPQ on Linux and the Pi, BPQ32 on Windows).

BBSes pass mail to each other, a process called **forwarding**. So a message you leave on
your local BBS can reach a ham whose own BBS is in another state. That is what the long
addresses like `KC9MTP.#NWIN.IN.USA.NOAM` are for: they tell the BBSes where to send it.
Chapter 3 explains them.

### How is that different from Winlink?

Both move mail over radio, but they are different systems:

| | Packet BBS | Winlink |
|---|---|---|
| Built from | BBSes run by local hams, forwarding to each other | Gateway stations linked to central internet servers |
| Addresses | Callsigns and BBS routes (`CALL@BBS`) | Callsigns, plus internet email addresses |
| Bulletins | Yes: public categories anyone can read | Mainly person-to-person; bulletins by request from a catalog |
| Needs the internet | No: BBSes can forward entirely by radio | Normally, though radio-only modes exist |
| Program | A BBS client such as QtC, or a plain terminal | Winlink Express, Pat and others |

Many hams use both. QtC is for the packet BBS side.

## What you need

- **A BBS you can reach.** Ask your local club, your ARES/RACES group, or a nearby sysop.
  The sysop can tell you the BBS's callsign, frequency and modes.
- **For radio:**
  - a radio;
  - a sound card interface between the radio and the computer (Digirig, SignaLink,
    RigBlaster or similar);
  - a **modem program**: VARA HF, VARA FM, Direwolf or SoundModem. The modem turns data
    into audio and back. QtC talks to the modem; the modem talks to the radio.
- **For Telnet (internet):** just the BBS's internet address, port, and a login from the
  sysop. No radio or modem.

QtC never transmits on its own. It keys the radio only when you ask it to: **⚡ Connect**,
**🔄 Send / Receive**, **🔄 Refresh now** (bulletin categories), **🔴 Test PTT**, or the
scheduled checks you can turn on (Mail-Call, Chapter 13).

## How to use this manual

Read **Part 1** (Chapters 2–7) in order. It takes you from installing QtC to your first
connect.

- **Telnet only?** In Chapter 5, read only the Telnet section, and skip Chapter 6
  (PTT).
- **Already know BPQ?** Chapters 8–11 cover the everyday mail screens. Chapter 17 lists
  every setting.
- **Stuck?** Chapter 16, Troubleshooting.

On-screen names are in **bold**, exactly as QtC shows them, including the emoji.
Things you type are in `code` style.
