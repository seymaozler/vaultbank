set -o errexit
set -o pipefail
set -o nounset

# Apply migrations, then start the application
alembic upgrade head

exec uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload