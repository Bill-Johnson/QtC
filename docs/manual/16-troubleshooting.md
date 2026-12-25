# 16. Troubleshooting

Something isn't working? This chapter starts with three quick checks that solve most
problems, then goes through the common ones by what you see.

## Three quick checks first

1. **Close QtC and start it again.** A QtC left running for days, or one that was
   stopped partway through something, can act strangely. A fresh start clears it.
2. **Is the modem program running?** VARA, Direwolf, SoundModem and the others are
   separate programs. QtC talks to them, but it can't start them for you.
3. **Read the status line and the Terminal view.** QtC usually says what went wrong in
   plain words. The **🔬 Debug View** (**F4**) has every detail (see the end of this
   chapter).

## Can't connect

| What you see | What to check |
|---|---|
| **… isn't answering on 127.0.0.1:8300** (or another address) | The modem program isn't running, or it's listening on a different port. Start it, or check the port in the BBS entry and in the modem (Chapter 5). |
| **Cannot reach … AGW port …** | The same for Direwolf or SoundModem: start it, and check it has its AGW port turned on (Chapter 5). |
| **… could not connect to N0BBS-1 — no answer** | The modem called and nobody answered. See **When the BBS doesn't answer** below. |
| **The modem rejected MYCALL …** | Your callsign in **Settings → My Station** isn't one the modem accepts. Check for typos. A registered VARA only works with the callsigns in its license. |
| **Connected, but the BBS sent nothing back.** | The link came up, but the station at the other end never sent its prompt. It may be a mailbox that's switched off. Tell its owner. |
| **Login failed — check callsign and BBS address.** | Check the BBS entry (Chapter 4). On Telnet, check the **Username** and password; on BPQ BBSes the username is case-sensitive. |
| **Login failed — The BBS didn't accept the username or password.** | Telnet only. Check both in the BBS entry, or in **My Station** if the entry's are blank. |
| Telnet: **Invalid Command** right after logging in | Harmless. QtC sends `bbs` in case the login lands at the node instead of the BBS. If it was already at the BBS, the BBS doesn't know that command. |

## When the BBS doesn't answer

Over the radio, "no answer" doesn't always mean something is wrong at your end. Go
through these:

- **The callsign and SSID.** Check the BBS entry against what the sysop gave you. Not
  every BBS uses `-1`, and some use no SSID at all (`N0BBS`, not `N0BBS-1`). The wrong
  SSID gets no answer, even when the BBS is right there.
- **Band conditions.** On HF, a path that works one day may not work the next. A weak
  or noisy path may connect on the second or third try, or not until conditions change.
- **The right band for the time of day.** Lower bands (80 m, 40 m) usually work better
  at night, higher ones (20 m) during the day. Many HF BBSes list which band to use at
  which hours. Ask the sysop.
- **The BBS is busy.** A BBS serves one station at a time on each frequency. If someone
  else is connected, on your frequency or on another band the BBS also listens on, it
  can't answer you until they finish. Wait a while and try again.
- **The BBS is scanning.** Many HF BBSes scan through a list of frequencies, stopping on
  each for a short time. Your call has to arrive while it's on your frequency, so it
  can take several tries, or a few minutes, before it hears you.
- **The frequency, and (VARA HF) the bandwidth,** match what the BBS uses.
- **Your radio is actually transmitting** (next section).
- **Is the BBS on the air?** If nothing works for a long time, ask the sysop.

## The radio doesn't transmit

The modem shows it's sending, but the radio stays on receive:

- **Test it.** **Settings → 🎙️ PTT → 🔴 Test PTT (1 second key)** keys the radio for one
  second without calling anyone (Chapter 6).
- **PTT port did not open.** QtC says **PTT port … did not open** when another program
  already has the port open. Only one program can use a COM port at a time: close
  VARA Terminal or any other program using it, then reconnect.
- **Right kind of PTT?** VARA HF needs QtC to key the radio. VARA FM, Direwolf and
  SoundModem key it themselves, so QtC's PTT stays at **None** for those. Both keying at
  once causes trouble (Chapter 6).
- **VOX:** the audio level going to the radio has to be high enough to trip VOX.

## The radio won't stop transmitting

Turn the radio off or pull its PTT cable first. Then:

- QtC releases its own PTT after **35 seconds** of continuous transmit, whatever kind of
  PTT you use, and notes it in the Debug view.
- If QtC says **PTT port … could not unkey the radio … Check the radio NOW**, the USB
  cable to your interface has dropped out, usually because of stray RF (next section).
- A modem that keys the radio itself (VARA FM, Direwolf, SoundModem) has its own
  controls; QtC can't unkey it.

## Stray RF: frozen modems, stuck PTT, USB dropouts

Strong RF getting into your shack's cables is one of the most common problems, with QtC
or any other digital program. It usually shows up only when you transmit, often on
one band more than others, and often at higher power. Signs:

