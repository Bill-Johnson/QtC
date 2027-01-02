# QtC v1.1.0-dev — config.py  (built 2027-01-01)
# QtC — A multi-modem BBS mail client for amateur radio.
# Connects to LinBPQ/BPQ32 nodes over RF modems, packet, and Telnet.
#
# Copyright (C) 2025-2027 Bill Johnson, KC9MTP
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""QtC settings storage: config.json and window_state.json.

Moved out of main_window.py on 2026-12-12 (refactor step 1; see CLAUDE.md,
"Core modules vs main_window.py"). Qt-free. main_window imports the public
names from here. Tests that sandbox the settings file patch THIS module:
config._CONFIG_PATH / _CONFIG_BAK / _CONFIG_RECOVERY.
"""
import json, os, shutil, threading
from datetime import datetime

# ─────────────────────────────────────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────────────────────────────────────

def _get_app_dir() -> str:
    """Return the QtC application directory, creating it if needed.
    Linux/Mac: ~/.local/share/qtc   Windows: %APPDATA%\\qtc
    """
    if os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
        d = os.path.join(base, "qtc")
    else:
        xdg = os.environ.get("XDG_DATA_HOME",
                              os.path.join(os.path.expanduser("~"),
                                           ".local", "share"))
        d = os.path.join(xdg, "qtc")
    os.makedirs(d, exist_ok=True)
    # Owner-only (security review 2026-11-23, #3): this folder holds the
    # Telnet password (config.json), all mail and downloads. On distros
    # with world-readable home folders (Debian, Raspberry Pi OS) other
    # local accounts could read them. Windows %APPDATA% is per-user.
    if os.name == "posix":
        try:
            os.chmod(d, 0o700)
        except OSError:
            pass
    return d

_APP_DIR     = _get_app_dir()
_CONFIG_PATH = os.path.join(_APP_DIR, "config.json")

_CONFIG_BAK  = _CONFIG_PATH + ".bak"
_config_lock = threading.Lock()
# Set by load_config() when config.json had to be recovered; main() shows
# it once the window is up. None = nothing happened.
_CONFIG_RECOVERY = None

def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def load_config():
    """Load config.json. Never silently throws settings away (security
    review 2026-11-23, #4): a damaged file is kept as
    config.json.corrupt-<time>, and the last good copy (config.json.bak,
    written by save_config) is used before falling back to defaults."""
    global _CONFIG_RECOVERY
    if not os.path.exists(_CONFIG_PATH):
        # First run — create a default config and continue
        _write_default_config()
    # Empty file: the installer may have written a blank. Use the last
    # good copy if there is one, otherwise defaults (first run).
    if os.path.getsize(_CONFIG_PATH) == 0:
        try:
            cfg = _read_json(_CONFIG_BAK)
            save_config(cfg)
            return cfg
        except (OSError, ValueError):
            _write_default_config()
    if os.name == "posix":
        try:
            os.chmod(_CONFIG_PATH, 0o600)    # older installs wrote it 0644
        except OSError:
            pass
    try:
        return _read_json(_CONFIG_PATH)
    except ValueError:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        kept = f"{_CONFIG_PATH}.corrupt-{stamp}"
        try:
            os.replace(_CONFIG_PATH, kept)
        except OSError:
            kept = "(could not be kept)"
        try:
            cfg = _read_json(_CONFIG_BAK)
            save_config(cfg)
            _CONFIG_RECOVERY = (
                "Your settings file was damaged, so QtC restored the last "
                "good copy it had saved.\n\n"
                f"The damaged file was kept as:\n{kept}")
            return cfg
        except (OSError, ValueError):
            _write_default_config()
            _CONFIG_RECOVERY = (
                "Your settings file was damaged and no good copy was "
                "found, so QtC started with default settings. Your "
                "messages are not affected.\n\n"
                f"The damaged file was kept as:\n{kept}")
            return _read_json(_CONFIG_PATH)


def entry_page_limit(cfg: dict, entry: dict) -> int:
    """The OP page limit for one BBS List entry (0.16, Bill 2026-11-29).
    Each entry has its own, so a fast Telnet / VARA FM BBS isn't hobbled
    by a slow 300 baud one. An entry from before 0.16 (or a toolbar
    connect that isn't in the list) uses Settings → App's default.
    Telnet is always 0: the link is fast, so paging only costs keystrokes."""
    if (entry or {}).get("transport") == "telnet":
        return 0   # Telnet: always no paging (Bill, 2026-11-29)
    v = (entry or {}).get("page_limit")
    if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 255:
        return v
    try:
        return int((cfg.get("app", {}) or {}).get("page_limit", 20))
    except (TypeError, ValueError):
        return 20


def migrate_page_limits(cfg: dict) -> int:
    """0.16 upgrade, once: give every BBS List entry the page limit it was
    already using (the old global value), so nothing changes on upgrade and
    later edits of the default only affect new entries. Returns how many
    entries were filled in."""
    n = 0
    default = entry_page_limit(cfg, {})
    for e in cfg.get("bbs_list", []) or []:
        if isinstance(e, dict) and "page_limit" not in e:
            e["page_limit"] = entry_page_limit(cfg, e) if \
                e.get("transport") == "telnet" else default
            n += 1
    return n


def _write_default_config():
    """Write a valid default config.json — used on first run or if file is corrupt."""
    default = {
        "user": {"callsign": "NOCALL", "name": "", "qth": "",
                 "zip": "", "home_bbs": ""},
        "bbs_list": [],
        "vara": {"hf_host": "127.0.0.1",
                 "hf_cmd_port": 8300, "hf_data_port": 8301},
        "ptt": {"mode": "none", "port": "COM3", "signal": "rts"},
        "app": {"page_limit": 20}
    }
    os.makedirs(os.path.dirname(_CONFIG_PATH), exist_ok=True)
    _write_json_atomic(_CONFIG_PATH, default)

def _write_json_atomic(path, data):
    """Write JSON so a crash or power cut can never leave a half-written
    file: write a temp file beside it, flush it to disk, then swap it in
    with os.replace (atomic on Linux and Windows)."""
    tmp = f"{path}.tmp"
    # 0o600: config.json holds the Telnet password. (Ignored on Windows.)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    if os.name == "posix":
        os.chmod(tmp, 0o600)         # in case an old .tmp was left wider
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)

def save_config(cfg):
    """Save config.json atomically. Called from the GUI thread and the
    session worker, so one lock serialises writers. Before replacing a
    good file, keep it as config.json.bak for load_config() to fall
    back on."""
    with _config_lock:
        try:
            if os.path.getsize(_CONFIG_PATH) > 0:
                _read_json(_CONFIG_PATH)            # only back up a good file
                shutil.copyfile(_CONFIG_PATH, _CONFIG_BAK)
                if os.name == "posix":
                    os.chmod(_CONFIG_BAK, 0o600)
        except (OSError, ValueError):
            pass
        _write_json_atomic(_CONFIG_PATH, cfg)


# ── Remembered window sizes (Bill, 2026-11-22) ───────────────────────────────
# Any resize holds until the user changes it again: the main window, the
# Mail view dividers and message-list columns, and each dialog. Kept in
# window_state.json beside config.json, never IN config.json, so a crash
# or half-written save can't touch settings or the BBS list. A missing or
# broken file just means the built-in default sizes.

def _ui_state_path() -> str:
    # Follows _CONFIG_PATH at call time (tests point that at a temp dir).
    return os.path.join(os.path.dirname(_CONFIG_PATH), "window_state.json")


def load_ui_state() -> dict:
    try:
        with open(_ui_state_path(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_ui_state(updates: dict):
    """Merge `updates` into window_state.json. Written to a temp file and
    swapped in, so the file is never half-written. Never raises."""
    try:
        d = load_ui_state()
        d.update(updates)
        path = _ui_state_path()
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)
        os.replace(tmp, path)
    except (OSError, TypeError, ValueError):
        pass
