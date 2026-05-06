"""
FootScan — Wait for PostgreSQL to be ready.
Called from entrypoint.sh before migrate.
"""
import os
import time
import sys


def wait_for_db(max_retries=30, delay=2):
    import django
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
    django.setup()

    from django.db import connections
    from django.db.utils import OperationalError

    db_conn = connections["default"]
    for attempt in range(1, max_retries + 1):
        try:
            db_conn.ensure_connection()
            print(f"✅ PostgreSQL ready (attempt {attempt})")
            return True
        except OperationalError:
            print(f"⏳ PostgreSQL not ready — retrying ({attempt}/{max_retries})...")
            time.sleep(delay)

    print("❌ PostgreSQL failed to become ready")
    sys.exit(1)


if __name__ == "__main__":
    wait_for_db()