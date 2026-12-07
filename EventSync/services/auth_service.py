"""
services/auth_service.py
--------------------------
Handles login for all four roles. Returns a plain dict describing the
logged-in user (never the password hash) or None on failure.
"""

from config import ROLE_ADMIN, ROLE_STUDENT, ROLE_TEACHER, ROLE_EVENT_MANAGER
from models import lookup_model, student_model, teacher_model
from utils.password_utils import verify_password


def login(role: str, username: str, password: str):
    username = (username or "").strip()
    password = password or ""

    if role == ROLE_ADMIN:
        row = lookup_model.get_admin_by_username(username)
        if row and row["is_active"] and verify_password(password, row["password_hash"]):
            return {
                "role": ROLE_ADMIN,
                "id": row["admin_id"],
                "name": row["name"],
                "username": row["username"],
            }
        return None

    if role == ROLE_TEACHER:
        row = teacher_model.get_by_employee_id(username, role="TEACHER")
        if row and row["is_active"] and verify_password(password, row["password_hash"]):
            return {
                "role": ROLE_TEACHER,
                "id": row["teacher_id"],
                "name": row["name"],
                "username": row["employee_id"],
                "department_id": row["department_id"],
            }
        return None

    if role == ROLE_EVENT_MANAGER:
        row = teacher_model.get_by_employee_id(username, role="EVENT_MANAGER")
        if row and row["is_active"] and verify_password(password, row["password_hash"]):
            return {
                "role": ROLE_EVENT_MANAGER,
                "id": row["teacher_id"],
                "name": row["name"],
                "username": row["employee_id"],
                "department_id": row["department_id"],
            }
        return None

    if role == ROLE_STUDENT:
        row = student_model.get_by_roll(username)
        if row and row["is_active"] and verify_password(password, row["password_hash"]):
            return {
                "role": ROLE_STUDENT,
                "id": row["student_id"],
                "name": row["name"],
                "username": row["roll_no"],
                "department_id": row["department_id"],
                "semester_id": row["semester_id"],
                "section_id": row["section_id"],
                "department_name": row["department_name"],
                "semester_number": row["semester_number"],
                "section_name": row["section_name"],
            }
        return None

    return None
