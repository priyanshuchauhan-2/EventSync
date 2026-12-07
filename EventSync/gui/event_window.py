"""
gui/event_window.py
----------------------
Reusable "Create Event" dialog used by the Event Manager dashboard.
"""

import tkinter as tk
from tkinter import ttk

from config import COLOR_BG, COLOR_PRIMARY
from utils import ui_utils
from services import event_service


class CreateEventDialog(tk.Toplevel):
    def __init__(self, parent, manager_id, on_saved=None):
        super().__init__(parent)
        self.manager_id = manager_id
        self.on_saved = on_saved
        self.title("Create Event")
        ui_utils.center_window(self, 420, 440)
        self.configure(bg=COLOR_BG)
        self._build()

    def _build(self):
        frm = tk.Frame(self, bg=COLOR_BG)
        frm.pack(fill="both", expand=True, padx=18, pady=18)

        self.name_entry = ui_utils.labeled_entry(frm, "Event Name", 0, width=30)
        self.date_entry = ui_utils.labeled_entry(frm, "Date (YYYY-MM-DD)", 1, width=30)
        self.start_entry = ui_utils.labeled_entry(frm, "Start Time (HH:MM)", 2, width=30)
        self.end_entry = ui_utils.labeled_entry(frm, "End Time (HH:MM)", 3, width=30)
        self.venue_entry = ui_utils.labeled_entry(frm, "Venue", 4, width=30)

        tk.Label(frm, text="Description", bg=COLOR_BG).grid(row=5, column=0, sticky="nw", padx=6, pady=6)
        self.desc_text = tk.Text(frm, width=24, height=5)
        self.desc_text.grid(row=5, column=1, padx=6, pady=6)

        tk.Button(frm, text="Create Event", bg=COLOR_PRIMARY, fg="white", relief="flat",
                  command=self._save).grid(row=6, column=0, columnspan=2, pady=16)

    def _save(self):
        name = self.name_entry.get().strip()
        date = self.date_entry.get().strip()
        start = self.start_entry.get().strip()
        end = self.end_entry.get().strip()
        venue = self.venue_entry.get().strip()
        desc = self.desc_text.get("1.0", "end").strip()

        event_id, errors = event_service.create_event(
            name, date, start, end, venue, desc, self.manager_id
        )
        if errors:
            ui_utils.error("Validation Error", "\n".join(errors))
            return

        ui_utils.info("Event Created", f"'{name}' created successfully (ID {event_id}).")
        if self.on_saved:
            self.on_saved()
        self.destroy()
