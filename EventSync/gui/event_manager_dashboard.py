"""
gui/event_manager_dashboard.py
---------------------------------
Event Manager dashboard: create events, manage participants (add/remove,
CSV/Excel bulk upload, lock list -> triggers automatic notifications),
and mark attendance.
"""

import tkinter as tk
from tkinter import ttk

from config import COLOR_BG, COLOR_PRIMARY
from utils import ui_utils
from services import event_service


class EventManagerDashboard(tk.Tk):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.title("EventSync - Event Manager Dashboard")
        ui_utils.apply_theme(self)
        ui_utils.center_window(self, 1080, 680)

        ui_utils.make_header(self, "EventSync", f"Event Manager: {user['name']}")
        bar = tk.Frame(self, bg=COLOR_BG)
        bar.pack(fill="x")
        tk.Button(bar, text="Logout", command=self._logout).pack(side="right", padx=10, pady=6)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_overview = ttk.Frame(self.notebook)
        self.tab_events = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_overview, text="Dashboard")
        self.notebook.add(self.tab_events, text="My Events")

        self._build_overview_tab()
        self._build_events_tab()

        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self._refresh_all())

    def _logout(self):
        self.destroy()
        from gui.login_window import LoginWindow
        LoginWindow().mainloop()

    def _refresh_all(self):
        self._refresh_overview()
        self._refresh_events()

    # ------------------------------------------------------------------
    def _build_overview_tab(self):
        self.cards_frame = tk.Frame(self.tab_overview, bg=COLOR_BG)
        self.cards_frame.pack(fill="x", padx=10, pady=20)
        self._refresh_overview()

    def _refresh_overview(self):
        for w in self.cards_frame.winfo_children():
            w.destroy()
        events = event_service.list_events_for_manager(self.user["id"])
        from models import participation_model
        total = len(events)
        locked = len([e for e in events if e["is_locked"]])
        upcoming = len([e for e in events if e["status"] == "UPCOMING"])
        total_participants = sum(participation_model.count_for_event(e["event_id"]) for e in events)

        stats = [
            ("My Events", total), ("Upcoming", upcoming),
            ("Locked Lists", locked), ("Total Participants", total_participants),
        ]
        for i, (title, value) in enumerate(stats):
            card = ui_utils.make_stat_card(self.cards_frame, title, value)
            card.grid(row=0, column=i, padx=8, pady=8, sticky="nsew")
            self.cards_frame.grid_columnconfigure(i, weight=1)

    # ------------------------------------------------------------------
    def _build_events_tab(self):
        top = tk.Frame(self.tab_events, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=8)
        tk.Button(top, text="Create Event", bg=COLOR_PRIMARY, fg="white",
                  command=self._create_event).pack(side="left")
        tk.Button(top, text="Refresh", command=self._refresh_events).pack(side="left", padx=6)
        tk.Button(top, text="Manage Participants", command=self._manage_participants).pack(side="left", padx=10)
        tk.Button(top, text="Mark Attendance", command=self._mark_attendance).pack(side="left", padx=6)

        cols = ("event_id", "event_name", "event_date", "start_time", "end_time",
                "venue", "status", "is_locked")
        headers = ["ID", "Event", "Date", "Start", "End", "Venue", "Status", "List"]
        self.evt_tree = ttk.Treeview(self.tab_events, columns=cols, show="headings", height=18)
        for c, h in zip(cols, headers):
            self.evt_tree.heading(c, text=h)
            self.evt_tree.column(c, width=110)
        self.evt_tree.pack(fill="both", expand=True, padx=10, pady=6)
        self._refresh_events()

    def _refresh_events(self):
        events = [dict(e) for e in event_service.list_events_for_manager(self.user["id"])]
        for e in events:
            e["is_locked"] = "LOCKED" if e["is_locked"] else "Unlocked"
        cols = ("event_id", "event_name", "event_date", "start_time", "end_time",
                "venue", "status", "is_locked")
        ui_utils.populate_treeview(self.evt_tree, cols, events, row_key="event_id")

    def _create_event(self):
        from gui.event_window import CreateEventDialog
        CreateEventDialog(self, self.user["id"], on_saved=self._refresh_all)

    def _selected_event_id(self):
        sel = self.evt_tree.selection()
        return int(sel[0]) if sel else None

    def _manage_participants(self):
        event_id = self._selected_event_id()
        if not event_id:
            ui_utils.warn("Select event", "Select an event first.")
            return
        from gui.participant_window import ParticipantManagerWindow
        win = ParticipantManagerWindow(self, event_id)
        self.wait_window(win)
        self._refresh_all()

    def _mark_attendance(self):
        event_id = self._selected_event_id()
        if not event_id:
            ui_utils.warn("Select event", "Select an event first.")
            return
        from gui.attendance_window import AttendanceMarkingWindow
        win = AttendanceMarkingWindow(self, event_id, self.user)
        self.wait_window(win)
        self._refresh_all()
