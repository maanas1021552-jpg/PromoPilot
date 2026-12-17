#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
bin=${PG_BIN:-/Library/PostgreSQL/19/bin}
base="$PWD/data/processed"
db="$base/pgdata"
socket="$base/socket"
umask 077
mkdir -p "$socket"
export PGHOST="$socket" PGDATABASE=promopilot PGUSER=promopilot PGPORT=5432
case "${1:-}" in
  start)
    if [ ! -f "$db/PG_VERSION" ]; then
      "$bin/initdb" -D "$db" -U "$PGUSER" --encoding=UTF8 --locale=C --auth-local=trust --auth-host=reject
    fi
    if ! "$bin/pg_ctl" -D "$db" status >/dev/null; then
      "$bin/pg_ctl" -D "$db" -l "$base/postgres.log" -o "-c listen_addresses='' -k '$socket'" -w start
    fi
    if [ "$("$bin/psql" -d postgres -AtXc "SELECT 1 FROM pg_database WHERE datname='promopilot'")" != 1 ]; then
      "$bin/createdb" promopilot
    fi ;;
  stop) "$bin/pg_ctl" -D "$db" -w stop ;;
  sql) shift; exec "$bin/psql" -X -v ON_ERROR_STOP=1 "$@" ;;
  *) echo "Usage: sh src/local_db.sh start|sql|stop"; exit 2 ;;
esac
