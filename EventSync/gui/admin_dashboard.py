"""
gui/admin_dashboard.py
-------------------------
Admin dashboard: overview stats, student/teacher/department/section
management, timetable oversight, participant-lock override, attendance
correction, reports, and "Reset Demo Data".
"""

import tkinter as tk
from tkinter import ttk, filedialog

from config import COLOR_BG, COLOR_PRIMARY, COLOR_DANGER, FONT_FAMILY
from utils import ui_utils
from models import (
    student_model, teacher_model, lookup_model, event_model, attendance_model,
)
from services import (
    event_service, participant_service, timetable_service, notification_service,
    attendance_service, validation_service,
)
from database.seed_data import reset_demo_data


class AdminDashboard(tk.Tk):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.title("EventSync - Admin Dashboard")
        ui_utils.apply_theme(self)
        ui_utils.center_window(self, 1180, 720)

        ui_utils.make_header(self, "EventSync", f"Admin: {user['name']}")
        self._build_logout_bar()

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_overview = ttk.Frame(self.notebook)
        self.tab_students = ttk.Frame(self.notebook)
        self.tab_teachers = ttk.Frame(self.notebook)
        self.tab_org = ttk.Frame(self.notebook)
        self.tab_timetable = ttk.Frame(self.notebook)
        self.tab_events = ttk.Frame(self.notebook)
        self.tab_attendance = ttk.Frame(self.notebook)
        self.tab_reports = ttk.Frame(self.notebook)

        for frame, label in [
            (self.tab_overview, "Dashboard"), (self.tab_students, "Students"),
            (self.tab_teachers, "Teachers"), (self.tab_org, "Departments/Sections"),
            (self.tab_timetable, "Timetable"), (self.tab_events, "Events"),
            (self.tab_attendance, "Attendance"), (self.tab_reports, "Reports"),
        ]:
            self.notebook.add(frame, text=label)

        self._build_overview_tab()
        self._build_students_tab()
        self._build_teachers_tab()
        self._build_org_tab()
        self._build_timetable_tab()
        self._build_events_tab()
        self._build_attendance_tab()
        self._build_reports_tab()

        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self._refresh_current_tab())

    # ------------------------------------------------------------------
    def _build_logout_bar(self):
        bar = tk.Frame(self, bg=COLOR_BG)
        bar.pack(fill="x")
        tk.Button(bar, text="Reset Demo Data", bg=COLOR_DANGER, fg="white",
                  relief="flat", command=self._reset_demo_data).pack(side="right", padx=10, pady=6)
        tk.Button(bar, text="Logout", command=self._logout).pack(side="right", padx=4, pady=6)

    def _logout(self):
        self.destroy()
        from gui.login_window import LoginWindow
        LoginWindow().mainloop()

    def _reset_demo_data(self):
        if ui_utils.confirm("Reset Demo Data",
                             "This will WIPE all data and reload fresh demo data.\nContinue?"):
            reset_demo_data()
            ui_utils.info("Reset Complete", "Demo data has been reset.")
            self.destroy()
            from gui.login_window import LoginWindow
            LoginWindow().mainloop()

    def _refresh_current_tab(self):
        idx = self.notebook.index(self.notebook.select())
        refreshers = [
            self._refresh_overview, self._refresh_students, self._refresh_teachers,
            self._refresh_org, self._refresh_timetable_sections, self._refresh_events,
            self._refresh_attendance_events, None,
        ]
        fn = refreshers[idx]
        if fn:
            fn()

    # ------------------------------------------------------------------
    # Overview tab
    # ------------------------------------------------------------------
    def _build_overview_tab(self):
        self.cards_frame = tk.Frame(self.tab_overview, bg=COLOR_BG)
        self.cards_frame.pack(fill="x", padx=10, pady=10)
        self._refresh_overview()

    def _refresh_overview(self):
        for w in self.cards_frame.winfo_children():
            w.destroy()
        event_service.refresh_all_statuses()
        from models import participation_model, notification_model
        stats = [
            ("Total Students", student_model.count_all()),
            ("Total Teachers", teacher_model.count_all()),
            ("Total Events", event_model.count_all()),
            ("Total Participants", participation_model.count_all()),
            ("Pending Notifications", notification_model.count_pending()),
        ]
        for i, (title, value) in enumerate(stats):
            card = ui_utils.make_stat_card(self.cards_frame, title, value)
            card.grid(row=0, column=i, padx=8, pady=8, sticky="nsew")
            self.cards_frame.grid_columnconfigure(i, weight=1)

    # ------------------------------------------------------------------
    # Students tab
    # ------------------------------------------------------------------
    def _build_students_tab(self):
        top = tk.Frame(self.tab_students, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=8)

        tk.Label(top, text="Search:", bg=COLOR_BG).pack(side="left")
        self.stu_search_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.stu_search_var, width=20).pack(side="left", padx=4)

        self.stu_dept_var = tk.StringVar()
        self.stu_dept_combo = ttk.Combobox(top, textvariable=self.stu_dept_var, width=14, state="readonly")
        self.stu_dept_combo.pack(side="left", padx=4)

        tk.Button(top, text="Filter", command=self._refresh_students).pack(side="left", padx=4)
        tk.Button(top, text="Add Student", command=self._open_add_student_dialog).pack(side="left", padx=10)
        tk.Button(top, text="Edit Selected", command=self._open_edit_student_dialog).pack(side="left", padx=4)
        tk.Button(top, text="Activate/Deactivate", command=self._toggle_student_active).pack(side="left", padx=4)

        cols = ("student_id", "roll_no", "name", "department_name", "semester_number",
                "section_name", "email", "is_active")
        self.stu_tree = ttk.Treeview(self.tab_students, columns=cols, show="headings", height=18)
        headers = ["ID", "Roll No", "Name", "Department", "Semester", "Section", "Email", "Active"]
        for c, h in zip(cols, headers):
            self.stu_tree.heading(c, text=h)
            self.stu_tree.column(c, width=110 if c != "name" else 150)
        self.stu_tree.pack(fill="both", expand=True, padx=10, pady=6)

        self._refresh_students()

    def _refresh_students(self):
        depts = lookup_model.get_departments()
        self.stu_dept_combo["values"] = ["All"] + [d["department_name"] for d in depts]
        if not self.stu_dept_var.get():
            self.stu_dept_var.set("All")

        keyword = self.stu_search_var.get().strip() or None
        dept_id = None
        if self.stu_dept_var.get() != "All":
            match = next((d for d in depts if d["department_name"] == self.stu_dept_var.get()), None)
            dept_id = match["department_id"] if match else None

        rows = student_model.search(keyword=keyword, department_id=dept_id)
        cols = ("student_id", "roll_no", "name", "department_name", "semester_number",
                "section_name", "email", "is_active")
        display_rows = [dict(r) for r in rows]
        for r in display_rows:
            r["is_active"] = "Yes" if r["is_active"] else "No"
        ui_utils.populate_treeview(self.stu_tree, cols, display_rows, row_key="student_id")

    def _open_add_student_dialog(self):
        StudentFormDialog(self, mode="add", on_saved=self._refresh_students)

    def _open_edit_student_dialog(self):
        sel = self.stu_tree.selection()
        if not sel:
            ui_utils.warn("Select a student", "Please select a student row first.")
            return
        student_id = int(sel[0])
        StudentFormDialog(self, mode="edit", student_id=student_id, on_saved=self._refresh_students)

    def _toggle_student_active(self):
        sel = self.stu_tree.selection()
        if not sel:
            ui_utils.warn("Select a student", "Please select a student row first.")
            return
        student_id = int(sel[0])
        student = student_model.get_by_id(student_id)
        student_model.set_active(student_id, not student["is_active"])
        self._refresh_students()

    # ------------------------------------------------------------------
    # Teachers tab
    # ------------------------------------------------------------------
    def _build_teachers_tab(self):
        top = tk.Frame(self.tab_teachers, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=8)
        tk.Button(top, text="Add Teacher", command=self._open_add_teacher_dialog).pack(side="left")
        tk.Button(top, text="Activate/Deactivate", command=self._toggle_teacher_active).pack(side="left", padx=6)

        cols = ("teacher_id", "employee_id", "name", "department_name", "role", "email", "is_active")
        headers = ["ID", "Employee ID", "Name", "Department", "Role", "Email", "Active"]
        self.tea_tree = ttk.Treeview(self.tab_teachers, columns=cols, show="headings", height=18)
        for c, h in zip(cols, headers):
            self.tea_tree.heading(c, text=h)
            self.tea_tree.column(c, width=120)
        self.tea_tree.pack(fill="both", expand=True, padx=10, pady=6)
        self._refresh_teachers()

    def _refresh_teachers(self):
        rows = [dict(r) for r in teacher_model.get_all()]
        for r in rows:
            r["is_active"] = "Yes" if r["is_active"] else "No"
        cols = ("teacher_id", "employee_id", "name", "department_name", "role", "email", "is_active")
        ui_utils.populate_treeview(self.tea_tree, cols, rows, row_key="teacher_id")

    def _open_add_teacher_dialog(self):
        TeacherFormDialog(self, on_saved=self._refresh_teachers)

    def _toggle_teacher_active(self):
        sel = self.tea_tree.selection()
        if not sel:
            ui_utils.warn("Select a teacher", "Please select a row first.")
            return
        teacher_id = int(sel[0])
        teacher = teacher_model.get_by_id(teacher_id)
        teacher_model.set_active(teacher_id, not teacher["is_active"])
        self._refresh_teachers()

    # ------------------------------------------------------------------
    # Departments / semesters / sections tab
    # ------------------------------------------------------------------
    def _build_org_tab(self):
        container = tk.Frame(self.tab_org, bg=COLOR_BG)
        container.pack(fill="both", expand=True, padx=10, pady=10)

        # Department add
        dept_box = tk.LabelFrame(container, text="Departments", bg=COLOR_BG)
        dept_box.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        self.new_dept_entry = ttk.Entry(dept_box, width=20)
        self.new_dept_entry.pack(side="left", padx=6, pady=6)
        tk.Button(dept_box, text="Add Department", command=self._add_department).pack(side="left", padx=6)
        self.dept_list = tk.Listbox(container, height=8, width=30)
        self.dept_list.grid(row=1, column=0, padx=6, pady=6, sticky="nsew")

        # Semester add
        sem_box = tk.LabelFrame(container, text="Semesters", bg=COLOR_BG)
        sem_box.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)
        self.new_sem_entry = ttk.Entry(sem_box, width=10)
        self.new_sem_entry.pack(side="left", padx=6, pady=6)
        tk.Button(sem_box, text="Add Semester", command=self._add_semester).pack(side="left", padx=6)
        self.sem_list = tk.Listbox(container, height=8, width=20)
        self.sem_list.grid(row=1, column=1, padx=6, pady=6, sticky="nsew")

        # Section add
        sec_box = tk.LabelFrame(container, text="Sections", bg=COLOR_BG)
        sec_box.grid(row=0, column=2, sticky="nsew", padx=6, pady=6)
        self.sec_dept_var = tk.StringVar()
        self.sec_dept_combo = ttk.Combobox(sec_box, textvariable=self.sec_dept_var, width=12, state="readonly")
        self.sec_dept_combo.pack(side="left", padx=4)
        self.sec_sem_var = tk.StringVar()
        self.sec_sem_combo = ttk.Combobox(sec_box, textvariable=self.sec_sem_var, width=6, state="readonly")
        self.sec_sem_combo.pack(side="left", padx=4)
        self.new_sec_entry = ttk.Entry(sec_box, width=8)
        self.new_sec_entry.pack(side="left", padx=4)
        tk.Button(sec_box, text="Add Section", command=self._add_section).pack(side="left", padx=4)
        self.sec_list = tk.Listbox(container, height=8, width=36)
        self.sec_list.grid(row=1, column=2, padx=6, pady=6, sticky="nsew")

        self._refresh_org()

    def _refresh_org(self):
        depts = lookup_model.get_departments()
        sems = lookup_model.get_semesters()
        secs = lookup_model.get_sections()

        self.dept_list.delete(0, "end")
        for d in depts:
            self.dept_list.insert("end", d["department_name"])

        self.sem_list.delete(0, "end")
        for s in sems:
            self.sem_list.insert("end", f"Semester {s['semester_number']}")

        self.sec_list.delete(0, "end")
        for s in secs:
            self.sec_list.insert(
                "end", f"{s['department_name']} Sem{s['semester_number']} - {s['section_name']}"
            )

        self.sec_dept_combo["values"] = [d["department_name"] for d in depts]
        self.sec_sem_combo["values"] = [str(s["semester_number"]) for s in sems]

    def _add_department(self):
        name = self.new_dept_entry.get().strip()
        if not name:
            return
        lookup_model.add_department(name)
        self.new_dept_entry.delete(0, "end")
        self._refresh_org()

    def _add_semester(self):
        val = self.new_sem_entry.get().strip()
        if not val.isdigit():
            ui_utils.error("Invalid", "Semester must be a number.")
            return
        lookup_model.add_semester(int(val))
        self.new_sem_entry.delete(0, "end")
        self._refresh_org()

    def _add_section(self):
        dept_name = self.sec_dept_var.get()
        sem_num = self.sec_sem_var.get()
        sec_name = self.new_sec_entry.get().strip()
        if not (dept_name and sem_num and sec_name):
            ui_utils.error("Missing", "Select department, semester and enter a section name.")
            return
        dept = lookup_model.get_department_by_name(dept_name)
        sem = lookup_model.get_semester_by_number(int(sem_num))
        lookup_model.add_section(dept["department_id"], sem["semester_id"], sec_name)
        self.new_sec_entry.delete(0, "end")
        self._refresh_org()

    # ------------------------------------------------------------------
    # Timetable tab
    # ------------------------------------------------------------------
    def _build_timetable_tab(self):
        top = tk.Frame(self.tab_timetable, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=8)

        tk.Label(top, text="Section:", bg=COLOR_BG).pack(side="left")
        self.tt_section_var = tk.StringVar()
        self.tt_section_combo = ttk.Combobox(top, textvariable=self.tt_section_var, width=30, state="readonly")
        self.tt_section_combo.pack(side="left", padx=4)
        tk.Button(top, text="View Active Timetable", command=self._refresh_timetable_view).pack(side="left", padx=6)
        tk.Button(top, text="View All Versions", command=self._view_all_versions).pack(side="left", padx=4)
        tk.Button(top, text="Upload Excel/CSV", command=self._upload_timetable_file).pack(side="left", padx=10)
        tk.Button(top, text="Add Manual Entry", command=self._open_add_timetable_dialog).pack(side="left", padx=4)
        tk.Button(top, text="Delete Selected", command=self._delete_timetable_entry).pack(side="left", padx=4)
        tk.Button(top, text="Weekly Browser (All Sections)", bg=COLOR_PRIMARY, fg="white",
                  command=self._open_timetable_browser).pack(side="left", padx=10)

        cols = ("timetable_id", "day_of_week", "start_time", "end_time",
                "subject_name", "teacher_name", "version", "is_active")
        headers = ["ID", "Day", "Start", "End", "Subject", "Teacher", "Version", "Active"]
        self.tt_tree = ttk.Treeview(self.tab_timetable, columns=cols, show="headings", height=16)
        for c, h in zip(cols, headers):
            self.tt_tree.heading(c, text=h)
            self.tt_tree.column(c, width=110)
        self.tt_tree.pack(fill="both", expand=True, padx=10, pady=6)

        self._refresh_timetable_sections()

    def _refresh_timetable_sections(self):
        secs = lookup_model.get_sections()
        self._tt_sections = secs
        labels = [f"{s['department_name']} Sem{s['semester_number']} - {s['section_name']}" for s in secs]
        self.tt_section_combo["values"] = labels
        if labels and not self.tt_section_var.get():
            self.tt_section_var.set(labels[0])
        self._refresh_timetable_view()

    def _get_selected_section_row(self):
        label = self.tt_section_var.get()
        for s in getattr(self, "_tt_sections", []):
            if f"{s['department_name']} Sem{s['semester_number']} - {s['section_name']}" == label:
                return s
        return None

    def _refresh_timetable_view(self):
        sec = self._get_selected_section_row()
        if not sec:
            return
        rows = timetable_service.get_active_timetable(
            sec["department_id"], sec["semester_id"], sec["section_id"]
        )
        cols = ("timetable_id", "day_of_week", "start_time", "end_time",
                "subject_name", "teacher_name", "version", "is_active")
        display = [dict(r) for r in rows]
        for r in display:
            r["is_active"] = "Yes" if r["is_active"] else "No"
        ui_utils.populate_treeview(self.tt_tree, cols, display, row_key="timetable_id")

    def _view_all_versions(self):
        sec = self._get_selected_section_row()
        if not sec:
            return
        rows = timetable_service.get_all_versions(
            sec["department_id"], sec["semester_id"], sec["section_id"]
        )
        cols = ("timetable_id", "day_of_week", "start_time", "end_time",
                "subject_name", "teacher_name", "version", "is_active")
        display = [dict(r) for r in rows]
        for r in display:
            r["is_active"] = "Yes" if r["is_active"] else "No"
        ui_utils.populate_treeview(self.tt_tree, cols, display, row_key="timetable_id")

    def _open_timetable_browser(self):
        from gui.timetable_window import TimetableBrowserWindow
        TimetableBrowserWindow(self)

    def _upload_timetable_file(self):
        path = filedialog.askopenfilename(
            title="Select timetable CSV/Excel file",
            filetypes=[("CSV/Excel files", "*.csv *.xlsx *.xls")],
        )
        if not path:
            return
        summary = timetable_service.import_timetable_file(path)
        if "error" in summary:
            ui_utils.error("Import Failed", summary["error"])
            return
        msg = (
            f"Imported: {summary['total']}\n"
            f"Successful: {summary['success']}\n"
            f"Failed: {summary['failed']}"
        )
        if summary["failed_rows"]:
            msg += "\n\nFirst failures:\n" + "\n".join(
                f"- {reason}" for _, reason in summary["failed_rows"][:5]
            )
        ui_utils.info("Import Summary", msg)
        self._refresh_timetable_sections()

    def _open_add_timetable_dialog(self):
        sec = self._get_selected_section_row()
        if not sec:
            ui_utils.warn("Select section", "Choose a section first.")
            return
        TimetableFormDialog(self, sec, on_saved=self._refresh_timetable_view)

    def _delete_timetable_entry(self):
        sel = self.tt_tree.selection()
        if not sel:
            ui_utils.warn("Select entry", "Select a timetable row first.")
            return
        if ui_utils.confirm("Delete", "Delete this timetable entry?"):
            timetable_service.delete_entry(int(sel[0]))
            self._refresh_timetable_view()

    # ------------------------------------------------------------------
    # Events tab (admin oversight / unlock override)
    # ------------------------------------------------------------------
    def _build_events_tab(self):
        top = tk.Frame(self.tab_events, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=8)
        tk.Button(top, text="Refresh", command=self._refresh_events).pack(side="left")
        tk.Button(top, text="Unlock Selected (Emergency Override)",
                  command=self._unlock_event).pack(side="left", padx=8)
        tk.Button(top, text="Cancel Selected Event", command=self._cancel_event).pack(side="left", padx=4)

        cols = ("event_id", "event_name", "event_date", "start_time", "end_time",
                "venue", "manager_name", "status", "is_locked")
        headers = ["ID", "Event", "Date", "Start", "End", "Venue", "Manager", "Status", "Locked"]
        self.evt_tree = ttk.Treeview(self.tab_events, columns=cols, show="headings", height=18)
        for c, h in zip(cols, headers):
            self.evt_tree.heading(c, text=h)
            self.evt_tree.column(c, width=110)
        self.evt_tree.pack(fill="both", expand=True, padx=10, pady=6)
        self._refresh_events()

    def _refresh_events(self):
        rows = [dict(r) for r in event_service.list_events()]
        for r in rows:
            r["is_locked"] = "LOCKED" if r["is_locked"] else "Unlocked"
        cols = ("event_id", "event_name", "event_date", "start_time", "end_time",
                "venue", "manager_name", "status", "is_locked")
        ui_utils.populate_treeview(self.evt_tree, cols, rows, row_key="event_id")

    def _unlock_event(self):
        sel = self.evt_tree.selection()
        if not sel:
            ui_utils.warn("Select event", "Select an event row first.")
            return
        if ui_utils.confirm("Emergency Override", "Unlock this participant list?"):
            participant_service.unlock_list(int(sel[0]))
            self._refresh_events()

    def _cancel_event(self):
        sel = self.evt_tree.selection()
        if not sel:
            ui_utils.warn("Select event", "Select an event row first.")
            return
        if ui_utils.confirm("Cancel Event", "Mark this event as CANCELLED?"):
            event_service.cancel_event(int(sel[0]))
            self._refresh_events()

    # ------------------------------------------------------------------
    # Attendance correction tab
    # ------------------------------------------------------------------
    def _build_attendance_tab(self):
        top = tk.Frame(self.tab_attendance, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=8)
        tk.Label(top, text="Event:", bg=COLOR_BG).pack(side="left")
        self.att_event_var = tk.StringVar()
        self.att_event_combo = ttk.Combobox(top, textvariable=self.att_event_var, width=40, state="readonly")
        self.att_event_combo.pack(side="left", padx=6)
        tk.Button(top, text="Load", command=self._load_attendance_for_correction).pack(side="left", padx=6)
        tk.Button(top, text="Correct to PRESENT", command=lambda: self._correct_attendance("PRESENT")).pack(side="left", padx=6)
        tk.Button(top, text="Correct to ABSENT", command=lambda: self._correct_attendance("ABSENT")).pack(side="left", padx=4)

        cols = ("attendance_id", "roll_no", "name", "status", "marked_by", "marked_at")
        headers = ["ID", "Roll No", "Name", "Status", "Marked By", "Marked At"]
        self.att_tree = ttk.Treeview(self.tab_attendance, columns=cols, show="headings", height=16)
        for c, h in zip(cols, headers):
            self.att_tree.heading(c, text=h)
            self.att_tree.column(c, width=130)
        self.att_tree.pack(fill="both", expand=True, padx=10, pady=6)
        self._refresh_attendance_events()

    def _refresh_attendance_events(self):
        events = event_service.list_events()
        self._att_events = events
        self.att_event_combo["values"] = [f"{e['event_id']} - {e['event_name']} ({e['event_date']})" for e in events]

    def _selected_att_event_id(self):
        val = self.att_event_var.get()
        if not val:
            return None
        return int(val.split(" - ")[0])

    def _load_attendance_for_correction(self):
        event_id = self._selected_att_event_id()
        if not event_id:
            return
        rows = [dict(r) for r in attendance_service.get_for_event(event_id)]
        cols = ("attendance_id", "roll_no", "name", "status", "marked_by", "marked_at")
        ui_utils.populate_treeview(self.att_tree, cols, rows, row_key="attendance_id")

    def _correct_attendance(self, new_status):
        sel = self.att_tree.selection()
        if not sel:
            ui_utils.warn("Select record", "Select an attendance row first.")
            return
        ok, msg = attendance_service.admin_correct_attendance(
            int(sel[0]), new_status, self.user, "Admin manual correction"
        )
        if ok:
            self._load_attendance_for_correction()
        else:
            ui_utils.error("Correction Failed", msg)

    # ------------------------------------------------------------------
    # Reports tab
    # ------------------------------------------------------------------
    def _build_reports_tab(self):
        from gui.report_window import build_reports_panel
        build_reports_panel(self.tab_reports, self.user)


