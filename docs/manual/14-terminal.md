# 14. Terminal view and BBS commands

The Terminal view is a plain terminal. You type BBS commands yourself and read the BBS's
answers as they come in, the way packet operators did before mail programs. It's handy
for trying a BBS you've never used, reading bulletins without a Home BBS, using BBS
features QtC doesn't have buttons for, and seeing exactly what's going on.

Most of the time you won't need it: **📬 Mail View** does all of this for you.

## Opening it

Press **F3**, pick **💻 Terminal View** from the **View** menu, or pick **💻 Terminal**
in the view list at the right end of the toolbar (Chapter 8).

![The Terminal view after typing lc and lb. The listing has paused at the BBS's Continue prompt.](images/Terminal_View_LC_LB.png)

The window has:

- **📟 Terminal — Raw BBS Session** across the top, with **📁 File Download - YAPP**
  (Chapter 15) and **Clear** (empties the screen) beside it.
- The black **screen**, showing what the BBS sends and what you type.
- The **command box**, marked **>**, where you type. Press **Enter** or click **Send**.
- A row of **Quick:** buttons for common commands.

## Connecting from the Terminal view

Pick a BBS in the toolbar and click **⚡ Connect** while the Terminal view is showing.
QtC then works as a **plain terminal**:

- It brings up the link and shows the BBS's welcome and prompt as they arrive.
- **It sends nothing by itself.** It doesn't check your mail, look for bulletins, change
  the page length or send your Outbox. Everything after the link comes up is yours to
  type.
- **Telnet is the one exception.** QtC answers the username and password prompts for you
  (each only after its prompt arrives), then stops. On many Telnet logins you land at
  the node, not the BBS: type `bbs` to get to the mail system. If the BBS doesn't accept
  the login, QtC says so and you can type it yourself. **Send / Receive** won't start
  until you're logged in.
- A new BBS may ask for your name, QTH and so on. In the Terminal view you answer those
  yourself.

The view that's showing when you click **⚡ Connect** decides how the session runs.
Switching to the Terminal view during a **Mail View** connect lets you watch, but doesn't
stop QtC doing its job. Switching from the Terminal view to **Mail View** mid-session
doesn't start the automatic run either. **Mail-Call** (Chapter 13) always does its full
run, whichever view is open.

Click **✖ Disconnect** when you're done, or type `B`.

## Typing commands

Type a command in the box and press **Enter**. BBS commands don't care about upper or
lower case.

**Enter on an empty box** sends a bare return. That's how you answer the BBS when it
pauses a long listing (see **Long listings** below).

## The Quick buttons

Each button sends its command at once. Hover over one to see what it does.

| Button | Sends | What it does |
|---|---|---|
| **L** | `L` | Lists new messages since your last `L`. |
| **LM** | `LM` | Lists the messages addressed to you. |
| **LL 20** | `LL 20` | Lists the last 20 messages on the BBS. |
| **RM** | `RM` | Reads your new messages (see the warning below). |
| **KM** | `KM` | Kills your read messages **on the BBS**. QtC asks first (see below). |
| **I** | `I` | Information about this BBS. |
| **?** | `?` | The BBS's command list. |
| **B** | `B` | Says goodbye and disconnects. |
| **Files** | `files` | Lists the files you can download (Chapter 15). |
| **Read** | `read ` | Puts `read ` in the box. Add a file name and press **Enter** to show a text file on screen. |
| **⏎ CR** | a bare return | Answers the BBS's **Continue** prompt. Same as **Enter** on an empty box. |
| **A** | `A` | Stops a long listing and goes back to the BBS prompt. |

### KM asks first

`KM` ("Kill Mine") deletes the messages you've already read **from the BBS**. QtC asks
**Kill your read messages on the BBS?** before sending it, and **Cancel** is the
default. The copies already in QtC's Inbox stay. Clearing out old mail on the BBS keeps
your listings short, which makes connects faster. Don't use it unless that's what you
want: it can't be undone.

QtC asks the same question if you type `KM` yourself.

## Common BBS commands

These work on BPQ BBSes, the most common kind, and most work on other BBSes too. Type `?`
on your BBS for its own list.

| Command | What it does |
|---|---|
| `L` | New messages since your last `L`. |
| `LM` | Messages addressed to you. |
| `LL 20` | The last 20 messages. |
| `L> WX` | Messages to `WX`: the `WX` bulletins. |
| `L< N0CALL` | Messages from N0CALL. |
| `LC` | The bulletin categories this BBS carries. |
| `R 1234` | Read message 1234. |
| `RM` | Read your new messages. |
| `I N0CALL` | What the White Pages know about N0CALL. |
| `N`, `Q`, `Home` | Show or change your name, QTH, or Home BBS on this BBS. |
| `B` | Bye: disconnect. |

### Reading mail here keeps it out of your Inbox

When QtC checks your mail, it downloads only the messages the BBS still marks as **new**.
If you read one of your messages in the Terminal view (`R 1234` or `RM`), the BBS
marks it as read, so a later **Mail View** connect **won't download it**. It stays on the
BBS, but it won't be in QtC's Inbox.

Use **📬 Mail View** for your own mail, and the Terminal view for looking around.

**Sending mail:** you can type the BBS's send commands (such as `SP`) here, but
**✏ New Message** in Mail View is easier, and it wraps lines and keeps a copy in **📨 Sent**
(Chapter 10).

## Long listings

QtC sets a page length on each BBS (**Page limit (OP):**, Chapter 4), so a long listing pauses every few
lines and the BBS asks something like:

```
<A>bort, <R Msg(s)>, <CR> = Continue..>
```

- **⏎ CR** (or **Enter** on an empty box): show the next page.
- **A**: stop the listing and go back to the BBS prompt.
- `R 1234` reads that message straight from the listing. When you've finished, send
  **A** to close the listing before typing anything else, or the BBS will seem stuck.

Inside a long message the BBS pauses with a shorter prompt, `<A>bort, <CR> Continue..>`.
Answer it only with **⏎ CR** or **A**.

![After A, the BBS prompt comes back; B then says goodbye and disconnects.](images/Terminal_View_A_B_Disc.png)

## The Debug view

The **🔬 Debug View** (**F4**) shows the same session with much more detail: a time on
every line, what QtC sent, what the modem reported, and QtC's own notes. It's for
when something goes wrong, and **Save Log…** saves it to a file you can share. Chapter 16
covers it. A **⚡ Connect** from the Debug view works like one from the Terminal view.

## Next

Chapter 15 covers downloading files from the BBS with YAPP.
