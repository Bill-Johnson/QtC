# 17. Settings reference

Every setting in QtC, tab by tab, in one place. Open them from **File → Settings…**. Changes take effect when you click **OK**; **Cancel**
throws them away.

Most tabs have their own chapter with the full story. This chapter is the quick
lookup. The **⚙️ App** tab isn't covered anywhere else, so it's described in full here.

## 👤 My Station

Who you are. Chapter 3.

| Setting | What it is |
|---|---|
| **Callsign:** | Your callsign. Add an SSID only if your sysop asked you to. Can't be blank. |
| **Name:** | Your first name. Sent when a BBS asks new users to register. |
| **QTH:** | Your town and state. Optional; sent at registration. |
| **Zip/Postcode:** | Optional; sent if the BBS asks for it at registration. |
| **Home BBS:** | The BBS you collect your mail from, as its full address (for example `N0BBS.#REGION.ST.USA.NOAM`). Leave it blank until you've settled on one. Bulletins and Mail-Call only work with a Home BBS. |

Telnet logins aren't here: each Telnet BBS entry has its own (Chapter 4).

## BBS List

The BBSes you connect to. Chapter 4. This one isn't a Settings tab: open it from
**File → BBS List…**. **➕ Add**, **✏ Edit** and **🗑 Remove** manage the
list. Each entry has:

| Setting | What it is |
|---|---|
| **Name:**, **Callsign:** | Your label for the BBS, and its callsign with the right SSID (or none). |
| **Transport:** | How you reach it: an RF modem, packet (Direwolf or (Qt)SoundModem), or Telnet. The fields below change to match. |
| **Frequency (MHz):**, **Bandwidth:** | VARA and the emerging modems. Use the BBS's bandwidth (Chapter 4). |
| **Host:**, **Command port:** | VARA and the emerging modems: where the modem program is listening, usually this computer (`127.0.0.1`). |
| **Host:**, **Port:** | Telnet: the BBS's internet address and Telnet port, from the sysop. |
| **Host:**, **AGW Port:**, **Channel:** | Direwolf and SoundModem: where the modem is, its AGW port, and which radio channel (Chapter 5). |
| **Username:**, **Password:** | Telnet only: your login for this BBS. |
| **Page limit (OP):** | How many lines this BBS sends before pausing. See **Default page limit** below. |
| **Notes:** | Anything you like. |

## 🎙️ PTT

How QtC keys your radio, when QtC is the one keying it. Chapter 6.

| Setting | What it is |
|---|---|
| **PTT Mode:** | **None (VOX / disabled)**, **COM Port (RTS / DTR)**, **CAT via flrig** or **CAT via Hamlib rigctld**. Which one you need depends on your modem (Chapter 6). |
| **Serial port:** | COM Port mode: your interface's port. **🔄 Refresh** re-reads the list after you plug something in. |
| **PTT signal:** | COM Port mode: **RTS**, **DTR** or **RTS + DTR**. Most interfaces use RTS. |
| **Host:**, **Port:** | CAT modes: where flrig or rigctld is running. |
| **🔴 Test PTT (1 second key)** | Keys the radio for one second without calling anyone. |

Whatever PTT you use, QtC releases its own PTT after 35 seconds of continuous transmit.

## 📋 Bulletins

Which bulletins QtC fetches from your Home BBS. Chapter 12.

| Setting | What it is |
|---|---|
| **Check for new bulletins on connect** | The main switch. Off: no bulletins are downloaded. |
| Category list | Tick the categories you want. **🔄 Refresh now** fetches the list from your Home BBS. |
| **🔄 Reset bulletin check state for …** | Brings back bulletins you skipped or deleted, under **Recover a lost bulletin**. |

The tab is grayed out until you set a Home BBS.

## 📬 Mail-Call !!!

Scheduled connects to your Home BBS. Chapter 13.

| Setting | What it is |
|---|---|
| **Enable scheduled Home BBS connections** | Turns Mail-Call on or off. |
| **Home BBS:** | Shown from My Station. |
| **Connection:** | Which BBS List entry for your Home BBS to use. |
| **Time zone:** | **Local** or **UTC**, for the times below. |
| **Schedule** | **Once daily**, **Twice daily**, **Three times/day**, **Every _n_ hours** or **Custom times:**, at least 2 hours apart. For your own BBS over Telnet there's also **Every _n_ minutes**, from 10 up. |
| **Countdown to the next run:** | **Small, in the status bar**, or **Large, in the toolbar**. |
| **📖 Review Responsibility…** | Shows the radio responsibility text again. |

## ⚙️ App

How QtC looks and behaves, in four groups: **Appearance**, **Sending mail**, **BBS text**,
and **Storage and passwords**.

![Settings, App tab](images/17_Settings_App.png)

### Dark mode

**Dark mode (takes effect on next launch)** switches QtC to light text on a dark
background. Close and restart QtC to see it.

### Message font size

**Message font size:** sets the size of the text in the reading pane, from **8 pt** to
**20 pt**. The preview under it shows the size as you change it.

### Always ask me before sending my Outbox

On at first: after a Mail view connect, QtC asks before it sends what's in your Outbox.
Untick it and QtC sends without asking on your Home BBS. It still asks on any other BBS,
in case you connected to the wrong one. A Mail-Call check never asks, and Terminal view
never sends by itself.

### Tell me when a message is saved to my Outbox

On at first: a small window says so each time you finish a message. Untick it, or tick
**Do not show this again** in that window, and QtC only notes it in the status line at the
bottom.

### Signature

**Signature:** is text QtC puts at the end of each new message, for example
`73, Bob N0CALL`. It's empty at first. It appears when Compose opens, so you can change or
delete it for that message.

**Also on replies** is on at first. Untick it to leave the signature off your replies.

Keep it short, one line if you can. Every line goes over the air with every message.

### Character set

**Character set:** is how QtC turns the bytes the BBS sends into letters.

- **UTF-8 (default)**: right for nearly everything.
- **CP437 (DOS graphics)**: for bulletins drawn with old DOS box and line characters.
- **CP850 (DOS Latin-1)**: the DOS set with accented letters.

If a bulletin's boxes or lines come out as odd symbols, switch to CP437 and read it in
the **Terminal** view (Chapter 9). Switch back to UTF-8 afterwards.

### Default page limit (OP)

**Default page limit (OP):** is how many lines a BBS sends before it pauses and waits
(the BBS's `OP` command).

- **This is only the starting value for new BBS entries.** Each BBS has its own,
  in **BBS List → ✏ Edit → Page limit (OP):**. Changing the default doesn't change the
  BBSes already in your list.
- **Default 20.** **0** turns paging off. Otherwise the BBS wants 10 or more, so values
  from 1 to 9 become 10.
- QtC reads past each pause by itself in **Mail View**. In the **Terminal** view you
  answer the pause yourself (Chapter 14).
- A low limit is good manners on slow HF: a month of bulletins doesn't arrive as one long
  listing that ties up the frequency.
- Telnet BBSes never page.

### Data directory

**Data directory:** is where QtC keeps your messages. Leave it at **data**, which is
inside QtC's own folder (Appendix D). Changing it takes effect the next time QtC starts,
and QtC doesn't move your existing messages for you.

### Passwords

**Store Telnet passwords in the system keyring** decides where your Telnet passwords
are kept:

- **Off** (the default): in QtC's settings file, readable only by your own account on
  this computer.
- **On**: in Windows Credential Manager, or your Linux desktop's keyring.

If the keyring isn't available on your computer, the box is grayed out and says why.

## Next

Chapter 18 lists the keyboard shortcuts.
