# 9. Reading mail

This chapter covers getting your mail and reading it: what QtC downloads by itself,
how to find a message, and what deleting does.

## How mail gets to you

You don't ask for mail one message at a time. When you **⚡ Connect** from **📬 Mail
View**, QtC lists your personal mail on the BBS and downloads every new message for
you. New mail lands in the **📥 Inbox**, and the folder shows a count, for example
**📥 Inbox (3 new)**.

- **First visit to a BBS:** QtC asks whether to download all your personal messages or
  only the new ones (Chapter 7). After that it always fetches new messages only.
- **Already connected?** Click **🔄 Send / Receive** to check again without hanging up.
- **Once QtC has a message, the BBS counts it as read**, so it won't come down again on
  the next connect.

![On your first visit, QtC asks which messages to download](images/PY_PN.png)

QtC downloads only mail addressed to you. Bulletins have their own rules (Chapter 12).

The status bar shows the download as it goes, for example **Downloading 3 new
message(s)…** and then **3 / 7** while each one comes in. Over the radio a long message
can take a while. Let it finish.

## Reading a message

1. Click **📥 Inbox** in the folders.
2. Click a message in the list. It opens in the reading pane below.

Opening a message marks it read: the blue **●** goes away, the row is no longer **bold**,
and the folder's count goes down by one.

The top of the reading pane shows **From**, **To**, the **Subject** and the **Date**. The
body is in a fixed-width font, so tables and lined-up text look the way the sender typed
them.

From the keyboard: use **↑** / **↓** in the list, **Enter** to move into the body, and
**Esc** to go back to the list.

**Text too small?** Change **Message font size:** in **Settings → ⚙️ App**.

## Reading several at once

Hold **Ctrl** and click to pick single messages, or click one and **Shift**-click
another to pick everything in between. That's handy for deleting a batch.

**✓ Mark All Read** marks every message in your Inbox as read in one go. In **🔔
Notifications** the same button marks the notifications instead, and in a bulletin
folder it marks bulletins (Chapter 12).

## Answering a message

Select the message and click **↩ Reply**, press **Ctrl+R**, or right-click it and choose
**Reply**. The Compose window opens addressed to the sender. Chapter 10 covers writing and sending.

## Sorting the list

The newest messages are at the top, whichever BBS they came from. The Outbox is the
exception: it starts with the oldest, the order your messages are sent in.

Click a column header to sort by that column, and click it again to reverse the order.
A small arrow shows which column is in use. The narrow first column puts unread
messages on top. QtC remembers your choice for each folder; all bulletin categories
share one.

## Finding a message: 🔍 Search

The easiest way to find a particular message is to search for it.

1. Click **🔍 Search** under the list (or press **Ctrl+F**). A search bar opens above
   the list.
2. Type part of a callsign, a subject or a word from the message. The list updates as
   you type.
3. Use the list on the right of the search bar to pick where to look: **All folders**,
   or one folder (**Inbox**, **Drafts**, **Outbox**, **Sent**, **Notifications** or
   **Bulletins**).

QtC looks in the callsigns, the subject and the body. Click a result to open it; the
words you searched for are highlighted in the reading pane.

To go back to the normal list, click **✕** at the end of the search bar, or clear the
search box.

![A search, with the folder list open and the matches highlighted](images/Main_Search_Tropical_Folder_Dropdown.png)

## Deleting messages

Select one or more messages and click **🗑 Delete** (or press **Delete**). QtC asks
first, for example **Remove 3 messages from local storage?**

![QtC asks before it deletes a message](images/Message_Delete_Query.png)

Deleting removes the messages **from QtC only**. It never deletes anything on the BBS.
The BBS clears old mail out by itself, usually after about 30 days.

A message you delete in QtC doesn't come back on the next connect, because the BBS
already counts it as read.

## Notifications

The **🔔 Notifications** folder holds notes from QtC itself, for example a new bulletin
category on your Home BBS. They're marked with **🔔** in the list. Nothing in this
folder came over the radio, and nothing in it is ever sent.

Read and delete them the same way as mail.

## Line-art and odd characters

Most BBS text is plain ASCII and looks fine. A few bulletins, often in technical
categories, are drawn with old DOS box-drawing characters. With the normal setting they
show up as odd symbols.

To read one of those:

1. Open **Settings → ⚙️ App** and set **Character set:** to **CP437 (DOS graphics)**.
   **CP850 (DOS Latin-1)** is for older European text.
2. Click **OK**. The change takes effect right away, even while you're connected.
3. Read the bulletin in **💻 Terminal View** (Chapter 14).

The setting changes how QtC reads text as it arrives. Messages already downloaded stay as
they are. Set it back to **UTF-8 (default)** when you're done, so normal mail keeps
reading correctly.

## Next

Chapter 10 covers writing and sending mail.
