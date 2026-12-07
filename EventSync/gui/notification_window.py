"""
gui/notification_window.py
-----------------------------
Notification detail popup used by the Teacher dashboard's Notification
Center. Shown when a teacher clicks "View Details" on a notification: it
displays the event, the class/subject affected, and the full list of
students (with roll numbers) covered by that notification - including
grouped notifications where several students from the same section share
a single message.
"""

import tkinter as tk
from tkinter import ttk

from config import COLOR_BG, FONT_FAMILY
from utils import ui_utils


class NotificationDetailDialog(tk.Toplevel):
    def __init__(self, parent, notification, students):
        super().__init__(parent)
        self.title("Notification Details")
        ui_utils.center_window(self, 520, 500)
        self.configure(bg=COLOR_BG)
        self.transient(parent)
        self.grab_set()

        frm = tk.Frame(self, bg=COLOR_BG)
        frm.pack(fill="both", expand=True, padx=16, pady=16)

        info_lines = [
            ("Event", notification["event_name"]),
            ("Date", notification["event_date"]),
            ("Event Timing", f"{notification['start_time']} - {notification['end_time']}"),
            ("Venue", notification["venue"]),
            ("Affected Subject", notification["subject_name"] or "-"),
            ("Status", notification["status"]),
        ]
        for label, value in info_lines:
            row = tk.Frame(frm, bg=COLOR_BG)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=f"{label}:", bg=COLOR_BG, font=(FONT_FAMILY, 10, "bold"),
                     width=16, anchor="w").pack(side="left")
            tk.Label(row, text=str(value), bg=COLOR_BG, font=(FONT_FAMILY, 10), anchor="w").pack(side="left")

        tk.Label(frm, text="Message:", bg=COLOR_BG, font=(FONT_FAMILY, 10, "bold")).pack(
            anchor="w", pady=(10, 2)
        )
        tk.Label(frm, text=notification["message"], bg=COLOR_BG, font=(FONT_FAMILY, 10),
                 wraplength=470, justify="left").pack(anchor="w")

        tk.Label(frm, text="Affected Students:", bg=COLOR_BG, font=(FONT_FAMILY, 10, "bold")).pack(
            anchor="w", pady=(14, 2)
        )
        cols = ("roll_no", "name")
        tree = ttk.Treeview(frm, columns=cols, show="headings", height=8)
        tree.heading("roll_no", text="Roll No")
        tree.heading("name", text="Name")
        tree.column("roll_no", width=150)
        tree.column("name", width=250)
        tree.pack(fill="both", expand=True, pady=6)
        for s in students:
            if s:
                tree.insert("", "end", values=(s["roll_no"], s["name"]))

        tk.Button(frm, text="Close", command=self.destroy).pack(pady=10)
