"""
utils/excel_handler.py
-------------------------
Thin wrapper helpers around pandas + openpyxl for reading/writing Excel
(.xlsx) files, used by GUI file-picker workflows.
"""

import pandas as pd


def read_excel_as_records(filepath):
    """Return list[dict] of the first sheet's rows (all values as strings)."""
    df = pd.read_excel(filepath, dtype=str, engine="openpyxl")
    return df.to_dict(orient="records")


def write_records_to_excel(records, filepath):
    if not records:
        return False
    df = pd.DataFrame(records)
    df.to_excel(filepath, index=False, engine="openpyxl")
    return True
