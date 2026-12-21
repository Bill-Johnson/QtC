# 11. Address Book

The Address Book saves the people you write to: their callsign, name, where they live,
and their Home BBS. Once someone is in it, Compose fills in their Home BBS for you.

Open it from **File → Address Book…**, or with **👤** beside **To (callsign):** in the
Compose window.

![The Address Book with six contacts, most-used first](images/Address_Book.png)

## Add a contact

There are two ways.

**From the Address Book:**

1. Click **+ Add Contact**.
2. Fill in the **Add Contact** window:

   | Field | Example |
   |---|---|
   | **Callsign:** | `N0CALL` (required) |
   | **Name:** | `Bob Novak` |
   | **City/St:** | `Flint, MI` |
   | **Home BBS:** | `N0BBS.#SEMI.MI.USA.NOAM`, or just `N0BBS` |

   ![The Add Contact window](images/Address_Add_Contact.png)

3. Click **OK**.

**While writing a message:** type a callsign that isn't in your Address Book yet, and
**+ save to address book** appears under the fields. Click it, fill in the rest, and click
**OK**. The callsign and anything in **@ Home BBS:** are already filled in.

![+ save to address book under the fields, for a callsign that isn't saved yet](images/Address_Add_To_Book.png)

Only the callsign is required. The Home BBS is the useful part: it tells your BBS
exactly where to send the mail.

## Use a contact in Compose

You don't have to open the Address Book to use it:

- **Type the callsign** in **To (callsign):**. If it's in the Address Book, **@ Home
  BBS:** fills in by itself.

  ![Typing K8NEW fills in @ Home BBS from the Address Book](images/Address_Auto_HomeBBS.png)
- **Click ▾** beside **To** for your five most-used contacts, with their names and towns.

  ![The ▾ menu with the five most-used contacts](images/Address_Top_5.png)
- **Click 👤** to open the whole Address Book, then **Select** beside the person you want.
  **To** and **@ Home BBS** are filled in, and the cursor moves to **Subject**.

  ![Opened from Compose, each row has a Select button](images/Address_Select_from_compose.png)

  ![Compose after Select: To and @ Home BBS filled in](images/Address_After_Select.png)

## Most-used first

Every time a message to someone goes out, that contact moves up. The Address Book list
and the **▾** menu both put the people you write to most at the top, so your regulars are
always a click away.

## Find, edit and delete

- **Find:** type in the search box at the top: part of a callsign, a name, a city or a
  state. The list narrows as you type.

  ![Typing k narrows the list to the four contacts with a k in them](images/Address_Find_K.png)

  ![Typing mi finds the contact in Michigan, and Mike](images/Address_Find_MI.png)
- **Edit:** click **Edit** on the person's row, or double-click the row.
- **Delete:** click **Delete** on the row. QtC asks first.

Deleting a contact doesn't touch any mail to or from them.

## Where it's kept

Your contacts are stored with your mail, on your computer only, in the file
`messages.db`:

- **Windows:** `%APPDATA%\qtc\data\messages.db`
- **Linux:** `~/.local/share/qtc/data/messages.db`

Upgrading QtC keeps them. Appendix D has more on QtC's files and backing them up.

## Next

Part 3 starts with Chapter 12, bulletins.
