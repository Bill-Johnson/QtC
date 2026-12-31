# 3. First start: My Station

The first time you start QtC, it says **Welcome to QtC!** and opens the **Settings**
window for you. You can open it again any time from **File → Settings…**.

Settings has five tabs: **👤 My Station**, **🎙️ PTT**, **📋 Bulletins**,
**📬 Mail-Call !!!** and **⚙️ App**. To get on the air you need the first two, plus an
entry in the **BBS List**, which has its own window (Chapter 4). This chapter covers **👤 My Station**.

![Settings, My Station tab, with Callsign and Name filled in](images/My_Station_Minimal.png)

## The fields

| Field | What to put | Example |
|---|---|---|
| **Callsign:** | Your callsign. Add an SSID only if your BBS sysop asked you to use one. | `N0CALL` |
| **Name:** | Your first name, the way you sign on the air. | `Bill` |
| **QTH:** | Your town and state. Optional. | `Anytown IN` |
| **Zip/Postcode:** | Optional. | `12345` |
| **Home BBS:** | Only if you already have one: the full address of the BBS where your mail is delivered (see below). Otherwise leave it blank for now. | `N0BBS.#NIN.IN.USA.NOAM` |

The first time you connect to a BBS, it asks you to register: your name, and on many
BPQ systems your QTH, zip code and Home BBS too. QtC answers those questions for you from
this tab, so fill in **Callsign** and **Name** (and QTH and zip if you like) before your
first connect. Anything left blank is skipped, or gets a blank answer if the BBS insists on
one.

Your callsign is always sent in capital letters over the radio, however you type it.

## Your Home BBS

Your **Home BBS** is the one BBS where your mail is delivered and where you pick it up.
Other hams address mail to you "at" it, and BBSes forward it there.

**If you already have a Home BBS, enter it.** If you're new to BBSes, **leave Home BBS
blank for now.** Connect to a few BBSes first and find the one you can reach most
reliably, often your nearest one, or the one your club or ARES group uses. Then make that
your Home BBS and stay with it.

Why wait? When you register a Home BBS, the BBS shares it with the rest of the network
(the **White Pages**), so mail for you anywhere gets forwarded there. Changing it often
leaves stale entries around the network, and mail can go to a BBS you no longer use.

**Pick once, pick well.**

QtC treats your Home BBS specially:

- **Bulletins** are only fetched from your Home BBS (Chapter 12). That keeps your
  airtime, and everyone else's, down.
- **Mail-Call !!!**, the scheduled mail check, only calls your Home BBS (Chapter 13).

Until you set a Home BBS, bulletins and Mail-Call !!! stay off, and their settings are
grayed out. Your personal mail works the same either way.

QtC recognizes your Home BBS by its base callsign. `N0BBS.#NIN.IN.USA.NOAM` here matches
a BBS List entry with callsign `N0BBS-1`, `N0BBS-4` and so on.

Once you've chosen your Home BBS, **👤 My Station** looks like this:

![Settings, My Station tab, with every field filled in](images/My_Station_fully_filled.png)

## Hierarchical addresses (HA)

`N0BBS.#NIN.IN.USA.NOAM` is a **hierarchical address**. Read it from right to left, the way
you would read a postal address from the bottom up:

| Part | Means |
|---|---|
| `NOAM` | North America |
| `USA` | United States |
| `IN` | Indiana |
| `#NIN` | a region within the state (here, northern Indiana); regions start with `#` |
| `N0BBS` | the BBS itself |

BBSes use it to forward mail to the right place. You don't have to memorize anything:

- **Ask your sysop** for the Home BBS address. It's a one-line answer.
- Or look at a message on the BBS. The BBS's own address appears in the headers of mail
  it has forwarded.

If you enter only a plain callsign like `N0BBS`, mail on that BBS still reaches you, but
mail from farther away may not find you. Enter the full address once you have it.

To learn more, and to see real BBS hierarchical addresses, see Appendix F.

## Next

Click **OK** to save. Then open **File → BBS List…** to add the BBS you'll connect to
(Chapter 4).
