BEGIN TRANSACTION;
CREATE TABLE bbs_watermarks (
            mycall_bbs  TEXT PRIMARY KEY,
            msg_number  INTEGER NOT NULL,
            updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        );
INSERT INTO "bbs_watermarks" VALUES('N0CALL@N0BBS-1',1,'2026-11-11 08:31:00');
INSERT INTO "bbs_watermarks" VALUES('W1XYZ@N0BBS-1',2,'2026-11-12 08:32:00');
INSERT INTO "bbs_watermarks" VALUES('K0ABC@N0BBS-1',3,'2026-11-13 08:33:00');
CREATE TABLE bulletin_tombstones (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            msg_number  INTEGER,
            bbs_id      TEXT,
            deleted_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(msg_number, bbs_id)
        );
INSERT INTO "bulletin_tombstones" VALUES(1901,1,'bulletin_tombstones.bbs_id #1 — fixture ✓','2026-11-11 08:31:00');
INSERT INTO "bulletin_tombstones" VALUES(1902,2,'bulletin_tombstones.bbs_id #2 — fixture ✓','2026-11-12 08:32:00');
INSERT INTO "bulletin_tombstones" VALUES(1903,3,'bulletin_tombstones.bbs_id #3 — fixture ✓','2026-11-13 08:33:00');
CREATE TABLE bulletins (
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
INSERT INTO "bulletins" VALUES(901,1,'bulletins.bbs_id #1 — fixture ✓','bulletins.category #1 — fixture ✓','bulletins.at_bbs #1 — fixture ✓','N0CALL','bulletins.date #1 — fixture ✓','bulletins.subject #1 — fixture ✓','bulletins.body #1 — fixture ✓',1,'bulletins.bid #1 — fixture ✓',1,'2026-11-11 08:31:00');
INSERT INTO "bulletins" VALUES(902,2,'bulletins.bbs_id #2 — fixture ✓','bulletins.category #2 — fixture ✓','bulletins.at_bbs #2 — fixture ✓','W1XYZ','bulletins.date #2 — fixture ✓','bulletins.subject #2 — fixture ✓','bulletins.body #2 — fixture ✓',2,'bulletins.bid #2 — fixture ✓',2,'2026-11-12 08:32:00');
INSERT INTO "bulletins" VALUES(903,3,'bulletins.bbs_id #3 — fixture ✓','bulletins.category #3 — fixture ✓','bulletins.at_bbs #3 — fixture ✓','K0ABC','bulletins.date #3 — fixture ✓','bulletins.subject #3 — fixture ✓','bulletins.body #3 — fixture ✓',3,'bulletins.bid #3 — fixture ✓',3,'2026-11-13 08:33:00');
CREATE TABLE contacts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            callsign    TEXT UNIQUE NOT NULL,
            name        TEXT DEFAULT '',
            qth         TEXT DEFAULT '',
            home_bbs    TEXT DEFAULT '',
            send_now    INTEGER DEFAULT 1,
            use_count   INTEGER DEFAULT 0,
            last_used   DATETIME
        );
