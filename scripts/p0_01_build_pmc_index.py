"""Phase 0, step 1: build a local SQLite index of PMC.

Two inputs, both pinned in src/bxb/config.py:

  1. PMC-ids.csv.gz  - the PMID / PMCID / DOI cross-reference from the PMC FTP
     service. Covers all of PMC, not only the open-access subsets, and carries
     journal title, year and an author-manuscript identifier.

  2. The S3 inventory report for the bucket s3://pmc-oa-opendata - one row per
     article *version* actually present in the bucket. This is the reachability
     test: a PMCID that is not in the inventory cannot be retrieved in bulk.

Output: data/interim/pmc_index.sqlite with tables `pmc_ids` and `pmc_bucket`.

This script replaces the legacy approach of intersecting against
oa_file_list.csv and of converting PMIDs through the NCBI ID Converter API.
Both were retired upstream in August 2026; see docs/sources.md.
"""

from __future__ import annotations

import csv
import gzip
import io
import re
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bxb import config  # noqa: E402

# metadata/PMC10000002.1.json -> (10000002, 1)
INVENTORY_KEY_RE = re.compile(r"^metadata/PMC(\d+)\.(\d+)\.json$")


def build_pmc_ids(con: sqlite3.Connection) -> int:
    con.executescript(
        """
        DROP TABLE IF EXISTS pmc_ids;
        CREATE TABLE pmc_ids (
            pmcid_num     INTEGER PRIMARY KEY,
            pmid          INTEGER,
            doi           TEXT,
            journal       TEXT,
            year          INTEGER,
            manuscript_id TEXT,
            release_date  TEXT
        );
        """
    )

    rows = []
    n = 0
    with gzip.open(config.PMC_IDS_PATH, "rt", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        expected = {
            "Journal Title", "ISSN", "eISSN", "Year", "Volume", "Issue",
            "Page", "DOI", "PMCID", "PMID", "Manuscript Id", "Release Date",
        }
        missing = expected - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(
                f"PMC-ids.csv column layout changed; missing {sorted(missing)}. "
                f"Found: {reader.fieldnames}"
            )

        for rec in reader:
            pmcid = (rec["PMCID"] or "").strip()
            if not pmcid.startswith("PMC"):
                continue
            try:
                pmcid_num = int(pmcid[3:])
            except ValueError:
                continue

            pmid_raw = (rec["PMID"] or "").strip()
            pmid = int(pmid_raw) if pmid_raw.isdigit() else None

            year_raw = (rec["Year"] or "").strip()
            year = int(year_raw) if year_raw.isdigit() else None

            rows.append((
                pmcid_num,
                pmid,
                (rec["DOI"] or "").strip() or None,
                (rec["Journal Title"] or "").strip() or None,
                year,
                (rec["Manuscript Id"] or "").strip() or None,
                (rec["Release Date"] or "").strip() or None,
            ))
            n += 1
            if len(rows) >= 100_000:
                con.executemany(
                    "INSERT OR REPLACE INTO pmc_ids VALUES (?,?,?,?,?,?,?)", rows
                )
                rows.clear()

    if rows:
        con.executemany(
            "INSERT OR REPLACE INTO pmc_ids VALUES (?,?,?,?,?,?,?)", rows
        )
    con.commit()
    con.execute("CREATE INDEX idx_pmc_ids_pmid ON pmc_ids(pmid)")
    con.commit()
    return n


def build_pmc_bucket(con: sqlite3.Connection) -> tuple[int, int]:
    con.executescript(
        """
        DROP TABLE IF EXISTS pmc_bucket;
        CREATE TABLE pmc_bucket (
            pmcid_num INTEGER NOT NULL,
            version   INTEGER NOT NULL,
            PRIMARY KEY (pmcid_num, version)
        ) WITHOUT ROWID;
        """
    )

    parts = sorted(config.PMC_INVENTORY_DIR.glob("*.csv.gz"))
    if not parts:
        raise SystemExit(f"no inventory parts found in {config.PMC_INVENTORY_DIR}")

    rows = []
    n_rows = 0
    n_skipped = 0
    for part in parts:
        with gzip.open(part, "rt", encoding="utf-8", newline="") as fh:
            for rec in csv.reader(fh):
                # fileSchema: Bucket, Key, LastModifiedDate, ETag
                if len(rec) < 2:
                    n_skipped += 1
                    continue
                m = INVENTORY_KEY_RE.match(rec[1])
                if not m:
                    # Non-metadata keys (README.txt, inventory-reports/...) and
                    # the per-article object copies are expected here.
                    n_skipped += 1
                    continue
                rows.append((int(m.group(1)), int(m.group(2))))
                n_rows += 1
                if len(rows) >= 200_000:
                    con.executemany(
                        "INSERT OR REPLACE INTO pmc_bucket VALUES (?,?)", rows
                    )
                    rows.clear()
        print(f"  parsed {part.name}: running total {n_rows:,} versions",
              flush=True)

    if rows:
        con.executemany("INSERT OR REPLACE INTO pmc_bucket VALUES (?,?)", rows)
    con.commit()

    # One row per PMCID, collapsing versions. Joining on this rather than on
    # (pmcid_num, version = 1) matters: 49,359 PMCIDs in the 2026-12-30
    # inventory have no version 1 and would otherwise be counted unreachable.
    con.executescript(
        """
        DROP TABLE IF EXISTS pmc_bucket_ids;
        CREATE TABLE pmc_bucket_ids AS
            SELECT pmcid_num,
                   COUNT(*)     AS n_versions,
                   MAX(version) AS max_version
            FROM pmc_bucket
            GROUP BY pmcid_num;
        CREATE UNIQUE INDEX idx_bucket_ids ON pmc_bucket_ids(pmcid_num);
        """
    )
    con.commit()
    return n_rows, n_skipped


def main() -> None:
    config.INTERIM.mkdir(parents=True, exist_ok=True)
    out = config.PMC_INDEX_DB
    if out.exists():
        out.unlink()

    con = sqlite3.connect(out)
    con.execute("PRAGMA journal_mode=OFF")
    con.execute("PRAGMA synchronous=OFF")

    t0 = time.time()
    print(f"[1/2] parsing {config.PMC_IDS_PATH.name} "
          f"(snapshot {config.PMC_IDS_SNAPSHOT_DATE})", flush=True)
    n_ids = build_pmc_ids(con)
    print(f"      {n_ids:,} PMC articles indexed "
          f"({time.time() - t0:.0f}s)", flush=True)

    t1 = time.time()
    print(f"[2/2] parsing S3 inventory {config.PMC_INVENTORY_VERSION}", flush=True)
    n_versions, n_skipped = build_pmc_bucket(con)
    print(f"      {n_versions:,} article versions in bucket, "
          f"{n_skipped:,} non-metadata keys skipped "
          f"({time.time() - t1:.0f}s)", flush=True)

    distinct = con.execute(
        "SELECT COUNT(DISTINCT pmcid_num) FROM pmc_bucket"
    ).fetchone()[0]
    both = con.execute(
        "SELECT COUNT(*) FROM pmc_bucket b JOIN pmc_ids i "
        "ON i.pmcid_num = b.pmcid_num"
    ).fetchone()[0]
    with_pmid = con.execute(
        "SELECT COUNT(DISTINCT b.pmcid_num) FROM pmc_bucket b JOIN pmc_ids i "
        "ON i.pmcid_num = b.pmcid_num WHERE i.pmid IS NOT NULL"
    ).fetchone()[0]
    manuscripts = con.execute(
        "SELECT COUNT(DISTINCT b.pmcid_num) FROM pmc_bucket b JOIN pmc_ids i "
        "ON i.pmcid_num = b.pmcid_num WHERE i.manuscript_id IS NOT NULL"
    ).fetchone()[0]

    print()
    print(f"  distinct PMCIDs in bucket            : {distinct:,}")
    print(f"  bucket versions matched in PMC-ids   : {both:,}")
    print(f"  distinct bucket PMCIDs with a PMID   : {with_pmid:,}")
    print(f"  distinct bucket PMCIDs w/ manuscript id: {manuscripts:,}")
    print(f"\nwrote {out} ({out.stat().st_size / 1e6:.0f} MB)")

    con.close()


if __name__ == "__main__":
    main()
