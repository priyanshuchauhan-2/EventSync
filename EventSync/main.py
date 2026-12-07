"""
main.py
--------
EventSync - College Event Management & Participation Notification System
Entry point of the application.

Run with:
   

What happens on startup:
    1. The SQLite database file (eventsync.db) is created automatically if
       it does not already exist.
    2. All required tables are created (CREATE TABLE IF NOT EXISTS), so this
       is completely safe to run every single time.
    3. If the database is empty (first run), realistic demo data is seeded
       automatically so the six showcase scenarios can be demonstrated
       immediately - no manual setup required.
    4. The Login window is shown. Based on the role + credentials entered,
       the matching dashboard (Admin / Student / Teacher / Event Manager)
       is opened.
"""

import sys
import traceback


def main():
    try:
        from database.db import init_db
        from database.seed_data import seed_if_empty

        # Step 1 + 2: create eventsync.db and all tables if missing.
        init_db()

        # Step 3: populate demo data on first run only.
        newly_seeded = seed_if_empty()
        if newly_seeded:
            print("[EventSync] First run detected - demo data has been created.")
        else:
            print("[EventSync] Existing database found - using saved data.")

        # Step 4: launch the GUI, starting with the login screen.
        from gui.login_window import LoginWindow
        app = LoginWindow()
        app.mainloop()

    except ImportError as exc:
        print("=" * 70)
        print("EventSync failed to start because a required package is missing.")
        print(f"Details: {exc}")
        print("Please install dependencies first with:")
        print("    pip install -r requirements.txt")
        print("=" * 70)
        sys.exit(1)

    except Exception:
        print("=" * 70)
        print("EventSync encountered an unexpected error while starting up.")
        traceback.print_exc()
        print("=" * 70)
        sys.exit(1)  


if __name__ == "__main__":
    main()
