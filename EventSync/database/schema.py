"""
database/schema.py
-------------------
All CREATE TABLE statements for EventSync live here so the entire database
design can be reviewed (and explained in a viva) in a single file.

Design notes for viva:
  * Every table has a single-column INTEGER PRIMARY KEY (SQLite ROWID alias),
    which is the standard, efficient way to give every row a unique surrogate
    key.
  * Foreign keys enforce referential integrity (e.g. a participation record
    cannot point to an event or student that does not exist).
  * UNIQUE constraints stop duplicate data at the database level, in addition
    to the checks done in the service layer (defense in depth):
        - students.roll_no is UNIQUE
        - teachers.employee_id is UNIQUE
        - participations (event_id, student_id) is UNIQUE -> prevents a
          student registering twice for the same event.
        - attendance (event_id, student_id) is UNIQUE -> one attendance
          record per student per event.

Two small tables (`admins` and, on `teachers`, an extra `role` column) were
added beyond the literal table list in the brief because a working login
system needs *somewhere* to store the Admin account and to distinguish a
plain Teacher from an Event Manager. Both fit naturally into the existing
relational design and are explained in the README.
"""

SCHEMA_STATEMENTS = [
    # ------------------------------------------------------------------
    "PRAGMA foreign_keys = ON;",

    # ------------------------------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS departments (
        department_id   INTEGER PRIMARY KEY AUTOINCREMENT,
        department_name TEXT NOT NULL UNIQUE
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS semesters (
        semester_id     INTEGER PRIMARY KEY AUTOINCREMENT,
        semester_number INTEGER NOT NULL UNIQUE
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS sections (
        section_id    INTEGER PRIMARY KEY AUTOINCREMENT,
        department_id INTEGER NOT NULL,
        semester_id   INTEGER NOT NULL,
        section_name  TEXT NOT NULL,
        FOREIGN KEY (department_id) REFERENCES departments(department_id),
        FOREIGN KEY (semester_id) REFERENCES semesters(semester_id),
        UNIQUE (department_id, semester_id, section_name)
    );
    """,

    # Admin accounts (extension - needed for a working login screen)
    """
    CREATE TABLE IF NOT EXISTS admins (
        admin_id      INTEGER PRIMARY KEY AUTOINCREMENT,
        username      TEXT NOT NULL UNIQUE,
        name          TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        is_active     INTEGER NOT NULL DEFAULT 1
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS students (
        student_id    INTEGER PRIMARY KEY AUTOINCREMENT,
        roll_no       TEXT NOT NULL UNIQUE,
        name          TEXT NOT NULL,
        department_id INTEGER NOT NULL,
        semester_id   INTEGER NOT NULL,
        section_id    INTEGER NOT NULL,
        email         TEXT,
        password_hash TEXT NOT NULL,
        is_active     INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY (department_id) REFERENCES departments(department_id),
        FOREIGN KEY (semester_id) REFERENCES semesters(semester_id),
        FOREIGN KEY (section_id) REFERENCES sections(section_id)
    );
    """,

    # role: 'TEACHER' or 'EVENT_MANAGER' - lets one table serve both logins
    """
    CREATE TABLE IF NOT EXISTS teachers (
        teacher_id    INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id   TEXT NOT NULL UNIQUE,
        name          TEXT NOT NULL,
        department_id INTEGER NOT NULL,
        email         TEXT,
        password_hash TEXT NOT NULL,
        role          TEXT NOT NULL DEFAULT 'TEACHER',
        is_active     INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS subjects (
        subject_id    INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_name  TEXT NOT NULL,
        department_id INTEGER NOT NULL,
        FOREIGN KEY (department_id) REFERENCES departments(department_id),
        UNIQUE (subject_name, department_id)
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS events (
        event_id    INTEGER PRIMARY KEY AUTOINCREMENT,
        event_name  TEXT NOT NULL,
        event_date  TEXT NOT NULL,        -- YYYY-MM-DD
        start_time  TEXT NOT NULL,        -- HH:MM (24h)
        end_time    TEXT NOT NULL,        -- HH:MM (24h)
        venue       TEXT,
        description TEXT,
        manager_id  INTEGER NOT NULL,     -- teachers.teacher_id (role=EVENT_MANAGER)
        status      TEXT NOT NULL DEFAULT 'UPCOMING',
        is_locked   INTEGER NOT NULL DEFAULT 0,
        created_at  TEXT NOT NULL,
        FOREIGN KEY (manager_id) REFERENCES teachers(teacher_id)
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS participations (
        participation_id    INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id            INTEGER NOT NULL,
        student_id           INTEGER NOT NULL,
        registration_date    TEXT NOT NULL,
        registration_status  TEXT NOT NULL DEFAULT 'ACTIVE',
        FOREIGN KEY (event_id) REFERENCES events(event_id),
        FOREIGN KEY (student_id) REFERENCES students(student_id),
        UNIQUE (event_id, student_id)
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS timetable (
        timetable_id  INTEGER PRIMARY KEY AUTOINCREMENT,
        department_id INTEGER NOT NULL,
        semester_id   INTEGER NOT NULL,
        section_id    INTEGER NOT NULL,
        day_of_week   TEXT NOT NULL,      -- Monday..Sunday
        start_time    TEXT NOT NULL,
        end_time      TEXT NOT NULL,
        subject_id    INTEGER NOT NULL,
        teacher_id    INTEGER NOT NULL,
        version       INTEGER NOT NULL DEFAULT 1,
        is_active     INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY (department_id) REFERENCES departments(department_id),
        FOREIGN KEY (semester_id) REFERENCES semesters(semester_id),
        FOREIGN KEY (section_id) REFERENCES sections(section_id),
        FOREIGN KEY (subject_id) REFERENCES subjects(subject_id),
        FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id)
    );
    """,

    # student_ids: comma-separated list of student_id values covered by a
    # grouped notification -- lets the teacher drill into the full list
    # without needing a separate join table.
    """
    CREATE TABLE IF NOT EXISTS notifications (
        notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
        teacher_id  INTEGER NOT NULL,
        event_id    INTEGER NOT NULL,
        student_id  INTEGER,              -- NULL for grouped notifications
        student_ids TEXT,                  -- comma separated student_id list
        subject_id  INTEGER,
        message     TEXT NOT NULL,
        created_at  TEXT NOT NULL,
        status      TEXT NOT NULL DEFAULT 'NEW',
        FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id),
        FOREIGN KEY (event_id) REFERENCES events(event_id),
        FOREIGN KEY (student_id) REFERENCES students(student_id),
        FOREIGN KEY (subject_id) REFERENCES subjects(subject_id)
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS attendance (
        attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id   INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        status     TEXT NOT NULL,          -- PRESENT / ABSENT
        marked_by  TEXT NOT NULL,          -- descriptive: role + name
        marked_at  TEXT NOT NULL,
        FOREIGN KEY (event_id) REFERENCES events(event_id),
        FOREIGN KEY (student_id) REFERENCES students(student_id),
        UNIQUE (event_id, student_id)
    );
    """,

    # Simple audit trail for admin attendance corrections (security feature)
    """
    CREATE TABLE IF NOT EXISTS attendance_audit (
        audit_id      INTEGER PRIMARY KEY AUTOINCREMENT,
        attendance_id INTEGER NOT NULL,
        old_status    TEXT,
        new_status    TEXT,
        changed_by    TEXT NOT NULL,
        changed_at    TEXT NOT NULL,
        reason        TEXT,
        FOREIGN KEY (attendance_id) REFERENCES attendance(attendance_id)
    );
    """,
]
