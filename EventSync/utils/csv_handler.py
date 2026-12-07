"""
utils/csv_handler.py
----------------------
Thin wrapper helpers around pandas for reading/writing CSV files, used by
GUI file-picker workflows (timetable and participant bulk import, and
report export).
"""

import pandas as pd


def read_csv_as_records(filepath):
    """Return list[dict] of the CSV rows (all values as strings)."""
    df = pd.read_csv(filepath, dtype=str)
    return df.to_dict(orient="records")


def write_records_to_csv(records, filepath):
    if not records:
        return False
    df = pd.DataFrame(records)
    df.to_csv(filepath, index=False)
    return True
