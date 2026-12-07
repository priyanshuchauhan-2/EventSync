"""
gui/login_window.py
----------------------
Single login screen for all four roles. On success it opens the matching
dashboard and closes itself.
"""

import tkinter as tk
from tkinter import ttk

from config import (
    APP_NAME, APP_TAGLINE, ROLES, ROLE_ADMIN, ROLE_STUDENT, ROLE_TEACHER,
    ROLE_EVENT_MANAGER, COLOR_PRIMARY, COLOR_BG, COLOR_ACCENT, FONT_FAMILY,
)
from services import auth_service
from utils import ui_utils


class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} - Login")
        ui_utils.apply_theme(self)
        ui_utils.center_window(self, 480, 560)
        self.resizable(False, False)
        self._build_ui()

    def _build_ui(self):
        header = tk.Frame(self, bg=COLOR_PRIMARY, height=120)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=APP_NAME, bg=COLOR_PRIMARY, fg="white",
                 font=(FONT_FAMILY, 26, "bold")).pack(pady=(24, 0))
        tk.Label(header, text=APP_TAGLINE, bg=COLOR_PRIMARY, fg="#D6E4F0",
                 font=(FONT_FAMILY, 10, "italic")).pack()

        body = tk.Frame(self, bg=COLOR_BG)
        body.pack(fill="both", expand=True, padx=36, pady=24)

        tk.Label(body, text="Login as", bg=COLOR_BG, font=(FONT_FAMILY, 11, "bold")).pack(
            anchor="w", pady=(6, 2)
        )
        self.role_var = tk.StringVar(value=ROLE_STUDENT)
        role_combo = ttk.Combobox(
            body, textvariable=self.role_var, values=ROLES, state="readonly", width=30
        )
        role_combo.pack(anchor="w", pady=(0, 14))

        tk.Label(body, text="Username", bg=COLOR_BG, font=(FONT_FAMILY, 11, "bold")).pack(
            anchor="w", pady=(6, 2)
        )
        self.username_entry = ttk.Entry(body, width=33)
        self.username_entry.pack(anchor="w", pady=(0, 14))

        tk.Label(body, text="Password", bg=COLOR_BG, font=(FONT_FAMILY, 11, "bold")).pack(
            anchor="w", pady=(6, 2)
        )
        self.password_entry = ttk.Entry(body, width=33, show="*")
        self.password_entry.pack(anchor="w", pady=(0, 6))
        self.password_entry.bind("<Return>", lambda e: self._attempt_login())

        self.error_label = tk.Label(body, text="", bg=COLOR_BG, fg="#C0392B",
                                     font=(FONT_FAMILY, 9, "bold"))
        self.error_label.pack(anchor="w", pady=(2, 10))

        login_btn = tk.Button(
            body, text="LOGIN", bg=COLOR_ACCENT, fg="white", font=(FONT_FAMILY, 11, "bold"),
            relief="flat", padx=20, pady=8, command=self._attempt_login, cursor="hand2",
        )
        login_btn.pack(anchor="w", pady=(6, 20))

        hint = (
            "Demo credentials:\n"
            "  Admin -> admin / admin123\n"
            "  Teacher -> T001 / teacher123\n"
            "  Event Manager -> EM001 / manager123\n"
            "  Student -> UU2509000497 / student123"
        )
        tk.Label(body, text=hint, bg=COLOR_BG, fg="#6B7280", font=(FONT_FAMILY, 9),
                 justify="left").pack(anchor="w", pady=(10, 0))

    def _attempt_login(self):
        role = self.role_var.get()
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            self.error_label.config(text="Please enter both username and password.")
            return

        user = auth_service.login(role, username, password)
        if not user:
            self.error_label.config(text="Invalid credentials, inactive account, or wrong role selected.")
            return

        self.destroy()
        _open_dashboard(user)


def _open_dashboard(user):
    role = user["role"]
    if role == ROLE_ADMIN:
        from gui.admin_dashboard import AdminDashboard
        AdminDashboard(user).mainloop()
    elif role == ROLE_STUDENT:
        from gui.student_dashboard import StudentDashboard
        StudentDashboard(user).mainloop()
    elif role == ROLE_TEACHER:
        from gui.teacher_dashboard import TeacherDashboard
        TeacherDashboard(user).mainloop()
    elif role == ROLE_EVENT_MANAGER:
        from gui.event_manager_dashboard import EventManagerDashboard
        EventManagerDashboard(user).mainloop()
