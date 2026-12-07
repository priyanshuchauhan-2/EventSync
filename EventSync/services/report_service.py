"""
services/report_service.py
-----------------------------
Generates the four reports required by the brief and produces Matplotlib
charts saved into the reports/ folder. Also supports exporting any report
to CSV.
"""

import os
import csv
from datetime import datetime

import matplotlib
matplotlib.use("Agg")  # no GUI backend needed - we just save PNG files
import matplotlib.pyplot as plt

from config import REPORTS_DIR
from database.db import run_query
from models import event_model, attendance_model, participation_model


# ---------------------------------------------------------------------------
# Data reports
# ---------------------------------------------------------------------------

def event_report(event_id):
    event = event_model.get_by_id(event_id)
    if not event:
        return None
    total = participation_model.count_for_event(event_id)
    present, absent = attendance_model.counts_for_event(event_id)
    pct = round((present / total) * 100, 1) if total else 0.0
    return {
        "event_name": event["event_name"],
        "event_date": event["event_date"],
        "venue": event["venue"],
        "total_participants": total,
        "present": present,
        "absent": absent,
        "attendance_percentage": pct,
    }


def student_participation_report():
    return run_query(
        """
        SELECT s.name, s.roll_no, d.department_name, sem.semester_number, sec.section_name,
               COUNT(DISTINCT p.event_id) AS events_participated,
               SUM(CASE WHEN a.status = 'PRESENT' THEN 1 ELSE 0 END) AS present_count,
               SUM(CASE WHEN a.status = 'ABSENT' THEN 1 ELSE 0 END) AS absent_count
        FROM students s
        JOIN departments d ON s.department_id = d.department_id
        JOIN semesters sem ON s.semester_id = sem.semester_id
        JOIN sections sec ON s.section_id = sec.section_id
        LEFT JOIN participations p ON p.student_id = s.student_id AND p.registration_status='ACTIVE'
        LEFT JOIN attendance a ON a.student_id = s.student_id
        GROUP BY s.student_id
        ORDER BY events_participated DESC, s.name
        """,
        fetch="all",
    )


def teacher_notification_report():
    return run_query(
        """
        SELECT t.name AS teacher_name, e.event_name, sub.subject_name,
               CASE WHEN n.student_ids IS NOT NULL
                    THEN (LENGTH(n.student_ids) - LENGTH(REPLACE(n.student_ids, ',', '')) + 1)
                    ELSE 1 END AS student_count,
               n.status
        FROM notifications n
        JOIN teachers t ON n.teacher_id = t.teacher_id
        JOIN events e ON n.event_id = e.event_id
        LEFT JOIN subjects sub ON n.subject_id = sub.subject_id
        ORDER BY n.created_at DESC
        """,
        fetch="all",
    )


def section_report(section_id):
    total_students = run_query(
        "SELECT COUNT(*) AS c FROM students WHERE section_id = ? AND is_active = 1",
        (section_id,), fetch="one",
    )["c"]

    participants = run_query(
        """
        SELECT COUNT(DISTINCT p.student_id) AS c
        FROM participations p JOIN students s ON p.student_id = s.student_id
        WHERE s.section_id = ? AND p.registration_status='ACTIVE'
        """,
        (section_id,), fetch="one",
    )["c"]

    present = run_query(
        """
        SELECT COUNT(*) AS c FROM attendance a JOIN students s ON a.student_id = s.student_id
        WHERE s.section_id = ? AND a.status = 'PRESENT'
        """,
        (section_id,), fetch="one",
    )["c"]

    absent = run_query(
        """
        SELECT COUNT(*) AS c FROM attendance a JOIN students s ON a.student_id = s.student_id
        WHERE s.section_id = ? AND a.status = 'ABSENT'
        """,
        (section_id,), fetch="one",
    )["c"]

    return {
        "total_students": total_students,
        "participants": participants,
        "present": present,
        "absent": absent,
    }


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def _timestamped_path(name):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(REPORTS_DIR, f"{name}_{ts}.png")


def chart_event_participation_bar():
    rows = run_query(
        """
        SELECT e.event_name, COUNT(p.participation_id) AS cnt
        FROM events e LEFT JOIN participations p
            ON e.event_id = p.event_id AND p.registration_status = 'ACTIVE'
        GROUP BY e.event_id ORDER BY cnt DESC LIMIT 10
        """,
        fetch="all",
    )
    names = [r["event_name"] for r in rows] or ["No Data"]
    counts = [r["cnt"] for r in rows] or [0]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(names, counts, color="#2E75B6")
    ax.set_title("Event Participation (Top 10)")
    ax.set_ylabel("Number of Participants")
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names, rotation=30, ha="right")
    fig.tight_layout()
    path = _timestamped_path("event_participation_bar")
    fig.savefig(path)
    plt.close(fig)
    return path


def chart_attendance_pie():
    present = run_query("SELECT COUNT(*) AS c FROM attendance WHERE status='PRESENT'", fetch="one")["c"]
    absent = run_query("SELECT COUNT(*) AS c FROM attendance WHERE status='ABSENT'", fetch="one")["c"]
    values = [present, absent] if (present + absent) > 0 else [1, 0]
    labels = ["Present", "Absent"]

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.pie(values, labels=labels, autopct="%1.1f%%", colors=["#27AE60", "#EB5757"])
    ax.set_title("Overall Attendance")
    fig.tight_layout()
    path = _timestamped_path("attendance_pie")
    fig.savefig(path)
    plt.close(fig)
    return path


def chart_section_wise_participation():
    rows = run_query(
        """
        SELECT d.department_name || ' ' || sem.semester_number || '-' || sec.section_name AS label,
               COUNT(DISTINCT p.student_id) AS cnt
        FROM sections sec
        JOIN departments d ON sec.department_id = d.department_id
        JOIN semesters sem ON sec.semester_id = sem.semester_id
        JOIN students s ON s.section_id = sec.section_id
        LEFT JOIN participations p ON p.student_id = s.student_id AND p.registration_status='ACTIVE'
        GROUP BY sec.section_id
        ORDER BY cnt DESC
        """,
        fetch="all",
    )
    labels = [r["label"] for r in rows] or ["No Data"]
    counts = [r["cnt"] for r in rows] or [0]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(labels, counts, color="#F2994A")
    ax.set_title("Section-wise Participation")
    ax.set_ylabel("Distinct Participants")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=30, ha="right")
    fig.tight_layout()
    path = _timestamped_path("section_wise_participation")
    fig.savefig(path)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# CSV export
# ---------------------------------------------------------------------------

def export_rows_to_csv(rows, filename_prefix):
    if not rows:
        return None
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(REPORTS_DIR, f"{filename_prefix}_{ts}.csv")
    keys = rows[0].keys()
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(keys))
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r[k] for k in keys})
    return path
