import sqlite3
import os
from pathlib import Path

DB_PATH = os.getenv("DB_PATH", "data/meeting_intelligence.db")

_MIGRATIONS = [
    "ALTER TABLE action_items ADD COLUMN priority_score INTEGER DEFAULT 0",
    "ALTER TABLE action_items ADD COLUMN priority_level TEXT DEFAULT 'low'",
    "ALTER TABLE action_items ADD COLUMN recurring INTEGER DEFAULT 0",
]


def get_connection() -> sqlite3.Connection:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # Idempotent column migrations — safe to run on every connection
    for sql in _MIGRATIONS:
        try:
            conn.execute(sql)
            conn.commit()
        except Exception:
            pass  # column already exists
    return conn


def create_schema():
    conn = get_connection()
    c = conn.cursor()

    c.executescript("""
        CREATE TABLE IF NOT EXISTS meetings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  TEXT UNIQUE NOT NULL,
            title       TEXT,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            duration_s  REAL,
            language    TEXT DEFAULT 'en',
            audio_path  TEXT,
            status      TEXT DEFAULT 'processing'
        );

        CREATE TABLE IF NOT EXISTS transcripts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_id  INTEGER NOT NULL REFERENCES meetings(id),
            raw_text    TEXT NOT NULL,
            segments    TEXT NOT NULL,
            word_count  INTEGER,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS speakers (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_id  INTEGER NOT NULL REFERENCES meetings(id),
            label       TEXT NOT NULL,
            turn_count  INTEGER DEFAULT 0,
            word_count  INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS entities (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_id  INTEGER NOT NULL REFERENCES meetings(id),
            text        TEXT NOT NULL,
            label       TEXT NOT NULL,
            frequency   INTEGER DEFAULT 1,
            context     TEXT
        );

        CREATE TABLE IF NOT EXISTS action_items (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_id      INTEGER NOT NULL REFERENCES meetings(id),
            description     TEXT NOT NULL,
            assignee        TEXT,
            deadline        TEXT,
            priority_score  INTEGER DEFAULT 0,
            priority_level  TEXT DEFAULT 'low',
            recurring       INTEGER DEFAULT 0,
            status          TEXT DEFAULT 'open',
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS summaries (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_id   INTEGER NOT NULL REFERENCES meetings(id),
            summary_md   TEXT NOT NULL,
            key_topics   TEXT,
            risks        TEXT,
            created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_entities_text     ON entities(text);
        CREATE INDEX IF NOT EXISTS idx_meetings_created  ON meetings(created_at);
        CREATE INDEX IF NOT EXISTS idx_meetings_status   ON meetings(status);
    """)

    conn.commit()
    conn.close()
    print(f"Schema ready at: {DB_PATH}")


# ─── Atomic write helpers ──────────────────────────────────────────────────────

def insert_full_session(
    session_id, title, duration_s, language, audio_path,
    raw_text, segments_json, word_count,
    speaker_turns: list, entities: list,
) -> int:
    """Write all per-session data in one atomic transaction."""
    conn = get_connection()
    try:
        c = conn.cursor()

        c.execute(
            "INSERT INTO meetings (session_id, title, duration_s, language, audio_path, status)"
            " VALUES (?,?,?,?,?,?)",
            (session_id, title, duration_s, language, audio_path, "processing"),
        )
        meeting_id = c.lastrowid

        c.execute(
            "INSERT INTO transcripts (meeting_id, raw_text, segments, word_count) VALUES (?,?,?,?)",
            (meeting_id, raw_text, segments_json, word_count),
        )

        speaker_stats: dict[str, dict] = {}
        for turn in speaker_turns:
            label = turn["speaker_id"]
            if label not in speaker_stats:
                speaker_stats[label] = {"turn_count": 0, "word_count": 0}
            speaker_stats[label]["turn_count"] += 1
            speaker_stats[label]["word_count"] += len(turn["text"].split())

        for label, s in speaker_stats.items():
            c.execute(
                "INSERT INTO speakers (meeting_id, label, turn_count, word_count) VALUES (?,?,?,?)",
                (meeting_id, label, s["turn_count"], s["word_count"]),
            )

        if entities:
            c.executemany(
                "INSERT INTO entities (meeting_id, text, label, frequency, context) VALUES (?,?,?,?,?)",
                [(meeting_id, e["text"], e["label"], e["frequency"], e.get("context", "")) for e in entities],
            )

        conn.commit()
        return meeting_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def insert_full_output(meeting_id, summary_md, key_topics_json, risks_json, action_items: list):
    """Write summary + action items + mark complete in one atomic transaction."""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO summaries (meeting_id, summary_md, key_topics, risks) VALUES (?,?,?,?)",
            (meeting_id, summary_md, key_topics_json, risks_json),
        )
        if action_items:
            conn.executemany(
                "INSERT INTO action_items"
                " (meeting_id, description, assignee, deadline, priority_score, priority_level, recurring)"
                " VALUES (?,?,?,?,?,?,?)",
                [
                    (
                        meeting_id,
                        i["description"],
                        i.get("assignee"),
                        i.get("deadline"),
                        i.get("priority", {}).get("score", 0),
                        i.get("priority", {}).get("level", "low"),
                        1 if i.get("recurring") else 0,
                    )
                    for i in action_items
                ],
            )
        conn.execute("UPDATE meetings SET status=? WHERE id=?", ("complete", meeting_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ─── Query helpers ─────────────────────────────────────────────────────────────

def get_meetings(limit=20, offset=0) -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, session_id, title, created_at, duration_s, status"
        " FROM meetings ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_meeting_by_session(session_id) -> dict | None:
    conn = get_connection()
    row = conn.execute("SELECT * FROM meetings WHERE session_id=?", (session_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_transcript(meeting_id) -> dict | None:
    conn = get_connection()
    row = conn.execute("SELECT * FROM transcripts WHERE meeting_id=?", (meeting_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_action_items(meeting_id) -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM action_items WHERE meeting_id=? ORDER BY priority_score DESC",
        (meeting_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_summary(meeting_id) -> dict | None:
    conn = get_connection()
    row = conn.execute("SELECT * FROM summaries WHERE meeting_id=?", (meeting_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def find_meetings_by_entities(entity_texts: list[str], exclude_meeting_id=None) -> list:
    """Single batch query — replaces N individual find_meetings_by_entity calls."""
    if not entity_texts:
        return []
    conn = get_connection()
    placeholders = ",".join("?" * len(entity_texts))
    query = (
        f"SELECT DISTINCT m.id, m.session_id, m.title, m.created_at, e.text AS shared_entity"
        f" FROM meetings m"
        f" JOIN entities e ON e.meeting_id = m.id"
        f" WHERE e.text IN ({placeholders}) AND m.status = 'complete'"
    )
    params = list(entity_texts)
    if exclude_meeting_id:
        query += " AND m.id != ?"
        params.append(exclude_meeting_id)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_meeting_status(meeting_id, status):
    conn = get_connection()
    conn.execute("UPDATE meetings SET status=? WHERE id=?", (status, meeting_id))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_schema()
