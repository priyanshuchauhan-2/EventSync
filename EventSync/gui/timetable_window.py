"""
gui/timetable_window.py
--------------------------
A read-only, college-wide Timetable Browser.

The Admin dashboard's "Timetable" tab already handles CRUD (add, edit,
delete, upload) for one section at a time. This window complements it by
letting Admin (or anyone it is opened for) pick ANY department/semester/
section and instantly see that section's full weekly timetable, grouped by
day, in one screen - handy for double-checking a section's schedule before
creating an event, without wading through a flat table.
"""

import tkinter as tk
from tkinter import ttk

from config import COLOR_BG, COLOR_PRIMARY, FONT_FAMILY
from utils import ui_utils
from utils.validators import DAYS_OF_WEEK
from models import lookup_model
from services import timetable_service


class TimetableBrowserWindow(tk.Toplevel):
    """Standalone weekly timetable viewer for any department/semester/section."""

    def __init__(self, parent):
        super().__init__(parent)
        self.title("EventSync - Timetable Browser")
        ui_utils.center_window(self, 900, 620)
        self.configure(bg=COLOR_BG)
        self.transient(parent)

        top = tk.Frame(self, bg=COLOR_BG)
        top.pack(fill="x", padx=12, pady=10)

        tk.Label(top, text="Section:", bg=COLOR_BG, font=(FONT_FAMILY, 10, "bold")).pack(side="left")
        self.section_var = tk.StringVar()
        self.section_combo = ttk.Combobox(top, textvariable=self.section_var, state="readonly", width=40)
        self.section_combo.pack(side="left", padx=8)
        self.section_combo.bind("<<ComboboxSelected>>", lambda e: self._refresh())

        tk.Button(top, text="Refresh", command=self._refresh).pack(side="left", padx=8)

        self._sections = []
        self._load_sections()

        self.body = tk.Frame(self, bg=COLOR_BG)
        self.body.pack(fill="both", expand=True, padx=12, pady=6)

        self.day_trees = {}
        self._build_day_grid()

        if self._sections:
            self.section_combo.current(0)
            self._refresh()

    def _load_sections(self):
        rows = [dict(r) for r in lookup_model.get_sections()]
        self._sections = rows
        labels = [f"{r['department_name']} {r['semester_number']}-{r['section_name']}" for r in rows]
        self.section_combo["values"] = labels

    def _build_day_grid(self):
        # Two columns of days so all 7 fit on screen without scrolling.
        left = tk.Frame(self.body, bg=COLOR_BG)
        right = tk.Frame(self.body, bg=COLOR_BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 6))
        right.pack(side="left", fill="both", expand=True, padx=(6, 0))

        for i, day in enumerate(DAYS_OF_WEEK):
            parent = left if i % 2 == 0 else right
            frame = tk.LabelFrame(parent, text=day, bg=COLOR_BG, font=(FONT_FAMILY, 9, "bold"),
                                   fg=COLOR_PRIMARY)
            frame.pack(fill="x", pady=4)
            cols = ("time", "subject", "teacher")
            tree = ttk.Treeview(frame, columns=cols, show="headings", height=3)
            tree.heading("time", text="Time")
            tree.heading("subject", text="Subject")
            tree.heading("teacher", text="Teacher")
            tree.column("time", width=110)
            tree.column("subject", width=160)
            tree.column("teacher", width=140)
            tree.pack(fill="x")
            self.day_trees[day] = tree

    def _refresh(self):
        idx = self.section_combo.current()
        if idx < 0 or idx >= len(self._sections):
            return
        sec = self._sections[idx]
        rows = [dict(r) for r in timetable_service.get_active_timetable(
            sec["department_id"], sec["semester_id"], sec["section_id"]
        )]

        by_day = {d: [] for d in DAYS_OF_WEEK}
        for r in rows:
            by_day.setdefault(r["day_of_week"], []).append(r)

        for day, tree in self.day_trees.items():
            for item in tree.get_children():
                tree.delete(item)
            entries = sorted(by_day.get(day, []), key=lambda r: r["start_time"])
            if not entries:
                tree.insert("", "end", values=("-", "FREE (no class scheduled)", "-"))
            for r in entries:
                tree.insert("", "end", values=(
                    f"{r['start_time']} - {r['end_time']}", r["subject_name"], r["teacher_name"]
                ))
