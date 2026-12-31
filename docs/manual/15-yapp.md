# 15. Downloading files (YAPP)

Many BBSes keep a **Files** area: frequency lists, net schedules, how-to guides, small
programs. QtC can download them over the radio with **YAPP**, the file-transfer method
packet BBSes have used since the 1980s.

QtC can download files. It can't upload them yet.

## What you need

- **A radio connection.** YAPP over Telnet doesn't work reliably, so use a radio
  connection for file downloads. (Over Telnet you can still show a text file with
  `read`, below.)
- **The Terminal view** (Chapter 14). Downloads are started from there.
- **A BBS that offers files.** Not every BBS has a Files area.

## 1. See what's there

1. Press **F3** for the **💻 Terminal View** and **⚡ Connect** to the BBS.
2. Click the **Files** quick button (or type `files`).

The BBS lists its files, one per line, with each file's size in bytes:

![The Terminal view after clicking Files: seven files, each with its size in bytes](images/15_Files_List.png)

You'll need the exact name of the one you want. Upper and lower case matter on some BBSes.

**Easiest way to get the name right: copy it.** Drag across the file name in the
Terminal view, right-click it and choose **Copy** (or press **Ctrl+C**). Then paste it with
**Ctrl+V** where the name is needed.

![A file name selected in the Terminal view, with Copy in the right-click menu](images/15_Copy_File_Name.png)

### Just want to read a text file?

You don't need YAPP for that. Click **Read**, type the file name after `read `, and press
**Enter**. The BBS shows the file in the Terminal view, and a long file pauses like any
listing (**⏎ CR** for more, **A** to stop).

![The Read button, and the file NETS.txt shown on screen](images/15_Read_Button.png)

You can also type the whole command yourself, without the button:

![The command read YAPP_HELP.txt typed by hand, and the file on screen](images/15_Read_Typed.png)

The file isn't saved to your computer, but this works over Telnet too. To keep a copy,
select the text in the Terminal view and paste it into a text editor. Better Telnet file
downloads are on the list for a future version.

## 2. Download it

1. Click **📁 File Download - YAPP**, at the top right of the Terminal view.
2. In the **Get File via YAPP** window:
   - **Filename:** type or paste the name exactly as the `files` list showed it.
   - **Save to:** the folder to save it in. The first time, that's QtC's own downloads
     folder (Appendix D). Click **Browse…** to pick another, and QtC remembers it for next
     time.
3. Click **OK**.

![Get File via YAPP with the file name filled in](images/15_Get_File.png)

The first time, **Save to:** shows QtC's own downloads folder. On Windows:

![Get File via YAPP on Windows, with QtC's downloads folder](images/15_Get_File_Default_Win.png)

On Linux:

![Get File via YAPP on Linux, with QtC's downloads folder](images/15_Get_File_Default_Linux.png)

**File names with spaces can't be downloaded.** BPQ BBSes, the most common kind, can't
send them, and QtC tells you so before it asks the BBS. Ask the sysop to rename the file, or use
`read` to show it on screen.

### Once it starts, it can't be stopped

Over the radio, QtC asks **Start file download?** first:

> **A file download cannot be stopped once it starts.** The BBS sends the whole of
> the file, and the session cannot be used until it has finished. On a slow link that
> can be many minutes of airtime: about 7 minutes for a 5 KB file at 300 baud.

That's how the BBS works, not a QtC choice. When the download starts, the BBS hands
the whole file to the radio link at once. Even if QtC asks it to stop, everything
already queued still goes out, and the BBS's prompt comes after it. So **check the
size in the `files` list before you click Download**, and think about how long it
will take on your link.

Click **Download** to go ahead, or **Cancel** to send nothing.

## 3. While it downloads

QtC asks the BBS for the file and shows **Waiting for the BBS to send …** in the status
line. Over the radio it can take a little while before anything happens. The Terminal
view then counts the bytes as they arrive, for example:

```
[YAPP] 508/925 bytes  (54%)
```

**Abort** stays grayed out during a download, for the reason above. Let it finish.

When it's done:

```
[YAPP] ✓ Saved: …/downloads/QTC_README.txt
```

and the status line says **File saved: QTC_README.txt**. The BBS prompt comes back,
and you can carry on typing commands or disconnect.

![A finished download: the byte count, the Saved line, and File saved in the status line](images/15_Download_Done.png)

**Already have a file with that name?** QtC never overwrites it. It saves the new one
as `QTC_README_1.txt`, then `_2` and so on.

## When it doesn't work

| What you see | What it means |
|---|---|
| The BBS says the file wasn't found | Check the name against the `files` list, including upper and lower case and the ending (`.txt` and so on). Names with spaces can't be downloaded. |
| **YAPP: timed out waiting for ENQ — BBS may not support YAPP or filename was not found** | The BBS never started sending. It may not offer YAPP downloads, or the name is wrong. |
| **[YAPP] Error: …** in the Terminal view and **YAPP transfer failed** in the status line | The transfer broke off, usually because the link dropped. Nothing is saved; a half-finished file is thrown away. Try again when the path is better. |

Over Telnet a YAPP download usually fails partway. Use a radio connection, or `read`
for text files.

The **Debug** view (Chapter 16) shows every step of the transfer, which helps if you
need to ask for help.

## Next

Part 4 starts with Chapter 16, Troubleshooting.
