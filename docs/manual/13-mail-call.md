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

![The Mail-Call !!! tab, turned on, with Twice daily selected](images/Mail_Call_Twice.png)

1. Tick **Enable scheduled Home BBS connections**.
2. Check **Home BBS:**. It shows the Home BBS from My Station.
3. Pick the **Connection:**, meaning which BBS List entry Mail-Call uses. If you reach
   your Home BBS more than one way (say over the radio and over Telnet), all of them are
   listed here. See **Choosing the connection** below.
4. Pick the **Time zone:**, **Local** or **UTC**. The times below are in that zone.
5. Pick a **Schedule** (next section).
6. Click **OK**.

**Over the radio, you'll be asked to accept responsibility first.** The first time you
turn Mail-Call on with a radio connection, QtC shows **QtC — Mail-Call !!!
Responsibility (RF)**. Read it, tick **I understand and accept these
responsibilities.** and click **Enable Mail-Call !!!**. Telnet doesn't send anything
over the air, so it doesn't ask.

![The responsibility window, with the box ticked](images/Mail_Call_Responsibility.png)

**Is the modem running?** When you click **OK** with Mail-Call on, QtC checks that the
modem program for that BBS is answering. It doesn't transmit to check. If it isn't
answering, QtC tells you straight away, while you're still at the desk, so you can start
the modem before the first run.

![The warning when the modem isn't running](images/Mail_Call_Modem_Not_Running.png)

## Choosing the connection

![The Connection list, showing four ways to connect](images/Mail_Call_Multi_Home_BBS.png)

**Why is my Home BBS listed more than once?** Your Home BBS is one BBS, but you may have
several ways to reach it: VARA HF, packet, Telnet and so on. Each way is its own entry in
your BBS List (Chapter 4), and **Connection:** shows every entry that has your Home BBS's
callsign. "Home BBS only" limits **which BBS** Mail-Call calls, not **how** it gets there.
If two entries use the same modem, on two bands for example, each also shows its name and
frequency.

**Mail-Call uses only the one you pick.** If that one doesn't get through, it doesn't try
the others. You can still use any of them yourself with **⚡ Connect**.

Pick the one most likely to work every time with nobody there:

| Connection | Good to know |
|---|---|
| **Telnet** | The simplest to leave on its own. It's fast, and nothing is transmitted. It needs a working internet connection and a saved login. |
| **VHF/UHF FM** (VARA FM, VardeFM or packet) | A good choice if the BBS is in range. A local path usually works the same day and night. |
| **HF** (VARA HF, Data2G, Mercury or HF packet) | Reaches a distant BBS without the internet, but it's slower, and the band has to be open at the times you schedule. A band that works at noon may be dead at night. |

**Using the radio?** At each scheduled time the modem must be running and the radio must
be on that BBS's frequency. QtC doesn't tune the radio for you. Before you rely on it,
connect by hand with the same entry at about the same time of day.

**Check the SSID too.** QtC matches the callsign without its SSID, so `N0BBS-1` and
`N0BBS-4` would both be listed. If the sysop runs more than one BBS under the same
callsign, pick the one that holds your mail. QtC keeps track of bulletins separately for
each SSID, so switching between two of them can bring the same bulletins down twice.

## Picking a schedule

| Choice | Runs at |
|---|---|
| **Once daily** | 08:00 |
| **Twice daily** | 08:00 and 20:00 |
| **Three times/day** | 06:00, 14:00 and 22:00 |
| **Every _n_ hours** | Every 2 to 12 hours, counted from midnight. **Every 6 hours** runs at 00:00, 06:00, 12:00 and 18:00. |
| **Every _n_ minutes** | Only for your own BBS over Telnet; see below. |
| **Custom times:** | Your own times. Pick a time and click **➕ Add Time**. Select one in the list and click **➖ Remove** to take it out. |

![Custom times, with two times added](images/Mail_Call_Custom.png)

Times must be **at least 2 hours apart**. **Every** can't go below 2 hours, and if two
custom times are closer than that, QtC won't save them and asks you to adjust them.

**Run your own BBS?** If the BBS has the same callsign as yours (the SSID doesn't matter)
and the **Connection:** is Telnet, one more choice appears: **Every** 10, 15, 20, 30 or 60
**minutes**. It uses no airtime and it's your own system, so the 2-hour limit doesn't apply.
If a check can't connect, QtC simply tries again at the next one.

Read the **⚠️ Be kind to your sysop and the frequency** box on the tab. Twice a day is
plenty for most people. The 2-hour minimum is a safety limit, not a target, and
**⚡ Connect** is always there if something can't wait.

## Where to see the next run

The status bar at the bottom of the main window shows the next run, for example
**Next Mail-Call: 20:00 Local (in 3h 12m)** (Chapter 8). If Mail-Call can't run, the
same spot says why.

![The status bar, showing the next Mail-Call run](images/Mail_Call_Running.png)

**Want it bigger?** In **Settings → 📬 Mail-Call !!!**, set **Countdown to the next run:** to
**Large, in the toolbar**. It then shows as a colored block to the left of the view list,
and not in the status bar:

| Color | What it means |
|---|---|
| Green | Waiting for the next run |
| Amber | Less than 5 minutes to go, or waiting to try again |
| Blue | A run is going on now |
| Red | Mail-Call can't run. Point at the block to see why. |

With checks set minutes apart, it stays green until a run starts. With Mail-Call turned off,
the block isn't there at all.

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

- **Frequency busy?** Just before a scheduled call, QtC checks whether the modem has
  reported a busy frequency. VARA, Data2G, Mercury and VardeFM can report that. If it's
  busy, QtC doesn't call. It waits 3 minutes and tries again. Packet modems don't report it
  to QtC; they wait by themselves when they hear other packet signals.

  ![Mail-Call found the frequency busy and will try again](images/Mail_Call_Connect_Fail.png)

- **Connect failed?** QtC waits 3 minutes and tries again.
- **At most 5 tries, within 20 minutes.** After that it gives up on this run and waits
  for the next scheduled time. It never makes up a missed run. No window pops up; the
  status bar says so.

  ![The status bar after the fifth try failed: Mail-Call waits for the next scheduled time](images/Mail_Call_Failed_Rollover.png)

While it waits, the status bar counts down to the next try. If you click **⚡ Connect**
during the wait, Mail-Call drops that run and the session is yours. The next run happens at
its usual time.

**Don't count on it to catch everything.** A modem can miss a weak signal, or a station it
can't hear. The check is also only for scheduled runs: when you click **⚡ Connect**
yourself, QtC calls right away, even if the frequency is busy. Listen first.

**The toolbar may change by itself.** For a run, QtC switches the toolbar to your Mail-Call
BBS, just as it's saved in the BBS List. Afterward, and between tries, it goes back to the
BBS you left it on.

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
says **Mail-Call: disabled**. The large countdown, if you use it, goes away.

QtC may turn it off by itself and tell you why, for example if you change your Home BBS
(connect to the new one by hand once, then turn Mail-Call back on), or if you delete the
BBS List entry it used.

## Next

Chapter 14 covers the Terminal view, where you can type BBS commands yourself.
