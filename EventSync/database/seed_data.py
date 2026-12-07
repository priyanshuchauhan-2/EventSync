"""
database/seed_data.py
------------------------
Populates the database with enough realistic demo data to run all six
showcase scenarios described in the project brief, straight after the very
first launch.

seed_if_empty()   -> called once from main.py at startup; does nothing if
                     data already exists (so re-running the app does not
                     duplicate demo data).
reset_demo_data() -> wipes every table and reseeds from scratch. Exposed to
                     the Admin dashboard as "Reset Demo Data".
"""

from datetime import datetime, timedelta

from database.db import get_connection
from models import lookup_model, student_model, teacher_model, event_model
from models import timetable_model, participation_model, attendance_model
from services.notification_service import generate_notifications_for_event


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _next_date_for_weekday(weekday_name, from_today_inclusive=True):
    """Return the next date (YYYY-MM-DD) that falls on the given weekday
    name (e.g. 'Monday'), counting today as a candidate."""
    names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    target = names.index(weekday_name)
    today = datetime.now().date()
    offset = (target - today.weekday()) % 7
    if offset == 0 and not from_today_inclusive:
        offset = 7
    return (today + timedelta(days=offset)).strftime("%Y-%m-%d")


def _past_date(days_ago):
    return (datetime.now().date() - timedelta(days=days_ago)).strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Main seed routine
# ---------------------------------------------------------------------------

