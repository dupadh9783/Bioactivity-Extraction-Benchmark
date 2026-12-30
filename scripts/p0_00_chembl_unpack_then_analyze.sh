#!/bin/bash
# Waits for the ChEMBL download to verify, unpacks it, then runs the overlap
# analysis. Safe to run while data/raw/chembl/fetch.sh is still downloading.
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO/data/raw/chembl"

echo "waiting for download to complete..."
while pgrep -f "fetch.sh" > /dev/null 2>&1; do sleep 20; done

if ! grep -q "CHECKSUM OK" fetch.log; then
  echo "FAILED: checksum not verified. fetch.log tail:"; tail -5 fetch.log; exit 1
fi
echo "checksum verified, unpacking $(du -h chembl_37_sqlite.tar.gz | cut -f1)"
mkdir -p chembl_37
tar -xzf chembl_37_sqlite.tar.gz -C chembl_37 --strip-components=0 || exit 1
echo "unpacked:"; find chembl_37 -name '*.db' -exec ls -la {} \;

cd "$REPO"
echo "running p0_03_chembl_overlap.py"
.venv/bin/python scripts/p0_03_chembl_overlap.py
echo CHAIN_DONE
