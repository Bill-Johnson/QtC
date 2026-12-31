# 8. The main window

This chapter is a tour of the main window, top to bottom. Chapters 9–11 cover the
everyday jobs: reading, writing and the Address Book.

![The main window in Mail view, before the first connect](images/Mail_View_Initial_Launch_after_settings_saved.png)

![The main window with its five parts numbered](images/Main_Demo_IMG_Option.png)

The window has five parts:

1. **The menu bar**: **File**, **Message**, **View** and **Help**.
2. **The toolbar**: which BBS to use, how to reach it, and the connect buttons.
3. **The folders** down the left side.
4. **The message list** and, under it, **the reading pane**.
5. **The status bar** along the bottom.

## The toolbar

From left to right:

| Item | What it does |
|---|---|
| **BBS:** | Picks one of the BBSes you saved in **Settings → 📡 BBS List** (Chapter 4). Picking one fills in the rest of the toolbar. |
| **Mode:** | How to reach the BBS: VARA HF, VARA FM or another sound-card modem, or Direwolf / (Qt)SoundModem for AX.25 packet. Telnet entries show **Call:**, **IP:** and **Port:** here instead. |
| **Call:** | The BBS's callsign, with its SSID (`N0BBS-1`). |
| **BW:** | The modem's bandwidth. It must match the BBS. Packet modes hide it. |
| **💾** | Saves what's in the toolbar as a new BBS entry. Handy after trying a different setting. |
| **⚡ Connect** | Connects and does the whole job (Chapter 7). |
| **✖ Disconnect** | Ends the session. |
| **⏹ Abort** | Stops a download in progress. You stay connected. |
| **●** and the text beside it | The link light and what's happening now (see below). |
| View list (far right) | **📬 Mail**, **💻 Terminal** or **🔬 Debug**. Same as the **View** menu. |

Normally you only touch **BBS:** and **⚡ Connect**. The other fields come from the BBS
entry. Change them there, so the change sticks.

### The link light

| Light | Meaning |
|---|---|
| Gray | Not connected. |
| Amber | Connecting: the modem is calling the BBS, or logging in. |
| Green | Connected. |

The text beside the light says what QtC is doing, for example **Connected** or
**Session complete — disconnecting…**.

## The three views

The big area under the toolbar shows one of three views. Switch with the **View** menu,
the list at the right end of the toolbar, or a function key:

| View | Key | What it's for |
|---|---|---|
| **📬 Mail View** | **F2** | Reading and writing mail. Where you'll spend nearly all your time. |
| **💻 Terminal View** | **F3** | Typing BBS commands yourself (Chapter 14). |
| **🔬 Debug View** | **F4** | Every line sent to and from the BBS and the modem, for when something goes wrong (Chapter 16). |

The view you connect from decides who drives the session: QtC in Mail view, you in
Terminal or Debug view (Chapter 7).

## The folders

| Folder | What's in it |
|---|---|
| **📥 Inbox** | Personal mail downloaded from your BBSes. |
| **📝 Drafts** | Messages you started and saved for later. |
| **📤 Outbox** | Messages waiting to be sent at your next connect. |
| **📨 Sent** | Messages that went out. |
| **🔔 Notifications** | Notes from QtC itself, such as a new bulletin category on your BBS. They never come from the radio. |
| **📋 Bulletins** | One subfolder for each bulletin category you follow (Chapter 12). |

A folder with something new in it shows a count, for example **📥 Inbox (3 new)** or
**📋 Bulletins (12 new)**.

The **Inbox** holds mail from every BBS you use. Message numbers belong to each BBS,
so a mailbox you collect from two BBSes can show numbers that look out of order. Use
**🔍 Search** to find a message by sender or subject (Chapter 9).

## The message list

The list shows the messages in the folder you picked, newest message number first. Its
columns are:

