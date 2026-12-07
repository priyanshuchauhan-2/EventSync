"""
models/participation_model.py
-------------------------------
Database access for the `participations` table (event registrations).
"""

from datetime import datetime
from database.db import run_query


def is_registered(event_id, student_id):
    return run_query(
        "SELECT participation_id FROM participations WHERE event_id = ? AND student_id = ?",
        (event_id, student_id), fetch="one",
    ) is not None


def register(event_id, student_id):
    return run_query(
        """
        INSERT INTO participations (event_id, student_id, registration_date, registration_status)
        VALUES (?, ?, ?, 'ACTIVE')
        """,
        (event_id, student_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        commit=True,
    )


def remove(event_id, student_id):
    run_query(
        "DELETE FROM participations WHERE event_id = ? AND student_id = ?",
        (event_id, student_id), commit=True,
    )


def get_participants(event_id):
    return run_query(
        """
        SELECT p.*, s.roll_no, s.name, s.department_id, s.semester_id, s.section_id,
               d.department_name, sem.semester_number, sec.section_name
        FROM participations p
        JOIN students s ON p.student_id = s.student_id
        JOIN departments d ON s.department_id = d.department_id
        JOIN semesters sem ON s.semester_id = sem.semester_id
        JOIN sections sec ON s.section_id = sec.section_id
        WHERE p.event_id = ? AND p.registration_status = 'ACTIVE'
        ORDER BY s.name
        """,
        (event_id,), fetch="all",
    )


def get_registrations_for_student(student_id):
    return run_query(
        """
        SELECT p.*, e.event_name, e.event_date, e.start_time, e.end_time,
               e.venue, e.status AS event_status
        FROM participations p
        JOIN events e ON p.event_id = e.event_id
        WHERE p.student_id = ? AND p.registration_status = 'ACTIVE'
        ORDER BY e.event_date DESC
        """,
        (student_id,), fetch="all",
    )


def count_all():
    row = run_query(
        "SELECT COUNT(*) AS c FROM participations WHERE registration_status='ACTIVE'",
        fetch="one",
    )
    return row["c"] if row else 0


def count_for_event(event_id):
    row = run_query(
        "SELECT COUNT(*) AS c FROM participations WHERE event_id=? AND registration_status='ACTIVE'",
        (event_id,), fetch="one",
    )
    return row["c"] if row else 0
