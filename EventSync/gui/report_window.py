"""
gui/report_window.py
-----------------------
Builds the Reports panel (used inside the Admin dashboard's "Reports" tab).
Provides the four tabular reports plus three Matplotlib charts, and CSV
export for each table.
"""

import tkinter as tk
from tkinter import ttk

from config import COLOR_BG, COLOR_PRIMARY, FONT_FAMILY
from utils import ui_utils
from services import report_service
from models import lookup_model


def build_reports_panel(parent, user):
    notebook = ttk.Notebook(parent)
    notebook.pack(fill="both", expand=True, padx=6, pady=6)

    tab_event = ttk.Frame(notebook)
    tab_student = ttk.Frame(notebook)
    tab_teacher = ttk.Frame(notebook)
    tab_section = ttk.Frame(notebook)
    tab_charts = ttk.Frame(notebook)

    notebook.add(tab_event, text="Event Report")
    notebook.add(tab_student, text="Student Participation")
    notebook.add(tab_teacher, text="Teacher Notifications")
    notebook.add(tab_section, text="Section Report")
    notebook.add(tab_charts, text="Charts")

    _build_event_report_tab(tab_event)
    _build_student_report_tab(tab_student)
    _build_teacher_report_tab(tab_teacher)
    _build_section_report_tab(tab_section)
    _build_charts_tab(tab_charts)


# ---------------------------------------------------------------------------
def _build_event_report_tab(tab):
    from services import event_service

    top = tk.Frame(tab, bg=COLOR_BG)
    top.pack(fill="x", padx=8, pady=8)
    tk.Label(top, text="Event:", bg=COLOR_BG).pack(side="left")
    event_var = tk.StringVar()
    events = event_service.list_events()
    combo = ttk.Combobox(top, textvariable=event_var, width=40, state="readonly",
                          values=[f"{e['event_id']} - {e['event_name']}" for e in events])
    combo.pack(side="left", padx=6)

    result_frame = tk.Frame(tab, bg=COLOR_BG)
    result_frame.pack(fill="both", expand=True, padx=10, pady=10)

    def generate():
        val = event_var.get()
        if not val:
            return
        event_id = int(val.split(" - ")[0])
        report = report_service.event_report(event_id)
        for w in result_frame.winfo_children():
            w.destroy()
        if not report:
            tk.Label(result_frame, text="No data.", bg=COLOR_BG).pack()
            return
        lines = [
            ("Event Name", report["event_name"]), ("Date", report["event_date"]),
            ("Venue", report["venue"]), ("Total Participants", report["total_participants"]),
            ("Present", report["present"]), ("Absent", report["absent"]),
            ("Attendance %", f"{report['attendance_percentage']}%"),
        ]
        for label, value in lines:
            row = tk.Frame(result_frame, bg=COLOR_BG)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=f"{label}:", bg=COLOR_BG, font=(FONT_FAMILY, 10, "bold"),
                     width=20, anchor="w").pack(side="left")
            tk.Label(row, text=str(value), bg=COLOR_BG, anchor="w").pack(side="left")

    tk.Button(top, text="Generate", command=generate).pack(side="left", padx=6)


def _build_student_report_tab(tab):
    top = tk.Frame(tab, bg=COLOR_BG)
    top.pack(fill="x", padx=8, pady=8)
    cols = ("name", "roll_no", "department_name", "semester_number", "section_name",
            "events_participated", "present_count", "absent_count")
    headers = ["Student", "Roll No", "Department", "Semester", "Section",
               "Events Participated", "Present", "Absent"]
    tree = ttk.Treeview(tab, columns=cols, show="headings", height=18)
    for c, h in zip(cols, headers):
        tree.heading(c, text=h)
        tree.column(c, width=110)
    tree.pack(fill="both", expand=True, padx=10, pady=6)

    def generate():
        rows = [dict(r) for r in report_service.student_participation_report()]
        ui_utils.populate_treeview(tree, cols, rows)

    def export():
        rows = [dict(r) for r in report_service.student_participation_report()]
        path = report_service.export_rows_to_csv(rows, "student_participation_report")
        if path:
            ui_utils.info("Exported", f"Saved to:\n{path}")

    tk.Button(top, text="Generate", command=generate).pack(side="left")
    tk.Button(top, text="Export CSV", command=export).pack(side="left", padx=6)
    generate()


