"""
models/student_model.py
------------------------
All direct database access for the `students` table.
"""

from database.db import run_query
from utils.password_utils import hash_password


def get_all(include_inactive=True):
    if include_inactive:
        query = """
            SELECT s.*, d.department_name, sem.semester_number, sec.section_name
            FROM students s
            JOIN departments d ON s.department_id = d.department_id
            JOIN semesters sem ON s.semester_id = sem.semester_id
            JOIN sections sec ON s.section_id = sec.section_id
            ORDER BY s.name
        """
    else:
        query = """
            SELECT s.*, d.department_name, sem.semester_number, sec.section_name
            FROM students s
            JOIN departments d ON s.department_id = d.department_id
            JOIN semesters sem ON s.semester_id = sem.semester_id
            JOIN sections sec ON s.section_id = sec.section_id
            WHERE s.is_active = 1
            ORDER BY s.name
        """
    return run_query(query, fetch="all")


def get_by_id(student_id):
    return run_query(
        """
        SELECT s.*, d.department_name, sem.semester_number, sec.section_name
        FROM students s
        JOIN departments d ON s.department_id = d.department_id
        JOIN semesters sem ON s.semester_id = sem.semester_id
        JOIN sections sec ON s.section_id = sec.section_id
        WHERE s.student_id = ?
        """,
        (student_id,),
        fetch="one",
    )


def get_by_roll(roll_no):
    return run_query(
        """
        SELECT s.*, d.department_name, sem.semester_number, sec.section_name
        FROM students s
        JOIN departments d ON s.department_id = d.department_id
        JOIN semesters sem ON s.semester_id = sem.semester_id
        JOIN sections sec ON s.section_id = sec.section_id
        WHERE s.roll_no = ?
        """,
        (roll_no,),
        fetch="one",
    )


def roll_exists(roll_no):
    return run_query(
        "SELECT student_id FROM students WHERE roll_no = ?", (roll_no,), fetch="one"
    ) is not None


def create(roll_no, name, department_id, semester_id, section_id, email, plain_password):
    return run_query(
        """
        INSERT INTO students
            (roll_no, name, department_id, semester_id, section_id, email,
             password_hash, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, 1)
        """,
        (roll_no, name, department_id, semester_id, section_id, email,
         hash_password(plain_password)),
        commit=True,
    )


def update(student_id, name, department_id, semester_id, section_id, email):
    run_query(
        """
        UPDATE students
        SET name = ?, department_id = ?, semester_id = ?, section_id = ?, email = ?
        WHERE student_id = ?
        """,
        (name, department_id, semester_id, section_id, email, student_id),
        commit=True,
    )


def set_active(student_id, is_active: bool):
    run_query(
        "UPDATE students SET is_active = ? WHERE student_id = ?",
        (1 if is_active else 0, student_id),
        commit=True,
    )


def search(keyword=None, department_id=None, semester_id=None, section_id=None):
    query = """
        SELECT s.*, d.department_name, sem.semester_number, sec.section_name
        FROM students s
        JOIN departments d ON s.department_id = d.department_id
        JOIN semesters sem ON s.semester_id = sem.semester_id
        JOIN sections sec ON s.section_id = sec.section_id
        WHERE 1=1
    """
    params = []
    if keyword:
        query += " AND (s.name LIKE ? OR s.roll_no LIKE ?)"
        params += [f"%{keyword}%", f"%{keyword}%"]
    if department_id:
        query += " AND s.department_id = ?"
        params.append(department_id)
    if semester_id:
        query += " AND s.semester_id = ?"
        params.append(semester_id)
    if section_id:
        query += " AND s.section_id = ?"
        params.append(section_id)
    query += " ORDER BY s.name"
    return run_query(query, tuple(params), fetch="all")


def count_all():
    row = run_query("SELECT COUNT(*) AS c FROM students", fetch="one")
    return row["c"] if row else 0
