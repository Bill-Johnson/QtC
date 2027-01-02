# 4. Add your BBS

Every BBS you connect to gets an entry in the **BBS List**. Open it from **File → BBS List…**. Make one entry for
each BBS *and each way you reach it*. If you reach the same BBS by VARA FM at home and by
Telnet when you travel, that's two entries.

![The BBS List, with one entry](images/BBS_List_1_Entry.png)

As you add BBSes, and more ways to reach them, the list grows:

![BBS List with several entries: the same BBS appears once for each way to reach it](images/4_BBS_List_Several.png)

## Adding an entry

1. **File → BBS List…**.
2. Click **➕ Add**. The **Add BBS Entry** window opens.
3. Fill in the fields below, then click **OK**.

To change an entry later, select it and click **✏ Edit**. **🗑 Remove** deletes it (QtC
asks first). The table shows each entry's **Type**, **Name**, **Callsign**, **Freq**,
**BW**, **Host**, **Port** and **Notes**; click a column heading to sort by it.

![The Add BBS Entry window for a VARA HF BBS](images/Add_BBS.png)

### Fields every entry has

| Field | What to put |
|---|---|
| **Name:** | Any name that helps you, e.g. `Club BBS`. It's what you'll pick from the toolbar, which adds the callsign and transport by itself. |
| **Callsign:** | The BBS's callsign, **with its SSID** if it has one, e.g. `N0BBS-1`. Ask the sysop; the SSID matters, because `N0BBS` and `N0BBS-1` can be different stations. |
| **Transport:** | How you reach it. See "Which transport?" below. |
| **Page limit (OP):** | Leave it at **20**. See below. |
| **Notes:** | Anything you like: hours, sysop's name, frequency notes. |

The rest of the window changes with the **Transport** you pick.

## Which transport?

| You have… | Pick | Then read |
|---|---|---|
| An HF radio and VARA HF | **VARA HF** | Chapter 5.1 |
| A VHF/UHF FM radio and VARA FM | **VARA FM** | Chapter 5.1 |
| Any radio and the free Direwolf modem (1200 baud VHF, or 300 baud HF packet) | **Direwolf** | Chapter 5.2 |
| Any radio and UZ7HO SoundModem or QtSoundModem | **(Qt)SoundModem** | Chapter 5.3 |
| An internet connection, and a login from the sysop | **Telnet** | Chapter 5.4 |
| Data2G, Mercury or VardeFM | that modem's name | Appendix C |

**The BBS has to run the same mode.** A VARA FM BBS can't hear Direwolf packet, and the
other way round. Your sysop can tell you which modes and frequencies the BBS listens on.

### VARA HF / VARA FM fields

| Field | What to put |
|---|---|
| **Frequency (MHz):** | The BBS's frequency, for your reference, e.g. `14.105.000`. QtC doesn't tune the radio yet: set the frequency on the radio yourself. |
| **Bandwidth:** | VARA HF: **500** or **2300** Hz. Use what the BBS uses; ask the sysop. VARA FM sets Narrow or Wide in VARA FM itself, so set it there. |
| **Host:** | The computer that runs the modem. `127.0.0.1` means this computer, and is right for most people. |
| **Command port:** | VARA's command port: **8300** unless you changed it in VARA. The data port, one higher (**8301**), is shown beside it. |

### Direwolf and (Qt)SoundModem fields

| Field | What to put |
|---|---|
| **Host:** | The computer that runs the modem. `127.0.0.1` means this computer. |
| **AGW Port:** | The modem's AGW port: **8000** unless you changed it. |
| **Channel:** | Leave it at **0** for one radio. (Direwolf: the `CHANNEL` number. SoundModem: 0 = Modem A, 1 = Modem B.) |

Packet length, retries and PTT for packet are set in the modem, not in QtC.

### Telnet fields

| Field | What to put |
|---|---|
| **Host:** | The BBS's internet address or name, from the sysop. |
| **Port:** | The BBS's Telnet port, from the sysop. BPQ's usual one is **8010**. |
| **Username:** | Your BBS username, from the sysop. **On LinBPQ it is case-sensitive**: type it exactly as given. |
| **Password:** | Your BBS password. Tick **Show** to check what you typed. |

![A Telnet entry for a BBS on the local network](images/Telnet_BBS_Add.png)

Telnet sends your username and password **unencrypted** over the internet, so use a
password you don't use anywhere else. QtC keeps it in its settings file, which only your
own user account can read, on Windows and on Linux. (To keep it in the system keyring
instead, the Windows Credential Manager or your Linux desktop's keyring, see Appendix B.)

You can leave **Username** and **Password** empty. Then you log in by typing them
yourself, from Terminal view (Chapter 14).

## Page limit (OP)

Leave it at **20**. It makes the BBS pause every 20 lines on a slow radio link, so a long
list can't tie up the channel. Telnet entries never pause. To tune it, see Appendix B.

## Modem on another computer?

Leave **Host** at `127.0.0.1` if the modem runs on this computer. If it runs on another
PC in the shack, see Appendix B.

## Next

Chapter 5: set up your modem.
