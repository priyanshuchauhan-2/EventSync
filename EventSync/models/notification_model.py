"""
models/notification_model.py
-------------------------------
Database access for the `notifications` table.
"""

from datetime import datetime
from database.db import run_query


def create(teacher_id, event_id, message, student_id=None, student_ids=None, subject_id=None):
    return run_query(
        """
        INSERT INTO notifications
            (teacher_id, event_id, student_id, student_ids, subject_id,
             message, created_at, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'NEW')
        """,
        (teacher_id, event_id, student_id, student_ids, subject_id, message,
         datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        commit=True,
    )


def exists_for_teacher_event_subject(teacher_id, event_id, subject_id):
    return run_query(
        """
        SELECT notification_id FROM notifications
        WHERE teacher_id = ? AND event_id = ? AND subject_id IS ?
        """,
        (teacher_id, event_id, subject_id), fetch="one",
    ) is not None


def get_for_teacher(teacher_id, status=None):
    query = """
        SELECT n.*, e.event_name, e.event_date, e.start_time, e.end_time, e.venue,
               sub.subject_name
        FROM notifications n
        JOIN events e ON n.event_id = e.event_id
        LEFT JOIN subjects sub ON n.subject_id = sub.subject_id
        WHERE n.teacher_id = ?
    """
    params = [teacher_id]
    if status:
        query += " AND n.status = ?"
        params.append(status)
    query += " ORDER BY n.created_at DESC"
    return run_query(query, tuple(params), fetch="all")


def get_by_id(notification_id):
    return run_query(
        """
        SELECT n.*, e.event_name, e.event_date, e.start_time, e.end_time, e.venue,
               sub.subject_name, t.name AS teacher_name
        FROM notifications n
        JOIN events e ON n.event_id = e.event_id
        LEFT JOIN subjects sub ON n.subject_id = sub.subject_id
        JOIN teachers t ON n.teacher_id = t.teacher_id
        WHERE n.notification_id = ?
        """,
        (notification_id,), fetch="one",
    )


def set_status(notification_id, status):
    run_query(
        "UPDATE notifications SET status = ? WHERE notification_id = ?",
        (status, notification_id), commit=True,
    )


def get_all():
    return run_query(
        """
        SELECT n.*, e.event_name, t.name AS teacher_name, sub.subject_name
        FROM notifications n
        JOIN events e ON n.event_id = e.event_id
        JOIN teachers t ON n.teacher_id = t.teacher_id
        LEFT JOIN subjects sub ON n.subject_id = sub.subject_id
        ORDER BY n.created_at DESC
        """,
        fetch="all",
    )


def count_pending():
    row = run_query(
        "SELECT COUNT(*) AS c FROM notifications WHERE status != 'ACKNOWLEDGED'",
        fetch="one",
    )
    return row["c"] if row else 0
