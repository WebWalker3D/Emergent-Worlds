#!/usr/bin/env bash
# Capture a consistent snapshot of the remote database, including committed WAL rows.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p backups
latest="${EW_BACKUP_TARGET:-}"
if [[ -n "$latest" && ! "$latest" =~ ^backups/[[:alnum:]][[:alnum:]_-]*-latest\.sqlite3$ ]]; then
    echo 'EW_BACKUP_TARGET must be a named latest snapshot in backups/' >&2
    exit 2
fi
target="${latest:-backups/$(date -u +%Y%m%dT%H%M%SZ).sqlite3}"
tmp="$(mktemp backups/snapshot.XXXXXXXX)"
trap 'rm -f -- "$tmp"' EXIT
ssh -T -p "${EW_SSH_PORT:-22}" -o BatchMode=yes -o StrictHostKeyChecking=yes "${EW_SSH_HOST:?Set EW_SSH_HOST to the SSH destination}" \
  'cd /workspace/alder && python3 -' > "$tmp" <<'PY'
import archive, shutil, sqlite3, sys, tempfile
from contextlib import closing
with tempfile.TemporaryDirectory(dir='.') as folder:
    file=folder+'/snapshot.db'
    with closing(archive.connect(True)) as remote, closing(sqlite3.connect(file)) as dest:
        remote.backup(dest)
        dest.execute('PRAGMA journal_mode=DELETE')
    with open(file,'rb') as stream:
        shutil.copyfileobj(stream,sys.stdout.buffer)
PY
python3 - "$tmp" <<'PY'
import sqlite3,sys
db=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True)
if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
    raise SystemExit('Invalid snapshot')
tick=db.execute('SELECT MAX(tick) FROM worlds').fetchone()[0]
if tick is None:
    raise SystemExit('Snapshot has no settled world')
print('Snapshot through turn',tick)
PY
if [[ -n "$latest" ]]; then
    mv -fT -- "$tmp" "$target"
else
    mv -n -- "$tmp" "$target"
fi
echo "$target"
