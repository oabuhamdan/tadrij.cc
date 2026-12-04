# Shared helpers for backup.sh, restore.sh and backup-check.sh (sourced, not run).
# Everything runs inside the compose `db` container, whose local socket needs no password, so
# no credential is ever read, passed as an argument or printed. User and default database come
# from the container's own POSTGRES_USER and POSTGRES_DB.
#   MASAR_COMPOSE_FILE      compose file (default docker-compose.yml at the repo root)
#   MASAR_DB_SERVICE        compose service holding the database (default db; db-dev in development)
#   MASAR_COMPOSE_ENV_FILE  optional --env-file for interpolation
#   MASAR_DB_NAME           database to act on (default: the container's POSTGRES_DB)

DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_FILE="${MASAR_COMPOSE_FILE:-$DEPLOY_DIR/../docker-compose.yml}"
DB_SERVICE="${MASAR_DB_SERVICE:-db}"
COMPOSE_ENV_FILE="${MASAR_COMPOSE_ENV_FILE:-}"

# Run docker compose against the chosen file.
dc() {
  if [ -n "$COMPOSE_ENV_FILE" ]; then
    docker compose -f "$COMPOSE_FILE" --env-file "$COMPOSE_ENV_FILE" "$@"
  else
    docker compose -f "$COMPOSE_FILE" "$@"
  fi
}

# Print the database to act on: MASAR_DB_NAME or the container's POSTGRES_DB.
live_db_name() {
  if [ -n "${MASAR_DB_NAME:-}" ]; then
    printf '%s\n' "$MASAR_DB_NAME"
  else
    dc exec -T "$DB_SERVICE" sh -c 'printf "%s\n" "$POSTGRES_DB"'
  fi
}

# Fail unless $1 is a plain lower-case identifier (it is later quoted into SQL).
require_plain_name() {
  [[ "$1" =~ ^[a-z][a-z0-9_]{0,62}$ ]] || { echo "Refusing database name '$1': not a plain identifier" >&2; return 1; }
}

# Run one SQL statement ($1) against database $2 (default postgres), unaligned and tuples only.
sql() {
  dc exec -T "$DB_SERVICE" sh -c 'PGOPTIONS=--client-min-messages=warning psql -U "$POSTGRES_USER" -d "$2" -v ON_ERROR_STOP=1 -qtA -c "$1"' sh "$1" "${2:-postgres}"
}

# Print "table count content-md5" for every public table of database $1, exact, sorted. The md5
# covers every row's text form in sorted order, so a changed value differs, not only a count.
row_counts() {
  sql "SELECT table_name || ' ' || (xpath('/row/c/text()', x))[1]::text || ' ' || (xpath('/row/h/text()', x))[1]::text FROM (SELECT table_name, query_to_xml(format('SELECT count(*) AS c, md5(coalesce(string_agg(t::text, '''' ORDER BY t::text), '''')) AS h FROM %I.%I t', table_schema, table_name), false, true, '') AS x FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE') q ORDER BY 1" "$1"
}

# Print the alembic head recorded in database $1.
alembic_head() {
  sql "SELECT version_num FROM alembic_version" "$1"
}

# Succeed when stdin is a custom-format pg_dump archive (magic bytes, then pg_restore --list).
is_custom_dump() {
  local file="$1"
  [ -f "$file" ] && [ "$(head -c 5 "$file")" = "PGDMP" ] || return 1
  dc exec -T "$DB_SERVICE" pg_restore --list < "$file" > /dev/null 2>&1
}
