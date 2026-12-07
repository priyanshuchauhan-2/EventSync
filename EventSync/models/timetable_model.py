"""
models/timetable_model.py
---------------------------
Database access for the `timetable` table. Handles versioning: uploading a
new timetable for the same (department, semester, section) combination does
NOT delete the old rows, it simply deactivates them (is_active = 0) and
inserts the new rows as the latest, active version.
"""

from database.db import run_query, get_connection


def get_max_version(department_id, semester_id, section_id):
    row = run_query(
        """
        SELECT MAX(version) AS v FROM timetable
        WHERE department_id = ? AND semester_id = ? AND section_id = ?
        """,
        (department_id, semester_id, section_id), fetch="one",
    )
    return row["v"] if row and row["v"] else 0


def deactivate_all(department_id, semester_id, section_id):
    run_query(
        """
        UPDATE timetable SET is_active = 0
        WHERE department_id = ? AND semester_id = ? AND section_id = ?
        """,
        (department_id, semester_id, section_id), commit=True,
    )


def add_entry(department_id, semester_id, section_id, day_of_week, start_time,
              end_time, subject_id, teacher_id, version, is_active=1):
    return run_query(
        """
        INSERT INTO timetable
            (department_id, semester_id, section_id, day_of_week, start_time,
             end_time, subject_id, teacher_id, version, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (department_id, semester_id, section_id, day_of_week, start_time,
         end_time, subject_id, teacher_id, version, is_active),
        commit=True,
    )


def insert_many(rows):
    """
    Bulk insert helper used by the Excel/CSV import. `rows` is a list of
    tuples matching add_entry's positional order (excluding version handling,
    which the service layer resolves per unique section before calling this).
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.executemany(
            """
            INSERT INTO timetable
                (department_id, semester_id, section_id, day_of_week, start_time,
                 end_time, subject_id, teacher_id, version, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()
    finally:
        conn.close()


def get_active_timetable(department_id, semester_id, section_id, day_of_week=None):
    query = """
        SELECT tt.*, sub.subject_name, t.name AS teacher_name, t.employee_id
        FROM timetable tt
        JOIN subjects sub ON tt.subject_id = sub.subject_id
        JOIN teachers t ON tt.teacher_id = t.teacher_id
        WHERE tt.department_id = ? AND tt.semester_id = ? AND tt.section_id = ?
          AND tt.is_active = 1
    """
    params = [department_id, semester_id, section_id]
    if day_of_week:
        query += " AND tt.day_of_week = ?"
        params.append(day_of_week)
    query += " ORDER BY tt.start_time"
    return run_query(query, tuple(params), fetch="all")


def get_all_versions(department_id, semester_id, section_id):
    return run_query(
        """
        SELECT tt.*, sub.subject_name, t.name AS teacher_name
        FROM timetable tt
        JOIN subjects sub ON tt.subject_id = sub.subject_id
        JOIN teachers t ON tt.teacher_id = t.teacher_id
        WHERE tt.department_id = ? AND tt.semester_id = ? AND tt.section_id = ?
        ORDER BY tt.version DESC, tt.day_of_week, tt.start_time
        """,
        (department_id, semester_id, section_id), fetch="all",
    )


def delete_entry(timetable_id):
    run_query("DELETE FROM timetable WHERE timetable_id = ?", (timetable_id,), commit=True)


def update_entry(timetable_id, day_of_week, start_time, end_time, subject_id, teacher_id):
    run_query(
        """
        UPDATE timetable
        SET day_of_week = ?, start_time = ?, end_time = ?, subject_id = ?, teacher_id = ?
        WHERE timetable_id = ?
        """,
        (day_of_week, start_time, end_time, subject_id, teacher_id, timetable_id),
        commit=True,
    )
