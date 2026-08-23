#!/bin/bash

set -o errexit
set -o pipefail
set -o nounset

# Wait until Postgres accepts connections
python << END
import sys
import time
import psycopg

max_tries = 30
wait_seconds = 1

for i in range(max_tries):
    try:
        psycopg.connect(
            dbname="${POSTGRES_DB}",
            user="${POSTGRES_USER}",
            password="${POSTGRES_PASSWORD}",
            host="${POSTGRES_HOST}",
            port="${POSTGRES_PORT}",
        )
        sys.exit(0)
    except psycopg.OperationalError:
        time.sleep(wait_seconds)

sys.exit(1)
END

>&2 echo "Postgres is ready — continuing"

exec "$@"