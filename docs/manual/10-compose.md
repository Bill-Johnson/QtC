# 10. Writing and sending

This chapter covers writing a message, addressing it, saving drafts, and how the Outbox
sends it.

You can write mail any time, connected or not. Messages wait in the **📤 Outbox** and go
out at your next connect.

## Write a new message

1. Click **✏ New Message** (or press **Ctrl+N**). The **Compose Message** window opens.
2. Fill in the fields (below).
3. Type your message in the big box.
4. Click **OK**. QtC says **Message to N0CALL saved to outbox. It goes out on your next
   Send / Receive.**, and shows the Outbox. Tick **Do not show this again** if you don't
   need telling every time; the status line at the bottom still says it.

QtC won't close the window until **To (callsign):** and **Subject:** are filled in. If
one is blank, it says which and puts the cursor there, and nothing you typed is lost.

![A new, empty Compose window](images/Compose_P_Blank.png)

![A personal message, ready for OK](images/Compose_P_Full.png)

![QtC confirms the message is in the Outbox](images/Compose_P_Saved.png)

## The fields

| Field | What to put there |
|---|---|
| **To (callsign):** | Who it's for. A callsign for personal mail (`N0CALL`), or a category for a bulletin (see below). **▾** lists the people you write to most; **👤** opens the Address Book (Chapter 11). |
| **@ Home BBS:** | The recipient's Home BBS, if you know it, for example `N0BBS` or the full address `N0BBS.#NWIN.IN.USA.NOAM`. Leave it blank if you don't know it. |
| **Subject:** | A short title. It can't be blank, and it stops at 59 characters, which is all the BBS keeps. Accented letters count as two. |
| **Type:** | **Personal (P)** for mail to one person. **Bulletin (B)** for everyone (see below). |

**Don't know their Home BBS?** Leave **@ Home BBS:** blank. Your BBS looks the callsign up
in its White Pages, a directory BBSes share with each other, and fills it in. If you
picked the person from the Address Book, QtC fills in the Home BBS saved there.

**+ save to address book** appears under the fields when you type a callsign that isn't in
your Address Book yet. Click it to save the person for next time.

## Bulletins

A bulletin (**Type: Bulletin (B)**) goes to everyone who follows its category, not to one
person. It's addressed to a **category**, such as `WX` or `SITREP`, and usually to an area
it should spread to, such as `USA`.

You can write the address two ways, and they do the same thing:

- **All in To:** `WX@USA`, with **@ Home BBS:** left blank.
- **Split:** `WX` in **To**, and `USA` in **@ Home BBS:**.

![A bulletin to WX@USA, typed all in the To field](images/WX_AT_USA_Compose.png)

![The same bulletin with WX in To and USA in the @ field](images/TO_WX_HBBS_USA_Compose.png)

Either way QtC sends the BBS `sb WX@USA`.

Bulletins travel from BBS to BBS across the whole area you name and use everyone's
airtime along the way. Keep them short, and check that the category fits. Chapter 12
covers reading bulletins.

## Traffic (T) messages

If you handle NTS traffic, you may have noticed that **Type:** has no **Traffic (T)**.
That's on purpose. QtC was planned from the start to be easy for people who are new to
BBSes, and a third type they may never use, with its own rules, was one more thing to
puzzle over. Experienced operators expect to find it, though, so here's where it stands.

**Full traffic support is being worked on now**, with the help of active traffic handlers.
It will come out in a version after 1.0, once they've tried it and are happy with it. The
plan so far:

- **Off until you want it.** One switch in Settings turns it on. If you don't handle
  traffic, nothing changes.
- **Its own place for traffic**, separate from your personal mail, where you can list the
  traffic waiting on a BBS and take the messages you'll handle.
- **A radiogram form** that lays out the message, counts the check and helps with the
  handling instructions (HX codes).
- **Delivery records**: log how and when a message was delivered, or why it couldn't be,
  and write the service message back.
- **A practice mode** with pretend BBSes, for learning without going on the air.

Details may change as the traffic handlers test it.

**Until then**, Mail View doesn't download traffic messages, even ones addressed to you.
You can handle traffic by hand in the **💻 Terminal View** (Chapter 14), with the BBS's
own commands. On BPQ BBSes:

| Command | What it does |
|---|---|
| `LT` | Lists traffic messages. |
| `R 1234` | Reads message 1234. |
| `ST 46383@NTSIN` | Starts a traffic message to ZIP code 46383 in Indiana. The BBS asks for the title, then the text. Type `/EX` on a line by itself to finish. |

