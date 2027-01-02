# QtC v1.1.0-dev — database.py  (built 2027-01-01)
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
# along with this program. If not, see <https://www.gnu.org/licenses/>.
# ---------------------------------------------------------------------------

"""
database.py — SQLite storage for QtC
Inbox, outbox, sent, drafts — all per-operation connections (no persistent handle).
"""

import sqlite3
import os
import re
from datetime import date, timedelta

from bbs_session import fit_subject


DB_FILE = os.path.join(os.path.dirname(__file__), "data", "messages.db")


def _get_conn(db_file=None):
    path = db_file if db_file else DB_FILE
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    _make_private(path)
    return conn


_private_done = set()

def _make_private(path):
    """Owner-only mail database (security review 2026-11-23, #3).
    SQLite gives its journal files the same mode as the database."""
    if os.name != "posix" or path in _private_done:
        return
    try:
        os.chmod(path, 0o600)
        _private_done.add(path)
    except OSError:
        pass


# ── Order of the message list ──────────────────────────────────────

SORT_COLUMNS = ("unread", "call", "subject", "date", "size")
_MONTHS = {m: i for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), start=1)}


def _iso_day(raw):
    try:
        return date.fromisoformat(str(raw or "")[:10])
    except ValueError:
        return None


def message_day(row: dict):
    """The day a message is dated, as a date, or None.

    A BBS listing says only "31-Dec". The year is the latest one that does
    not put the message after the day QtC saved it (two days' grace: a
    BBS clock may be ahead, and created_at is UTC)."""
    raw = str(row.get("date") or row.get("sent_at")
              or row.get("created_at") or "").strip()
    day = _iso_day(raw)
    if day:
        return day
    saved = _iso_day(row.get("created_at"))
    m = re.match(r"(\d{1,2})-([A-Za-z]{3})", raw)
    month = _MONTHS.get(m[2].lower()) if m else None
    if not month:
        return saved
    latest = (saved or date.today()) + timedelta(days=2)
    for year in range(latest.year, latest.year - 9, -1):   # 9: 29-Feb
        try:
            day = date(year, month, int(m[1]))
        except ValueError:
            continue
        if day <= latest:
            return day
    return saved


def _date_key(row: dict):
    raw = str(row.get("date") or row.get("sent_at")
              or row.get("created_at") or "")
    clock = raw[11:] if _iso_day(raw) else ""     # a BBS date has no time
    # Same day: the BBS's own number, which only counts within one BBS.
    return (message_day(row) or date.min, clock,
            row.get("msg_number") or 0, row.get("id") or 0)


def sort_messages(rows, column: str = "date", descending: bool = True,
                  row_of=lambda r: r) -> list:
    """Rows in the order the message list shows them. Rows that tie on the
    chosen column are newest first either way. row_of gets the message out
    of an item that carries more (search results)."""
    def key(item):
        rd = row_of(item)
        if column == "unread":
            return not rd.get("read", 1)
        if column == "call":
            return (rd.get("from_call") or rd.get("to_call") or "").casefold()
        if column == "subject":
            return (rd.get("subject") or "").strip().casefold()
        if column == "size":
            return (rd.get("size")
                    or len((rd.get("body") or "").encode("utf-8")))
        return _date_key(rd)
    out = sorted(rows, key=lambda i: _date_key(row_of(i)), reverse=True)
    # reverse=True keeps ties in their existing order, as sorted() does.
    return sorted(out, key=key, reverse=descending)


