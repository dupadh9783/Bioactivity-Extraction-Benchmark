#!/bin/bash
# Phase 0, step 0: resumable fetch of the ChEMBL 37 SQLite dump.
#
# The download is ~5.8 GB and the EBI FTP endpoint drops connections regularly,
# so this retries with byte-range resume rather than restarting. It verifies the
# SHA256 pinned in src/bxb/config.py (CHEMBL_SQLITE_SHA256) and reports whether
# it matched; it does not unpack. Run scripts/p0_00_chembl_unpack_then_analyze.sh
# for that.
#
# Safe to re-run: an already-complete file is left alone by curl -C -.

set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST_DIR="$REPO_ROOT/data/raw/chembl"
OUT="$DEST_DIR/chembl_37_sqlite.tar.gz"

URL="https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/latest/chembl_37_sqlite.tar.gz"
EXPECT="33c203740555f96067710cdfc1c3c55d890660e5908ec5cbf5817492c290d281"

mkdir -p "$DEST_DIR"

# stat's size flag differs between BSD/macOS (-f%z) and GNU/Linux (-c%s).
filesize() { stat -f%z "$1" 2>/dev/null || stat -c%s "$1" 2>/dev/null || echo 0; }

for i in $(seq 1 200); do
  echo "[attempt $i] size now: $(filesize "$OUT")"
  curl -sS -L -C - --speed-time 60 --speed-limit 10000 -o "$OUT" "$URL" && break
  sleep 5
done

echo "final size: $(filesize "$OUT")"

if command -v shasum >/dev/null 2>&1; then
  GOT=$(shasum -a 256 "$OUT" | cut -d' ' -f1)
else
  GOT=$(sha256sum "$OUT" | cut -d' ' -f1)
fi
echo "sha256: $GOT"

if [ "$GOT" = "$EXPECT" ]; then
  echo "CHECKSUM OK"
else
  echo "CHECKSUM MISMATCH (expected $EXPECT)"
  exit 1
fi
