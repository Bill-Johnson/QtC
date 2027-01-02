# 7. Your first connect

You've filled in **My Station**, added a BBS, set up the modem and (for VARA HF) PTT if
needed. Now connect.

## Before you click

- Close **Settings** with **OK**. QtC confirms where it saved them:

  ![The Settings Saved message](images/Settings_Saved.png)
- **Radio users:** the modem is running, the radio is on the BBS's frequency, and the
  frequency is clear. Listen first, as you would before calling on voice. QtC doesn't check
  for you: it calls as soon as you click.
- Make sure the **Mail** view is showing (**View → 📬 Mail View**, or press **F2**). The
  view you connect from matters; see "Mail view vs. Terminal view" below.

## Connect

1. In the toolbar, pick your BBS from the **BBS:** list.
2. Click **⚡ Connect**.

![The toolbar with a BBS picked, with the Connect button outlined](images/Title_bar_zoomed.png)

## What happens next

Watch the status line at the bottom of the window. A first connect goes like this:

1. **Calling.** QtC asks the modem to call the BBS. Over radio this can take a while,
   especially on HF; the modem keeps trying by itself. The light next to the status text
   shows the link state.
2. **Connected and logged in.** The BBS sends its welcome text.
3. **Registration.** A BBS you've never used asks who you are: your name, and on many
   systems your QTH, zip code and Home BBS. QtC answers from **My Station**. You don't
   need to type anything. When the BBS offers these as optional commands, QtC sends the
   ones you've filled in and skips the blank ones.
4. **Page limit.** QtC tells the BBS how many lines to send before pausing (Chapter 4).
5. **Your mailbox.** QtC lists the messages addressed to you (the BBS's `LM` command).
6. **"First visit to …"** QtC asks what to download this first time:
   - **📥 All personal messages (PN + PY)**: everything waiting for you, read and
     unread. Can be slow over radio if you have a lot.
   - **⚡ New messages only (PN)**: just the unread ones. The safe choice.

   ![The First visit window, with its two choices](images/PY_PN.png)

   On every later visit, QtC downloads new personal mail without asking.
7. **Bulletin categories** (your Home BBS only). QtC fetches the list of bulletin
   categories the BBS carries, so you can pick the ones you want later in **Settings →
   📋 Bulletins** (Chapter 12). It does this again on your first connect after you change
   your Home BBS.
8. **Outbox.** If you wrote messages while offline, QtC says how many are waiting and asks
   **"Send to N0CALL-1 now?"**, with the BBS you're on. Tick **Do not ask again, always
   send** if you'd rather it just sent them from then on (Chapter 10).
9. **Hang up.** When it's all done, the status line says **Session complete —
   disconnecting…** and QtC ends the link.

New mail lands in **Inbox**. Mail view then looks something like this:

![Mail view after a first connect, with new mail in the Inbox](images/7_After_First_Connect.png)

Chapter 9 covers reading it.

## What goes on in the background?

When you connect from Mail view, QtC types the BBS commands for you. You can always watch:
press **F3** for Terminal view while it's working. What QtC sends is in green, and what the
BBS answers is in white. Looking doesn't interrupt anything. Press **F2** to go back to your
mail.

Here is a first visit to a BBS over Telnet:

![Terminal view during a first visit: QtC logs in, registers you and checks your mail](images/7_Background_First_Visit.png)

From the top, QtC:

1. logs in, with your password hidden, and types `bbs` to enter the BBS;
2. answers the BBS's question with your name, then sends your QTH, zip code and Home BBS;
3. sets the page limit (`op 0`, which means no pauses);
4. lists your mail (`lm`). There's none yet;
5. says goodbye (`b`).

Over radio, there's no username or password. The rest looks much the same.

## Mail view vs. Terminal view

Where you click **⚡ Connect** decides who drives:

- **From Mail view**, QtC does everything above and hangs up by itself.
- **From Terminal view** (**F3**) or **Debug view** (**F4**), QtC only logs you in and
  then hands the BBS to you. You type the commands, and you hang up with
  **✖ Disconnect**. That's for exploring the BBS by hand (Chapter 14).

Switching views after you've connected doesn't change who drives.

The box at the right end of the toolbar shows which view you're in, and you can switch
there too. In the Mail view picture above, it says **Mail**. This is Terminal view:

![Terminal view, connected to a BBS](images/7_Terminal_View.png)

## Stopping

- **`a`** stops a mail or bulletin download and returns the BBS to its prompt. Type it in
  Terminal view and press **Enter**, or click the **A** quick button. You stay connected.
  What the BBS has already handed to the modem still arrives first.
  Whatever the modem is already sending still has to finish.
- **✖ Disconnect** ends the session.

## Connect or Send / Receive?

**⚡ Connect** does the whole job: connect, get your mail, download your bulletins, send
everything in the Outbox, and hang up. Most of the time it's the only button you need.

**🔄 Send / Receive** (the button in Mail view, or the **Message** menu) is for when you're
connected and QtC isn't driving. That's usually after you connected from Terminal view to
work the BBS by hand. Switch to Mail view (**F2**) and press it: QtC sends the Outbox,
checks for new personal mail and downloads it, then leaves you connected so you can carry
on. It doesn't fetch bulletins. During a Mail view connect QtC is already doing all of
this, so a press then is ignored.

## It didn't work

- **Nothing happens over radio, or "can't reach the modem":** the modem isn't running, or
  the port in the BBS entry doesn't match the modem's.
- **The modem calls but the BBS never answers:** check the frequency, the bandwidth, the
  BBS's callsign and SSID, and your audio levels.
- **"Login failed":** check the BBS's callsign, and for Telnet the host and port. If it
  says the BBS didn't accept the username or password, check those with the sysop.
- **"Connected, but the BBS sent nothing back":** your radio link worked, but the station
  at the other end never answered. A TNC mailbox such as a KPC-3 does this when its owner
  has left the TNC in converse mode or turned the mailbox off. Ask them to check.

Chapter 16 goes through these in detail. If you're stuck, the **Debug** view (**F4**)
shows every line exchanged with the BBS; **Save Log…** there saves it to a file you can
send with a question.

## Next

Part 2 starts with a tour of the main window (Chapter 8).
