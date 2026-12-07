"""
utils/validators.py
--------------------
Small, dependency-free validation helpers shared across services and GUI.
Keeping them here (instead of copy-pasted in every window) means a single
source of truth for "what counts as a valid date/time".
"""

import re
from datetime import datetime

DATE_FMT = "%Y-%m-%d"
TIME_FMT = "%H:%M"

DAYS_OF_WEEK = [
    "Monday", "Tuesday", "Wednesday", "Thursday",
    "Friday", "Saturday", "Sunday",
]

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_date(value: str) -> bool:
    try:
        datetime.strptime(value.strip(), DATE_FMT)
        return True
    except (ValueError, AttributeError):
        return False


def is_valid_time(value: str) -> bool:
    try:
        datetime.strptime(value.strip(), TIME_FMT)
        return True
    except (ValueError, AttributeError):
        return False


def is_valid_email(value: str) -> bool:
    if not value:
        return True  # email optional in some forms
    return bool(EMAIL_RE.match(value.strip()))


def time_to_minutes(value: str) -> int:
    """Convert 'HH:MM' into minutes-from-midnight for easy comparison."""
    dt = datetime.strptime(value.strip(), TIME_FMT)
    return dt.hour * 60 + dt.minute


def is_start_before_end(start: str, end: str) -> bool:
    if not (is_valid_time(start) and is_valid_time(end)):
        return False
    return time_to_minutes(start) < time_to_minutes(end)


def ranges_overlap(start1: str, end1: str, start2: str, end2: str) -> bool:
    """
    Standard interval overlap check: two half-open intervals [s1,e1) and
    [s2,e2) overlap if s1 < e2 and s2 < e1.
    """
    s1, e1 = time_to_minutes(start1), time_to_minutes(end1)
    s2, e2 = time_to_minutes(start2), time_to_minutes(end2)
    return s1 < e2 and s2 < e1


def day_name_from_date(date_str: str) -> str:
    dt = datetime.strptime(date_str.strip(), DATE_FMT)
    return DAYS_OF_WEEK[dt.weekday()]


def non_empty(value) -> bool:
    return value is not None and str(value).strip() != ""
