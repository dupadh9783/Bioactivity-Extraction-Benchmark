#!/bin/bash
# Phase 0, step 0b: unpack the ChEMBL 37 SQLite dump fetched by
# scripts/p0_00_fetch_chembl.sh.
#
# The tarball unpacks to chembl_37_sqlite/chembl_37.db inside the directory it
# is extracted into, which is why src/bxb/config.py expects
# data/raw/chembl/chembl_37/chembl_37/chembl_37_sqlite/chembl_37.db.
#
# Safe to re-run.

set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CHEMBL_DIR="$REPO/data/raw/chembl"
TARBALL="$CHEMBL_DIR/chembl_37_sqlite.tar.gz"

if [ ! -f "$TARBALL" ]; then
  echo "missing $TARBALL — run scripts/p0_00_fetch_chembl.sh first" >&2
  exit 1
fi

cd "$CHEMBL_DIR"
mkdir -p chembl_37
echo "unpacking $(du -h chembl_37_sqlite.tar.gz | cut -f1)..."
tar -xzf chembl_37_sqlite.tar.gz -C chembl_37

echo "unpacked:"
find chembl_37 -name '*.db' -exec ls -la {} \;
