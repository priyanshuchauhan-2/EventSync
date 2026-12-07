# EventSync

### College Event Management & Participation Notification System
**Tagline:** *Connecting Events, Students and Faculty Automatically.*

A BCA 3rd Semester Python + DBMS mini project built with **Python 3, Tkinter, and SQLite**.
It runs completely offline on a normal Windows laptop.

---

## 1. Problem Statement

In most colleges, when a student participates in an event (hackathon, competition,
workshop) that clashes with a scheduled class, the concerned teacher usually finds
out informally, late, or not at all. There is no reliable, automatic link between:

- who registered for an event,
- when/where that event happens, and
- which class/teacher that student would otherwise be sitting with.

This leads to confusion, unexcused "absences" in class, and manual chasing of
paperwork between the event organiser, students, and faculty.

## 2. Proposed Solution

**EventSync** is a desktop application that automatically links four things that
are usually managed separately in a college: **events, student participation,
the class timetable, and faculty notifications.**

The moment an Event Manager **locks** an event's participant list, EventSync:

1. Looks up each participating student's timetable (Department + Semester + Section).
2. Detects every class period that overlaps the event's date/time.
3. Automatically works out **which teacher(s)** are affected.
4. Sends each affected teacher a clear, grouped notification — with zero manual
   data entry.

If a student is free at that time (no class, or a free period), **no notification
is generated** — the system is not just a broadcast tool, it actually reasons about
the timetable.

## 3. Features

- Role-based login: **Admin, Student, Teacher, Event Manager**
- Admin: manage students, teachers, departments, semesters, sections, timetable
- Excel/CSV timetable upload with full validation + import summary + versioning
- Event creation, participant management (manual / CSV / Excel), roll-number auto-fill
- **Participant List Locking** with Admin-only emergency unlock
- **Automatic Participation-to-Faculty Notification engine** (the core USP)
- Teacher Notification Center: view / mark-viewed / acknowledge, with full drill-down
- Attendance marking restricted to Event Manager/Admin only, with audit trail for
  admin corrections
- Automatic event status calculation (UPCOMING / ONGOING / COMPLETED / CANCELLED)
- Reports: event report, student participation report, teacher notification report,
  section report — exportable to CSV
- Charts (Matplotlib): event participation bar chart, attendance pie chart,
  section-wise participation chart
- "Reset Demo Data" (Admin only) to restore the environment for a fresh demo
- Hashed passwords, parameterized SQL everywhere, foreign-key-enforced schema

## 4. Technology Stack

| Layer          | Technology                      |
|----------------|----------------------------------|
| Language       | Python 3                        |
| GUI            | Tkinter + ttk                   |
| Database       | SQLite3 (file: `eventsync.db`)  |
| Data import    | Pandas, OpenPyXL                |
| Charts/Reports | Matplotlib                      |
| Security       | `hashlib` (SHA-256 + per-user salt) |

No web framework (Django/Flask), no JavaScript, no internet connection required.

## 5. Folder Structure

```text
EventSync/
├── main.py                    Application entry point
├── requirements.txt
├── README.md
├── config.py                  Central paths, roles, statuses, theme colours
│
├── database/
│   ├── db.py                  Connection + generic query helper
│   ├── schema.py               All CREATE TABLE statements
│   └── seed_data.py            Demo data + Admin-triggered reset
│
├── models/                    One module per table - raw SQL, no business logic
│   ├── student_model.py / teacher_model.py / event_model.py
│   ├── timetable_model.py / participation_model.py
│   ├── notification_model.py / attendance_model.py
│   └── lookup_model.py         departments / semesters / sections / subjects / admins
│
├── services/                  Business logic (validation, rules, the USP engine)
│   ├── auth_service.py / event_service.py / participant_service.py
│   ├── timetable_service.py / notification_service.py / attendance_service.py
│   ├── report_service.py / validation_service.py
│
├── gui/                       Tkinter windows, one per screen
│   ├── login_window.py
│   ├── admin_dashboard.py / student_dashboard.py / teacher_dashboard.py
│   ├── event_manager_dashboard.py
│   ├── event_window.py / participant_window.py / attendance_window.py
│   ├── timetable_window.py / notification_window.py / report_window.py
│
├── utils/                     Cross-cutting helpers
│   ├── csv_handler.py / excel_handler.py
│   ├── password_utils.py / validators.py / ui_utils.py
│
├── data/                      Ready-to-use sample CSV files
│   ├── demo_students.csv / demo_teachers.csv
│   ├── demo_timetable.csv / demo_events.csv
│
├── reports/                   Generated reports/charts are saved here
└── assets/                    Reserved for future icons/images
```

## 6. Database Design

SQLite database `eventsync.db` is created automatically on first run, with
`PRAGMA foreign_keys = ON`.

