"""
services/timetable_service.py
--------------------------------
Handles manual timetable CRUD plus the Excel/CSV bulk-import workflow
described in the brief:

Expected columns (case-insensitive, order does not matter):
    Department, Semester, Section, Day, Start_Time, End_Time, Subject,
    Teacher_Employee_ID

Validation performed per row:
    1. All required columns present (checked once for the whole file).
    2. Department must already exist (created on the fly is NOT allowed -
       admin manages departments separately) - actually here we auto-create
       department/section/subject if missing, since the sample data files are
       meant to "just work" out of the box for a demo; teacher must exist.
    3. Semester must be a valid integer.
    4. Section resolved/created under department+semester.
    5. Teacher employee id must exist.
    6. Start/End time must be valid HH:MM and start < end.
    7. Duplicate/conflicting slot in the same import for the same
       department/semester/section/day: overlapping start/end -> rejected.
"""

import pandas as pd

from models import lookup_model, teacher_model, timetable_model
from utils.validators import (
    DAYS_OF_WEEK, is_valid_time, is_start_before_end, ranges_overlap,
)

REQUIRED_COLUMNS = [
    "department", "semester", "section", "day", "start_time", "end_time",
    "subject", "teacher_employee_id",
]


def _normalise_columns(df):
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df


def import_timetable_file(filepath):
    """
    Reads a CSV or Excel file and imports the timetable, returning a summary
    dict: {total, success, failed, failed_rows: [(row_dict, reason)], }
    """
    try:
        if filepath.lower().endswith(".csv"):
            df = pd.read_csv(filepath, dtype=str)
        else:
            df = pd.read_excel(filepath, dtype=str)
    except Exception as exc:
        return {"error": f"Could not read file: {exc}"}

    df = _normalise_columns(df)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return {"error": f"Missing required column(s): {', '.join(missing)}"}

    total = 0
    success = 0
    failed_rows = []

    # Track slots inserted in *this* import to detect internal conflicts,
    # keyed by (dept_id, sem_id, sec_id, day) -> list of (start,end)
    seen_slots = {}
    # Track the max existing version per (dept,sem,sec) combo touched, so we
    # only bump the version / deactivate old rows once per combo.
    touched_combos = {}

    new_rows_by_combo = {}

    for _, raw_row in df.iterrows():
        total += 1
        row = {k: (str(v).strip() if pd.notna(v) else "") for k, v in raw_row.items()}

        dept_name = row.get("department", "")
        sem_raw = row.get("semester", "")
        section_name = row.get("section", "")
        day = row.get("day", "").strip().title()
        start_time = row.get("start_time", "")
        end_time = row.get("end_time", "")
        subject_name = row.get("subject", "")
        employee_id = row.get("teacher_employee_id", "")

        if not all([dept_name, sem_raw, section_name, day, start_time, end_time,
                    subject_name, employee_id]):
            failed_rows.append((row, "One or more required fields are empty."))
            continue

        if day not in DAYS_OF_WEEK:
            failed_rows.append((row, f"Invalid day '{day}'. Must be one of {DAYS_OF_WEEK}."))
            continue

        try:
            semester_number = int(float(sem_raw))
        except ValueError:
            failed_rows.append((row, f"Invalid semester value '{sem_raw}'."))
            continue

        if not is_valid_time(start_time) or not is_valid_time(end_time):
            failed_rows.append((row, "Invalid time format (expected HH:MM)."))
            continue
        if not is_start_before_end(start_time, end_time):
            failed_rows.append((row, "Start time must be before end time."))
            continue

        teacher = teacher_model.get_by_employee_id(employee_id)
        if not teacher:
            failed_rows.append((row, f"Teacher employee ID '{employee_id}' not found."))
            continue

        department_id = lookup_model.add_department(dept_name)
        semester_id = lookup_model.add_semester(semester_number)
        section_id = lookup_model.add_section(department_id, semester_id, section_name)
        subject_id = lookup_model.add_subject(subject_name, department_id)

        combo_key = (department_id, semester_id, section_id)
        slot_key = (combo_key, day)
        seen_slots.setdefault(slot_key, [])

        conflict = False
        for (s, e) in seen_slots[slot_key]:
            if ranges_overlap(start_time, end_time, s, e):
                conflict = True
                break
        if conflict:
            failed_rows.append((row, f"Conflicts with another row in this file on {day}."))
            continue
        seen_slots[slot_key].append((start_time, end_time))

        touched_combos[combo_key] = True
        new_rows_by_combo.setdefault(combo_key, []).append(
            (department_id, semester_id, section_id, day, start_time, end_time,
             subject_id, teacher["teacher_id"])
        )
        success += 1

    # Now commit: for every touched combo, bump version and deactivate old rows
    for combo_key, rows in new_rows_by_combo.items():
        department_id, semester_id, section_id = combo_key
        current_version = timetable_model.get_max_version(department_id, semester_id, section_id)
        new_version = current_version + 1
        timetable_model.deactivate_all(department_id, semester_id, section_id)
        final_rows = [r + (new_version, 1) for r in rows]
        timetable_model.insert_many(final_rows)

    return {
        "total": total,
        "success": success,
        "failed": len(failed_rows),
        "failed_rows": failed_rows,
    }


def add_manual_entry(department_id, semester_id, section_id, day, start_time,
                      end_time, subject_id, teacher_id):
    from services.validation_service import validate_timetable_fields
    errors = validate_timetable_fields(day, start_time, end_time)
    if errors:
        return None, errors

    # Conflict check against currently active timetable for this section/day
    existing = timetable_model.get_active_timetable(department_id, semester_id, section_id, day)
    for entry in existing:
        if ranges_overlap(start_time, end_time, entry["start_time"], entry["end_time"]):
            return None, [
                f"Conflicts with existing slot {entry['start_time']}-{entry['end_time']} "
                f"({entry['subject_name']})."
            ]

    version = timetable_model.get_max_version(department_id, semester_id, section_id) or 1
    entry_id = timetable_model.add_entry(
        department_id, semester_id, section_id, day, start_time, end_time,
        subject_id, teacher_id, version, is_active=1
    )
    return entry_id, []


def get_active_timetable(department_id, semester_id, section_id):
    return timetable_model.get_active_timetable(department_id, semester_id, section_id)


def get_all_versions(department_id, semester_id, section_id):
    return timetable_model.get_all_versions(department_id, semester_id, section_id)


def delete_entry(timetable_id):
    timetable_model.delete_entry(timetable_id)


def update_entry(timetable_id, day, start_time, end_time, subject_id, teacher_id):
    from services.validation_service import validate_timetable_fields
    errors = validate_timetable_fields(day, start_time, end_time)
    if errors:
        return False, errors
    timetable_model.update_entry(timetable_id, day, start_time, end_time, subject_id, teacher_id)
    return True, []
