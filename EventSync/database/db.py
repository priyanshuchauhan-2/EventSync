"""
database/db.py
---------------
Low level database connection helpers. Every other module talks to SQLite
through this module only -- this keeps DB logic out of the GUI and services,
and means there is exactly one place that knows the file path / pragmas.
"""

import sqlite3
from config import DB_PATH
from database.schema import SCHEMA_STATEMENTS


def get_connection():
    """
    Return a new sqlite3 connection with foreign key enforcement turned on
    and rows returned as sqlite3.Row (dict-like access by column name).
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    """
    Create every table if it does not already exist. Safe to call every
    time the application starts (CREATE TABLE IF NOT EXISTS).
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        for statement in SCHEMA_STATEMENTS:
            cur.execute(statement)
        conn.commit()
    finally:
        conn.close()


def run_query(query, params=(), fetch=None, commit=False):
    """
    Generic helper used by model modules.

    fetch: None -> no fetch, "one" -> fetchone(), "all" -> fetchall()
    commit: True -> commit the transaction and return lastrowid
    Always uses parameterized queries (never string concatenation) to avoid
    SQL injection.
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        result = None
        if fetch == "one":
            result = cur.fetchone()
        elif fetch == "all":
            result = cur.fetchall()
        if commit:
            conn.commit()
            result = cur.lastrowid
        return result
    finally:
        conn.close()
