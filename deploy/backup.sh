#!/usr/bin/env bash
# Dump the production database to BACKUP_DIR/tadrij-<UTC yyyymmddTHHMMSSZ>.dump (custom format,
# mode 0600) and keep the newest BACKUP_KEEP dumps. A partial file is removed on any failure.
#   BACKUP_DIR   target directory (default deploy/backups, gitignored)
#   BACKUP_KEEP  number of dumps to keep (default 14)
set -euo pipefail
# shellcheck source=deploy/_db.sh
. "$(dirname "${BASH_SOURCE[0]}")/_db.sh"

BACKUP_DIR="${BACKUP_DIR:-$DEPLOY_DIR/backups}"
BACKUP_KEEP="${BACKUP_KEEP:-14}"
[[ "$BACKUP_KEEP" =~ ^[1-9][0-9]*$ ]] || { echo "BACKUP_KEEP must be a positive integer" >&2; exit 2; }

umask 077
mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
db="$(live_db_name)"
require_plain_name "$db"
target="$BACKUP_DIR/tadrij-$(date -u +%Y%m%dT%H%M%SZ).dump"

# Any exit before the dump is verified (error inside a function, INT, TERM) removes the file.
finished=0
cleanup_partial() { [ "$finished" -eq 1 ] || rm -f "$target"; }
trap cleanup_partial EXIT
trap 'exit 1' INT TERM
dc exec -T "$DB_SERVICE" sh -c 'pg_dump -Fc -U "$POSTGRES_USER" -d "$1"' sh "$db" > "$target"
chmod 600 "$target"
is_custom_dump "$target" || { echo "Backup is not a readable dump" >&2; exit 1; }
finished=1

# Prune: empty files never count as a kept backup; names sort by timestamp, so everything before the newest BACKUP_KEEP goes.
mapfile -t dumps < <(find "$BACKUP_DIR" -maxdepth 1 -name 'tadrij-*.dump' -type f -size +0 | sort)
excess=$(( ${#dumps[@]} - BACKUP_KEEP ))
for ((i = 0; i < excess; i++)); do rm -f "${dumps[$i]}"; done

echo "backup written: $target"
