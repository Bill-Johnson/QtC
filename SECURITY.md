# Security Policy

QtC is a free, volunteer project with one developer. Security reports are
welcome and are taken seriously.

## Supported versions

Only the latest release gets security fixes. If a problem is found, the
fix comes in a new release; older releases are not patched.

| Version | Security fixes |
|---|---|
| Latest release ([Releases page](https://github.com/Bill-Johnson/QtC/releases/latest)) | Yes |
| Anything older | No: please update |
| `dev` branch | Test snapshot; reports welcome, fixes go into the next release |

## Reporting a vulnerability

**Please don't report security problems in a public Issue or Discussion.**

Use GitHub's private reporting instead: open the
[**Security** tab](https://github.com/Bill-Johnson/QtC/security) and press
**Report a vulnerability**. Only you and the developer can see the report.

Please include:

- the QtC version (**Help → About QtC**) and your operating system
- the modem or connection (Telnet, VARA HF / FM, Direwolf, …)
- what someone could do and how, step by step if you can
- a Debug view log if it helps (**View → Debug View**). Remove passwords
  and anything else private first.

What to expect: an acknowledgement within about a week, and a fix in a
new release as soon as it's ready, with credit in the release notes if
you'd like it. This is a hobby project, so please allow some time.

## What QtC can and can't protect

Amateur radio has limits that no client can change. Please read these
before reporting.

- **Radio traffic is never encrypted.** Amateur radio rules (for example,
  FCC Part 97 in the US) don't allow messages to be encrypted or their
  meaning hidden. Anything you send or read over the air can be heard by
  anyone, and mail on a BBS can usually be read by other users and the
  sysop. Don't send anything private over a BBS.
- **Telnet logins are unencrypted.** BBS Telnet ports send your username
  and password in plain text, and QtC can only send them the way the BBS
  accepts them. QtC shows this under every Telnet login. Use a password
  you don't use anywhere else.
- **Your settings and mail stay on your computer.** QtC keeps them in
  `~/.local/share/qtc/` on Linux and `%APPDATA%\qtc\` on Windows. On Linux
  that folder is readable only by your account. Telnet passwords are kept
  in QtC's settings file, or in Windows Credential Manager or your
  desktop's keyring if you tick **Store Telnet passwords in the system
  keyring** (**Settings → App**).
- **QtC talks only to what you set up.** It connects to the BBSes in your
  BBS List (a Telnet BBS may be on the internet), your modem software,
  and flrig or rigctld if you use CAT PTT. Nothing else. There's no telemetry and no automatic
  update check. The Help menu's links open in your web browser.

## Checking a download

Every release has a `.sha256` file next to each download. To check the
file you downloaded (`<version>` is the release, for example `0.16.2-beta`):

- **Linux:** `sha256sum -c QtC-<version>.tar.gz.sha256`
- **Windows (PowerShell):** `Get-FileHash QtC-<version>-windows.zip`,
  then compare the hash with the one in the `.sha256` file.

## Not covered here

Please report these to their own developers:

- the BBS software (LinBPQ / BPQ32, FBB, …)
- the modems (VARA, Direwolf, (Qt)SoundModem, Data2G, Mercury, VardeFM)
- flrig, Hamlib rigctld and your operating system

If you're not sure which project a problem belongs to, report it here and
it will be passed on.
