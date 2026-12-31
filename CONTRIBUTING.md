# Contributing to QtC

Thanks for wanting to help! QtC is a free, volunteer project with one
maintainer, Bill Johnson, KC9MTP. Code, bug reports, testing on gear Bill
doesn't own, and fixes to the User Manual are all welcome. You don't need to
be a programmer.

## Ways to help

- **Report a bug:** open an [Issue](https://github.com/Bill-Johnson/QtC/issues)
  with your QtC version, operating system, modem, and what you did, what you
  expected and what happened.
- **Suggest or ask something:** start a
  [Discussion](https://github.com/Bill-Johnson/QtC/discussions).
- **Test:** tell us how QtC works with your radio, modem, BBS or computer.
- **Security problems:** please report them privately. See
  [SECURITY.md](SECURITY.md).

## Before you write code

**For anything bigger than a small fix, please open an Issue or Discussion
first.** It saves you from building something that is already under way or
doesn't fit. QtC tries to stay simple for people new to BBSes, so a good idea
may still get a "not now" or a "no thanks".

## Sending a pull request

1. **Start from `dev` and aim the pull request at `dev`.** GitHub picks
   `main` by default, so please change it. `main` only holds finished releases.
2. **Keep it to one topic.** Two small pull requests are easier to review than
   one big one.
3. **Run the offline tests** (below), and add one for a bug fix or new
   behavior when you can.
4. **Say what you tested, on what system, and what you didn't test.** "Not
   tested on the air" is a perfectly good answer. We just need to know.
5. **Leave version numbers and `VERSION` alone.** Those are updated at release
   time.

### Running the tests

You need Python 3.10 or newer. From the QtC folder:

```
python3 -m pip install -r requirements.txt pillow
python3 tests/run_all.py
```

On Windows, use `py` in place of `python3`. The tests need no radio, modem or
BBS, use throwaway settings, and take about five minutes. To run only some,
add a word from the file name: `python3 tests/run_all.py splash`

### Code that talks to a radio or a BBS

QtC keys real transmitters and shares busy frequencies, so these matter most:

- **Never leave a transmitter keyed.** PTT must always release, including after
  an error, a lost connection or a closed window. Keep the maximum transmit time.
- **Wait for the BBS to finish** before sending the next command. Radio links
  are half-duplex and can be very slow.
- **Keep airtime low.** Nothing new may transmit by itself unless the user turns
  it on.
- **Never send a command that deletes a user's mail** unless they asked for
  exactly that.
- Changes here need an on-the-air test before release. If you can't do one,
  say so and we'll work it out.

### Code layout

Put new logic in the modules that don't use the GUI (`bbs_session.py`,
`transport.py`, `database.py`, `ptt.py`, `credentials.py`). `main_window.py` is
for windows and widgets. Please ask before adding a new dependency.

### AI tools

AI help is fine. Please say that you used it, and be sure you understand and
have tested what you send. You are the one answering questions about it.

### Keep private things out

Check your code, logs and screenshots for passwords, logins, home addresses,
private network addresses and other people's personal mail. In examples, use
`N0CALL` and `example.com`.

## What happens next

- Bill reads every change before running it, and may ask questions or ask for
  changes. This is a hobby project, so please allow some time.
- Automated checks on pull requests from outside the project wait for Bill's OK.
- New dependencies, install scripts, network access, binary files and GitHub
  workflow files get extra review. For a binary file such as an icon, say how
  you made it.
- Accepted changes go into `dev`, get tested, and ship in a later release.
- **Release downloads are always built by the project from its own source.**
  Please don't send built apps or installers.

## Credit and license

- Contributors are credited in the release notes and in `VERSION`. Tell us how
  you'd like to appear: name, callsign, both, or not at all.
- You keep the copyright to your work. By contributing, you agree to license it
  under QtC's license, the GPL, version 3 or later (see [LICENSE](LICENSE)), and
  confirm that you have the right to do so.
- If you include someone else's work, say where it came from and what its
  license is.

Please be friendly and patient with each other, as you would on the air.

*73 de KC9MTP — Bill Johnson*
