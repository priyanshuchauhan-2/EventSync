"""
services/participant_service.py
----------------------------------
Business logic for adding/removing event participants, and for the
participant-list locking security feature.

When the list is locked, the notification engine automatically runs so the
"Automatic Participation-to-Faculty Notification" USP fires without any
manual step.
"""

import pandas as pd

from models import event_model, participation_model, student_model
from services import notification_service
from services.validation_service import validate_roll_number_exists


def register_student(event_id, roll_no):
    """Used by the Student dashboard's self-service 'Register for event'."""
    event = event_model.get_by_id(event_id)
    if not event:
        return False, "Event not found."
    if event["is_locked"]:
        return False, "Registration is closed - the participant list has been locked."
    if event["status"] in ("COMPLETED", "CANCELLED"):
        return False, f"Cannot register - event is {event['status']}."

    student, err = validate_roll_number_exists(roll_no)
    if err:
        return False, err

    if participation_model.is_registered(event_id, student["student_id"]):
        return False, "You are already registered for this event."

    participation_model.register(event_id, student["student_id"])
    return True, "Registration successful!"


def add_participant_manual(event_id, roll_no):
    """Used by the Event Manager to manually add a participant by roll number."""
    event = event_model.get_by_id(event_id)
    if not event:
        return False, "Event not found."
    if event["is_locked"]:
        return False, "Participant list is LOCKED. Unlock (Admin) before editing."

    student, err = validate_roll_number_exists(roll_no)
    if err:
        return False, err

    if participation_model.is_registered(event_id, student["student_id"]):
        return False, f"{student['name']} ({roll_no}) is already registered."

    participation_model.register(event_id, student["student_id"])
    return True, f"Added {student['name']} ({roll_no})."


def remove_participant(event_id, student_id):
    event = event_model.get_by_id(event_id)
    if not event:
        return False, "Event not found."
    if event["is_locked"]:
        return False, "Participant list is LOCKED. Cannot remove participants."
    participation_model.remove(event_id, student_id)
    return True, "Participant removed."


def bulk_add_from_file(event_id, filepath):
    """
    Import participants from a CSV/Excel file. Expected column: Roll_No
    (case-insensitive match on a column containing 'roll').
    Returns a summary dict.
    """
    event = event_model.get_by_id(event_id)
    if not event:
        return {"error": "Event not found."}
    if event["is_locked"]:
        return {"error": "Participant list is LOCKED."}

    try:
        if filepath.lower().endswith(".csv"):
            df = pd.read_csv(filepath, dtype=str)
        else:
            df = pd.read_excel(filepath, dtype=str)
    except Exception as exc:
        return {"error": f"Could not read file: {exc}"}

    roll_col = None
    for col in df.columns:
        if "roll" in col.lower():
            roll_col = col
            break
    if roll_col is None:
        return {"error": "No column containing 'Roll' found in the file."}

    total = 0
    success = 0
    failed_rows = []

    for _, row in df.iterrows():
        roll_no = str(row[roll_col]).strip()
        if not roll_no or roll_no.lower() == "nan":
            continue
        total += 1
        student, err = validate_roll_number_exists(roll_no)
        if err:
            failed_rows.append((roll_no, err))
            continue
        if participation_model.is_registered(event_id, student["student_id"]):
            failed_rows.append((roll_no, "Already registered."))
            continue
        participation_model.register(event_id, student["student_id"])
        success += 1

    return {
        "total": total,
        "success": success,
        "failed": len(failed_rows),
        "failed_rows": failed_rows,
    }


def get_participants(event_id):
    return participation_model.get_participants(event_id)


def lock_list(event_id):
    event_model.set_locked(event_id, True)
    # Trigger the automatic notification engine - the core USP.
    summary = notification_service.generate_notifications_for_event(event_id)
    return summary


def unlock_list(event_id):
    """Admin-only emergency override."""
    event_model.set_locked(event_id, False)
