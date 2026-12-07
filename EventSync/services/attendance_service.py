"""
services/attendance_service.py
---------------------------------
Attendance security rules (see brief section 15):
  * Only Event Manager and Admin can mark attendance.
  * Teachers cannot mark attendance directly.
  * Students can never mark their own attendance.
  * Once marked, normal users cannot edit; Admin can correct with an audit
    trail (attendance_audit table).
"""

from config import ROLE_ADMIN, ROLE_EVENT_MANAGER
from models import attendance_model, participation_model

AUTHORIZED_TO_MARK = {ROLE_ADMIN, ROLE_EVENT_MANAGER}


def mark_attendance(event_id, student_id, status, current_user):
    if current_user["role"] not in AUTHORIZED_TO_MARK:
        return False, "You are not authorized to mark attendance."
    if not participation_model.is_registered(event_id, student_id):
        return False, "Student is not a registered participant of this event."
    if status not in ("PRESENT", "ABSENT"):
        return False, "Invalid attendance status."

    marked_by_label = f"{current_user['role']}: {current_user['name']}"
    attendance_model.mark(event_id, student_id, status, marked_by_label)
    return True, "Attendance recorded."


def admin_correct_attendance(attendance_id, new_status, current_user, reason):
    if current_user["role"] != ROLE_ADMIN:
        return False, "Only Admin can correct submitted attendance."
    ok = attendance_model.admin_override(
        attendance_id, new_status, f"{current_user['role']}: {current_user['name']}", reason
    )
    if not ok:
        return False, "Attendance record not found."
    return True, "Attendance corrected (audit logged)."


def get_for_event(event_id):
    return attendance_model.get_for_event(event_id)


def get_for_student(student_id):
    return attendance_model.get_for_student(student_id)


def attendance_summary(event_id):
    present, absent = attendance_model.counts_for_event(event_id)
    total_participants = participation_model.count_for_event(event_id)
    return {
        "present": present,
        "absent": absent,
        "marked": present + absent,
        "total_participants": total_participants,
        "unmarked": max(total_participants - (present + absent), 0),
    }