| Column | |
|---|---|
| (dot) | A blue **●** marks a message you haven't read. Unread messages are also **bold**. Notifications show a **🔔** instead. |
| **From** | The sender's callsign. |
| **Subject** | The subject line. |
| **Date** | The date the BBS shows for the message. |
| **Size** | Its size in bytes. |

Click a message to show it in the reading pane. That marks it read. Hold **Ctrl** or
**Shift** to pick several at once, for example to delete them together.

You can drag the dividers to resize the folders, the list and the reading pane, and
widen the **From**, **Date** and **Size** columns. QtC remembers the layout next time.

## The reading pane

The top of the pane shows who the message is from, who it's to, the subject and the
date. The body is below that, in a fixed-width font, so tables and lined-up text from
other BBS users look the way they were typed.

To make the text bigger, change **Message font size:** in **Settings → ⚙️ App**.

## The buttons under the list

| Button | What it does |
|---|---|
| **✏ New Message** | Write a new message (Chapter 10). In **Drafts** it reads **✏ Open Draft**. |
| **↩ Reply** | Reply to the selected message. |
| **🗑 Delete** | Removes the selected messages from QtC. It asks first, and shows a count when you've picked several. It doesn't delete them on the BBS. |
| **🔍 Search** | Opens a search bar over the list (Chapter 9). |
| **✓ Mark All Read** | Marks all your Inbox mail as read. In **🔔 Notifications** it marks the notifications instead. |
| **🔄 Send / Receive** | While you're connected: sends the **Outbox**, then checks for new personal mail and downloads it. It's grayed out when you're not connected. |

## The status bar

The bottom line shows what QtC is doing, in more detail than the toolbar. While
messages download it shows progress, for example **3 / 7**. If **Mail-Call** is on, it shows
when the next check will run (Chapter 13).

![The status bar with Mail-Call on, showing the next check](images/Mail_Call_Running.png)

Over VARA HF, VARA FM and Data2G it also shows the link's speed and signal-to-noise ratio
(S/N) as you go, for example **566 bps · S/N 2.7 dB**. They're the same numbers the modem
shows in its own window:

![Speed and S/N in VARA FM's window, and the same numbers in QtC's status bar](images/8_Speed_SNR.png)

## Working from the keyboard

Every button has a key. Press **F1** or choose **Help → ⌨ Keyboard Shortcuts** to see
the list on screen.

| Key | Does |
|---|---|
| **Tab** / **Shift+Tab** | Move between the folders, the list and the reading pane. |
| **↑** / **↓** | Move through the folders or the list; scroll the message body. |
| **Enter** | Jump from the list into the reading pane. |
| **Esc** | Back from the reading pane to the list. |
| **F2** / **F3** / **F4** | Mail, Terminal or Debug view. |
| **Ctrl+N** | New message. |
| **Ctrl+R** | Reply. |
| **Ctrl+F** | Search. |
| **Ctrl+Shift+M** | Mark all read. |
| **Ctrl+Shift+O** | Send / Receive (while connected). |
| **Ctrl+Q** | Quit. |

When the message list has the focus, single letters work too: **N** new, **R** reply,
**D** or **Delete** delete, **F** search, **M** mark all read.

## The Help menu

![The Help menu](images/Help_Menu.png)

| Choice | What it does |
|---|---|
| **📖 User Manual** | Shows where to find this manual: a PDF copy on your computer that matches your version of QtC, and a link to the latest version online. |
| **⌨ Keyboard Shortcuts** | Lists the keys. Same as **F1**. |
| **What's New** | Opens a web page that lists what changed in the latest version of QtC. |
| **Report a Problem** | Opens the web page for reporting a problem (Chapter 16). |
| **About QtC** | Shows which version of QtC you have and when it was built. |

**What's New**, **Report a Problem** and the link to the latest manual open in your web
browser, so they need the internet. The PDF copy works without it.

**Asking for help?** Say which version you have. It's at the top of **About QtC**:

![About QtC, with the version at the top](images/About_QtC.png)

## Next

Chapter 9 covers reading your mail.
