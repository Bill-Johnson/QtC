# 6. Keying the radio (PTT)

**PTT** (push-to-talk) is what puts the radio into transmit. Something has to press it
when the modem sends. Depending on your modem, that's QtC, the modem, or the radio itself.

| Modem | Who keys the radio | QtC's **🎙️ PTT** tab |
|---|---|---|
| VARA HF | **QtC** (VARA HF tells QtC when) | **COM Port** or **CAT** |
| VARA FM | **VARA FM itself** (its own PTT setting), or QtC if you prefer | **None**, or QtC's: never both |
| Direwolf / SoundModem | **the modem** (set in its config) | **None** |
| Data2G / Mercury / VardeFM | usually the modem; QtC can if you prefer | **None**, or QtC's: never both |
| Telnet | nobody: no radio | **None** |
| Any modem with VOX, or a SignaLink | **the interface**, from the audio | **None** |

If you're not on VARA HF and don't use CAT, you can usually set **PTT Mode** to
**None (VOX / disabled)** and skip to Chapter 7.

## VARA HF: QtC keys the radio

VARA HF has no PTT setting of its own. When it's ready to transmit, it tells the program
connected to it (QtC, Winlink Express, VARA Terminal, a BBS) with a **PTT ON** message, and
**PTT OFF** when it's done. That program keys the radio. With QtC, that means QtC's
**🎙️ PTT** tab must be set to **COM Port** or **CAT**, or the radio never transmits and the
connect fails with no answer from the other station.

The exception is a VOX interface such as a SignaLink: it keys from the audio, so PTT Mode
stays **None**.

## VARA FM: VARA keys the radio

VARA FM has its own PTT setting: in VARA FM, **Settings → PTT**. Pick **COM** and your
interface's port and pin (or **CAT**, or **VOX** for a SignaLink), and VARA FM keys the
radio by itself. Leave QtC's **PTT Mode** at **None**.

![VARA FM's PTT window, with COM selected](images/VaraFM_PTT_COM.png)

**On Linux,** VARA FM runs under Wine or CrossOver, and its PTT list only shows COM ports.
Appendix B.6 shows how to give your interface a COM number.
`[CHECK: Bill tries the Wine COM-port setup on a few machines before v1]`

QtC can key the radio for VARA FM instead, the same way it does for VARA HF: set VARA
FM's PTT to **VOX**, so VARA FM leaves the port alone, and set QtC's **PTT Mode** to
**COM Port** or **CAT**. Do one or the other, **never both**: two programs can't hold the
same COM port.

![VARA FM's PTT window, with VOX selected](images/VaraFM_PTT_VOX.png)

**Linux users:** letting QtC key the radio is the easy way. QtC opens your interface
under its Linux name, so you don't have to give Wine a COM port (Appendix B.6).
`[CHECK: Windows vs Linux PTT timing test before v1; put the result here as proof]`

## VARA Terminal's PTT setting doesn't affect QtC

VARA Terminal, the small terminal program that comes with VARA, has its own PTT settings
(**Settings → PTT** in VARA Terminal). Those only apply while **VARA Terminal** is the
program using VARA. QtC doesn't read them. If you set up your radio with VARA Terminal
first, copy the same port and pin into QtC's **🎙️ PTT** tab:

| VARA Terminal | QtC's **🎙️ PTT** tab |
|---|---|
| **PTT Via: COM**, **Port:** COM7, **PTT Pin:** RTS | **PTT Mode:** COM Port (RTS / DTR), **Serial port:** COM7, **PTT signal:** RTS |
| **PTT Via: CAT** (brand, model, port, baud) | **PTT Mode:** CAT via flrig or rigctld (Appendix B) |
| **PTT Via: VOX/RA-Board** | **PTT Mode:** None |

![VARA Terminal's PTT window: COM, port COM7, pin RTS](images/6_VARA_Terminal_PTT.png)

**Close VARA Terminal before you connect with QtC.** Only one program can use VARA at a
time, and VARA Terminal also holds the COM port open.

![Settings, PTT tab, as it first opens: PTT Mode None](images/PTT_Screen_Default.png)

![The PTT Mode list open, showing its four choices](images/PTT_Options.png)

## COM Port (RTS / DTR): Digirig and similar

Most sound card interfaces with a PTT line (Digirig, and many others) key the radio from a
signal on a USB serial (COM) port.

1. Plug the interface in. **File → Settings… → 🎙️ PTT**.
2. **PTT Mode:** **COM Port (RTS / DTR)**.
3. **Serial port:** pick your interface's COM port (for example **COM5**). Plugged it in
   after opening Settings? Click **🔄 Refresh**.
4. **PTT signal:** **RTS** for a Digirig. Some interfaces use **DTR**; check its manual.
5. Click **🔴 Test PTT (1 second key)**. The radio should transmit for one second.

**Which COM port is it?** Open Windows **Device Manager** and expand **Ports (COM &
LPT)**, then unplug and re-plug the interface to see which entry comes and goes. Some
interfaces (CP2105 dual-port chips, including some Digirig models) show **two** ports:
PTT is usually on the **Standard** one, not the **Enhanced** one.

![Device Manager, with the interface on COM13](images/6_Device_Manager_COM.png)

**Only one program can use a COM port at a time.** Close VARA Terminal, and set VARA FM's
own PTT to something else, before testing here or connecting.

QtC sets both PTT lines off *before* it opens the port, so starting QtC doesn't key your
radio.

## Radio keyed over CAT?

Many newer radios with a built-in USB sound card (IC-705, X6100 and others) are keyed by a
CAT command instead of a COM port line. QtC does that through **flrig** or Hamlib's
**rigctld**: set **PTT Mode** to **CAT via flrig** or **CAT via Hamlib rigctld**, then
follow the steps in Appendix B.

## The 35-second safety release

Whenever QtC keys the radio, by COM port or by CAT, it watches the time. If the radio has
been keyed for more than **35 seconds** without the modem asking for PTT off, QtC
releases it and tells you. If QtC can't unkey the radio at all, it warns you to check the
radio at once. With CAT, QtC also checks that the radio really did unkey.

Most modems transmit for only a few seconds at a time; Mercury's slowest rounds run up to
30 seconds. When one transmission runs longer than the modem normally needs (20 seconds;
31 for Mercury), QtC leaves a **Note: long transmission** line in the **Debug** view.
Nothing stops. It's a hint to check the modem's settings and the cables.

**Stray RF is the usual cause.** RF getting into the audio, USB or serial cables can
knock out the interface's USB port, or garble the modem's PTT off, and leave the radio
stuck in transmit. It happens with many programs, not just QtC. If you see the 35-second
message, or the long-transmission note, more than once, look at RF first: snap-on ferrite chokes on the USB and audio
cables, a good ground, the antenna farther from the shack, or less power. Chapter 16 has
more.

## If Test PTT doesn't key the radio

Chapter 16 has the full list. The common ones:

- Wrong COM port, or the other port of a dual-port interface.
- RTS when the interface wants DTR (or the other way round).
- Another program holds the port (VARA Terminal, VARA FM's own PTT set to the same COM
  port, a logger, a second copy of a modem).
- The interface's driver isn't installed (Device Manager shows a yellow warning).
- CAT: flrig or rigctld not started, or the wrong port number.

## Next

Chapter 7: your first connect.