def init_db(db_file=None):
    conn = _get_conn(db_file)
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS inbox (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            msg_number  INTEGER,
            bbs_id      TEXT,
            date        TEXT,
            msg_type    TEXT,
            status      TEXT,
            to_call     TEXT,
            from_call   TEXT,
            subject     TEXT,
            body        TEXT,
            size        INTEGER DEFAULT 0,
            downloaded  INTEGER DEFAULT 0,
            read        INTEGER DEFAULT 0,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(msg_number, bbs_id)
        );
        CREATE TABLE IF NOT EXISTS outbox (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            to_call     TEXT,
            at_bbs      TEXT,
            subject     TEXT,
            body        TEXT,
            msg_type    TEXT DEFAULT 'P',
            status      TEXT DEFAULT 'pending',
            send_now    INTEGER DEFAULT 1,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS sent (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            to_call     TEXT,
            at_bbs      TEXT,
            subject     TEXT,
            body        TEXT,
            msg_type    TEXT DEFAULT 'P',
            size        INTEGER DEFAULT 0,
            sent_at     DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS contacts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            callsign    TEXT UNIQUE NOT NULL,
            name        TEXT DEFAULT '',
            qth         TEXT DEFAULT '',
            home_bbs    TEXT DEFAULT '',
            send_now    INTEGER DEFAULT 1,
            use_count   INTEGER DEFAULT 0,
            last_used   DATETIME
        );
        CREATE TABLE IF NOT EXISTS drafts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            to_call     TEXT,
            at_bbs      TEXT,
            subject     TEXT,
            body        TEXT,
            msg_type    TEXT DEFAULT 'P',
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS bulletins (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            msg_number  INTEGER,
            bbs_id      TEXT,
            category    TEXT,
            at_bbs      TEXT DEFAULT '',
            from_call   TEXT,
            date        TEXT,
            subject     TEXT,
            body        TEXT,
            size        INTEGER DEFAULT 0,
            bid         TEXT DEFAULT '',
            read        INTEGER DEFAULT 0,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(msg_number, bbs_id)
        );
        CREATE TABLE IF NOT EXISTS bulletin_tombstones (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            msg_number  INTEGER,
            bbs_id      TEXT,
            deleted_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(msg_number, bbs_id)
        );
        CREATE TABLE IF NOT EXISTS bbs_watermarks (
            mycall_bbs  TEXT PRIMARY KEY,
            msg_number  INTEGER NOT NULL,
            updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    # Migration: add size to existing databases
    try:
        conn.execute("ALTER TABLE inbox ADD COLUMN size INTEGER DEFAULT 0")
        conn.commit()
    except Exception:
        pass
    # Migration: add send_now to existing outbox
    try:
        conn.execute("ALTER TABLE outbox ADD COLUMN send_now INTEGER DEFAULT 1")
        conn.commit()
    except Exception:
        pass
    # Migration: add size to existing sent table
    try:
        conn.execute("ALTER TABLE sent ADD COLUMN size INTEGER DEFAULT 0")
        conn.commit()
    except Exception:
        pass
    conn.close()

    # Trim bulletin tombstones older than 120 days
    # BBS messages expire in 30-60 days — no need to keep tombstones longer
    conn2 = _get_conn(db_file)
    conn2.execute("""
        DELETE FROM bulletin_tombstones
        WHERE deleted_at < datetime('now', '-120 days')
    """)
    conn2.commit()
    conn2.close()


# ── Contacts / Address Book ───────────────────────────────────────────────────

def bulletin_home_base(home_bbs: str) -> str:
    """N0BBS.#REGION.ST.USA.NOAM / N0BBS-1 / n0bbs → N0BBS ('' if blank)."""
    return (home_bbs or "").strip().upper().split(".")[0].split("-")[0]


def forget_bulletins_seen(visited: dict, home_bbs: str) -> int:
    """Drop the 'first bulletin check done' flags of the Home BBS from a
    config's visited_bbs dict, under ANY SSID (they are stored as
    bulletins_seen@<BBS List callsign>, e.g. bulletins_seen@N0BBS-1).
    Returns how many were removed. Used by the bulletin reset."""
    base = bulletin_home_base(home_bbs)
    if not base or not isinstance(visited, dict):
        return 0
    keys = [k for k in visited
            if k.upper() == f"BULLETINS_SEEN@{base}"
            or k.upper().startswith(f"BULLETINS_SEEN@{base}-")]
    for k in keys:
        visited.pop(k, None)
    return len(keys)


class ContactsDB:
    def __init__(self, db_path: str):
        self._path = db_path

    def _conn(self):
        import sqlite3
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_all(self) -> list:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM contacts ORDER BY use_count DESC, callsign ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_top(self, n: int = 5) -> list:
        """Return top N contacts by use_count then last_used."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM contacts ORDER BY use_count DESC, last_used DESC LIMIT ?",
                (n,)).fetchall()
            return [dict(r) for r in rows]

    def get_by_callsign(self, callsign: str):
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM contacts WHERE callsign=? COLLATE NOCASE",
                (callsign.upper(),)).fetchone()
            return dict(row) if row else None

    def save(self, callsign: str, name: str = "", qth: str = "",
             home_bbs: str = "", send_now: bool = True):
        """Insert or update a contact."""
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO contacts (callsign, name, qth, home_bbs, send_now) "
                "VALUES (?,?,?,?,?) ON CONFLICT(callsign) DO UPDATE SET "
                "name=excluded.name, qth=excluded.qth, "
                "home_bbs=excluded.home_bbs, send_now=excluded.send_now",
                (callsign.upper(), name, qth, home_bbs.upper(),
                 1 if send_now else 0))

    def increment_use(self, callsign: str):
        """Bump use_count and last_used when a message is sent."""
        with self._conn() as conn:
            conn.execute(
                "UPDATE contacts SET use_count=use_count+1, "
                "last_used=CURRENT_TIMESTAMP WHERE callsign=? COLLATE NOCASE",
                (callsign.upper(),))

    def delete(self, callsign: str):
        with self._conn() as conn:
            conn.execute("DELETE FROM contacts WHERE callsign=? COLLATE NOCASE",
                         (callsign.upper(),))

    def search(self, query: str) -> list:
        """Search callsign, name, qth."""
        q = f"%{query.lower()}%"
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM contacts WHERE "
                "lower(callsign) LIKE ? OR lower(name) LIKE ? OR lower(qth) LIKE ? "
                "ORDER BY use_count DESC, callsign ASC",
                (q, q, q)).fetchall()
            return [dict(r) for r in rows]


class MessageDatabase:
    def __init__(self, data_dir=None):
        if data_dir:
            self._db_file = os.path.join(data_dir, "messages.db")
        else:
            self._db_file = DB_FILE
        init_db(self._db_file)

    def _conn(self):
        return _get_conn(self._db_file)

    def close(self):
        pass   # Per-operation connections — nothing persistent to close

    # ── Inbox ──────────────────────────────────────────────────────

    def message_exists(self, msg_number: int, bbs_id: str) -> bool:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT id FROM inbox WHERE msg_number=? AND bbs_id=?",
                (msg_number, bbs_id)).fetchone()
            return row is not None

    def save_to_inbox(self, msg, bbs_id: str):
        with self._conn() as conn:
            conn.execute("""
                INSERT OR IGNORE INTO inbox
                  (msg_number, bbs_id, date, msg_type, status,
                   to_call, from_call, subject, body, size, downloaded, read)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,0)
            """, (msg.msg_number, bbs_id, msg.date, msg.msg_type,
                  msg.status, msg.to_call, msg.from_call,
                  msg.subject, msg.body, msg.size, int(msg.downloaded)))

    def get_inbox(self, bbs_id: str = None) -> list:
        """Return real radio mail only. QtC-generated notifications live in
        their own bbs_id namespace (SYSTEM_BBS_ID) and are returned by
        get_notifications() so they get their own folder instead of being
        buried at the bottom of the Inbox by msg_number ordering."""
        with self._conn() as conn:
            if bbs_id:
                rows = conn.execute(
                    "SELECT * FROM inbox WHERE bbs_id=? AND bbs_id!=? "
                    "ORDER BY msg_number DESC",
                    (bbs_id, self.SYSTEM_BBS_ID)).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM inbox WHERE bbs_id!=? ORDER BY msg_number DESC",
                    (self.SYSTEM_BBS_ID,)).fetchall()
            return [dict(r) for r in rows]

    def get_notifications(self) -> list:
        """Return QtC-generated notifications (new bulletin category, etc.),
        newest first. These share the inbox table but live in the
        SYSTEM_BBS_ID namespace."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM inbox WHERE bbs_id=? ORDER BY msg_number DESC",
                (self.SYSTEM_BBS_ID,)).fetchall()
            return [dict(r) for r in rows]

    def get_unread_count(self) -> int:
        """Unread real-mail count (excludes QtC notifications)."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM inbox WHERE read=0 AND bbs_id!=?",
                (self.SYSTEM_BBS_ID,)).fetchone()
            return row[0] if row else 0

    def get_notification_unread_count(self) -> int:
        """Unread QtC-notification count."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM inbox WHERE read=0 AND bbs_id=?",
                (self.SYSTEM_BBS_ID,)).fetchone()
            return row[0] if row else 0

    def mark_read(self, row_id: int):
        with self._conn() as conn:
            conn.execute("UPDATE inbox SET read=1 WHERE id=?", (row_id,))

    def mark_all_read(self):
        """Mark every real inbox message as read (leaves notifications alone)."""
        with self._conn() as conn:
            conn.execute(
                "UPDATE inbox SET read=1 WHERE read=0 AND bbs_id!=?",
                (self.SYSTEM_BBS_ID,))

    def mark_all_notifications_read(self):
        """Mark every QtC notification as read."""
        with self._conn() as conn:
            conn.execute(
                "UPDATE inbox SET read=1 WHERE read=0 AND bbs_id=?",
                (self.SYSTEM_BBS_ID,))

    # Which table each Mail-view folder lives in. Notifications are inbox
    # rows (see get_notifications).
    _FOLDER_TABLE = {"inbox": "inbox", "notifications": "inbox",
                     "outbox": "outbox", "sent": "sent", "drafts": "drafts"}

    def delete_message(self, row_id: int, folder: str):
        """Delete one row from the table behind `folder`.

        Every table numbers its rows from 1 on its own, so an id alone does
        not say which message it is. This used to delete that id from inbox,
        outbox AND sent: deleting Outbox #3 also deleted Inbox #3 and Sent #3
        (found 2026-11-18). The folder is required so that cannot come back."""
        table = self._FOLDER_TABLE.get(folder)
        if table is None:
            raise ValueError(f"delete_message: unknown folder {folder!r}")
        with self._conn() as conn:
            # table comes from the fixed _FOLDER_TABLE map, never from input
            conn.execute(f"DELETE FROM {table} WHERE id=?", (row_id,))  # nosec B608

    # ── Outbox ─────────────────────────────────────────────────────

    def queue_outgoing(self, to_call: str, subject: str, body: str,
                       msg_type: str = "P", at_bbs: str = "",
                       send_now: bool = True):
        """Add a message to the outbox with status='pending'."""
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO outbox (to_call, at_bbs, subject, body, msg_type, status, send_now) "
                "VALUES (?,?,?,?,?,'pending',?)",
                (to_call.upper(), at_bbs.upper(), subject, body, msg_type,
                 1 if send_now else 0))

    def get_outbox(self) -> list:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM outbox ORDER BY created_at ASC").fetchall()
            return [dict(r) for r in rows]

    def get_pending_outbox(self) -> list:
        """Return only outbox rows with status='pending'."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM outbox WHERE status='pending' ORDER BY created_at ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def move_to_drafts(self, row_ids) -> list:
        """Move waiting Outbox messages to Drafts and return their new ids.
        One transaction: a message is never in both, or in neither."""
        moved = []
        with self._conn() as conn:
            for row_id in row_ids:
                cur = conn.execute(
                    "INSERT INTO drafts (to_call, at_bbs, subject, body, msg_type) "
                    "SELECT to_call, at_bbs, subject, body, msg_type "
                    "FROM outbox WHERE id=? AND status='pending'", (row_id,))
                if cur.rowcount == 1:
                    moved.append(cur.lastrowid)
                    conn.execute("DELETE FROM outbox WHERE id=?", (row_id,))
        return moved

    def mark_sent(self, row_id: int):
        """Move outbox row to sent table and delete from outbox. The
        subject is stored as it went out: a row queued before the Subject
        box had its 59-byte cap may be longer than the BBS keeps."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM outbox WHERE id=?", (row_id,)).fetchone()
            if row:
                body = row["body"] or ""
                conn.execute(
                    "INSERT INTO sent (to_call, at_bbs, subject, body, msg_type, size) "
                    "VALUES (?,?,?,?,?,?)",
                    (row["to_call"], row["at_bbs"], fit_subject(row["subject"]),
                     body, row["msg_type"], len(body.encode("utf-8"))))
                conn.execute("DELETE FROM outbox WHERE id=?", (row_id,))

    # ── Sent ───────────────────────────────────────────────────────

    def get_sent(self) -> list:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM sent ORDER BY sent_at DESC").fetchall()
            return [dict(r) for r in rows]

    # ── Drafts ─────────────────────────────────────────────────────

    def save_draft(self, to_call: str, subject: str, body: str,
                   msg_type: str = "P", at_bbs: str = "",
                   draft_id: int = None) -> int:
        """Save a draft and return its id. With draft_id, overwrite that
        draft in place (re-saving an opened draft must not make a copy).
        created_at is bumped either way, so it reads as "last saved"."""
        vals = (to_call.upper(), at_bbs.upper(), subject, body, msg_type)
        with self._conn() as conn:
            if draft_id is not None:
                cur = conn.execute(
                    "UPDATE drafts SET to_call=?, at_bbs=?, subject=?, body=?, "
                    "msg_type=?, created_at=CURRENT_TIMESTAMP WHERE id=?",
                    vals + (draft_id,))
                if cur.rowcount:
                    return draft_id
            cur = conn.execute(
                "INSERT INTO drafts (to_call, at_bbs, subject, body, msg_type) "
                "VALUES (?,?,?,?,?)", vals)
            return cur.lastrowid

    def get_drafts(self) -> list:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM drafts ORDER BY created_at DESC, id DESC").fetchall()
            return [dict(r) for r in rows]

    def delete_draft(self, row_id: int):
        with self._conn() as conn:
            conn.execute("DELETE FROM drafts WHERE id=?", (row_id,))

    # ── Bulletins ──────────────────────────────────────────────────

    def bulletin_exists(self, msg_number: int, bbs_id: str) -> bool:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT id FROM bulletins WHERE msg_number=? AND bbs_id=?",
                (msg_number, bbs_id)).fetchone()
            return row is not None

    def save_bulletin(self, msg, bbs_id: str, bid: str = ""):
        with self._conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO bulletins
                  (msg_number, bbs_id, category, at_bbs, from_call,
                   date, subject, body, size, bid, read)
                VALUES (?,?,?,?,?,?,?,?,?,?,0)
            """, (msg.msg_number, bbs_id,
                  msg.to_call.upper(),
                  msg.at_bbs or "",
                  msg.from_call,
                  msg.date, msg.subject,
                  msg.body or "", msg.size, bid))

    def get_bulletins(self, category: str = None) -> list:
        with self._conn() as conn:
            if category:
                rows = conn.execute(
                    "SELECT * FROM bulletins WHERE category=? "
                    "ORDER BY msg_number DESC",
                    (category.upper(),)).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM bulletins ORDER BY msg_number DESC"
                ).fetchall()
            return [dict(r) for r in rows]

    def get_bulletin_categories(self) -> list:
        """Return list of (category, total, unread) tuples."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT category, COUNT(*) as total, "
                "SUM(CASE WHEN read=0 THEN 1 ELSE 0 END) as unread "
                "FROM bulletins GROUP BY category ORDER BY category ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def mark_bulletin_read(self, row_id: int):
        with self._conn() as conn:
            conn.execute("UPDATE bulletins SET read=1 WHERE id=?", (row_id,))

    def delete_bulletin(self, row_id: int):
        """Delete bulletin and add tombstone so it won't be re-downloaded."""
        with self._conn() as conn:
            # Get msg_number and bbs_id before deleting
            row = conn.execute(
                "SELECT msg_number, bbs_id FROM bulletins WHERE id=?",
                (row_id,)).fetchone()
            if row:
                conn.execute("""
                    INSERT OR IGNORE INTO bulletin_tombstones
                        (msg_number, bbs_id)
                    VALUES (?,?)
                """, (row["msg_number"], row["bbs_id"]))
            conn.execute("DELETE FROM bulletins WHERE id=?", (row_id,))

    def bulletin_tombstone_exists(self, msg_number: int, bbs_id: str) -> bool:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT id FROM bulletin_tombstones "
                "WHERE msg_number=? AND bbs_id=?",
                (msg_number, bbs_id)).fetchone()
            return row is not None

    def add_bulletin_tombstones_batch(self, items: list, bbs_id: str):
        """Tombstone a list of BBSMessage objects in one transaction."""
        with self._conn() as conn:
            conn.executemany("""
                INSERT OR IGNORE INTO bulletin_tombstones (msg_number, bbs_id)
                VALUES (?,?)
            """, [(m.msg_number, bbs_id) for m in items])

    def clear_bulletin_tombstones_for_bbs(self, home_bbs: str) -> int:
        """Clear the tombstones of the Home BBS, under ANY SSID. Returns the
        number of rows deleted. Does NOT delete any rows from the bulletins
        table — downloaded bulletins remain in the user's folders. Used by
        the Bulletins-tab 'recover a lost bulletin' reset.

        Tombstones are stored as MYCALL@<BBS List callsign>, e.g.
        N0CALL@N0BBS-1, while Home BBS is the bare or hierarchical call
        (N0BBS / N0BBS.#REGION.ST.USA.NOAM). Until 2026-12-20 this matched
        '%@N0BBS' only, so with an SSID on the entry (the usual case) the
        reset cleared nothing. Matching follows _is_home_bbs: base call."""
        base = bulletin_home_base(home_bbs)
        if not base:
            return 0
        with self._conn() as conn:
            cur = conn.execute(
                "DELETE FROM bulletin_tombstones "
                "WHERE UPPER(bbs_id) LIKE ? OR UPPER(bbs_id) LIKE ?",
                (f"%@{base}", f"%@{base}-%"))
            return cur.rowcount

    def mark_bulletins_read(self, category: str = None) -> int:
        """Mark bulletins read: one category, or every bulletin when
        category is None. Returns how many changed. ✓ Mark All Read in a
        bulletin folder (2026-12-20; it used to mark the Inbox there)."""
        with self._conn() as conn:
            if category:
                cur = conn.execute(
                    "UPDATE bulletins SET read=1 WHERE read=0 AND category=?",
                    (category.upper(),))
            else:
                cur = conn.execute(
                    "UPDATE bulletins SET read=1 WHERE read=0")
            return cur.rowcount

    # ── Local system messages ──────────────────────────────────────

    SYSTEM_BBS_ID = "QtC-system"

    def create_system_message(self, mycall: str, subject: str,
                              body: str) -> int:
        """Insert a local QtC-generated notification into the inbox.
        Used for things like 'new bulletin category appeared on your Home BBS'.
        Returns the auto-incrementing msg_number assigned within the
        SYSTEM_BBS_ID namespace, starting at 1."""
        import datetime as _dt
        with self._conn() as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(msg_number), 0) FROM inbox WHERE bbs_id=?",
                (self.SYSTEM_BBS_ID,)).fetchone()
            next_n = (row[0] if row and row[0] is not None else 0) + 1
            date_str = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
            conn.execute("""
                INSERT INTO inbox
                  (msg_number, bbs_id, date, msg_type, status,
                   to_call, from_call, subject, body, size,
                   downloaded, read)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,0)
            """, (next_n, self.SYSTEM_BBS_ID, date_str, "P", "N",
                  mycall.upper(), "QtC", subject, body,
                  len(body.encode("utf-8")), 1))
            return next_n

    # ── Watermarks ─────────────────────────────────────────────────

    def get_watermark(self, mycall_bbs: str):
        """Return the highest seen message number for mycall_bbs, or None."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT msg_number FROM bbs_watermarks WHERE mycall_bbs=?",
                (mycall_bbs,)).fetchone()
            return row[0] if row else None

    def set_watermark(self, mycall_bbs: str, msg_number: int):
        """Store (or update) the watermark for mycall_bbs."""
        with self._conn() as conn:
            conn.execute("""
                INSERT INTO bbs_watermarks (mycall_bbs, msg_number, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(mycall_bbs) DO UPDATE SET
                    msg_number = excluded.msg_number,
                    updated_at = excluded.updated_at
            """, (mycall_bbs, msg_number))
