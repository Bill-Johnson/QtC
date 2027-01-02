# 1. Welcome to QtC

QtC is a mail program for packet radio. It connects to a BBS over your radio, or over the
internet, picks up your mail, sends what you've written, and hangs up. You read and write
your messages offline, in a window that works like an ordinary email program.

**Never used a BBS before? This manual is written for you.** You don't need to know any BBS
commands. QtC types them for you.

QtC is free and open source (GPL-3). It runs on Windows 11, Linux and the Raspberry Pi.

## What is a BBS?

A BBS (bulletin board system) is a computer that a ham keeps on the air to hold messages.
Think of it as a post office with a notice board:

- **Personal mail** is addressed to one ham. It waits at the BBS until they pick it up.
- **Bulletins** are for everyone: news, weather, ARES/RACES updates, technical notes and
  more. You choose the categories you want.

The ham who runs the BBS is the **sysop** (system operator).

BBSes also pass mail to each other, which is called **forwarding**. You leave a message on
your local BBS, and it can reach a ham whose BBS is in another state. It may take a few
hours or longer, because it travels from one BBS to the next.

## What a first connect is like

1. You pick a BBS in QtC and click **⚡ Connect**.
2. Your radio calls the BBS. The status line at the bottom of the window shows what's
   happening.
3. The BBS answers and asks who you are. QtC gives your name and the other details you
   filled in beforehand.
4. QtC asks which of your messages to download. If nobody has written to you yet, there
   may be none.
5. QtC sends anything you've written, and hangs up.

Chapter 7 goes through this step by step.

## What's normal

New users often think something is broken when it isn't:

- **It's slower than the internet.** A short message can take from a few seconds to a few
  minutes over the radio, depending on the modem and the signal.
- **There are quiet spells.** The two stations take turns, so your radio switches between
  transmit and receive, with pauses in between.
- **Sometimes the BBS doesn't answer.** It may be busy with another station, listening on
  another frequency, or out of range at that time of day. Try again later.
- **Your mailbox starts out empty.** Write to the sysop to say hello. It's a good first
  message, and a good test.

## What you need

**1. An amateur radio license**, to transmit.

**2. A BBS you can reach.** Ask your club or a nearby sysop, or search online
(Appendix E). Appendix F has a few that are happy to help first-time users.

**3. A way to connect.** Pick one to start with:

| | By radio | By internet (Telnet) |
|---|---|---|
| **You need** | A radio, a sound card interface (Digirig, SignaLink or similar) and a modem program | An internet connection |
| **From the sysop** | Callsign, frequency and mode | Internet address, port, username and password |
| **Setup** | More steps: modem, audio levels, and keying the radio | The easiest start |

The **modem program** turns your messages into sound for the radio, and back again. QtC
talks to the modem, and the modem talks to the radio. Chapter 5 helps you choose one.

**Not sure? If your BBS offers Telnet, start there.** You can learn QtC first and add the
radio later.

## What to ask the sysop

Copy this list and fill it in. You'll use the answers in Chapter 4.

- What is the BBS's callsign, including the number after the dash (such as `N0BBS-1`)?
- Which modems or modes can I use (VARA, Data2G, Mercury, VardeFM, packet, or something else)?
- What frequency is each one on, and at what times?
- For an HF or FM modem, which bandwidth? For packet, which speed (such as 1200 baud)?
- Is there Telnet access? If so, what are the address, port and login?
- Do I need to be set up on the BBS before I connect?

## When does QtC transmit?

Only when you ask it to: **⚡ Connect**, **🔄 Send / Receive**, **🔄 Refresh now** (bulletin
categories), **🔴 Test PTT**, or the scheduled checks you can turn on yourself (Mail-Call,
Chapter 13). You can stop at any time with **✖ Disconnect**.

## How to use this manual

**Part 1 (Chapters 2–7)** takes you from installing QtC to your first connect. Read it in
order.

- **Telnet only?** In Chapter 5, read only the Telnet section, and skip Chapter 6 (PTT).
- **Used a BBS before?** Skim Part 1, then go to Chapters 8–11 for the everyday mail
  screens.
- **Stuck?** Chapter 16 is Troubleshooting.
- **A word you don't know?** Appendix A explains the terms.

Names you see on the screen are in **bold**, exactly as QtC shows them, including the emoji.
Things you type are in `code` style.
