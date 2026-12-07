"""
gui/student_dashboard.py
---------------------------
Student dashboard: profile, upcoming events, register for events, view
registered events + status, and attendance history.

Students explicitly CANNOT: mark attendance, edit attendance, change the
participant list, or modify event records - none of those actions are
exposed here.
"""

import tkinter as tk
from tkinter import ttk

from config import COLOR_BG, COLOR_PRIMARY, FONT_FAMILY
from utils import ui_utils
from services import event_service, participant_service, attendance_service


class StudentDashboard(tk.Tk):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.title("EventSync - Student Dashboard")
        ui_utils.apply_theme(self)
        ui_utils.center_window(self, 1000, 660)

        ui_utils.make_header(self, "EventSync",
                              f"{user['name']} | {user['department_name']} "
                              f"Sem {user['semester_number']} - {user['section_name']}")
        bar = tk.Frame(self, bg=COLOR_BG)
        bar.pack(fill="x")
        tk.Button(bar, text="Logout", command=self._logout).pack(side="right", padx=10, pady=6)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_profile = ttk.Frame(self.notebook)
        self.tab_events = ttk.Frame(self.notebook)
        self.tab_registered = ttk.Frame(self.notebook)
        self.tab_attendance = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_profile, text="My Profile")
        self.notebook.add(self.tab_events, text="Upcoming Events")
        self.notebook.add(self.tab_registered, text="My Registrations")
        self.notebook.add(self.tab_attendance, text="Attendance History")

        self._build_profile_tab()
        self._build_events_tab()
        self._build_registered_tab()
        self._build_attendance_tab()

        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self._refresh_all())

    def _logout(self):
        self.destroy()
        from gui.login_window import LoginWindow
        LoginWindow().mainloop()

    def _refresh_all(self):
        self._refresh_events()
        self._refresh_registered()
        self._refresh_attendance()

    # ------------------------------------------------------------------
    def _build_profile_tab(self):
        frm = tk.Frame(self.tab_profile, bg=COLOR_BG)
        frm.pack(padx=30, pady=30, anchor="w")
        u = self.user
        fields = [
            ("Name", u["name"]), ("Roll No", u["username"]),
            ("Department", u["department_name"]), ("Semester", u["semester_number"]),
            ("Section", u["section_name"]),
        ]
        for i, (label, value) in enumerate(fields):
            tk.Label(frm, text=f"{label}:", bg=COLOR_BG, font=(FONT_FAMILY, 11, "bold")).grid(
                row=i, column=0, sticky="w", pady=6, padx=(0, 12)
            )
            tk.Label(frm, text=str(value), bg=COLOR_BG, font=(FONT_FAMILY, 11)).grid(
                row=i, column=1, sticky="w", pady=6
            )

    # ------------------------------------------------------------------
    def _build_events_tab(self):
        top = tk.Frame(self.tab_events, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=8)
        tk.Button(top, text="Refresh", command=self._refresh_events).pack(side="left")
        tk.Button(top, text="Register for Selected Event", bg=COLOR_PRIMARY, fg="white",
                  command=self._register_selected).pack(side="left", padx=10)

        cols = ("event_id", "event_name", "event_date", "start_time", "end_time",
                "venue", "status", "is_locked")
        headers = ["ID", "Event", "Date", "Start", "End", "Venue", "Status", "Registration"]
        self.evt_tree = ttk.Treeview(self.tab_events, columns=cols, show="headings", height=16)
        for c, h in zip(cols, headers):
            self.evt_tree.heading(c, text=h)
            self.evt_tree.column(c, width=110)
        self.evt_tree.pack(fill="both", expand=True, padx=10, pady=6)
        self._refresh_events()

    def _refresh_events(self):
        events = [dict(e) for e in event_service.list_events()]
        events = [e for e in events if e["status"] in ("UPCOMING", "ONGOING")]
        for e in events:
            e["is_locked"] = "CLOSED (Locked)" if e["is_locked"] else "Open"
        cols = ("event_id", "event_name", "event_date", "start_time", "end_time",
                "venue", "status", "is_locked")
        ui_utils.populate_treeview(self.evt_tree, cols, events, row_key="event_id")

    def _register_selected(self):
        sel = self.evt_tree.selection()
        if not sel:
            ui_utils.warn("Select event", "Please select an event to register for.")
            return
        event_id = int(sel[0])
        ok, msg = participant_service.register_student(event_id, self.user["username"])
        if ok:
            ui_utils.info("Registration Successful", msg)
        else:
            ui_utils.error("Registration Failed", msg)
        self._refresh_all()

    # ------------------------------------------------------------------
    def _build_registered_tab(self):
        top = tk.Frame(self.tab_registered, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=8)
        tk.Button(top, text="Refresh", command=self._refresh_registered).pack(side="left")

        cols = ("event_name", "event_date", "start_time", "end_time", "venue",
                "event_status", "registration_status", "registration_date")
        headers = ["Event", "Date", "Start", "End", "Venue", "Event Status",
                   "Reg. Status", "Registered On"]
        self.reg_tree = ttk.Treeview(self.tab_registered, columns=cols, show="headings", height=16)
        for c, h in zip(cols, headers):
            self.reg_tree.heading(c, text=h)
            self.reg_tree.column(c, width=110)
        self.reg_tree.pack(fill="both", expand=True, padx=10, pady=6)
        self._refresh_registered()

    def _refresh_registered(self):
        from models import participation_model
        rows = [dict(r) for r in participation_model.get_registrations_for_student(self.user["id"])]
        cols = ("event_name", "event_date", "start_time", "end_time", "venue",
                "event_status", "registration_status", "registration_date")
        ui_utils.populate_treeview(self.reg_tree, cols, rows)

    # ------------------------------------------------------------------
    def _build_attendance_tab(self):
        top = tk.Frame(self.tab_attendance, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=8)
        tk.Button(top, text="Refresh", command=self._refresh_attendance).pack(side="left")

        cols = ("event_name", "event_date", "status", "marked_at")
        headers = ["Event", "Date", "Status", "Marked At"]
        self.att_tree = ttk.Treeview(self.tab_attendance, columns=cols, show="headings", height=16)
        for c, h in zip(cols, headers):
            self.att_tree.heading(c, text=h)
            self.att_tree.column(c, width=150)
        self.att_tree.pack(fill="both", expand=True, padx=10, pady=6)
        self._refresh_attendance()

    def _refresh_attendance(self):
        rows = [dict(r) for r in attendance_service.get_for_student(self.user["id"])]
        cols = ("event_name", "event_date", "status", "marked_at")
        ui_utils.populate_treeview(self.att_tree, cols, rows)
