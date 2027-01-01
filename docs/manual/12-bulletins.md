# 12. Bulletins

This chapter covers bulletins: what they are, how to pick the ones you want, and how
QtC downloads them without tying up the BBS or the frequency.

## What a bulletin is

A bulletin is a message to everyone, not to one person. It's filed under a
**category** such as `WX` (weather), `TECH` or `SALE`, and sent to an area, for
example `WX@USA`. BBSes pass bulletins along to each other, so one posted in Texas can
reach your BBS in Indiana. Each BBS keeps them for a few weeks (often about 30 days),
then deletes them.

Your personal mail always comes down when you connect (Chapter 9). Bulletins don't. You
choose the categories you want, and QtC only fetches those.

## Home BBS only

QtC fetches bulletins **only from your Home BBS**, the one you set on the **My
Station** tab (Chapter 3). When you connect to any other BBS, QtC gets your mail and
leaves the bulletins alone.

Why: most bulletins are on every BBS. If QtC collected them everywhere you connect,
you'd download the same large bulletins again and again from every BBS you visit, and
tie up each BBS and its frequency while you do it. Many BBSes share one frequency, so
that adds up quickly.

**Can I reach it more than one way?** Yes. "Home BBS only" means one BBS, not one kind of
connection. If your BBS List has entries for your Home BBS over the radio and over Telnet,
bulletins come down on whichever one you connect with. A bulletin you already have isn't
downloaded again, as long as the entries use the same callsign and SSID.

**No Home BBS yet?** Then the **📋 Bulletins** settings tab is grayed out and shows
**Set a Home BBS on the My Station tab to use bulletins.** That's on purpose. Find the
BBS you want to stay with first (Chapter 3). Until then you can still read bulletins by
hand in the **Terminal** view (Chapter 14): `L> WX` lists the `WX` bulletins and
`R 1234` reads message 1234.

## Setting up bulletins

Open **File → Settings…** and click the **📋 Bulletins** tab.

![The Bulletins tab before the category list has been fetched](images/Bulletins_Tab.png)

### 1. Get the category list

Each BBS carries its own set of categories. QtC asks your Home BBS for the list (the
BBS command `LC`) and shows it under **Available categories on N0CALL — tick to
subscribe:**, with the BBS's call where N0CALL is. The number beside each category is
how many bulletins the BBS holds in it right now.

You usually don't have to do anything for this step:

- **First connect to your Home BBS:** QtC fetches the list by itself (Chapter 7). It does
  this even if bulletins are turned off, so the list is ready when you open this tab.
  Nothing downloads yet.
- **After that:** while **Check for new bulletins on connect** is on, QtC fetches the list
  again every 10 days, on a normal connect to your Home BBS.
- **🔄 Refresh now** fetches it straight away. If you're not connected, QtC connects to
  your Home BBS, fetches the list and hangs up. The toolbar then goes back to the BBS you
  had picked. While it's connecting, the button reads
  **✖ Cancel**. If you're already connected to your Home BBS, it just fetches the list.
  If you're connected to a different BBS, QtC asks you to disconnect first.

  If you can reach your Home BBS more than one way, QtC uses the one picked in the toolbar.
  If the toolbar is on another BBS, it uses the **Connection:** in **Settings → 📬
  Mail-Call !!!**, even with Mail-Call turned off. If you've never set that, it asks. To
  set it, open that tab, check the connection it shows, and click **OK**.

The line beside the button says when the list was last fetched, for example **Last
checked: 2026-12-20 14:05 UTC**, or **Last checked: never**.

![Close-up: when the list was last fetched, and the Refresh now button](images/Bull_Refresh_Subbed.png)

**Why every 10 days?** A BBS deletes bulletins after about 30 days. A quiet category
can be created and emptied between two checks, and QtC never lists a category that is
empty at the time. Ten days keeps the list close to what the BBS actually has, without
asking every time you connect.

### 2. Tick what you want

1. Tick **Check for new bulletins on connect**. This is the main switch. While it's off,
   QtC downloads no bulletins at all.
2. Tick each category you'll actually read.
3. Click **OK**.

![The main switch, still off](images/Bull_Check_Off.png)

![The Bulletins tab with the category list filled in and three categories ticked](images/Bull_Check_On_With_Subs.png)

Read the **⚠️ Be kind to your sysop and the frequency** box. Every ticked category
comes down each time you connect to your Home BBS. On a slow or weak link a big batch
can take a very long time, and the BBS and the frequency are tied up the whole while.
Start with one or two categories. You can always tick more later.

A category shown with **?** instead of a number is one you've ticked that had no
bulletins at the last check. Leave it ticked if you want the next ones. Un-tick it to
stop following it.

## What happens when you connect

When you **⚡ Connect** to your Home BBS from **📬 Mail View**, QtC does your personal
mail first, then the bulletins, then your Outbox.

For bulletins, QtC asks the BBS for one page of each ticked category (the BBS command
`L> WX`, for example) and compares it with what you already have. The status line shows
**Checking bulletins…**. If nothing is new, it says **No new bulletins.** and moves on.

### Your first check: only the newest few

