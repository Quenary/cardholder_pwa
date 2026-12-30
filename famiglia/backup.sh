#!/bin/sh
# Copy of database and logos next to this script, 14 copies kept. Run it daily.
set -e
cd "$(dirname "$0")"
mkdir -p backups && chmod 700 backups
tmp=$(mktemp -d)
python3 -c "import sqlite3,sys; s=sqlite3.connect('data/cardholder_pwa.db'); d=sqlite3.connect(sys.argv[1]); s.backup(d)" "$tmp/cardholder_pwa.db"
[ -d data/logos ] && cp -r data/logos "$tmp/"
tar -czf "backups/carte-$(date +%F).tar.gz" -C "$tmp" .
rm -rf "$tmp"
ls -1t backups/carte-*.tar.gz | tail -n +15 | xargs -r rm -f
