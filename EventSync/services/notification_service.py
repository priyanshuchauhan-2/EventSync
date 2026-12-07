"""
services/notification_service.py
------------------------------------
THE MAIN USP OF EVENTSYNC: "Automatic Participation-to-Faculty Notification".

When an Event Manager locks an event's participant list, this module:

  1. Groups the locked-in participants by (department, semester, section)
     because those three fields determine which timetable applies to them.
  2. Works out the day of week for the event date.
  3. Looks up the ACTIVE timetable for that (department, semester, section)
     on that day.
  4. Finds every timetable slot that time-overlaps the event
     (see utils.validators.ranges_overlap).
  5. For every overlapping slot it knows the subject + teacher, i.e. exactly
     which class the students would otherwise have been sitting in.
  6. Groups all affected students per (teacher, subject) pair into ONE
     notification (so a teacher with 5 affected students gets a single,
     readable message instead of 5 separate ones).
  7. If a student's period at that time is free (no timetable row at all,
     or the timetable row overlaps nothing), NO notification is generated
     for that teacher - this is the "free period" edge case.

This function is idempotent-ish: if called twice for the same event it will
simply create duplicate notification rows, so the GUI only calls it once,
at the moment of locking.
"""

from collections import defaultdict

from models import event_model, participation_model, timetable_model, notification_model
from utils.validators import ranges_overlap, day_name_from_date


def generate_notifications_for_event(event_id):
    event = event_model.get_by_id(event_id)
    if not event:
        return {"error": "Event not found."}

    participants = participation_model.get_participants(event_id)
    if not participants:
        return {"notifications_created": 0, "groups_checked": 0, "details": []}

    day_of_week = day_name_from_date(event["event_date"])

    # Group students by (department_id, semester_id, section_id) - this is
    # the key that determines which timetable applies.
    groups = defaultdict(list)
    for p in participants:
        key = (p["department_id"], p["semester_id"], p["section_id"])
        groups[key].append(p)

    # affected[(teacher_id, subject_id)] -> {"students": [...], "section_name":..}
    affected = defaultdict(lambda: {"students": [], "section_label": "", "subject_name": ""})

    for (dept_id, sem_id, sec_id), students in groups.items():
        timetable_entries = timetable_model.get_active_timetable(
            dept_id, sem_id, sec_id, day_of_week=day_of_week
        )
        section_label = None
        if students:
            section_label = (
                f"{students[0]['department_name']} "
                f"{students[0]['semester_number']}-{students[0]['section_name']}"
            )

        for entry in timetable_entries:
            if ranges_overlap(
                event["start_time"], event["end_time"], entry["start_time"], entry["end_time"]
            ):
                key = (entry["teacher_id"], entry["subject_id"])
                affected[key]["students"].extend(students)
                affected[key]["section_label"] = section_label
                affected[key]["subject_name"] = entry["subject_name"]
        # If no timetable entry overlaps -> free period -> no notification
        # for this group (handled implicitly: nothing added to `affected`).

    notifications_created = 0
    details = []

    for (teacher_id, subject_id), info in affected.items():
        students = info["students"]
        if not students:
            continue
        count = len(students)
        section_label = info["section_label"]
        subject_name = info["subject_name"]
        student_ids_csv = ",".join(str(s["student_id"]) for s in students)

        if count == 1:
            s = students[0]
            message = (
                f"{s['name']} from {section_label} is participating in "
                f"{event['event_name']} from {event['start_time']} to {event['end_time']} "
                f"during your scheduled {subject_name} class."
            )
        else:
            message = (
                f"{count} students from {section_label} are participating in "
                f"{event['event_name']} from {event['start_time']} to {event['end_time']} "
                f"during your scheduled {subject_name} class."
            )

        notification_model.create(
            teacher_id=teacher_id,
            event_id=event_id,
            message=message,
            student_id=None,
            student_ids=student_ids_csv,
            subject_id=subject_id,
        )
        notifications_created += 1
        details.append(
            {
                "teacher_id": teacher_id,
                "subject": subject_name,
                "student_count": count,
                "section": section_label,
            }
        )

    return {
        "notifications_created": notifications_created,
        "groups_checked": len(groups),
        "details": details,
    }


def get_notification_students(notification):
    """Given a notification row, resolve the full student list it covers."""
    from models import student_model  # local import to avoid a cycle at module load

    ids_csv = notification["student_ids"]
    if ids_csv:
        ids = [int(x) for x in ids_csv.split(",") if x.strip()]
        return [student_model.get_by_id(i) for i in ids]
    if notification["student_id"]:
        return [student_model.get_by_id(notification["student_id"])]
    return []


def mark_viewed(notification_id):
    from config import NOTIF_VIEWED
    notification_model.set_status(notification_id, NOTIF_VIEWED)


def acknowledge(notification_id):
    from config import NOTIF_ACKNOWLEDGED
    notification_model.set_status(notification_id, NOTIF_ACKNOWLEDGED)


def get_for_teacher(teacher_id, status=None):
    return notification_model.get_for_teacher(teacher_id, status)
