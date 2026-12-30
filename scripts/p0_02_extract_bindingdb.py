"""Phase 0, step 2: pull candidate-target rows out of the BindingDB TSV.

The full BindingDB_All TSV is 9.0 GB uncompressed and has 640 columns, of which
600 are repeated per-target-chain blocks. Rather than extract it to disk, this
script streams it out of the zip once and keeps only the rows whose target
chains include one of the candidate UniProt accessions, writing them to
data/interim/bindingdb_candidates.sqlite.

It also tallies, over the whole file, how affinity values are written, so that
the censored-value convention is established from the data rather than assumed:
BindingDB's combined TSV carries relations as a text prefix inside the numeric
column (e.g. ">1000"), whereas the newer split Bin file uses lower/upper bound
column pairs.
"""

from __future__ import annotations

import csv
import io
import re
import sqlite3
import sys
import time
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bxb import config, targets  # noqa: E402

csv.field_size_limit(10_000_000)

AFFINITY_COLS = ["Ki (nM)", "IC50 (nM)", "Kd (nM)", "EC50 (nM)"]

SCALAR_COLS = [
    "BindingDB Reactant_set_id",
    "Ligand SMILES",
    "Ligand InChI Key",
    "BindingDB MonomerID",
    "BindingDB Ligand Name",
    "Target Name",
    "Target Source Organism According to Curator or DataSource",
    "Curation/DataSource",
    "Article DOI",
    "PMID",
    "Patent Number",
    "Date of publication",
    "ChEMBL ID of Ligand",
    "Number of Protein Chains in Target (>1 implies a multichain complex)",
]

RELATION_RE = re.compile(r"^\s*(>=|<=|>|<|~)?\s*([0-9.eE+\-]+)\s*$")


def parse_affinity(raw: str) -> tuple[str | None, float | None, str]:
    """Return (relation, value, kind) for one BindingDB affinity cell."""
    s = (raw or "").strip()
    if not s:
        return None, None, "empty"
    m = RELATION_RE.match(s)
    if not m:
        return None, None, "unparsed"
    rel = m.group(1) or "="
    try:
        val = float(m.group(2))
    except ValueError:
        return None, None, "unparsed"
    return rel, val, "ok"


