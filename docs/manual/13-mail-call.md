# 13. Mail-Call !!!

Mail-Call !!! connects to your Home BBS for you at set times of day. It gets your mail,
brings down new bulletins in your ticked categories, sends anything in your Outbox and
hangs up, all without you at the keyboard.

It's off until you turn it on. Read this whole chapter before you do, especially
**You're still the control operator** below.

## Before you start

Mail-Call needs four things:

1. **A Home BBS** on the **My Station** tab (Chapter 3). Mail-Call only ever calls your
   Home BBS.
2. **A BBS List entry for it** (Chapter 4). The entry's callsign must match your Home
   BBS, with or without an SSID (`N0BBS` or `N0BBS-1`).
3. **One connect by hand first.** Connect to your Home BBS once with the toolbar's
   **⚡ Connect** from **📬 Mail View**, and check that everything looks right. That first
   connect tells QtC where your mail and bulletins stand, so the first unattended run
   doesn't download a whole backlog and tie up the frequency.
4. **For Telnet: a saved login** (Chapter 4). With nobody there to type it, Mail-Call
   skips a Telnet BBS that has no saved login.

Without the first three, Mail-Call can't be turned on, and the tab tells you what's
missing. For example: **Set a Home BBS in the My Station tab to enable Mail-Call !!!.**
Without the fourth, it can be turned on, but each Telnet run is skipped.

## Turning it on

Open **File → Settings…** and click the **📬 Mail-Call !!!** tab.

[SHOT: Mail-Call !!! tab, enabled, Twice daily selected]

1. Tick **Enable scheduled Home BBS connections**.
2. Check **Home BBS:**. It shows the Home BBS from My Station.
3. Pick the **Connection:**, meaning which BBS List entry Mail-Call uses. If you reach
   your Home BBS more than one way (say over the radio and over Telnet), all of them are
   listed here.
4. Pick the **Time zone:**, **Local** or **UTC**. The times below are in that zone.
5. Pick a **Schedule** (next section).
6. Click **OK**.

**Over the radio, you'll be asked to accept responsibility first.** The first time you
turn Mail-Call on with a radio connection, QtC shows **QtC — Mail-Call !!!
Responsibility (RF)**. Read it, tick **I understand and accept these
responsibilities.** and click **Enable Mail-Call !!!**. Telnet doesn't send anything
over the air, so it doesn't ask.

**Is the modem running?** When you click **OK** with Mail-Call on, QtC checks that the
modem program for that BBS is answering. It doesn't transmit to check. If it isn't
answering, QtC tells you straight away, while you're still at the desk, so you can start
the modem before the first run.

## Picking a schedule

| Choice | Runs at |
|---|---|
| **Once daily** | 08:00 |
| **Twice daily** | 08:00 and 20:00 |
| **Three times/day** | 06:00, 14:00 and 22:00 |
| **Every _n_ hours** | Every 2 to 12 hours, counted from midnight. **Every 6 hours** runs at 00:00, 06:00, 12:00 and 18:00. |
| **Custom times:** | Your own times. Pick a time and click **➕ Add Time**. Select one in the list and click **➖ Remove** to take it out. |

Times must be **at least 2 hours apart**. **Every** can't go below 2 hours, and if two
custom times are closer than that, QtC won't save them and asks you to adjust them.

Read the **⚠️ Be kind to your sysop and the frequency** box on the tab. Twice a day is
plenty for most people. The 2-hour minimum is a safety limit, not a target, and
**⚡ Connect** is always there if something can't wait.

## Where to see the next run

The status bar at the bottom of the main window shows the next run, for example
**Next Mail-Call: 20:00 Local (in 3h 12m)** (Chapter 8). If Mail-Call can't run, the
same spot says why.

[SHOT: status bar showing Next Mail-Call]

## What a run does

A Mail-Call run does the same things as **⚡ Connect** from **📬 Mail View**, with three
differences because nobody is watching:

- **New bulletins come down without the selection window.** Every new bulletin in your
  ticked categories is downloaded (Chapter 12). The window you'd see on a hand connect
  is skipped.
- **Your Outbox goes out without asking.** On a hand connect QtC asks first (Chapter 10).
- **It always does the full run**, whichever view is open. Even with the **Terminal**
  view showing, Mail-Call gets mail and bulletins and sends your Outbox.

Then it hangs up.

That's also why the first hand connect matters: after it, each run only picks up what's
new since the last one, so runs stay short.

## When the run can't connect

Over the radio, QtC is careful not to pile onto a busy frequency:

- **Frequency busy?** VARA shows **BUSY** when it hears someone else on the frequency,
  and won't call. QtC then waits 3 minutes and tries again. Packet modems listen before
  they transmit on their own. `[CHECK: which experimental modems report busy]`
- **Connect failed?** QtC waits 3 minutes and tries again.
- **At most 5 tries, within 20 minutes.** After that it gives up on this run and waits
  for the next scheduled time. It never makes up a missed run.

While it waits, the status bar counts down to the next try.

**QtC already busy?** If you're connected, or QtC is in the middle of something else
when a run is due, that run is skipped. Your own session always comes first.

**QtC was closed?** Mail-Call only runs while QtC is open. If QtC was closed at a
scheduled time, that run is skipped, not made up later. Opening QtC never sends
anything by itself: it waits for the next scheduled time. (Many people open QtC just to
write a few messages before connecting.)

**Link lost partway through?** If the link drops during a run, QtC leaves a note in
**🔔 Notifications**, for example **Mail-Call: link to N0BBS-1 lost**. It doesn't retry
then. The next run happens at its usual time.

The **Debug** view records every Mail-Call step on a line starting `[SCHED]`, which is
the place to look if a run didn't happen (Chapter 16).

## You're still the control operator

Over the radio, Mail-Call keys your transmitter with nobody at the station. The rules
and the responsibility are yours, not QtC's:

- **Your station must be safe to leave**: antenna tuned (or a tuner you trust), and the
  power set sensibly, not at maximum.
- **Check your frequency is allowed for automatic operation.** In the US, unattended
  automatic operation is limited to certain parts of the bands (FCC §97.221). QtC can't
  see your dial and doesn't check.
- **QtC can't see failures outside the computer**: a stuck PTT, a bumped VFO knob, an
  antenna or coax failure, a radio fault. If any of these happen, QtC won't know, and the
  radio may key anyway.

While Mail-Call is on with a radio connection, the tab shows a red **⚠️ Mail-Call is
armed** reminder. **📖 Review Responsibility…** shows the full text again.

**Build trust first.** Watch a few runs from the desk before you leave Mail-Call running
on its own.

## Turning it off

Un-tick **Enable scheduled Home BBS connections** and click **OK**. The status bar then
says **Mail-Call: disabled**.

QtC may turn it off by itself and tell you why, for example if you change your Home BBS
(connect to the new one by hand once, then turn Mail-Call back on), or if you delete the
BBS List entry it used.

## Next

Chapter 14 covers the Terminal view, where you can type BBS commands yourself.