The first time QtC checks bulletins on your Home BBS, it doesn't hand you weeks of
backlog. It keeps only the newest **2 per category on VARA HF or packet**, or **3 on
faster links such as VARA FM or Telnet**, and marks the older ones as already seen.
After that, each check offers only what's new since the last one. As the Bulletins tab
puts it: *RF just isn't 1 Gb/s fiber, and both the BBS and the frequency are shared
with other ops.*

### Choosing what to download

When there are new bulletins, QtC shows the **New Bulletins Available** window.

![The New Bulletins Available window, with bulletins in three categories](images/Connect_Bull_Download_Selector_Telnet.png)

- The top line gives the totals, for example **5 new bulletin(s) found across 2
  category(s) — 8,412 bytes total**.
- Each bulletin is listed under its category with its number, date, size, sender and
  subject. They all start ticked.
- **Selected:** shows how many bytes you've picked. When the modem has reported the link
  speed, it also estimates the time, for example **est. 3m 12s at 350 bps**.
- **✓ Select All** and **✗ Select None** tick or clear the whole list.

Then click one of these:

- **📥 Download Selected** downloads the ticked bulletins. The status line counts them
  as they come in.
- **⏭ Skip These Bulletins** downloads nothing and goes on to your Outbox.

![Downloading the fourth of eight bulletins](images/Bull_Download_Progress_4_of_8.png)

**Skipping is for good.** Any bulletin you un-tick, or skip with the button, is marked
as seen and isn't offered again on later connects (the button's tooltip says so too). That stops QtC asking about the same
bulletins every time. If you change your mind, see **Getting a skipped bulletin back**
below.

The window warns that bulletins can be large: at slow speeds, a big batch can run past
the BBS's session time limit and get cut off. Pick what you need.

**Mail-Call** (Chapter 13) runs with nobody at the radio, so it skips this window and
downloads every new bulletin in your ticked categories.

## Reading bulletins

Bulletins go in the **📋 Bulletins** folder, with one **📄** subfolder per category.
A category's folder appears after its first bulletin comes down. New ones are counted
the same way as mail, for example **📄 WX (2 new)**, and **📋 Bulletins (3 new)** shows
the total.

![Close-up: the Bulletins folder and its new category folders](images/Bull_New_Folders_Added.png)

![The Bulletins folder, listing new bulletins from every category](images/Bull_Main_Folder_Listing.png)

![The WX folder, with three unread bulletins](images/Bull_WX_Sub_Folder.png)

![The WX folder, with a bulletin open in the reading pane](images/Bull_WX_Read.png)

Click a category, then a bulletin. The top of the reading pane shows the **Category**
(with its area, such as `WX@USA`), **From**, **Subject** and **Date**. Reading and
moving around with the keyboard work the same as in the Inbox (Chapter 9). Opening a
bulletin marks it read.

To answer the person who wrote it, click **↩ Reply** (or press **Ctrl+R**). It goes to
them as personal mail, not to everyone (Chapter 10).

**✓ Mark All Read** marks only what you're looking at: in a category folder such as
**📄 WX**, it marks that category's bulletins; in **📋 Bulletins** itself, it marks all of
them. Your Inbox isn't touched.

To find a bulletin, use **🔍 Search** and set the scope to **Bulletins** (Chapter 9).

**Line art looks wrong?** Some bulletins use old DOS box-drawing characters. See
**Character set** in Chapter 9.

## Deleting bulletins

Select one or more bulletins and click **🗑 Delete** (or press **Delete**). QtC asks
**Remove … from local storage?** before it deletes anything.

Deleting removes the bulletin from your computer only; it stays on the BBS for everyone
else. QtC also remembers it, so it won't download it again.

## New categories

Sometimes a BBS starts carrying a new category. When QtC fetches the list and finds
one that wasn't there last time, it puts a notice in **🔔 Notifications**, for example
**New bulletin category on N0CALL: TECH**. The notice says how many bulletins the
category holds and how to follow it: open **Settings → 📋 Bulletins** and tick it.

![A new-category notice in the Notifications folder](images/12_New_Category_Notice.png)

New categories always arrive **un-ticked**. QtC never adds one for you.

## Getting a skipped bulletin back

Skipped one by mistake? At the bottom of the **📋 Bulletins** tab, under **Recover a
lost bulletin**, click **🔄 Reset bulletin check state for N0CALL…** (your Home BBS's
call is in the button). QtC asks you to confirm.

A reset does two things:

- It forgets every bulletin you skipped or deleted on your Home BBS, so the ones still
  on the BBS can be offered again.
- It treats your next check like your first one: only the newest few per category, so
  you aren't handed the whole backlog at once.

Your downloaded bulletins, mail and contacts stay as they are. A bulletin the BBS has
already deleted can't come back, so reset soon if you want one.

## Sending a bulletin

Writing a bulletin is covered in Chapter 10. Put the category and area in **To**, for
example `WX@USA`, and pick **Bulletin (B)** as the type.

## Next

Chapter 13 covers Mail-Call !!!, which connects for you on a schedule and can bring your
bulletins down while you're away.
