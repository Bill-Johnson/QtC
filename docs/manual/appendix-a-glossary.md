# Appendix A. Glossary

Words you'll meet in QtC, on BBSes, and in modem programs, in plain terms.

**@ (at), distribution.** The part of an address after the `@`. On a personal message
it's the BBS the person collects mail from (`N0CALL@N0BBS`). On a bulletin it's the area
it goes to (`WX@USA`). See Chapter 10.

**AGW, AGWPE.** A way for a program like QtC to talk to a packet modem over a network
port. Direwolf and SoundModem offer it, usually on port 8000. QtC uses it for packet.

**ALC.** The radio's automatic level control meter. For digital modes, keep the audio
from the computer low enough that the ALC barely moves.

**AX.25.** The protocol packet radio uses to carry data between stations. Versions 2.0
and 2.2 exist; most BBSes use 2.0 (see `MAXV22 0`, Chapter 5).

**Bandwidth.** How wide a signal is. VARA HF runs at 500 or 2300 Hz; use what the BBS
uses.

**Baud.** The speed of a packet signal: 1200 baud on VHF/UHF FM, 300 baud on HF.

**BBS (bulletin board system).** A computer run by a ham that stores mail and
bulletins, and passes them on to other BBSes. You connect to it by radio or over the
internet.

**BID.** A bulletin's unique ID, which BBSes use so they don't pass the same bulletin
around twice.

**Bulletin (B).** A message to everyone, filed under a category, such as `WX`. See
Chapter 12.

**CAT.** Computer control of a radio over a cable. QtC can key the radio through CAT,
using flrig or Hamlib's rigctld (Chapter 6).

**Category.** The "To" of a bulletin: `WX`, `TECH`, `SALE` and so on. Each BBS carries its
own set.

**COM port, serial port.** The connection a PTT cable or interface uses. On Windows it's
`COM3` and so on; on Linux, `/dev/ttyUSB0` and so on.

**Connect.** Bringing up a link to the BBS. Over the radio, the modem calls the BBS and
the BBS answers.

**Control operator.** The licensed ham responsible for a station's transmissions,
including automatic ones like Mail-Call. That's you.

**Direwolf.** A free software packet modem for Windows and Linux (Chapter 5).

**Forwarding.** BBSes passing mail and bulletins to each other, so a message can travel
far beyond the BBS it was posted on.

**Hierarchical address (HA).** A BBS's full address, from local to worldwide: for
example `N0BBS.#REGION.ST.USA.NOAM`. Your Home BBS is entered this way (Chapter 3).

**Home BBS.** The one BBS you collect your mail from, and where QtC fetches bulletins
and runs Mail-Call.

**Interface.** The box between the computer and the radio that carries the audio and
the PTT, such as a Digirig or a SignaLink. Many have their own sound card.

**KISS.** Another way for programs to talk to a packet modem. QtC uses AGW instead.

**LC, LM, L>.** BBS commands: list the bulletin categories, list your own messages, and
list the messages to a category or callsign (Chapter 14).

**Mail-Call !!!** QtC's scheduled connects to your Home BBS (Chapter 13).

**Modem.** The program that turns data into sound for the radio and back. Chapter 5 and
Appendix C cover the ones QtC works with. QtC talks to the modem; the modem talks to the radio.

**Node.** The part of a BBS station that handles connections and links to other
stations. Some logins land at the node first; type `bbs` to reach the mail system.

**OP, page limit.** How many lines the BBS sends before pausing to ask if you want more
(Chapter 17).

**Outbox.** Messages you've written that haven't been sent yet. They go out on your next
connect (Chapter 10).

**Packet.** Data sent in short blocks over the radio, each checked and resent if it
didn't arrive. Also the general name for AX.25 packet radio.

**Personal (P) message.** Mail to one person.

**Prompt.** The line where the BBS waits for your next command, often ending in `>`, such
as `de N0BBS>`.

**PTT (push to talk).** What switches the radio to transmit. The modem, QtC, or a VOX
interface can do it (Chapter 6).

**QTH.** Your location, usually town and state.

**RTS, DTR.** The two control lines on a serial port that interfaces use for PTT. Most use
RTS.

**S/N (signal-to-noise ratio).** How far the signal stands above the noise. Higher is
better; VARA shows it during a session.

**Scanning.** Many HF BBSes cycle through several frequencies, listening on each for a
short time.

**SoundModem, QtSoundModem.** Free packet modems with a window you set up with the mouse
(Chapter 5).

**SSID.** A number after a callsign, like the `-1` in `N0BBS-1`, so one station can run
several services. A BBS may use one or none; use exactly what the sysop gives you.

**Sysop.** The ham who runs the BBS.

**Telnet.** Connecting to a BBS over the internet instead of the radio.

**Tombstone.** QtC's note that you've already seen or skipped a bulletin, so it isn't
offered again.

**Traffic (T) message.** A formal message for the National Traffic System (NTS), such as
a radiogram. Chapter 10 explains where QtC stands on these.

**VARA.** Commercial HF and FM modems (VARA HF, VARA FM) widely used for BBS and Winlink
connections. They run unregistered, more slowly, until you buy a license.

**VOX.** Voice-operated transmit: the radio or interface keys itself when it hears audio.
Simple, but slower to key than a PTT line.

**White Pages.** The BBS network's directory of which BBS each ham uses as Home. It's how
mail finds you when the sender doesn't know your Home BBS.

**YAPP.** The file-transfer method packet BBSes use. QtC can download files with it
(Chapter 15).
