import sqlite3
import json
import os
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "incidents.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS incidents (
            id                      INTEGER PRIMARY KEY AUTOINCREMENT,

            -- Patient details
            patient_first_name      TEXT,
            patient_last_name       TEXT,
            patient_id              TEXT,
            treatment_organ         TEXT,

            -- Reporter
            reporter_name           TEXT,
            reporter_role           TEXT,
            is_anonymous            INTEGER DEFAULT 0,

            -- Incident details (Form 1 — staff)
            description             TEXT NOT NULL,
            improvement_notes       TEXT,
            stage                   TEXT,
            stage_other_detail      TEXT,
            incident_type           TEXT,
            injury_nature           TEXT,
            frequency               TEXT,
            recurrence_count        INTEGER,
            recurrence_end_date     TEXT,
            incident_date           TEXT,
            incident_shift          TEXT,
            incident_hour           TEXT,
            primary_cause           TEXT,
            primary_cause_other     TEXT,
            supporting_params       TEXT,
            equipment_type          TEXT,
            treatment_method        TEXT,
            treatment_urgency       TEXT,
            attachment_path         TEXT,
            report_date             TEXT DEFAULT (date('now')),

            -- QI discussion (Form 2 — management)
            discussion_date         TEXT,
            participants            TEXT,
            qi_conclusion           TEXT,
            qi_report_type          TEXT,
            qi_conclusion_detail    TEXT,
            dosimetric_severity     INTEGER,
            case_summary            TEXT,
            category                TEXT,
            ministry_report_required INTEGER DEFAULT 0,
            ministry_report_date    TEXT,

            -- Computed scores
            score_stage             INTEGER DEFAULT 0,
            score_type              INTEGER DEFAULT 0,
            score_nature            INTEGER DEFAULT 0,
            score_frequency         INTEGER DEFAULT 0,
            score_params            INTEGER DEFAULT 0,
            score_qi_conclusion     INTEGER DEFAULT 0,
            report_severity         INTEGER DEFAULT 0,
            overall_severity        INTEGER DEFAULT 0,

            status                  TEXT DEFAULT 'draft'
        );

        CREATE TABLE IF NOT EXISTS tasks (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id  INTEGER NOT NULL REFERENCES incidents(id) ON DELETE CASCADE,
            summary      TEXT,
            responsible  TEXT,
            due_date     TEXT
        );
    """)
    conn.commit()
    conn.close()


def create_incident(data: dict) -> int:
    conn = get_conn()
    cols = [k for k in data if k != "id"]
    placeholders = ", ".join("?" for _ in cols)
    col_names = ", ".join(cols)
    values = [data[k] for k in cols]
    cur = conn.execute(
        f"INSERT INTO incidents ({col_names}) VALUES ({placeholders})", values
    )
    incident_id = cur.lastrowid
    conn.commit()
    conn.close()
    return incident_id


def update_incident(incident_id: int, data: dict):
    if not data:
        return
    conn = get_conn()
    sets = ", ".join(f"{k} = ?" for k in data)
    values = list(data.values()) + [incident_id]
    conn.execute(f"UPDATE incidents SET {sets} WHERE id = ?", values)
    conn.commit()
    conn.close()


def get_incident(incident_id: int) -> dict | None:
    conn = get_conn()
    row = conn.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def list_incidents(status_filter: str | None = None, date_filter: str | None = None) -> list[dict]:
    conn = get_conn()
    query = "SELECT * FROM incidents WHERE 1=1"
    params = []
    if status_filter:
        query += " AND status = ?"
        params.append(status_filter)
    if date_filter:
        query += " AND discussion_date = ?"
        params.append(date_filter)
    query += " ORDER BY overall_severity DESC, id DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_tasks(incident_id: int, tasks: list[dict]):
    conn = get_conn()
    conn.execute("DELETE FROM tasks WHERE incident_id = ?", (incident_id,))
    for t in tasks:
        conn.execute(
            "INSERT INTO tasks (incident_id, summary, responsible, due_date) VALUES (?, ?, ?, ?)",
            (incident_id, t.get("summary"), t.get("responsible"), t.get("due_date")),
        )
    conn.commit()
    conn.close()


def get_tasks(incident_id: int) -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM tasks WHERE incident_id = ? ORDER BY id", (incident_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def export_all_csv() -> list[dict]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM incidents ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]
