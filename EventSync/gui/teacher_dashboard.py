"""
gui/teacher_dashboard.py
---------------------------
Teacher dashboard: stat cards + the Notification Center where a teacher
sees automatically-generated notifications ("N students from Section X are
participating in Event Y during your scheduled Subject class"), can view
full details (student list, roll numbers, timing, venue), mark as viewed,
and acknowledge.
"""

import tkinter as tk
from tkinter import ttk

from config import COLOR_BG, COLOR_PRIMARY, FONT_FAMILY, NOTIF_NEW, NOTIF_VIEWED, NOTIF_ACKNOWLEDGED
from utils import ui_utils
from models import notification_model
from services import notification_service
from gui.notification_window import NotificationDetailDialog


class TeacherDashboard(tk.Tk):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.title("EventSync - Teacher Dashboard")
        ui_utils.apply_theme(self)
        ui_utils.center_window(self, 1080, 680)

        ui_utils.make_header(self, "EventSync", f"Teacher: {user['name']}")
        bar = tk.Frame(self, bg=COLOR_BG)
        bar.pack(fill="x")
        tk.Button(bar, text="Logout", command=self._logout).pack(side="right", padx=10, pady=6)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_overview = ttk.Frame(self.notebook)
        self.tab_notifications = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_overview, text="Dashboard")
        self.notebook.add(self.tab_notifications, text="Notification Center")

        self._build_overview_tab()
        self._build_notifications_tab()

        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self._refresh_all())

    def _logout(self):
        self.destroy()
        from gui.login_window import LoginWindow
        LoginWindow().mainloop()

    def _refresh_all(self):
        self._refresh_overview()
        self._refresh_notifications()

    # ------------------------------------------------------------------
    def _build_overview_tab(self):
        self.cards_frame = tk.Frame(self.tab_overview, bg=COLOR_BG)
        self.cards_frame.pack(fill="x", padx=10, pady=20)
        self._refresh_overview()

    def _refresh_overview(self):
        for w in self.cards_frame.winfo_children():
            w.destroy()
        all_notifs = notification_model.get_for_teacher(self.user["id"])
        total = len(all_notifs)
        new_count = len([n for n in all_notifs if n["status"] == NOTIF_NEW])
        ack_count = len([n for n in all_notifs if n["status"] == NOTIF_ACKNOWLEDGED])

        import datetime
        today = datetime.date.today().strftime("%Y-%m-%d")
        students_today = 0
        for n in all_notifs:
            if n["event_date"] == today:
                ids = n["student_ids"]
                students_today += (ids.count(",") + 1) if ids else (1 if n["student_id"] else 0)

        stats = [
            ("Total Notifications", total), ("New Notifications", new_count),
            ("Acknowledged", ack_count), ("Students Participating Today", students_today),
        ]
        for i, (title, value) in enumerate(stats):
            card = ui_utils.make_stat_card(self.cards_frame, title, value)
            card.grid(row=0, column=i, padx=8, pady=8, sticky="nsew")
            self.cards_frame.grid_columnconfigure(i, weight=1)

    # ------------------------------------------------------------------
    def _build_notifications_tab(self):
        top = tk.Frame(self.tab_notifications, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=8)

        tk.Label(top, text="Filter by status:", bg=COLOR_BG).pack(side="left")
        self.status_filter_var = tk.StringVar(value="ALL")
        ttk.Combobox(top, textvariable=self.status_filter_var,
                     values=["ALL", NOTIF_NEW, NOTIF_VIEWED, NOTIF_ACKNOWLEDGED],
                     state="readonly", width=15).pack(side="left", padx=6)
        tk.Button(top, text="Apply Filter", command=self._refresh_notifications).pack(side="left", padx=6)
        tk.Button(top, text="View Details", bg=COLOR_PRIMARY, fg="white",
                  command=self._view_details).pack(side="left", padx=10)
        tk.Button(top, text="Mark as Viewed", command=self._mark_viewed).pack(side="left", padx=4)
        tk.Button(top, text="Acknowledge", command=self._acknowledge).pack(side="left", padx=4)

        cols = ("notification_id", "event_name", "event_date", "start_time", "end_time",
                "subject_name", "message", "status")
        headers = ["ID", "Event", "Date", "Start", "End", "Subject", "Message", "Status"]
        self.notif_tree = ttk.Treeview(self.tab_notifications, columns=cols, show="headings", height=18)
        for c, h in zip(cols, headers):
            self.notif_tree.heading(c, text=h)
            self.notif_tree.column(c, width=90 if c != "message" else 320)
        self.notif_tree.pack(fill="both", expand=True, padx=10, pady=6)
        self._refresh_notifications()

    def _refresh_notifications(self):
        status = self.status_filter_var.get()
        status = None if status == "ALL" else status
        rows = [dict(r) for r in notification_model.get_for_teacher(self.user["id"], status)]
        cols = ("notification_id", "event_name", "event_date", "start_time", "end_time",
                "subject_name", "message", "status")
        ui_utils.populate_treeview(self.notif_tree, cols, rows, row_key="notification_id")

    def _selected_notification_id(self):
        sel = self.notif_tree.selection()
        return int(sel[0]) if sel else None

    def _mark_viewed(self):
        nid = self._selected_notification_id()
        if not nid:
            ui_utils.warn("Select notification", "Select a notification first.")
            return
        notification_service.mark_viewed(nid)
        self._refresh_all()

    def _acknowledge(self):
        nid = self._selected_notification_id()
        if not nid:
            ui_utils.warn("Select notification", "Select a notification first.")
            return
        notification_service.acknowledge(nid)
        self._refresh_all()

    def _view_details(self):
        nid = self._selected_notification_id()
        if not nid:
            ui_utils.warn("Select notification", "Select a notification first.")
            return
        notification = notification_model.get_by_id(nid)
        students = notification_service.get_notification_students(notification)
        notification_service.mark_viewed(nid)
        self._refresh_all()
        NotificationDetailDialog(self, notification, students)
