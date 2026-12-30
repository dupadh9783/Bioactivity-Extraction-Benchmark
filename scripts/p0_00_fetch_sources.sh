#!/bin/bash
# Phase 0, step 0c: fetch the BindingDB distribution and the PMC inputs.
#
# ChEMBL is fetched separately by scripts/p0_00_fetch_chembl.sh (it is much
# larger and needs its own resume loop).
#
# A NOTE ON REPRODUCIBILITY, which applies to the PMC part only:
#
#   PMC's S3 inventory reports are retained upstream for 30 days. The snapshot
#   this project pinned (2026-12-30T01-00Z, see src/bxb/config.py) therefore
#   stopped being fetchable around 2027-01-29. This script does not hardcode
#   that snapshot's part keys; it reads whichever inventory is current from the
#   bucket's own manifest. A run today reproduces the method exactly and the PMC
#   counts approximately - the bucket grows, so expect slightly more articles
#   than the figures in results/phase0/.
#
#   ChEMBL 37 and BindingDB 202612 are versioned releases and do not have this
#   problem; those figures reproduce exactly.
#
# Safe to re-run: curl -C - resumes rather than restarting.

set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UA="bioactivity-benchmark/0.1 (academic research)"

filesize() { stat -f%z "$1" 2>/dev/null || stat -c%s "$1" 2>/dev/null || echo 0; }

fetch() { # fetch <url> <out> <attempts>
  local url="$1" out="$2" n="${3:-20}"
  for _ in $(seq 1 "$n"); do
    curl -sS -L -C - --speed-time 90 --speed-limit 10000 -A "$UA" -o "$out" "$url" && return 0
    sleep 5
  done
  echo "FAILED after $n attempts: $url" >&2
  return 1
}

# ---------------------------------------------------------------- BindingDB
BDB_DIR="$REPO/data/raw/bindingdb"
BDB_BASE="https://www.bindingdb.org/rwd/bind/downloads"
mkdir -p "$BDB_DIR"
echo "=== BindingDB 202612 ==="
for f in \
  BindingDB_All_202612_tsv.zip \
  BindingDB_All_Bin_202612_tsv.zip \
  BindingDB_All_NoBin_202612_tsv.zip \
  BindingDB_All_202612_tsv.md5
do
  fetch "$BDB_BASE/$f" "$BDB_DIR/$f" 40 || exit 1
  echo "  $f  $(filesize "$BDB_DIR/$f") bytes"
done

# --------------------------------------------------------------------- PMC
PMC_DIR="$REPO/data/raw/pmc"
mkdir -p "$PMC_DIR/inventory"
echo "=== PMC ==="

echo "  PMC-ids.csv.gz"
fetch "https://ftp.ncbi.nlm.nih.gov/pub/pmc/PMC-ids.csv.gz" "$PMC_DIR/PMC-ids.csv.gz" 50 || exit 1
echo "    $(filesize "$PMC_DIR/PMC-ids.csv.gz") bytes"

# Resolve the inventory snapshot from the bucket's own manifest rather than
# hardcoding part keys, which expire with the 30-day retention window. Snapshots
# live under dated prefixes; prefer the one pinned in config.py if it is still
# retained, otherwise take the newest available and say so.
S3="https://pmc-oa-opendata.s3.amazonaws.com"
INV_PREFIX="inventory-reports/pmc-oa-opendata/metadata"
PINNED="2026-12-30T01-00Z"

echo "  locating inventory snapshot"
fetch "$S3/?list-type=2&prefix=$INV_PREFIX/&delimiter=/&max-keys=100" \
      "$PMC_DIR/snapshots.xml" 10 || exit 1

SNAP=$(grep -oE "<Prefix>[^<]*</Prefix>" "$PMC_DIR/snapshots.xml" \
       | sed 's/<[^>]*>//g' \
       | sed "s|$INV_PREFIX/||; s|/$||" \
       | grep -E '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}-[0-9]{2}Z$' \
       | sort | tail -1)

if [ -z "$SNAP" ]; then
  echo "  no dated inventory snapshots found under $INV_PREFIX/" >&2
  exit 1
fi

if grep -q "$PINNED" "$PMC_DIR/snapshots.xml"; then
  SNAP="$PINNED"
  echo "    using the pinned snapshot $SNAP"
else
  echo "    pinned snapshot $PINNED is past its 30-day retention; using $SNAP"
  echo "    (PMC counts will differ slightly from results/phase0/ - see header)"
fi

fetch "$S3/$INV_PREFIX/$SNAP/manifest.json" "$PMC_DIR/manifest.json" 10 || exit 1

"$REPO/.venv/bin/python" - "$PMC_DIR/manifest.json" "$PMC_DIR/dl_list.txt" <<'PY'
import json, sys
manifest, out = sys.argv[1], sys.argv[2]
with open(manifest) as fh:
    keys = [f["key"] for f in json.load(fh)["files"]]
with open(out, "w") as fh:
    fh.write("\n".join(keys) + "\n")
print(f"    {len(keys)} inventory parts listed")
PY

while read -r key; do
  [ -n "$key" ] || continue
  out="$PMC_DIR/inventory/$(basename "$key")"
  fetch "$S3/$key" "$out" 10 || exit 1
  echo "    $(basename "$key")  $(filesize "$out") bytes"
done < "$PMC_DIR/dl_list.txt"

echo "ALLDONE"