def seed_demo_data():
    # ---- Reference data ----------------------------------------------
    dept_bca = lookup_model.add_department("BCA")
    dept_bba = lookup_model.add_department("BBA")
    dept_btech = lookup_model.add_department("B.Tech")
    dept_mba = lookup_model.add_department("MBA")

    sem3 = lookup_model.add_semester(3)

    sec_bca_g = lookup_model.add_section(dept_bca, sem3, "G")
    sec_bca_a = lookup_model.add_section(dept_bca, sem3, "A")
    sec_bca_b = lookup_model.add_section(dept_bca, sem3, "B")
    sec_bba_a = lookup_model.add_section(dept_bba, sem3, "A")
    sec_btech_a = lookup_model.add_section(dept_btech, sem3, "A")
    sec_mba_a = lookup_model.add_section(dept_mba, sem3, "A")

    subj_python = lookup_model.add_subject("Python", dept_bca)
    subj_dbms = lookup_model.add_subject("DBMS", dept_bca)
    subj_cn = lookup_model.add_subject("Computer Networks", dept_bca)
    subj_se = lookup_model.add_subject("Software Engineering", dept_bca)
    subj_webtech = lookup_model.add_subject("Web Technology", dept_bca)
    lookup_model.add_subject("Mathematics", dept_bba)
    lookup_model.add_subject("Data Analytics", dept_mba)
    lookup_model.add_subject("Java", dept_btech)

    # ---- Admin ----------------------------------------------------------
    lookup_model.create_admin("admin", "System Administrator", "admin123")

    # ---- Teachers + Event Manager ---------------------------------------
    t001 = teacher_model.create("T001", "Amit Sharma", dept_bca, "amit.sharma@eventsync.edu", "teacher123", role="TEACHER")
    t002 = teacher_model.create("T002", "Neha Joshi", dept_bca, "neha.joshi@eventsync.edu", "teacher123", role="TEACHER")
    t003 = teacher_model.create("T003", "Deepak Verma", dept_bca, "deepak.verma@eventsync.edu", "teacher123", role="TEACHER")
    t004 = teacher_model.create("T004", "Anjali Rawat", dept_bca, "anjali.rawat@eventsync.edu", "teacher123", role="TEACHER")
    t005 = teacher_model.create("T005", "Rohit Singh", dept_bca, "rohit.singh@eventsync.edu", "teacher123", role="TEACHER")
    t006 = teacher_model.create("T006", "Pooja Mehta", dept_bca, "pooja.mehta@eventsync.edu", "teacher123", role="TEACHER")
    em001 = teacher_model.create("EM001", "Suresh Nair", dept_bca, "suresh.nair@eventsync.edu", "manager123", role="EVENT_MANAGER")

    # ---- Students ---------------------------------------------------------
    students = [
        # roll_no, name, section, dept
        ("UU2509000497", "Priyanshu Chauhan", sec_bca_g, dept_bca),
        ("UU2509000498", "Rahul Sharma", sec_bca_g, dept_bca),
        ("UU2509000499", "Aman Verma", sec_bca_g, dept_bca),
        ("UU2509000500", "Arjun Singh", sec_bca_g, dept_bca),
        ("UU2509000501", "Rohan Kumar", sec_bca_g, dept_bca),
        ("UU2509000502", "Sneha Patel", sec_bca_a, dept_bca),
        ("UU2509000503", "Kavya Nair", sec_bca_a, dept_bca),
        ("UU2509000504", "Isha Gupta", sec_bca_a, dept_bca),
        ("UU2509000505", "Manish Yadav", sec_bca_b, dept_bca),
        ("UU2509000506", "Suresh Kumar", sec_bca_b, dept_bca),
        ("UU2509000507", "Vikram Rathore", sec_bca_b, dept_bca),
        ("UU2509000508", "Neha Kapoor", sec_bba_a, dept_bba),
        ("UU2509000509", "Ritu Singh", sec_bba_a, dept_bba),
        ("UU2509000510", "Anjali Mehra", sec_bba_a, dept_bba),
        ("UU2509000511", "Karan Malhotra", sec_btech_a, dept_btech),
        ("UU2509000512", "Aditya Joshi", sec_btech_a, dept_btech),
        ("UU2509000513", "Siddharth Rao", sec_btech_a, dept_btech),
        ("UU2509000514", "Pooja Sharma", sec_mba_a, dept_mba),
        ("UU2509000515", "Rakesh Verma", sec_mba_a, dept_mba),
    ]
    student_ids = {}
    for roll_no, name, section_id, dept_id in students:
        sid = student_model.create(
            roll_no, name, dept_id, sem3, section_id,
            f"{name.split()[0].lower()}@student.eventsync.edu", "student123"
        )
        student_ids[roll_no] = sid

    # ---- Timetable (BCA 3-G) --------------------------------------------
    # Monday: DBMS 10-11 (T001), Python 11-12 (T002), Web Tech 12-1 (T004),
    #         [free 1-2], Computer Networks 2-3 (T003)
    timetable_model.add_entry(dept_bca, sem3, sec_bca_g, "Monday", "10:00", "11:00", subj_dbms, t001, version=1)
    timetable_model.add_entry(dept_bca, sem3, sec_bca_g, "Monday", "11:00", "12:00", subj_python, t002, version=1)
    timetable_model.add_entry(dept_bca, sem3, sec_bca_g, "Monday", "12:00", "13:00", subj_webtech, t004, version=1)
    timetable_model.add_entry(dept_bca, sem3, sec_bca_g, "Monday", "14:00", "15:00", subj_cn, t003, version=1)
    # Tuesday: Software Engineering 10-11 (T005), Python 11-12 (T002), DBMS 2-3 (T001)
    timetable_model.add_entry(dept_bca, sem3, sec_bca_g, "Tuesday", "10:00", "11:00", subj_se, t005, version=1)
    timetable_model.add_entry(dept_bca, sem3, sec_bca_g, "Tuesday", "11:00", "12:00", subj_python, t002, version=1)
    timetable_model.add_entry(dept_bca, sem3, sec_bca_g, "Tuesday", "14:00", "15:00", subj_dbms, t001, version=1)

    # A lighter timetable for the other demo sections so reports have data
    for sec in (sec_bca_a, sec_bca_b, sec_bba_a, sec_btech_a, sec_mba_a):
        dept_for_sec = {
            sec_bca_a: dept_bca, sec_bca_b: dept_bca, sec_bba_a: dept_bba,
            sec_btech_a: dept_btech, sec_mba_a: dept_mba,
        }[sec]
        subj = subj_dbms if dept_for_sec == dept_bca else lookup_model.add_subject("Core Subject", dept_for_sec)
        teacher_for = t001 if dept_for_sec == dept_bca else t006
        timetable_model.add_entry(dept_for_sec, sem3, sec, "Monday", "09:00", "10:00", subj, teacher_for, version=1)

    # ---- Events -----------------------------------------------------------
    monday_date = _next_date_for_weekday("Monday")

    # DEMO 1: plain registration demo - left with no pre-added participants
    event_coding_comp = event_model.create(
        "Coding Competition", monday_date, "15:00", "16:00", "Seminar Hall",
        "Open coding competition for all departments.", em001,
    )

    # DEMO 2 (PRIMARY): overlaps ONLY the DBMS class -> single-teacher notification
    event_hackathon = event_model.create(
        "Hackathon", monday_date, "10:15", "10:45", "Innovation Lab",
        "24-hour themed hackathon.", em001,
    )
    for roll in ("UU2509000497", "UU2509000498", "UU2509000499"):
        participation_model.register(event_hackathon, student_ids[roll])

    # DEMO 3: overlaps TWO classes (DBMS + Python) -> two teacher notifications
    event_marathon = event_model.create(
        "Coding Marathon", monday_date, "10:30", "12:00", "Computer Lab 2",
        "Extended coding marathon spanning two class periods.", em001,
    )
    for roll in ("UU2509000497", "UU2509000500", "UU2509000501"):
        participation_model.register(event_marathon, student_ids[roll])

    # DEMO 4: scheduled during BCA 3-G's FREE PERIOD (13:00-14:00) -> no notification
    event_workshop = event_model.create(
        "AI Workshop", monday_date, "13:00", "14:00", "Seminar Hall 2",
        "Hands-on workshop on applied AI.", em001,
    )
    for roll in ("UU2509000498", "UU2509000499"):
        participation_model.register(event_workshop, student_ids[roll])

    # DEMO 5 / reporting sample: a COMPLETED event, already locked, notified,
    # and with attendance marked - so reports have real data immediately.
    past_date = _past_date(7)
    event_quiz = event_model.create(
        "Quiz Championship", past_date, "10:00", "11:00", "Auditorium",
        "Inter-department quiz championship.", em001,
    )
    quiz_rolls = ("UU2509000497", "UU2509000502", "UU2509000505")
    for roll in quiz_rolls:
        participation_model.register(event_quiz, student_ids[roll])
    event_model.set_locked(event_quiz, True)
    generate_notifications_for_event(event_quiz)
    attendance_model.mark(event_quiz, student_ids["UU2509000497"], "PRESENT", "Event Manager: Suresh Nair")
    attendance_model.mark(event_quiz, student_ids["UU2509000502"], "PRESENT", "Event Manager: Suresh Nair")
    attendance_model.mark(event_quiz, student_ids["UU2509000505"], "ABSENT", "Event Manager: Suresh Nair")
    event_model.update_status(event_quiz, "COMPLETED")


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------

def seed_if_empty():
    row = student_model.count_all() if _table_exists("students") else 0
    if row and row > 0:
        return False
    seed_demo_data()
    return True


def _table_exists(name):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name = ?", (name,)
        )
        return cur.fetchone() is not None
    finally:
        conn.close()


TABLES_IN_DELETE_ORDER = [
    "attendance_audit", "attendance", "notifications", "participations",
    "timetable", "events", "subjects", "students", "teachers", "sections",
    "semesters", "departments", "admins",
]


def reset_demo_data():
    """Admin-only: wipes every table and reseeds fresh demo data."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        for table in TABLES_IN_DELETE_ORDER:
            cur.execute(f"DELETE FROM {table};")
            cur.execute(f"DELETE FROM sqlite_sequence WHERE name = ?;", (table,))
        conn.commit()
    finally:
        conn.close()
    seed_demo_data()