# =============================================================================
# Dialog helper windows
# =============================================================================

class StudentFormDialog(tk.Toplevel):
    def __init__(self, parent, mode, student_id=None, on_saved=None):
        super().__init__(parent)
        self.mode = mode
        self.student_id = student_id
        self.on_saved = on_saved
        self.title("Add Student" if mode == "add" else "Edit Student")
        ui_utils.center_window(self, 380, 380)
        self.configure(bg=COLOR_BG)
        self._build()

    def _build(self):
        depts = lookup_model.get_departments()
        sems = lookup_model.get_semesters()
        secs = lookup_model.get_sections()
        self._depts, self._sems, self._secs = depts, sems, secs

        frm = tk.Frame(self, bg=COLOR_BG)
        frm.pack(fill="both", expand=True, padx=16, pady=16)

        self.roll_entry = ui_utils.labeled_entry(frm, "Roll No", 0)
        self.name_entry = ui_utils.labeled_entry(frm, "Name", 1)
        self.email_entry = ui_utils.labeled_entry(frm, "Email", 2)

        tk.Label(frm, text="Department", bg=COLOR_BG).grid(row=3, column=0, sticky="w", padx=6, pady=6)
        self.dept_var = tk.StringVar()
        ttk.Combobox(frm, textvariable=self.dept_var, values=[d["department_name"] for d in depts],
                     state="readonly", width=25).grid(row=3, column=1, padx=6, pady=6)

        tk.Label(frm, text="Semester", bg=COLOR_BG).grid(row=4, column=0, sticky="w", padx=6, pady=6)
        self.sem_var = tk.StringVar()
        ttk.Combobox(frm, textvariable=self.sem_var, values=[str(s["semester_number"]) for s in sems],
                     state="readonly", width=25).grid(row=4, column=1, padx=6, pady=6)

        tk.Label(frm, text="Section", bg=COLOR_BG).grid(row=5, column=0, sticky="w", padx=6, pady=6)
        self.sec_var = tk.StringVar()
        self.sec_combo = ttk.Combobox(frm, textvariable=self.sec_var, state="readonly", width=25)
        self.sec_combo.grid(row=5, column=1, padx=6, pady=6)

        if self.mode == "edit":
            s = student_model.get_by_id(self.student_id)
            self.roll_entry.insert(0, s["roll_no"])
            self.roll_entry.config(state="disabled")
            self.name_entry.insert(0, s["name"])
            self.email_entry.insert(0, s["email"] or "")
            self.dept_var.set(s["department_name"])
            self.sem_var.set(str(s["semester_number"]))
        else:
            self.password_entry = ui_utils.labeled_entry(frm, "Password", 6, show="*")

        self._update_section_options()
        self.dept_var.trace_add("write", lambda *a: self._update_section_options())
        self.sem_var.trace_add("write", lambda *a: self._update_section_options())
        if self.mode == "edit":
            self.sec_var.set(s["section_name"])

        tk.Button(frm, text="Save", bg=COLOR_PRIMARY, fg="white", relief="flat",
                  command=self._save).grid(row=7, column=0, columnspan=2, pady=16)

    def _update_section_options(self):
        dept = next((d for d in self._depts if d["department_name"] == self.dept_var.get()), None)
        sem = next((s for s in self._sems if str(s["semester_number"]) == self.sem_var.get()), None)
        options = []
        if dept and sem:
            options = [s["section_name"] for s in self._secs
                       if s["department_id"] == dept["department_id"] and s["semester_id"] == sem["semester_id"]]
        self.sec_combo["values"] = options

    def _save(self):
        name = self.name_entry.get().strip()
        email = self.email_entry.get().strip()
        dept = next((d for d in self._depts if d["department_name"] == self.dept_var.get()), None)
        sem = next((s for s in self._sems if str(s["semester_number"]) == self.sem_var.get()), None)
        sec = next((s for s in self._secs if s["section_name"] == self.sec_var.get()
                     and (not dept or s["department_id"] == dept["department_id"])
                     and (not sem or s["semester_id"] == sem["semester_id"])), None)

        if not (name and dept and sem and sec):
            ui_utils.error("Missing fields", "Please fill Name, Department, Semester and Section.")
            return

        errors = validation_service.validate_student_fields(
            self.roll_entry.get().strip(), name, email
        )
        if errors:
            ui_utils.error("Validation Error", "\n".join(errors))
            return

        if self.mode == "add":
            roll_no = self.roll_entry.get().strip()
            if student_model.roll_exists(roll_no):
                ui_utils.error("Duplicate", "This roll number already exists.")
                return
            password = self.password_entry.get() or "student123"
            student_model.create(roll_no, name, dept["department_id"], sem["semester_id"],
                                  sec["section_id"], email, password)
        else:
            student_model.update(self.student_id, name, dept["department_id"], sem["semester_id"],
                                  sec["section_id"], email)

        if self.on_saved:
            self.on_saved()
        self.destroy()


