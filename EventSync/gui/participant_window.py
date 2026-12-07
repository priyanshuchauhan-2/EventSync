"""
gui/participant_window.py
----------------------------
Participant management + list-locking window for the Event Manager.

Security feature (section 10 of brief): once the list is LOCKED, the
Add/Remove/Upload controls are disabled for everyone except Admin's
emergency override (handled from the Admin dashboard). Locking also
triggers the automatic notification engine.
"""

import tkinter as tk
from tkinter import ttk, filedialog

from config import COLOR_BG, COLOR_PRIMARY, COLOR_DANGER, COLOR_SUCCESS, FONT_FAMILY
from utils import ui_utils
from services import event_service, participant_service


class ParticipantManagerWindow(tk.Toplevel):
    def __init__(self, parent, event_id):
        super().__init__(parent)
        self.event_id = event_id
        self.title("Manage Participants")
        ui_utils.center_window(self, 820, 600)
        self.configure(bg=COLOR_BG)
        self._build()

    def _build(self):
        event = event_service.get_event(self.event_id)
        self.status_label = tk.Label(
            self, text="", bg=COLOR_BG, font=(FONT_FAMILY, 12, "bold")
        )
        self.status_label.pack(pady=(12, 0))

        tk.Label(self, text=f"{event['event_name']}  |  {event['event_date']}  "
                             f"{event['start_time']}-{event['end_time']}  |  {event['venue']}",
                 bg=COLOR_BG, font=(FONT_FAMILY, 10)).pack()

        top = tk.Frame(self, bg=COLOR_BG)
        top.pack(fill="x", padx=10, pady=10)

        tk.Label(top, text="Roll No:", bg=COLOR_BG).pack(side="left")
        self.roll_entry = ttk.Entry(top, width=18)
        self.roll_entry.pack(side="left", padx=4)
        self.add_btn = tk.Button(top, text="Add Participant", command=self._add_manual)
        self.add_btn.pack(side="left", padx=6)
        self.upload_btn = tk.Button(top, text="Upload CSV/Excel", command=self._upload_file)
        self.upload_btn.pack(side="left", padx=6)
        self.remove_btn = tk.Button(top, text="Remove Selected", command=self._remove_selected)
        self.remove_btn.pack(side="left", padx=6)

        self.lock_btn = tk.Button(top, text="LOCK PARTICIPANT LIST", bg=COLOR_DANGER, fg="white",
                                   command=self._lock_list)
        self.lock_btn.pack(side="right", padx=6)

        cols = ("student_id", "roll_no", "name", "department_name", "semester_number", "section_name")
        headers = ["ID", "Roll No", "Name", "Department", "Semester", "Section"]
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=16)
        for c, h in zip(cols, headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=120)
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        self._refresh()

    def _refresh(self):
        event = event_service.get_event(self.event_id)
        locked = bool(event["is_locked"])
        if locked:
            self.status_label.config(text="Participant List Status: LOCKED", fg=COLOR_DANGER)
        else:
            self.status_label.config(text="Participant List Status: UNLOCKED", fg=COLOR_SUCCESS)

        state = "disabled" if locked else "normal"
        self.add_btn.config(state=state)
        self.upload_btn.config(state=state)
        self.remove_btn.config(state=state)
        self.lock_btn.config(state=("disabled" if locked else "normal"))

        rows = [dict(r) for r in participant_service.get_participants(self.event_id)]
        cols = ("student_id", "roll_no", "name", "department_name", "semester_number", "section_name")
        ui_utils.populate_treeview(self.tree, cols, rows, row_key="student_id")

    def _add_manual(self):
        roll = self.roll_entry.get().strip()
        if not roll:
            return
        ok, msg = participant_service.add_participant_manual(self.event_id, roll)
        if ok:
            self.roll_entry.delete(0, "end")
        else:
            ui_utils.error("Could not add", msg)
        self._refresh()

    def _upload_file(self):
        path = filedialog.askopenfilename(
            title="Select participant list (CSV/Excel)",
            filetypes=[("CSV/Excel files", "*.csv *.xlsx *.xls")],
        )
        if not path:
            return
        summary = participant_service.bulk_add_from_file(self.event_id, path)
        if "error" in summary:
            ui_utils.error("Import Failed", summary["error"])
            return
        msg = f"Total: {summary['total']}\nAdded: {summary['success']}\nFailed: {summary['failed']}"
        if summary["failed_rows"]:
            msg += "\n\nFirst issues:\n" + "\n".join(
                f"- {r}: {reason}" for r, reason in summary["failed_rows"][:5]
            )
        ui_utils.info("Import Summary", msg)
        self._refresh()

    def _remove_selected(self):
        sel = self.tree.selection()
        if not sel:
            ui_utils.warn("Select participant", "Select a participant row first.")
            return
        ok, msg = participant_service.remove_participant(self.event_id, int(sel[0]))
        if not ok:
            ui_utils.error("Could not remove", msg)
        self._refresh()

    def _lock_list(self):
        if not ui_utils.confirm(
            "Lock Participant List",
            "Locking will finalize the participant list and automatically run the "
            "notification engine. This cannot be undone except by Admin override.\n\nContinue?",
        ):
            return
        summary = participant_service.lock_list(self.event_id)
        self._refresh()
        ui_utils.info(
            "Participant List Locked",
            f"Notifications generated: {summary.get('notifications_created', 0)}\n"
            f"Section groups checked: {summary.get('groups_checked', 0)}\n\n"
            "Affected teachers can now see this in their Notification Center.",
        )
