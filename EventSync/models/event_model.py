"""
models/event_model.py
-----------------------
Database access for the `events` table.
"""

from datetime import datetime
from database.db import run_query


def create(event_name, event_date, start_time, end_time, venue, description, manager_id):
    return run_query(
        """
        INSERT INTO events
            (event_name, event_date, start_time, end_time, venue, description,
             manager_id, status, is_locked, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'UPCOMING', 0, ?)
        """,
        (event_name, event_date, start_time, end_time, venue, description,
         manager_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        commit=True,
    )


def get_all():
    return run_query(
        """
        SELECT e.*, t.name AS manager_name
        FROM events e
        JOIN teachers t ON e.manager_id = t.teacher_id
        ORDER BY e.event_date DESC, e.start_time
        """,
        fetch="all",
    )


def get_by_id(event_id):
    return run_query(
        """
        SELECT e.*, t.name AS manager_name
        FROM events e
        JOIN teachers t ON e.manager_id = t.teacher_id
        WHERE e.event_id = ?
        """,
        (event_id,), fetch="one",
    )


def get_by_manager(manager_id):
    return run_query(
        """
        SELECT e.*, t.name AS manager_name
        FROM events e
        JOIN teachers t ON e.manager_id = t.teacher_id
        WHERE e.manager_id = ?
        ORDER BY e.event_date DESC
        """,
        (manager_id,), fetch="all",
    )


def update_status(event_id, status):
    run_query(
        "UPDATE events SET status = ? WHERE event_id = ?",
        (status, event_id), commit=True,
    )


def set_locked(event_id, locked: bool):
    run_query(
        "UPDATE events SET is_locked = ? WHERE event_id = ?",
        (1 if locked else 0, event_id), commit=True,
    )


def set_status_bulk_if_changed(event_id, status):
    """Update only if the status actually changed, to avoid needless writes."""
    row = run_query("SELECT status FROM events WHERE event_id = ?", (event_id,), fetch="one")
    if row and row["status"] != status:
        update_status(event_id, status)


def count_all():
    row = run_query("SELECT COUNT(*) AS c FROM events", fetch="one")
    return row["c"] if row else 0


def cancel(event_id):
    update_status(event_id, "CANCELLED")
