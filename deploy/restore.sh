#!/usr/bin/env bash
# Restore a backup.sh dump.
#   restore.sh <dump> [--into <dbname>]   into a new scratch database (default tadrij_restore_<ts>)
#   restore.sh <dump> --over-live --yes   over the live database: safety backup, stops `api`, restores, restarts it
set -euo pipefail
# shellcheck source=deploy/_db.sh
. "$(dirname "${BASH_SOURCE[0]}")/_db.sh"

usage() { echo "usage: restore.sh <dump> [--into <dbname> | --over-live --yes]" >&2; exit 2; }

dump="" into="" over_live=0 yes=0
while [ $# -gt 0 ]; do
  case "$1" in
    --into) [ $# -ge 2 ] || usage; into="$2"; shift 2;;
    --over-live) over_live=1; shift;;
    --yes) yes=1; shift;;
    -*) usage;;
    *) [ -z "$dump" ] || usage; dump="$1"; shift;;
  esac
done
[ -n "$dump" ] || usage
[ "$over_live" -eq 0 ] || [ -z "$into" ] || usage
if [ "$over_live" -eq 1 ] && [ "$yes" -ne 1 ]; then
  echo "Restoring over the live database replaces its data: pass --over-live --yes to confirm" >&2
  exit 2
fi
is_custom_dump "$dump" || { echo "'$dump' is not a custom-format pg_dump file (made by backup.sh)" >&2; exit 1; }

restore_into() { # $1 database; extra pg_restore flags follow
  local db="$1"; shift
  dc exec -T "$DB_SERVICE" sh -c 'db=$1; shift; pg_restore -U "$POSTGRES_USER" -d "$db" --no-owner --exit-on-error "$@"' sh "$db" "$@" < "$dump"
}

if [ "$over_live" -eq 1 ]; then
  db="$(live_db_name)"
  require_plain_name "$db"
  # Work from a private copy: the safety backup's prune may delete the very dump being restored.
  work_copy="$(mktemp)"
  cp -- "$dump" "$work_copy"
  original_dump="$dump"
  dump="$work_copy"
  trap 'rm -f "$work_copy"' EXIT
  # Safety backup first: if it fails nothing is stopped or changed.
  echo "taking a safety backup of $db before restoring over it"
  "$(dirname "${BASH_SOURCE[0]}")/backup.sh" || { echo "Safety backup failed; live database left untouched" >&2; exit 1; }
  [ -e "$original_dump" ] || echo "note: the safety backup's rotation removed $original_dump; restoring from the private copy" >&2
  dc stop api
  trap 'dc start api; rm -f "$work_copy"' EXIT
  restore_into "$db" --clean --if-exists --single-transaction
  echo "restored over live database $db; api restarts now"
else
  db="${into:-tadrij_restore_$(date -u +%Y%m%dT%H%M%SZ | tr 'A-Z' 'a-z')}"
  require_plain_name "$db"
  sql "CREATE DATABASE \"$db\"" > /dev/null
  restore_into "$db" || { sql "DROP DATABASE IF EXISTS \"$db\" WITH (FORCE)" > /dev/null; exit 1; }
  echo "restored into new database $db"
fi
