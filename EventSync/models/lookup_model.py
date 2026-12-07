"""
models/lookup_model.py
------------------------
Database access for the small reference/lookup tables: departments,
semesters, sections, subjects, and admins. Grouped into one file since each
table only needs a handful of simple queries.
"""

from database.db import run_query
from utils.password_utils import hash_password

# ---------------------------------------------------------------------------
# Departments
# ---------------------------------------------------------------------------

def get_departments():
    return run_query("SELECT * FROM departments ORDER BY department_name", fetch="all")


def get_department_by_id(department_id):
    return run_query(
        "SELECT * FROM departments WHERE department_id = ?", (department_id,), fetch="one"
    )


def get_department_by_name(name):
    return run_query(
        "SELECT * FROM departments WHERE department_name = ?", (name,), fetch="one"
    )


def add_department(name):
    existing = get_department_by_name(name)
    if existing:
        return existing["department_id"]
    return run_query(
        "INSERT INTO departments (department_name) VALUES (?)", (name,), commit=True
    )


# ---------------------------------------------------------------------------
# Semesters
# ---------------------------------------------------------------------------

def get_semesters():
    return run_query("SELECT * FROM semesters ORDER BY semester_number", fetch="all")


def get_semester_by_number(number):
    return run_query(
        "SELECT * FROM semesters WHERE semester_number = ?", (number,), fetch="one"
    )


def add_semester(number):
    existing = get_semester_by_number(number)
    if existing:
        return existing["semester_id"]
    return run_query(
        "INSERT INTO semesters (semester_number) VALUES (?)", (number,), commit=True
    )


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------

def get_sections():
    return run_query(
        """
        SELECT sec.*, d.department_name, sem.semester_number
        FROM sections sec
        JOIN departments d ON sec.department_id = d.department_id
        JOIN semesters sem ON sec.semester_id = sem.semester_id
        ORDER BY d.department_name, sem.semester_number, sec.section_name
        """,
        fetch="all",
    )


def get_section_by_id(section_id):
    return run_query(
        """
        SELECT sec.*, d.department_name, sem.semester_number
        FROM sections sec
        JOIN departments d ON sec.department_id = d.department_id
        JOIN semesters sem ON sec.semester_id = sem.semester_id
        WHERE sec.section_id = ?
        """,
        (section_id,), fetch="one",
    )


def get_section(department_id, semester_id, section_name):
    return run_query(
        """
        SELECT * FROM sections
        WHERE department_id = ? AND semester_id = ? AND section_name = ?
        """,
        (department_id, semester_id, section_name),
        fetch="one",
    )


def add_section(department_id, semester_id, section_name):
    existing = get_section(department_id, semester_id, section_name)
    if existing:
        return existing["section_id"]
    return run_query(
        """
        INSERT INTO sections (department_id, semester_id, section_name)
        VALUES (?, ?, ?)
        """,
        (department_id, semester_id, section_name),
        commit=True,
    )


# ---------------------------------------------------------------------------
# Subjects
# ---------------------------------------------------------------------------

def get_subjects(department_id=None):
    if department_id:
        return run_query(
            "SELECT * FROM subjects WHERE department_id = ? ORDER BY subject_name",
            (department_id,), fetch="all",
        )
    return run_query("SELECT * FROM subjects ORDER BY subject_name", fetch="all")


def get_subject(subject_name, department_id):
    return run_query(
        "SELECT * FROM subjects WHERE subject_name = ? AND department_id = ?",
        (subject_name, department_id), fetch="one",
    )


def add_subject(subject_name, department_id):
    existing = get_subject(subject_name, department_id)
    if existing:
        return existing["subject_id"]
    return run_query(
        "INSERT INTO subjects (subject_name, department_id) VALUES (?, ?)",
        (subject_name, department_id), commit=True,
    )


# ---------------------------------------------------------------------------
# Admins
# ---------------------------------------------------------------------------

def get_admin_by_username(username):
    return run_query(
        "SELECT * FROM admins WHERE username = ?", (username,), fetch="one"
    )


def create_admin(username, name, plain_password):
    existing = get_admin_by_username(username)
    if existing:
        return existing["admin_id"]
    return run_query(
        "INSERT INTO admins (username, name, password_hash) VALUES (?, ?, ?)",
        (username, name, hash_password(plain_password)),
        commit=True,
    )