- **A modem goes deaf or freezes.** Its waterfall stops, or it stops decoding, after you
  transmit.
- **PTT sticks on**, or won't key at all.
- **A USB device drops off.** Windows plays its "device disconnected" sound, the sound
  card vanishes from the modem's settings, or the serial port stops working.
- **Tuning can trigger it.** While a tuner is still searching, the antenna is badly
  matched, and even a low-power tune carrier can knock a USB device off.

**Fixes**, roughly in order of how often they help:

1. **Ferrite chokes** (snap-on cores) on every cable at the computer and the radio:
   USB, audio, the interface, the power leads, even the monitor cable. One missing
   choke can be enough to cause trouble.
2. **A good antenna match.** High SWR puts more RF on cable shields. Tune the antenna
   for the frequency you're using.
3. **Less power.** Digital modes rarely need full power.
4. **Grounding and bonding.** Connect the radio, the power supply and the computer to a
   common ground.
5. **Antenna placement.** Keep the antenna and its feed line away from the shack and the
   computer. A feed-line choke at the antenna helps.
6. **The power supply.** A noisy or overloaded supply makes everything worse.

### After a USB dropout: restart the modem program

When a USB sound card or interface drops out, even for a second, the modem program
loses it, **whichever modem you use**. Most modem programs don't reconnect to it by
themselves: they sit there deaf, or can't key the radio, until you restart them.

1. Disconnect in QtC.
2. Close the modem program and start it again. Check that it has your sound card
   selected again.
3. Connect again in QtC. QtC opens its own PTT port fresh on every connect.

**On Linux,** the device may come back with a new name (`/dev/ttyUSB0` becomes
`/dev/ttyUSB1`). Using the device's `by-id` name instead avoids that (Appendix B).

## Slow, or the link drops partway

- **Weak signal.** The status bar shows the link's speed and S/N during VARA and Data2G
  sessions (Chapter 8). A low S/N means slow transfers and dropped links.
- **The BBS's session limit.** A very long session (a big batch of bulletins, a large
  file) can run into the BBS's time limit and get cut off. Download less at a time
  (Chapter 12).
- **Mail-Call dropped the link?** It leaves a note in **🔔 Notifications** (Chapter 13).
- **Direwolf packet link resets partway through.** QtC stops and says the link was
  reset. Add `MAXV22 0` to `direwolf.conf` and restart Direwolf (Chapter 5.2). On VHF/UHF,
  check with the sysop which AX.25 version the BBS uses: most, including TNC mailboxes
  such as the Kantronics KPC-3, only speak v2.0, and `MAXV22 0` makes Direwolf use v2.0
  from the start.

## Mail or bulletins missing

- **A message you expected isn't in the Inbox.** Did you read it in the Terminal view?
  The BBS then counts it as read, and QtC won't download it (Chapter 14). On your first
  visit to a BBS, choosing **New messages only** skips mail you'd already read there.
- **No bulletins at all.** Check that you have a Home BBS, that **Check for new bulletins
  on connect** is ticked, and that some categories are ticked (Chapter 12). Bulletins
  only come from your Home BBS.
- **A category you want isn't in the list.** Click **🔄 Refresh now** in **Settings → 📋
  Bulletins** (Chapter 12).
- **Skipped a bulletin by mistake.** Use **Reset bulletin check state** (Chapter 12).

## QtC won't start: "already running"

Only one copy of QtC runs at a time. If you see **QtC is already running.**, it's
already open somewhere: look for its window, or its icon on the taskbar (Chapter 2).
After a crash or a power cut you don't need to do anything: QtC notices the old copy is
gone and starts normally.

## Using the Debug view

The **🔬 Debug View** (**F4**) shows everything: each line QtC sends and receives, what
the modem reports, and QtC's own notes, each with the time.

![Debug view during a Telnet connect: SYS is QtC's own notes, TX is sent, RX is received](images/16_Debug_View.png)

**[SYS]** is a note from QtC, **[TX]** is what QtC sent, and **[RX]** is what the BBS sent
back.

- **Save Log…** saves it to a text file.
- Passwords are hidden in the log, but it can show your callsign, the BBS's address and
  your messages. **Read it before you post it anywhere public.**
- **Clear** empties the view.

Your modem program usually has its own monitor too. Watching both side by side
shows whether a problem is on the radio side or the QtC side.

![SoundModem's monitor during a Terminal-view session](images/SoundModem_Raw_Monitor.png)

## Asking for help

**Help → Report a Problem** opens QtC's GitHub page for reporting problems. Say what
you were doing, what you expected and what happened, which modem you use, and attach
the saved log if you can. For anything on the BBS's side (your login, the BBS's
frequencies, a file you can't download), ask the sysop.

**Still stuck?** Appendix E, Resources, lists where to find help online: groups where sysops and
experienced BBS users answer questions, and links for each modem.

## Next

Chapter 17 is a reference to every setting.
