"""Lightweight SQLite storage for review history, feedback logs, and standards records.

Note: SQLite only stores application records and history for the UI.
Long-term agent memory (Recall, Retain, Reflect) lives in Hindsight Cloud.
"""

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


def get_db_path() -> str:
    """Resolve the SQLite file path from DATABASE_URL."""
    database_url = os.getenv("DATABASE_URL", "sqlite:///./code_review.db").strip()
    if database_url.startswith("sqlite:///"):
        raw_path = database_url[len("sqlite:///"):]
        if raw_path.startswith("./"):
            base_dir = Path(__file__).resolve().parent
            return str(base_dir / raw_path[2:])
        return raw_path
    return str(Path(__file__).resolve().parent / "code_review.db")


def get_connection() -> sqlite3.Connection:
    """Open a SQLite connection with dictionary-style row access and foreign keys enabled."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Create application tables if they do not already exist."""
    conn = get_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_name TEXT NOT NULL,
                bank_id TEXT NOT NULL,
                language TEXT NOT NULL,
                code TEXT NOT NULL,
                summary TEXT NOT NULL,
                no_significant_issues INTEGER NOT NULL DEFAULT 0,
                issues_json TEXT NOT NULL,
                retrieved_memories_json TEXT NOT NULL,
                reflection_summary TEXT,
                memory_status TEXT NOT NULL,
                memory_warning TEXT,
                status TEXT NOT NULL DEFAULT 'Reviewed',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS feedbacks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                review_id INTEGER NOT NULL,
                issue_index INTEGER NOT NULL,
                issue_title TEXT NOT NULL,
                action TEXT NOT NULL,
                explanation TEXT NOT NULL DEFAULT '',
                memory_saved INTEGER NOT NULL DEFAULT 0,
                memory_error TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (review_id) REFERENCES reviews(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS standards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_name TEXT NOT NULL,
                bank_id TEXT NOT NULL,
                category TEXT NOT NULL,
                rule_text TEXT NOT NULL,
                memory_saved INTEGER NOT NULL DEFAULT 0,
                memory_error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def _row_to_feedback(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a SQLite feedback row into a plain dictionary."""
    return {
        "id": row["id"],
        "review_id": row["review_id"],
        "issue_index": row["issue_index"],
        "issue_title": row["issue_title"],
        "action": row["action"],
        "explanation": row["explanation"],
        "memory_saved": bool(row["memory_saved"]),
        "memory_error": row["memory_error"],
        "created_at": row["created_at"],
    }


def _row_to_standard(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a SQLite standard row into a plain dictionary."""
    return {
        "id": row["id"],
        "project_name": row["project_name"],
        "bank_id": row["bank_id"],
        "category": row["category"],
        "rule_text": row["rule_text"],
        "memory_saved": bool(row["memory_saved"]),
        "memory_error": row["memory_error"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_review(
    project_name: str,
    bank_id: str,
    language: str,
    code: str,
    summary: str,
    no_significant_issues: bool,
    issues: list[dict[str, Any]],
    retrieved_memories: list[dict[str, Any]],
    reflection_summary: Optional[str],
    memory_status: str,
    memory_warning: Optional[str],
) -> int:
    """Insert a completed code review into SQLite and return its new ID."""
    created_at = utc_now_iso()
    status = "No Issues" if len(issues) == 0 else "Reviewed"
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO reviews (
                project_name, bank_id, language, code, summary,
                no_significant_issues, issues_json, retrieved_memories_json,
                reflection_summary, memory_status, memory_warning, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_name,
                bank_id,
                language,
                code,
                summary,
                1 if no_significant_issues else 0,
                json.dumps(issues),
                json.dumps(retrieved_memories),
                reflection_summary,
                memory_status,
                memory_warning,
                status,
                created_at,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)
    finally:
        conn.close()


def list_reviews(project_name: Optional[str] = None, limit: int = 50) -> list[dict[str, Any]]:
    """Return recent reviews, optionally filtered by project name."""
    conn = get_connection()
    try:
        base_query = (
            "SELECT id, project_name, bank_id, language, issues_json, "
            "status, memory_status, created_at FROM reviews"
        )
        if project_name and project_name.strip():
            rows = conn.execute(
                f"{base_query} WHERE LOWER(project_name) = LOWER(?) ORDER BY id DESC LIMIT ?",
                (project_name.strip(), limit),
            ).fetchall()
        else:
            rows = conn.execute(
                f"{base_query} ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()

        result: list[dict[str, Any]] = []
        for row in rows:
            issues = json.loads(row["issues_json"])
            result.append(
                {
                    "id": row["id"],
                    "project_name": row["project_name"],
                    "bank_id": row["bank_id"],
                    "language": row["language"],
                    "issue_count": len(issues),
                    "status": row["status"],
                    "memory_status": row["memory_status"],
                    "created_at": row["created_at"],
                }
            )
        return result
    finally:
        conn.close()


def get_review_by_id(review_id: int) -> Optional[dict[str, Any]]:
    """Fetch a single review and all feedbacks attached to it."""
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM reviews WHERE id = ?", (review_id,)).fetchone()
        if row is None:
            return None

        feedback_rows = conn.execute(
            "SELECT * FROM feedbacks WHERE review_id = ? ORDER BY id ASC",
            (review_id,),
        ).fetchall()

        return {
            "id": row["id"],
            "project_name": row["project_name"],
            "bank_id": row["bank_id"],
            "language": row["language"],
            "code": row["code"],
            "summary": row["summary"],
            "no_significant_issues": bool(row["no_significant_issues"]),
            "issues": json.loads(row["issues_json"]),
            "retrieved_memories": json.loads(row["retrieved_memories_json"]),
            "reflection_summary": row["reflection_summary"],
            "memory_status": row["memory_status"],
            "memory_warning": row["memory_warning"],
            "status": row["status"],
            "created_at": row["created_at"],
            "feedbacks": [_row_to_feedback(fb) for fb in feedback_rows],
        }
    finally:
        conn.close()


def create_feedback(
    review_id: int,
    issue_index: int,
    issue_title: str,
    action: str,
    explanation: str,
    memory_saved: bool,
    memory_error: Optional[str],
) -> dict[str, Any]:
    """Save a developer feedback record and update the parent review's status."""
    created_at = utc_now_iso()
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO feedbacks (
                review_id, issue_index, issue_title, action, explanation,
                memory_saved, memory_error, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                review_id,
                issue_index,
                issue_title,
                action,
                explanation,
                1 if memory_saved else 0,
                memory_error,
                created_at,
            ),
        )
        conn.execute(
            "UPDATE reviews SET status = 'Feedback Recorded' WHERE id = ?",
            (review_id,),
        )
        conn.commit()
        return {
            "id": int(cursor.lastrowid),
            "review_id": review_id,
            "issue_index": issue_index,
            "issue_title": issue_title,
            "action": action,
            "explanation": explanation,
            "memory_saved": memory_saved,
            "memory_error": memory_error,
            "created_at": created_at,
        }
    finally:
        conn.close()


def count_similar_feedback(project_name: str, issue_title: str, action: str) -> int:
    """Count prior feedback records with the same project, issue title, and action."""
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM feedbacks f
            JOIN reviews r ON r.id = f.review_id
            WHERE LOWER(r.project_name) = LOWER(?)
              AND LOWER(f.issue_title) = LOWER(?)
              AND f.action = ?
            """,
            (project_name, issue_title, action),
        ).fetchone()
        return int(row["cnt"]) if row else 0
    finally:
        conn.close()


def create_standard(
    project_name: str,
    bank_id: str,
    category: str,
    rule_text: str,
    memory_saved: bool,
    memory_error: Optional[str],
) -> dict[str, Any]:
    """Insert a new team coding standard record into SQLite."""
    now = utc_now_iso()
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO standards (
                project_name, bank_id, category, rule_text,
                memory_saved, memory_error, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_name,
                bank_id,
                category,
                rule_text,
                1 if memory_saved else 0,
                memory_error,
                now,
                now,
            ),
        )
        conn.commit()
        return {
            "id": int(cursor.lastrowid),
            "project_name": project_name,
            "bank_id": bank_id,
            "category": category,
            "rule_text": rule_text,
            "memory_saved": memory_saved,
            "memory_error": memory_error,
            "created_at": now,
            "updated_at": now,
        }
    finally:
        conn.close()


def update_standard(
    standard_id: int,
    category: str,
    rule_text: str,
    memory_saved: bool,
    memory_error: Optional[str],
) -> Optional[dict[str, Any]]:
    """Update an existing team coding standard in SQLite, or return None if missing."""
    now = utc_now_iso()
    conn = get_connection()
    try:
        existing = conn.execute("SELECT * FROM standards WHERE id = ?", (standard_id,)).fetchone()
        if existing is None:
            return None

        conn.execute(
            """
            UPDATE standards
            SET category = ?, rule_text = ?, memory_saved = ?, memory_error = ?, updated_at = ?
            WHERE id = ?
            """,
            (category, rule_text, 1 if memory_saved else 0, memory_error, now, standard_id),
        )
        conn.commit()
        return {
            "id": standard_id,
            "project_name": existing["project_name"],
            "bank_id": existing["bank_id"],
            "category": category,
            "rule_text": rule_text,
            "memory_saved": memory_saved,
            "memory_error": memory_error,
            "created_at": existing["created_at"],
            "updated_at": now,
        }
    finally:
        conn.close()


def list_standards(project_name: Optional[str] = None) -> list[dict[str, Any]]:
    """List saved team standards, optionally filtered by project name."""
    conn = get_connection()
    try:
        if project_name and project_name.strip():
            rows = conn.execute(
                "SELECT * FROM standards WHERE LOWER(project_name) = LOWER(?) ORDER BY id DESC",
                (project_name.strip(),),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM standards ORDER BY id DESC").fetchall()
        return [_row_to_standard(row) for row in rows]
    finally:
        conn.close()


def get_dashboard_metrics() -> dict[str, Any]:
    """Compute total reviews and total issues across all SQLite review rows."""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT issues_json FROM reviews").fetchall()
        total_reviews = len(rows)
        total_issues = sum(len(json.loads(r["issues_json"])) for r in rows)
        return {
            "total_reviews": total_reviews,
            "total_issues": total_issues,
        }
    finally:
        conn.close()


def list_distinct_bank_ids() -> list[str]:
    """Collect every unique Hindsight bank ID referenced in SQLite."""
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT bank_id FROM reviews
            UNION
            SELECT bank_id FROM standards
            """
        ).fetchall()
        return [row["bank_id"] for row in rows if row["bank_id"]]
    finally:
        conn.close()
