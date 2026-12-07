"""
services/validation_service.py
---------------------------------
Higher-level validation that combines the pure helpers in utils.validators
with database lookups (e.g. "does this roll number actually exist?").
Centralising this means the same rules apply whether a student is added
through the GUI form or through a bulk CSV/Excel import.
"""

from utils import validators
from models import student_model


def validate_event_fields(event_name, event_date, start_time, end_time, venue):
    errors = []
    if not validators.non_empty(event_name):
        errors.append("Event name is required.")
    if not validators.is_valid_date(event_date):
        errors.append("Event date must be in YYYY-MM-DD format.")
    if not validators.is_valid_time(start_time) or not validators.is_valid_time(end_time):
        errors.append("Start/End time must be in HH:MM (24-hour) format.")
    elif not validators.is_start_before_end(start_time, end_time):
        errors.append("Start time must be earlier than end time.")
    if not validators.non_empty(venue):
        errors.append("Venue is required.")
    return errors


def validate_timetable_fields(day, start_time, end_time):
    errors = []
    if day not in validators.DAYS_OF_WEEK:
        errors.append(f"Day must be one of {validators.DAYS_OF_WEEK}.")
    if not validators.is_valid_time(start_time) or not validators.is_valid_time(end_time):
        errors.append("Start/End time must be HH:MM.")
    elif not validators.is_start_before_end(start_time, end_time):
        errors.append("Start time must be earlier than end time.")
    return errors


def validate_roll_number_exists(roll_no):
    student = student_model.get_by_roll(roll_no)
    if not student:
        return None, f"Roll number '{roll_no}' does not exist."
    if not student["is_active"]:
        return None, f"Student with roll number '{roll_no}' is deactivated."
    return student, None


def validate_student_fields(roll_no, name, email):
    errors = []
    if not validators.non_empty(roll_no):
        errors.append("Roll number is required.")
    if not validators.non_empty(name):
        errors.append("Name is required.")
    if not validators.is_valid_email(email):
        errors.append("Email format looks invalid.")
    return errors
