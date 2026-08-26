#!/bin/sh
set -e

echo "Waiting for database..."
python - <<'PY'
import os, time, sys
import sqlalchemy as sa

url = os.environ.get("DATABASE_URL", "")
if not url:
    print("DATABASE_URL is required", file=sys.stderr)
    sys.exit(1)

for attempt in range(60):
    try:
        engine = sa.create_engine(url)
        with engine.connect() as conn:
            conn.execute(sa.text("SELECT 1"))
        print("Database is ready")
        break
    except Exception as exc:
        print(f"DB not ready ({attempt+1}/60): {exc}")
        time.sleep(2)
else:
    print("Database did not become ready in time", file=sys.stderr)
    sys.exit(1)
PY

echo "Running migrations..."
alembic upgrade head

mkdir -p "${UPLOAD_DIR:-/data/uploads}"

echo "Starting application..."
exec "$@"
