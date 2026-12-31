# Appendix F. First time ever using a BBS?

Welcome! Here are a few BBSes that are very open to new users and happy to help you get
started. Real hams run them, and they'd like to hear from you.

It takes three steps:

1. **Pick a BBS** below that you can reach. Each one has a picture of the **Add BBS Entry**
   window, already filled in. Copy what you see (Chapter 4).
2. **Write your first message** to the sysop, the person who runs the BBS. There's one at
   the end of this page you can borrow.
3. **Click ⚡ Connect** (Chapter 7) and send it.

## Good to know first

- **Set your radio's frequency by hand.** QtC doesn't tune the radio yet. The
  **Frequency** box is just a reminder for you.
- **HF frequencies are USB dial**, in MHz, and times are in UTC.
- **These are just good places to start.** Most of these BBSes have more frequencies, times
  and modes than you see here. Once you're connected, ask the sysop what else they run.
- **For the HF ones, you need a General class license or higher** in the US.
- **No radio set up yet?** Go straight to N3MEL. All you need is the internet.
- **No answer?** That happens to everyone. The BBS may be busy, listening on another
  frequency, or out of range at that hour. Try again a little later.
- **Home BBS address** is listed for each one. You only need it if you make that BBS your own
  Home BBS: it goes in **My Station** (Chapter 3).

## K5DAT, Wisconsin: VARA HF

Lee runs this one in Shawano, Wisconsin. You don't need to ask first, just connect.

![Add BBS Entry filled in for K5DAT-1 on VARA HF](images/F_K5DAT.png)

| Frequency | Bandwidth | When (UTC) |
|---|---|---|
| 7.1032 | 500 | All day |
| 3.596 | 500 | 0000–1259 (night) |

**Home BBS address:** `K5DAT.#NEWI.WI.USA.NOAM`

## KJ5MIW, Oklahoma: VARA FM, VARA HF or Data2G

Adam runs this one, and new users can connect any time. If you're close enough, use VARA FM:

![Add BBS Entry filled in for KJ5MIW-1 on VARA FM](images/F_KJ5MIW.png)

Farther away? Use HF. Pick the modem below as the **Transport**, with one of these
frequencies:

| Frequency | Transport | Bandwidth | When (UTC) |
|---|---|---|---|
| 7.1032 | VARA HF | 500 | All day |
| 7.0973 | VARA HF | 500 | All day |
| 14.1065 | VARA HF or Data2G | 2300 | 1200–2359 (day) |

On HF, Adam's BBS listens on each frequency for 7 seconds, then moves to the next. Set the
retries in VARA HF to **15**, so it has time to come around and hear you.

**Home BBS address:** `KJ5MIW.OK.USA.NOAM`

## KC9MTP, Northwest Indiana: Data2G

This one is mine. I'm Bill, and I wrote QtC, so say hello and tell me how it's working for
you! Data2G is one of the newer modems in Appendix C.

![Add BBS Entry filled in for KC9MTP-1 on Data2G](images/F_KC9MTP.png)

| Frequency | Bandwidth | When (UTC) |
|---|---|---|
| 14.1065 | 2300 | 1200–2359 (day) |
| 3.587 | 2300 | All day, best at night |

**Home BBS address:** `KC9MTP.#NWIN.IN.USA.NOAM`

## N3MEL, Pennsylvania: Telnet, no radio needed

**Having a hard time connecting by radio?** Don't give up! Set up a Telnet login with
Glenn's BBS. You can learn QtC and send real mail there while you get help with your modem.

### Step 1: Make your login

1. Choose a password you don't use anywhere else, at least 4 characters long, and
   **write it down**.
2. In a web browser, open <https://n3mel-host.ddns.net>.
3. Enter your callsign and your new password, then click **Connect to Node**.

   ![The N3MEL sign-in page](images/F_N3MEL_Sign_In.png)

4. The web portal opens. Click **BYE** when you're ready to leave.

   ![The N3MEL web portal, with the BYE button outlined](images/F_N3MEL_Portal.png)

### Step 2: Add it to QtC

Fill in **Add BBS Entry** like this. In **Username** and **Password**, type exactly what you typed on
the web page. Capital and small letters matter.

![Add BBS Entry filled in for N3MEL-7 on Telnet](images/F_N3MEL.png)

**Home BBS address:** `N3MEL.#EPA.PA.USA.NOAM`

### While you're there, look around!

Glenn has put a lot of work into the web portal, and it's a great place to see what a packet
station can do. Go back any time and try these:

- **Node Guide** and **BBS Guide**, at the top of the page, explain the common commands.
- **BBS Mail** opens the BBS, so you can read messages right in your browser.
- **APPS** opens a menu of more applications to try.
- **Nodes**, **Routes** and **MHeard** show the other stations this one knows about or has
  heard.
- **NWS Live Reporting** and **Live Status** show weather reports and how the node is doing.
- **Sysop Chat** is green when Glenn is there to chat.

Hold your mouse over any button on the left for a second or two to see what it does.

---

## Your first message: "Hello world!"

When people learn to program, the first thing they do is make the computer print "Hello
world!" This is the BBS version. It's a small message, but when the answer comes back, you
know that everything works.

Click **✏ New Message**, fill it in like this, and click **OK**:

![A first message to K5DAT, ready for OK](images/F_Hello.png)

Here's the text to copy. Change the name, callsign and details to yours:

```text
Hello Lee!

My name is Pat, N0CALL, in Anytown, Ohio. This is my first time ever using a BBS, and yours is the first one I've connected to.

I'm using QtC with VARA HF on 7.1032, with 50 watts into a dipole.

Did this make it to you OK? Any tips for a beginner are welcome.

Thank you for running your BBS and letting new users like me on it!

73,
Pat, N0CALL
```

- **To (callsign):** the sysop's callsign, without the `-1` or `-7`.
- **@ Home BBS:** leave it blank. You're sending this on the sysop's own BBS, so it's already
  where it needs to be.

Your message waits in the Outbox. Click **⚡ Connect**, and when QtC asks to send it, say
yes. That's it: you've sent your first BBS message!

**Then come back for the answer.** Give the sysop a day or two, and connect again. The reply
goes to the Home BBS you set in **My Station** (Chapter 3). If you don't have one yet, use
the BBS you just connected to.

When it arrives, click **Reply** and keep it going. Downloading bulletins is fun, but
trading mail with other hams is what a BBS is for.

## Want one closer to home?

There are many more BBSes out there. **Appendix E** lists places to search for one, including
the U.S. BBS Search Portal, the TPRFN Hub Profiles and a map of stations.

Or ask your local club, or the groups in Appendix E. Say where you are, and which radio and
modem you have. Someone usually knows a BBS near you.
