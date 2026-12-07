"""
config.py
---------
Central configuration for the EventSync application.
Keeping configuration in one place makes the project easy to explain in a viva:
all paths, constants and role names are defined here instead of being
scattered (and possibly duplicated/mismatched) across modules.
"""

import os

# Base directory of the project (folder that contains this file)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
DB_NAME = "eventsync.db"
DB_PATH = os.path.join(BASE_DIR, DB_NAME)

# ---------------------------------------------------------------------------
# Folders
# ---------------------------------------------------------------------------
DATA_DIR = os.path.join(BASE_DIR, "data")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

for folder in (DATA_DIR, REPORTS_DIR, ASSETS_DIR):
    os.makedirs(folder, exist_ok=True)

# ---------------------------------------------------------------------------
# Application identity
# ---------------------------------------------------------------------------
APP_NAME = "EventSync"
APP_TAGLINE = "Connecting Events, Students and Faculty Automatically."
APP_VERSION = "1.0.0"

# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------
ROLE_ADMIN = "Admin"
ROLE_STUDENT = "Student"
ROLE_TEACHER = "Teacher"
ROLE_EVENT_MANAGER = "Event Manager"

ROLES = [ROLE_ADMIN, ROLE_STUDENT, ROLE_TEACHER, ROLE_EVENT_MANAGER]

# ---------------------------------------------------------------------------
# Status constants
# ---------------------------------------------------------------------------
EVENT_UPCOMING = "UPCOMING"
EVENT_ONGOING = "ONGOING"
EVENT_COMPLETED = "COMPLETED"
EVENT_CANCELLED = "CANCELLED"

REG_ACTIVE = "ACTIVE"
REG_CANCELLED = "CANCELLED"

NOTIF_NEW = "NEW"
NOTIF_VIEWED = "VIEWED"
NOTIF_ACKNOWLEDGED = "ACKNOWLEDGED"

ATTENDANCE_PRESENT = "PRESENT"
ATTENDANCE_ABSENT = "ABSENT"

# ---------------------------------------------------------------------------
# GUI theme constants
# ---------------------------------------------------------------------------
COLOR_PRIMARY = "#1F4E79"
COLOR_PRIMARY_LIGHT = "#2E75B6"
COLOR_ACCENT = "#F2994A"
COLOR_BG = "#F4F6F8"
COLOR_CARD_BG = "#FFFFFF"
COLOR_SUCCESS = "#27AE60"
COLOR_DANGER = "#EB5757"
COLOR_TEXT = "#1B1B1B"
COLOR_MUTED = "#6B7280"

FONT_FAMILY = "Segoe UI"