QtC doesn't save messages you read or send this way in its mail folders, so keep your
own copy. Reading a message doesn't take it off the BBS's list, so ask the sysop how to
mark traffic you've taken.

## Replying

Select a message and click **↩ Reply**, press **Ctrl+R**, or right-click the message and
choose **Reply**. Compose opens with:

- **To** set to the sender
- **@ Home BBS** filled in if the sender is in your Address Book with a Home BBS. If not,
  it's left blank, and your BBS looks it up in its White Pages.
- **Subject** starting with `Re:`
- the original message quoted under **--- Original ---**, each line starting with `>`

![A reply, with the original message quoted below it](images/Compose_Reply.png)

Trim the quote down to what matters before you send. Every line goes over the air.

**Replying to a bulletin** works the same way, with one difference: the bulletin isn't
quoted, because bulletins can be long. Your reply is a **Personal** message to the person
who wrote the bulletin, not a new bulletin to everyone.

![A reply to a bulletin: addressed to the person who wrote it, with nothing quoted](images/Bull_Reply.png)

## Long lines and line art

The Compose box wraps text to fit the window as you type. When the message is sent, QtC
breaks long lines at **72 characters**, between words, because many BBSes and terminals
handle longer lines badly.

Lines that are already short enough go out exactly as typed. Tables, lined-up columns
and ASCII art come through untouched, as long as each line is 72 characters or less. A
long web address is never split in the middle.

## Your signature

Tired of typing `73, Bob N0CALL`? Put it in **Settings → ⚙️ App → Signature:** and QtC adds
it to each new message, and to replies above the quoted text. Type above it. It's ordinary
text, so you can change or delete it in any message (Chapter 17).

## Drafts

Not ready to send? Close the window with **Cancel**, **Esc** or the window's **X**. If you
typed anything, QtC asks **Save this message as a draft?**:

![Closing Compose: Save Draft, Discard or Cancel](images/Draft_Save.png)

| Button | Does |
|---|---|
| **Save Draft** | Keeps it in **📝 Drafts**. Nothing is sent. |
| **Discard** | Throws it away. |
| **Cancel** | Goes back to the message, nothing lost. **Esc** does the same. |

To finish a draft, open **📝 Drafts**, select it and click **✏ Open Draft** (the **New
Message** button changes its name in this folder). Click **OK** when it's done; it moves
from Drafts to the Outbox.

![A saved draft in the Drafts folder](images/Drafts_Folder_Saved_Msg.png)

## The Outbox and sending

Every message you finish waits in **📤 Outbox**, connected or not. It goes out through
whichever BBS you connect to next, and that BBS forwards it on toward the recipient.

![A message waiting in the Outbox](images/Compose_Outbox_Saved.png)

| You are… | What happens |
|---|---|
| **Connecting from Mail view** | After your new mail comes down, QtC says how many messages are waiting and asks **Send to N0CALL-1 now?**, naming the BBS you're on. Click **Yes** to send them. |
| **Already connected** | Click **🔄 Send / Receive** (or press **Ctrl+Shift+O**). It sends the Outbox, then checks for new mail. |
| **On a Mail-Call check** | The Outbox goes out by itself, without asking (Chapter 13). |

![QtC asks before it sends the Outbox](images/Connect_Send_1_Waiting.png)

**Tired of the question?** Tick **Do not ask again, always send** before you click **Yes**.
From then on, a Mail view connect to your Home BBS sends the Outbox by itself, over radio
and Telnet. To be asked again, open **Settings → ⚙️ App** and tick **Always ask me before sending my Outbox**.

On any other BBS QtC still asks, and says it isn't your Home BBS. The Outbox goes to
whichever BBS you connected to, and the question is your last chance to notice it's the
wrong one. In Terminal view QtC never sends the Outbox by itself.

Each message moves to **📨 Sent** once the BBS takes it.

![The same message in Sent, and the Outbox empty](images/Connect_1_Sent.png)

**Spotted a mistake?** Until it goes out, select the message in **📤 Outbox** and click
**📝 Move to Drafts**. QtC takes it out of the Outbox and shows it in **📝 Drafts**, where
**✏ Open Draft** lets you fix it. It's also a way to hold a message back: nothing in Drafts
is sent. You can select several and move them together.

**Changed your mind?** A message in the Outbox can be deleted with **🗑 Delete** until it
goes out. Once it's sent, it's on the BBS network and can't be pulled back from QtC.

## Next

Chapter 11 covers the Address Book.