def main() -> None:
    src = config.BINDINGDB_ALL_TSV_ZIP
    if not src.exists():
        raise SystemExit(f"missing {src}")

    config.INTERIM.mkdir(parents=True, exist_ok=True)
    out = config.INTERIM / "bindingdb_candidates.sqlite"
    if out.exists():
        out.unlink()
    con = sqlite3.connect(out)
    con.execute("PRAGMA journal_mode=OFF")
    con.execute("PRAGMA synchronous=OFF")
    con.executescript(
        """
        CREATE TABLE bdb (
            reactant_set_id TEXT,
            uniprot         TEXT NOT NULL,
            chain_index     INTEGER,
            n_chains        TEXT,
            smiles          TEXT,
            inchikey        TEXT,
            monomer_id      TEXT,
            ligand_name     TEXT,
            target_name     TEXT,
            organism        TEXT,
            data_source     TEXT,
            article_doi     TEXT,
            pmid            INTEGER,
            patent_number   TEXT,
            pub_date        TEXT,
            chembl_ligand   TEXT,
            activity_type   TEXT NOT NULL,
            relation        TEXT,
            value_nm        REAL,
            raw_value       TEXT
        );
        """
    )

    wanted = set(targets.ACCESSIONS)
    z = zipfile.ZipFile(src)
    member = z.infolist()[0]
    print(f"streaming {member.filename} ({member.file_size / 1e9:.1f} GB "
          f"uncompressed)", flush=True)

    t0 = time.time()
    n_rows = 0
    n_kept = 0
    value_kinds: Counter[str] = Counter()
    relation_counts: Counter[str] = Counter()
    source_counts: Counter[str] = Counter()
    batch: list[tuple] = []

    with z.open(member) as fh:
        stream = io.TextIOWrapper(fh, encoding="utf-8", errors="replace",
                                  newline="")
        reader = csv.reader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
        header = next(reader)

        idx = {name: i for i, name in enumerate(header)}
        for needed in SCALAR_COLS + AFFINITY_COLS:
            if needed not in idx:
                raise SystemExit(
                    f"BindingDB column layout changed: {needed!r} not found"
                )

        # Per-chain accession columns, SwissProt and TrEMBL.
        chain_cols: list[tuple[int, int, str]] = []  # (col, chain_no, which)
        for name, i in idx.items():
            m = re.match(
                r"^UniProt \((SwissProt|TrEMBL)\) Primary ID of Target Chain (\d+)$",
                name,
            )
            if m:
                chain_cols.append((i, int(m.group(2)), m.group(1)))
        if not chain_cols:
            raise SystemExit("no per-chain UniProt primary ID columns found")
        print(f"  {len(header)} columns; {len(chain_cols)} chain accession "
              f"columns (max chain {max(c[1] for c in chain_cols)})", flush=True)

        aff_idx = [(t, idx[t]) for t in AFFINITY_COLS]
        scalar_idx = [idx[c] for c in SCALAR_COLS]
        ncol = len(header)

        for row in reader:
            n_rows += 1
            if n_rows % 500_000 == 0:
                print(f"  {n_rows:,} rows, {n_kept:,} kept "
                      f"({time.time() - t0:.0f}s)", flush=True)
            if len(row) < ncol:
                row = row + [""] * (ncol - len(row))

            # Tally value conventions across the whole file, not just the
            # candidate targets, so the convention is established from the data.
            for label, i in aff_idx:
                rel, _val, kind = parse_affinity(row[i])
                if kind != "empty":
                    value_kinds[kind] += 1
                    if rel:
                        relation_counts[rel] += 1

            hits = {}
            for i, chain_no, which in chain_cols:
                acc = row[i].strip()
                if acc and acc in wanted:
                    hits.setdefault(acc, (chain_no, which))
            if not hits:
                continue

            scalars = [row[i].strip() or None for i in scalar_idx]
            pmid_raw = scalars[SCALAR_COLS.index("PMID")]
            pmid = int(pmid_raw) if pmid_raw and pmid_raw.isdigit() else None
            src_label = scalars[SCALAR_COLS.index("Curation/DataSource")]

            for acc, (chain_no, _which) in hits.items():
                for label, i in aff_idx:
                    raw = row[i].strip()
                    if not raw:
                        continue
                    rel, val, kind = parse_affinity(raw)
                    if kind != "ok":
                        rel, val = None, None
                    batch.append((
                        scalars[0], acc, chain_no, scalars[13],
                        scalars[1], scalars[2], scalars[3], scalars[4],
                        scalars[5], scalars[6], src_label, scalars[8],
                        pmid, scalars[10], scalars[11], scalars[12],
                        label.split(" ")[0], rel, val, raw,
                    ))
                    n_kept += 1
                    source_counts[src_label or "(none)"] += 1

            if len(batch) >= 20_000:
                con.executemany(
                    "INSERT INTO bdb VALUES (" + ",".join("?" * 20) + ")", batch
                )
                batch.clear()

    if batch:
        con.executemany(
            "INSERT INTO bdb VALUES (" + ",".join("?" * 20) + ")", batch
        )
    con.commit()
    con.execute("CREATE INDEX idx_bdb_uniprot ON bdb(uniprot)")
    con.execute("CREATE INDEX idx_bdb_pmid ON bdb(pmid)")
    con.commit()

    print(f"\nscanned {n_rows:,} BindingDB rows in {time.time() - t0:.0f}s")
    print(f"kept {n_kept:,} candidate-target activity values")
    print("\nhow affinity cells parse, across the whole file:")
    for k, v in value_kinds.most_common():
        print(f"  {k:10s} {v:,}")
    print("\nrelation prefixes seen in affinity cells, whole file:")
    for k, v in relation_counts.most_common():
        print(f"  {k:4s} {v:,}")
    print("\nCuration/DataSource for kept rows:")
    for k, v in source_counts.most_common(15):
        print(f"  {v:>10,}  {k}")
    print(f"\nwrote {out}")
    con.close()


if __name__ == "__main__":
    main()
