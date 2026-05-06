#!/bin/sh
# ============================================================
# FootScan — Docker Entrypoint
# ============================================================
set -e

echo "⏳ Waiting for PostgreSQL..."
python scripts/wait_for_db.py

echo "⏳ Waiting for Redis..."
python -c "
import redis, os, time
r = redis.Redis.from_url(os.environ['REDIS_BROKER_URL'])
for _ in range(30):
    try:
        r.ping()
        print('✅ Redis ready')
        break
    except:
        time.sleep(1)
"

echo "🔄 Running migrations..."
python manage.py migrate --noinput

echo "📁 Collecting static files..."
python manage.py collectstatic --noinput --clear

echo "🚀 Starting application..."
exec "$@"