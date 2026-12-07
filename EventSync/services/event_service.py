"""
services/event_service.py
----------------------------
Business logic for events: creation, status calculation, listing.
"""

from datetime import datetime
from config import EVENT_UPCOMING, EVENT_ONGOING, EVENT_COMPLETED, EVENT_CANCELLED
from models import event_model
from services.validation_service import validate_event_fields


def create_event(event_name, event_date, start_time, end_time, venue, description, manager_id):
    errors = validate_event_fields(event_name, event_date, start_time, end_time, venue)
    if errors:
        return None, errors
    event_id = event_model.create(
        event_name, event_date, start_time, end_time, venue, description, manager_id
    )
    return event_id, []


def compute_status(event_row):
    """Return the correct status for an event based on the current date/time,
    unless it has been manually cancelled."""
    if event_row["status"] == EVENT_CANCELLED:
        return EVENT_CANCELLED

    now = datetime.now()
    try:
        event_date = datetime.strptime(event_row["event_date"], "%Y-%m-%d").date()
        start_dt = datetime.strptime(
            f"{event_row['event_date']} {event_row['start_time']}", "%Y-%m-%d %H:%M"
        )
        end_dt = datetime.strptime(
            f"{event_row['event_date']} {event_row['end_time']}", "%Y-%m-%d %H:%M"
        )
    except (ValueError, TypeError):
        return event_row["status"]

    if now < start_dt:
        return EVENT_UPCOMING
    elif start_dt <= now <= end_dt:
        return EVENT_ONGOING
    else:
        return EVENT_COMPLETED


def refresh_all_statuses():
    """Recompute and persist the status for every non-cancelled event.
    Called whenever a dashboard opens so statuses stay accurate."""
    events = event_model.get_all()
    for e in events:
        new_status = compute_status(e)
        if new_status != e["status"]:
            event_model.update_status(e["event_id"], new_status)


def list_events():
    refresh_all_statuses()
    return event_model.get_all()


def list_events_for_manager(manager_id):
    refresh_all_statuses()
    return event_model.get_by_manager(manager_id)


def get_event(event_id):
    return event_model.get_by_id(event_id)


def cancel_event(event_id):
    event_model.cancel(event_id)