class TeacherFormDialog(tk.Toplevel):
    def __init__(self, parent, on_saved=None):
        super().__init__(parent)
        self.on_saved = on_saved
        self.title("Add Teacher / Event Manager")
        ui_utils.center_window(self, 380, 340)
        self.configure(bg=COLOR_BG)
        self._build()

    def _build(self):
        depts = lookup_model.get_departments()
        self._depts = depts
        frm = tk.Frame(self, bg=COLOR_BG)
        frm.pack(fill="both", expand=True, padx=16, pady=16)

        self.emp_entry = ui_utils.labeled_entry(frm, "Employee ID", 0)
        self.name_entry = ui_utils.labeled_entry(frm, "Name", 1)
        self.email_entry = ui_utils.labeled_entry(frm, "Email", 2)
        self.pass_entry = ui_utils.labeled_entry(frm, "Password", 3, show="*")

        tk.Label(frm, text="Department", bg=COLOR_BG).grid(row=4, column=0, sticky="w", padx=6, pady=6)
        self.dept_var = tk.StringVar()
        ttk.Combobox(frm, textvariable=self.dept_var, values=[d["department_name"] for d in depts],
                     state="readonly", width=22).grid(row=4, column=1, padx=6, pady=6)

        tk.Label(frm, text="Role", bg=COLOR_BG).grid(row=5, column=0, sticky="w", padx=6, pady=6)
        self.role_var = tk.StringVar(value="TEACHER")
        ttk.Combobox(frm, textvariable=self.role_var, values=["TEACHER", "EVENT_MANAGER"],
                     state="readonly", width=22).grid(row=5, column=1, padx=6, pady=6)

        tk.Button(frm, text="Save", bg=COLOR_PRIMARY, fg="white", relief="flat",
                  command=self._save).grid(row=6, column=0, columnspan=2, pady=16)

    def _save(self):
        emp_id = self.emp_entry.get().strip()
        name = self.name_entry.get().strip()
        email = self.email_entry.get().strip()
        password = self.pass_entry.get() or "teacher123"
        dept = next((d for d in self._depts if d["department_name"] == self.dept_var.get()), None)

        if not (emp_id and name and dept):
            ui_utils.error("Missing fields", "Employee ID, Name and Department are required.")
            return
        if teacher_model.employee_id_exists(emp_id):
            ui_utils.error("Duplicate", "This employee ID already exists.")
            return

        teacher_model.create(emp_id, name, dept["department_id"], email, password, role=self.role_var.get())
        if self.on_saved:
            self.on_saved()
        self.destroy()


