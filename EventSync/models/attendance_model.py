"""
models/attendance_model.py
-----------------------------
Database access for `attendance` and `attendance_audit` tables.
"""

from datetime import datetime
from database.db import run_query


def exists(event_id, student_id):
    return run_query(
        "SELECT attendance_id FROM attendance WHERE event_id = ? AND student_id = ?",
        (event_id, student_id), fetch="one",
    )


def mark(event_id, student_id, status, marked_by):
    existing = exists(event_id, student_id)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if existing:
        run_query(
            "UPDATE attendance SET status = ?, marked_by = ?, marked_at = ? WHERE attendance_id = ?",
            (status, marked_by, now, existing["attendance_id"]), commit=True,
        )
        return existing["attendance_id"]
    return run_query(
        """
        INSERT INTO attendance (event_id, student_id, status, marked_by, marked_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (event_id, student_id, status, marked_by, now), commit=True,
    )


def admin_override(attendance_id, new_status, changed_by, reason):
    row = run_query(
        "SELECT * FROM attendance WHERE attendance_id = ?", (attendance_id,), fetch="one"
    )
    if not row:
        return False
    old_status = row["status"]
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    run_query(
        "UPDATE attendance SET status = ?, marked_by = ?, marked_at = ? WHERE attendance_id = ?",
        (new_status, changed_by, now, attendance_id), commit=True,
    )
    run_query(
        """
        INSERT INTO attendance_audit (attendance_id, old_status, new_status, changed_by, changed_at, reason)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (attendance_id, old_status, new_status, changed_by, now, reason), commit=True,
    )
    return True


def get_for_event(event_id):
    return run_query(
        """
        SELECT a.*, s.roll_no, s.name
        FROM attendance a
        JOIN students s ON a.student_id = s.student_id
        WHERE a.event_id = ?
        ORDER BY s.name
        """,
        (event_id,), fetch="all",
    )


def get_for_student(student_id):
    return run_query(
        """
        SELECT a.*, e.event_name, e.event_date
        FROM attendance a
        JOIN events e ON a.event_id = e.event_id
        WHERE a.student_id = ?
        ORDER BY e.event_date DESC
        """,
        (student_id,), fetch="all",
    )


def counts_for_event(event_id):
    present = run_query(
        "SELECT COUNT(*) AS c FROM attendance WHERE event_id=? AND status='PRESENT'",
        (event_id,), fetch="one",
    )["c"]
    absent = run_query(
        "SELECT COUNT(*) AS c FROM attendance WHERE event_id=? AND status='ABSENT'",
        (event_id,), fetch="one",
    )["c"]
    return present, absent
