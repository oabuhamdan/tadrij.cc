#!/usr/bin/env bash
# Round-trip proof for one slot: dump masar_test_<SLOT> (already migrated and seeded by
# `make backup-check`), restore it into a scratch database, compare row counts and a content checksum of every table
# and the alembic head, drop the scratch database and the dump. Needs MASAR_DB_NAME=masar_test_<n>
# and talks to the dev Postgres container only; any other database name is refused.
set -euo pipefail
# shellcheck source=deploy/_db.sh
. "$(dirname "${BASH_SOURCE[0]}")/_db.sh"

source_db="${MASAR_DB_NAME:-}"
[[ "$source_db" =~ ^masar_test_[0-4]$ ]] || { echo "backup-check refuses database '$source_db': only masar_test_<slot>" >&2; exit 1; }
scratch="${source_db}_restore"
work="$(mktemp -d)"

cleanup() {
  sql "DROP DATABASE IF EXISTS \"$scratch\" WITH (FORCE)" > /dev/null 2>&1 || true
  rm -rf "$work"
}
trap cleanup EXIT

sql "DROP DATABASE IF EXISTS \"$scratch\" WITH (FORCE)" > /dev/null
BACKUP_DIR="$work" BACKUP_KEEP=1 "$DEPLOY_DIR/backup.sh" > /dev/null
dump="$(find "$work" -name 'masar-*.dump' -type f)"
"$DEPLOY_DIR/restore.sh" "$dump" --into "$scratch" > /dev/null

before="$(row_counts "$source_db")"
after="$(row_counts "$scratch")"
[ -n "$before" ] || { echo "backup-check: no tables found in $source_db" >&2; exit 1; }
if [ "$before" != "$after" ]; then
  echo "backup-check FAILED: row counts or contents differ" >&2
  diff <(echo "$before") <(echo "$after") >&2 || true
  exit 1
fi
[ "$(alembic_head "$source_db")" = "$(alembic_head "$scratch")" ] \
  || { echo "backup-check FAILED: alembic head differs" >&2; exit 1; }
echo "backup-check OK: $(echo "$before" | wc -l) tables, alembic head $(alembic_head "$scratch")"