def _build_teacher_report_tab(tab):
    top = tk.Frame(tab, bg=COLOR_BG)
    top.pack(fill="x", padx=8, pady=8)
    cols = ("teacher_name", "event_name", "subject_name", "student_count", "status")
    headers = ["Teacher", "Event", "Affected Subject", "Students", "Notification Status"]
    tree = ttk.Treeview(tab, columns=cols, show="headings", height=18)
    for c, h in zip(cols, headers):
        tree.heading(c, text=h)
        tree.column(c, width=130)
    tree.pack(fill="both", expand=True, padx=10, pady=6)

    def generate():
        rows = [dict(r) for r in report_service.teacher_notification_report()]
        ui_utils.populate_treeview(tree, cols, rows)

    def export():
        rows = [dict(r) for r in report_service.teacher_notification_report()]
        path = report_service.export_rows_to_csv(rows, "teacher_notification_report")
        if path:
            ui_utils.info("Exported", f"Saved to:\n{path}")

    tk.Button(top, text="Generate", command=generate).pack(side="left")
    tk.Button(top, text="Export CSV", command=export).pack(side="left", padx=6)
    generate()


def _build_section_report_tab(tab):
    top = tk.Frame(tab, bg=COLOR_BG)
    top.pack(fill="x", padx=8, pady=8)
    tk.Label(top, text="Section:", bg=COLOR_BG).pack(side="left")
    secs = lookup_model.get_sections()
    section_var = tk.StringVar()
    labels = [f"{s['department_name']} Sem{s['semester_number']} - {s['section_name']}" for s in secs]
    combo = ttk.Combobox(top, textvariable=section_var, values=labels, state="readonly", width=30)
    combo.pack(side="left", padx=6)

    result_frame = tk.Frame(tab, bg=COLOR_BG)
    result_frame.pack(fill="both", expand=True, padx=10, pady=10)

    def generate():
        label = section_var.get()
        match = next((s for s in secs if
                      f"{s['department_name']} Sem{s['semester_number']} - {s['section_name']}" == label), None)
        if not match:
            return
        report = report_service.section_report(match["section_id"])
        for w in result_frame.winfo_children():
            w.destroy()
        lines = [
            ("Section", label), ("Total Students", report["total_students"]),
            ("Participants", report["participants"]), ("Present", report["present"]),
            ("Absent", report["absent"]),
        ]
        for l, v in lines:
            row = tk.Frame(result_frame, bg=COLOR_BG)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=f"{l}:", bg=COLOR_BG, font=(FONT_FAMILY, 10, "bold"),
                     width=16, anchor="w").pack(side="left")
            tk.Label(row, text=str(v), bg=COLOR_BG, anchor="w").pack(side="left")

    tk.Button(top, text="Generate", command=generate).pack(side="left", padx=6)


def _build_charts_tab(tab):
    top = tk.Frame(tab, bg=COLOR_BG)
    top.pack(fill="x", padx=8, pady=8)

    image_holder = tk.Label(tab, bg=COLOR_BG)
    image_holder.pack(fill="both", expand=True, padx=10, pady=10)

    def show_chart(path):
        img = tk.PhotoImage(file=path)
        image_holder.image = img  # keep reference
        image_holder.config(image=img)

    def gen_bar():
        show_chart(report_service.chart_event_participation_bar())

    def gen_pie():
        show_chart(report_service.chart_attendance_pie())

    def gen_section():
        show_chart(report_service.chart_section_wise_participation())

    tk.Button(top, text="Event Participation (Bar)", command=gen_bar).pack(side="left", padx=4)
    tk.Button(top, text="Attendance (Pie)", command=gen_pie).pack(side="left", padx=4)
    tk.Button(top, text="Section-wise Participation", command=gen_section).pack(side="left", padx=4)
    tk.Label(tab, text="Charts are also saved into the reports/ folder.",
             bg=COLOR_BG, fg="#6B7280").pack(pady=(0, 6))