class TimetableFormDialog(tk.Toplevel):
    def __init__(self, parent, section_row, on_saved=None):
        super().__init__(parent)
        self.section_row = section_row
        self.on_saved = on_saved
        self.title("Add Timetable Entry")
        ui_utils.center_window(self, 360, 340)
        self.configure(bg=COLOR_BG)
        self._build()

    def _build(self):
        from utils.validators import DAYS_OF_WEEK
        subjects = lookup_model.get_subjects(self.section_row["department_id"])
        teachers = teacher_model.get_all(role="TEACHER", include_inactive=False)
        self._subjects, self._teachers = subjects, teachers

        frm = tk.Frame(self, bg=COLOR_BG)
        frm.pack(fill="both", expand=True, padx=16, pady=16)

        tk.Label(frm, text="Day", bg=COLOR_BG).grid(row=0, column=0, sticky="w", padx=6, pady=6)
        self.day_var = tk.StringVar(value=DAYS_OF_WEEK[0])
        ttk.Combobox(frm, textvariable=self.day_var, values=DAYS_OF_WEEK, state="readonly",
                     width=20).grid(row=0, column=1, padx=6, pady=6)

        self.start_entry = ui_utils.labeled_entry(frm, "Start (HH:MM)", 1)
        self.end_entry = ui_utils.labeled_entry(frm, "End (HH:MM)", 2)

        tk.Label(frm, text="Subject", bg=COLOR_BG).grid(row=3, column=0, sticky="w", padx=6, pady=6)
        self.subj_var = tk.StringVar()
        ttk.Combobox(frm, textvariable=self.subj_var, values=[s["subject_name"] for s in subjects],
                     state="readonly", width=20).grid(row=3, column=1, padx=6, pady=6)

        tk.Label(frm, text="Teacher", bg=COLOR_BG).grid(row=4, column=0, sticky="w", padx=6, pady=6)
        self.teacher_var = tk.StringVar()
        ttk.Combobox(frm, textvariable=self.teacher_var,
                     values=[f"{t['employee_id']} - {t['name']}" for t in teachers],
                     state="readonly", width=20).grid(row=4, column=1, padx=6, pady=6)

        tk.Button(frm, text="Save", bg=COLOR_PRIMARY, fg="white", relief="flat",
                  command=self._save).grid(row=5, column=0, columnspan=2, pady=16)

    def _save(self):
        subj = next((s for s in self._subjects if s["subject_name"] == self.subj_var.get()), None)
        teacher_label = self.teacher_var.get()
        teacher = next((t for t in self._teachers if f"{t['employee_id']} - {t['name']}" == teacher_label), None)

        if not (subj and teacher):
            ui_utils.error("Missing fields", "Select subject and teacher.")
            return

        entry_id, errors = timetable_service.add_manual_entry(
            self.section_row["department_id"], self.section_row["semester_id"],
            self.section_row["section_id"], self.day_var.get(),
            self.start_entry.get().strip(), self.end_entry.get().strip(),
            subj["subject_id"], teacher["teacher_id"],
        )
        if errors:
            ui_utils.error("Validation Error", "\n".join(errors))
            return
        if self.on_saved:
            self.on_saved()
        self.destroy()