**Tables:** `departments`, `semesters`, `sections`, `admins`, `students`,
`teachers` (also stores Event Managers, distinguished by a `role` column),
`subjects`, `events`, `participations`, `timetable`, `notifications`,
`attendance`, `attendance_audit` (correction audit trail).

Key integrity rules:
- `students.roll_no` and `teachers.employee_id` are `UNIQUE`.
- `participations (event_id, student_id)` is `UNIQUE` → **prevents duplicate
  event registration** at the database level.
- `attendance (event_id, student_id)` is `UNIQUE` → one attendance record per
  student per event.
- Every child table has a `FOREIGN KEY` back to its parent (e.g. a
  participation record cannot reference an event or student that doesn't exist).

**Normalization:** the schema is in 3NF — department/semester/section/subject
names are stored once in their own lookup tables and referenced everywhere else
by ID, so renaming "BCA" to "BCA (Hons)" only requires one row to change.

## 7. Installation

```bash
pip install -r requirements.txt
```

(Tkinter and sqlite3 ship with a standard Python installation and do not need
to be installed separately.)

## 8. How to Run

```bash
python main.py
```

On the very first run, EventSync automatically:
1. Creates `eventsync.db` next to `main.py`.
2. Creates every table.
3. Seeds realistic demo data (departments, sections, 19 students, 7 staff
   accounts, timetables, subjects, and 5 demo events already wired up for the
   six showcase scenarios below).

On every later run, your saved data is used as-is — nothing is re-seeded.

## 9. Demo Login Credentials

| Role           | Username        | Password     |
|----------------|-----------------|--------------|
| Admin          | `admin`         | `admin123`   |
| Teacher        | `T001`          | `teacher123` |
| Event Manager  | `EM001`         | `manager123` |
| Student        | `UU2509000497`  | `student123` |

All student accounts use the pattern `student123` as password with roll numbers
`UU2509000497` through `UU2509000515` (see `data/demo_students.csv` for the full
list). All teacher accounts (`T001`–`T006`) use `teacher123`.

## 10. Six Showcase Demo Scenarios

These map directly to pre-seeded data so they can be run immediately.

**Demo 1 — Normal Event Registration**
Log in as a student, open "Coding Competition" under Upcoming Events, register,
and see it appear under "My Registered Events" with status REGISTERED.

**Demo 2 — Automatic Teacher Notification (PRIMARY DEMO)**
Log in as Event Manager (`EM001`). Open the **Hackathon** event (scheduled
10:15–10:45, overlapping BCA 3-G's DBMS class). Lock the participant list if not
already locked. Log out, log in as Teacher `T001` (Amit Sharma, who teaches
DBMS) and open the Notification Center — a notification saying *"3 students
from BCA 3-G are participating in Hackathon ... during your scheduled DBMS
class"* is already waiting.

**Demo 3 — Multiple Teachers Notified**
Open **Coding Marathon** (10:30–12:00), which spans both the DBMS (10–11) and
Python (11–12) periods. After locking, both Teacher T001 (DBMS) and Teacher
T002 (Python) each receive their own notification.

**Demo 4 — Free Period (no notification)**
Open **AI Workshop** (13:00–14:00), scheduled during BCA 3-G's free period
(12:00–13:00 class ends, 14:00 next class starts). After locking, check Teacher
dashboards — no new notification is created for this event, demonstrating that
the engine only notifies when a real class is actually displaced.

**Demo 5 — Fake Attendance Prevention**
Log in as a Student — there is no attendance-marking control anywhere in the
Student dashboard, only a read-only "Attendance History" tab. Log in as Event
Manager `EM001`, open the **Quiz Championship** (already completed) or any
locked event, and mark a student PRESENT/ABSENT from the Attendance window.
Log back in as that student to see it reflected in their attendance history.

**Demo 6 — Excel/CSV Timetable Upload**
Log in as Admin → Timetable tab → "Upload Excel/CSV" → select
`data/demo_timetable.csv`. The import summary shows total rows, successful
imports, and any invalid rows. Then create a new event that overlaps one of the
newly imported slots and lock its participant list to see a fresh automatic
notification generated from data that came entirely from the spreadsheet.

## 11. Excel/CSV Timetable Format

```text
Department,Semester,Section,Day,Start_Time,End_Time,Subject,Teacher_Employee_ID
BCA,3,G,Monday,10:00,11:00,DBMS,T001
BCA,3,G,Monday,11:00,12:00,Python,T002
```

Column names are matched case-insensitively. Each row is validated for: valid
day name, valid `HH:MM` times with start before end, an existing teacher
employee ID, and no time-slot conflicts within the same section/day (both
within the file and against what's already active). Valid rows are imported as
a new **version** of that section's timetable (old versions are kept, not
deleted, and simply marked inactive) — invalid rows are reported separately
with a reason, and a final `{total, success, failed}` summary is shown.

**Participant bulk-upload** (Event Manager → Participants → "Upload CSV/Excel")
accepts any file with a column whose name contains "Roll" — `data/demo_students.csv`
works directly for this.

## 12. Screens / Features by Role

- **Admin:** dashboard stats, student/teacher/department/semester/section CRUD,
  full timetable management (manual + upload + weekly browser across all
  sections), event oversight, emergency participant-list unlock, reports,
  reset demo data.
- **Student:** profile, upcoming events, event details, self-registration,
  registered events list, read-only attendance history. No attendance or
  participant-editing controls exist anywhere in this dashboard.
- **Event Manager:** create events, add participants (manual/CSV/Excel with
  roll-number auto-fill and duplicate detection), lock/view lock status, mark
  attendance.
- **Teacher:** dashboard stats (total/new/acknowledged notifications, students
  participating today), Notification Center with filter by status, full detail
  drill-down (event, timing, venue, subject, affected student list with roll
  numbers), mark viewed / acknowledge.

## 13. Security

- Passwords are stored only as salted SHA-256 hashes (`utils/password_utils.py`)
  — never in plain text.
- Every database query uses parameterized SQL (`?` placeholders) — no string
  concatenation, so SQL injection is not possible through the UI.
- Role-based access is enforced in the **service layer**, not just hidden in
  the UI — e.g. `attendance_service.mark_attendance()` rejects any caller whose
  role isn't Admin/Event Manager even if called directly.
- Participant-list locking prevents any further add/remove once an Event
  Manager finalises the list; only Admin has an emergency override, which is a
  deliberate, visible action (not a silent bypass).
- Attendance, once submitted, cannot be edited by normal users; Admin
  corrections are written to `attendance_audit` with old value, new value,
  who changed it, when, and why.

## 14. Future Scope

- Email/SMS delivery of notifications in addition to the in-app Notification
  Center.
- A student-facing calendar view merging their timetable and registered events.
- Multi-campus / multi-department admin roles with scoped permissions.
- Export of full reports to PDF alongside the existing CSV/PNG exports.

---

## Viva-Friendly Q&A Cheat Sheet

**Why Python?** Simple, readable syntax; Tkinter ships with it for GUI, and
sqlite3 ships with it for the database — no extra runtime to install on a lab
computer.

**Why SQLite?** Zero-configuration, single-file, serverless database — perfect
for a desktop app that must run without an internet connection or a separate
DB server, while still supporting real SQL, foreign keys, and transactions.

**Why Tkinter?** It's part of the Python standard library, so the project runs
on any Windows machine with Python installed, with no extra GUI framework to
set up — appropriate for a BCA-level mini project.

**What is normalization?** Organising data so each fact is stored once. Here,
a department name like "BCA" lives only in the `departments` table; every
other table (students, teachers, sections, subjects) stores a `department_id`
foreign key instead of repeating the text, which prevents inconsistent
spellings and makes updates safe.

**What are primary/foreign keys?** A primary key (e.g. `student_id`) uniquely
identifies a row in its own table. A foreign key (e.g. `students.department_id`)
is a column that must match a primary key in another table, which is how
SQLite enforces that you can't register a student under a department that
doesn't exist.

**How does timetable matching work?** `notification_service.generate_notifications_for_event()`
groups an event's locked participants by (department, semester, section),
finds that group's active timetable, calls `ranges_overlap()` on the event's
start/end time against every class period, and for each real overlap it knows
the exact teacher and subject to notify — students in a free period at that
time simply produce no overlapping row, so nothing is generated for them.

**How are duplicate registrations prevented?** A `UNIQUE(event_id, student_id)`
constraint on the `participations` table, backed up by an explicit
`is_registered()` check in the service layer before insert (defense in depth).

**How is attendance secured?** `attendance_service.mark_attendance()` checks
`current_user["role"]` against an explicit allow-list before touching the
database, independent of anything the GUI shows or hides — so even a modified
client couldn't bypass it.

**How are notifications generated?** Automatically, the instant an Event
Manager locks a participant list (`participant_service.lock_list()` calls
`notification_service.generate_notifications_for_event()` directly) — no
separate "send" step, no manual data entry.

**How does role-based access work?** The `role` returned by
`auth_service.login()` decides which dashboard class (`AdminDashboard`,
`StudentDashboard`, `TeacherDashboard`, `EventManagerDashboard`) is
instantiated, and every sensitive service function re-checks that role itself
before acting.

**How does Excel upload work?** Pandas reads the CSV/XLSX into a DataFrame,
columns are normalised, every row is validated (day/time/teacher/conflict
checks), valid rows are inserted as a new timetable **version** for that
section (old versions are deactivated, not deleted), and a
`{total, success, failed}` summary plus the list of rejected rows (with
reasons) is returned to the GUI.
