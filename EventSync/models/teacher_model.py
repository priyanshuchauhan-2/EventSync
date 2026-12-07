"""
models/teacher_model.py
------------------------
All direct database access for the `teachers` table. This table stores both
plain Teachers and Event Managers, distinguished by the `role` column
('TEACHER' or 'EVENT_MANAGER').
"""

from database.db import run_query
from utils.password_utils import hash_password


def get_all(role=None, include_inactive=True):
    query = """
        SELECT t.*, d.department_name
        FROM teachers t
        JOIN departments d ON t.department_id = d.department_id
        WHERE 1=1
    """
    params = []
    if role:
        query += " AND t.role = ?"
        params.append(role)
    if not include_inactive:
        query += " AND t.is_active = 1"
    query += " ORDER BY t.name"
    return run_query(query, tuple(params), fetch="all")


def get_by_id(teacher_id):
    return run_query(
        """
        SELECT t.*, d.department_name FROM teachers t
        JOIN departments d ON t.department_id = d.department_id
        WHERE t.teacher_id = ?
        """,
        (teacher_id,),
        fetch="one",
    )


def get_by_employee_id(employee_id, role=None):
    if role:
        return run_query(
            "SELECT * FROM teachers WHERE employee_id = ? AND role = ?",
            (employee_id, role),
            fetch="one",
        )
    return run_query(
        "SELECT * FROM teachers WHERE employee_id = ?", (employee_id,), fetch="one"
    )


def employee_id_exists(employee_id):
    return run_query(
        "SELECT teacher_id FROM teachers WHERE employee_id = ?",
        (employee_id,), fetch="one"
    ) is not None


def create(employee_id, name, department_id, email, plain_password, role="TEACHER"):
    return run_query(
        """
        INSERT INTO teachers
            (employee_id, name, department_id, email, password_hash, role, is_active)
        VALUES (?, ?, ?, ?, ?, ?, 1)
        """,
        (employee_id, name, department_id, email, hash_password(plain_password), role),
        commit=True,
    )


def update(teacher_id, name, department_id, email):
    run_query(
        "UPDATE teachers SET name = ?, department_id = ?, email = ? WHERE teacher_id = ?",
        (name, department_id, email, teacher_id),
        commit=True,
    )


def set_active(teacher_id, is_active: bool):
    run_query(
        "UPDATE teachers SET is_active = ? WHERE teacher_id = ?",
        (1 if is_active else 0, teacher_id),
        commit=True,
    )


def count_all():
    row = run_query(
        "SELECT COUNT(*) AS c FROM teachers WHERE role = 'TEACHER'", fetch="one"
    )
    return row["c"] if row else 0