INSERT INTO "contacts" VALUES(801,'N0CALL','contacts.name #1 — fixture ✓','contacts.qth #1 — fixture ✓','contacts.home_bbs #1 — fixture ✓',1,1,'2026-11-11 08:31:00');
INSERT INTO "contacts" VALUES(802,'W1XYZ','contacts.name #2 — fixture ✓','contacts.qth #2 — fixture ✓','contacts.home_bbs #2 — fixture ✓',2,2,'2026-11-12 08:32:00');
INSERT INTO "contacts" VALUES(803,'K0ABC','contacts.name #3 — fixture ✓','contacts.qth #3 — fixture ✓','contacts.home_bbs #3 — fixture ✓',3,3,'2026-11-13 08:33:00');
CREATE TABLE drafts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            to_call     TEXT,
            at_bbs      TEXT,
            subject     TEXT,
            body        TEXT,
            msg_type    TEXT DEFAULT 'P',
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        );
INSERT INTO "drafts" VALUES(601,'N0CALL','drafts.at_bbs #1 — fixture ✓','drafts.subject #1 — fixture ✓','drafts.body #1 — fixture ✓','drafts.msg_type #1 — fixture ✓','2026-11-11 08:31:00');
INSERT INTO "drafts" VALUES(602,'W1XYZ','drafts.at_bbs #2 — fixture ✓','drafts.subject #2 — fixture ✓','drafts.body #2 — fixture ✓','drafts.msg_type #2 — fixture ✓','2026-11-12 08:32:00');
INSERT INTO "drafts" VALUES(603,'K0ABC','drafts.at_bbs #3 — fixture ✓','drafts.subject #3 — fixture ✓','drafts.body #3 — fixture ✓','drafts.msg_type #3 — fixture ✓','2026-11-13 08:33:00');
CREATE TABLE inbox (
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
INSERT INTO "inbox" VALUES(501,1,'inbox.bbs_id #1 — fixture ✓','inbox.date #1 — fixture ✓','inbox.msg_type #1 — fixture ✓','inbox.status #1 — fixture ✓','N0CALL','N0CALL','inbox.subject #1 — fixture ✓','inbox.body #1 — fixture ✓',1,1,1,'2026-11-11 08:31:00');
INSERT INTO "inbox" VALUES(502,2,'inbox.bbs_id #2 — fixture ✓','inbox.date #2 — fixture ✓','inbox.msg_type #2 — fixture ✓','inbox.status #2 — fixture ✓','W1XYZ','W1XYZ','inbox.subject #2 — fixture ✓','inbox.body #2 — fixture ✓',2,2,2,'2026-11-12 08:32:00');
INSERT INTO "inbox" VALUES(503,3,'inbox.bbs_id #3 — fixture ✓','inbox.date #3 — fixture ✓','inbox.msg_type #3 — fixture ✓','inbox.status #3 — fixture ✓','K0ABC','K0ABC','inbox.subject #3 — fixture ✓','inbox.body #3 — fixture ✓',3,3,3,'2026-11-13 08:33:00');
CREATE TABLE outbox (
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
INSERT INTO "outbox" VALUES(601,'N0CALL','outbox.at_bbs #1 — fixture ✓','outbox.subject #1 — fixture ✓','outbox.body #1 — fixture ✓','outbox.msg_type #1 — fixture ✓','outbox.status #1 — fixture ✓',1,'2026-11-11 08:31:00');
INSERT INTO "outbox" VALUES(602,'W1XYZ','outbox.at_bbs #2 — fixture ✓','outbox.subject #2 — fixture ✓','outbox.body #2 — fixture ✓','outbox.msg_type #2 — fixture ✓','outbox.status #2 — fixture ✓',2,'2026-11-12 08:32:00');
INSERT INTO "outbox" VALUES(603,'K0ABC','outbox.at_bbs #3 — fixture ✓','outbox.subject #3 — fixture ✓','outbox.body #3 — fixture ✓','outbox.msg_type #3 — fixture ✓','outbox.status #3 — fixture ✓',3,'2026-11-13 08:33:00');
CREATE TABLE sent (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            to_call     TEXT,
            at_bbs      TEXT,
            subject     TEXT,
            body        TEXT,
            msg_type    TEXT DEFAULT 'P',
            size        INTEGER DEFAULT 0,
            sent_at     DATETIME DEFAULT CURRENT_TIMESTAMP
        );
INSERT INTO "sent" VALUES(401,'N0CALL','sent.at_bbs #1 — fixture ✓','sent.subject #1 — fixture ✓','sent.body #1 — fixture ✓','sent.msg_type #1 — fixture ✓',1,'2026-11-11 08:31:00');
INSERT INTO "sent" VALUES(402,'W1XYZ','sent.at_bbs #2 — fixture ✓','sent.subject #2 — fixture ✓','sent.body #2 — fixture ✓','sent.msg_type #2 — fixture ✓',2,'2026-11-12 08:32:00');
INSERT INTO "sent" VALUES(403,'K0ABC','sent.at_bbs #3 — fixture ✓','sent.subject #3 — fixture ✓','sent.body #3 — fixture ✓','sent.msg_type #3 — fixture ✓',3,'2026-11-13 08:33:00');
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('bulletin_tombstones',1903);
INSERT INTO "sqlite_sequence" VALUES('bulletins',903);
INSERT INTO "sqlite_sequence" VALUES('contacts',803);
INSERT INTO "sqlite_sequence" VALUES('drafts',603);
INSERT INTO "sqlite_sequence" VALUES('inbox',503);
INSERT INTO "sqlite_sequence" VALUES('outbox',603);
INSERT INTO "sqlite_sequence" VALUES('sent',403);
COMMIT;
