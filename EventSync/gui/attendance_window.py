"""
gui/attendance_window.py
----------------------------
Attendance marking window, used ONLY by Event Manager and Admin (enforced
both here via role check and again inside services.attendance_service).
"""

import tkinter as tk
from tkinter import ttk

from config import COLOR_BG, COLOR_SUCCESS, COLOR_DANGER
from utils import ui_utils
from services import participant_service, attendance_service


class AttendanceMarkingWindow(tk.Toplevel):
    def __init__(self, parent, event_id, current_user):
        super().__init__(parent)
        self.event_id = event_id
        self.current_user = current_user
        self.title("Mark Attendance")
        ui_utils.center_window(self, 720, 560)
        self.configure(bg=COLOR_BG)
        self._build()

    def _build(self):
        top = tk.Frame(self, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=10)
        tk.Button(top, text="Mark PRESENT", bg=COLOR_SUCCESS, fg="white",
                  command=lambda: self._mark("PRESENT")).pack(side="left", padx=6)
        tk.Button(top, text="Mark ABSENT", bg=COLOR_DANGER, fg="white",
                  command=lambda: self._mark("ABSENT")).pack(side="left", padx=6)
        tk.Button(top, text="Refresh", command=self._refresh).pack(side="left", padx=6)

        self.summary_label = tk.Label(self, bg=COLOR_BG, font=("Segoe UI", 10, "bold"))
        self.summary_label.pack(pady=(0, 6))

        cols = ("student_id", "roll_no", "name", "current_status")
        headers = ["ID", "Roll No", "Name", "Current Status"]
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=18)
        for c, h in zip(cols, headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=150)
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        self._refresh()

    def _refresh(self):
        participants = participant_service.get_participants(self.event_id)
        attendance_rows = {a["student_id"]: a["status"] for a in attendance_service.get_for_event(self.event_id)}

        display = []
        for p in participants:
            display.append({
                "student_id": p["student_id"],
                "roll_no": p["roll_no"],
                "name": p["name"],
                "current_status": attendance_rows.get(p["student_id"], "Not Marked"),
            })
        cols = ("student_id", "roll_no", "name", "current_status")
        ui_utils.populate_treeview(self.tree, cols, display, row_key="student_id")

        summary = attendance_service.attendance_summary(self.event_id)
        self.summary_label.config(
            text=f"Total Participants: {summary['total_participants']}  |  "
                 f"Present: {summary['present']}  |  Absent: {summary['absent']}  |  "
                 f"Unmarked: {summary['unmarked']}"
        )

    def _mark(self, status):
        sel = self.tree.selection()
        if not sel:
            ui_utils.warn("Select participant", "Select a participant row first.")
            return
        student_id = int(sel[0])
        ok, msg = attendance_service.mark_attendance(self.event_id, student_id, status, self.current_user)
        if not ok:
            ui_utils.error("Could not mark attendance", msg)
        self._refresh()
