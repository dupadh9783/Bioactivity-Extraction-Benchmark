"""Phase 0, step 4: BindingDB overlap figures for every candidate target.

Mirrors p0_03 for the second candidate reference standard. Two things are
reported that have no ChEMBL analogue and that matter for the Phase 0 decision:

  1. The Curation/DataSource breakdown. BindingDB aggregates: a large share of
     its rows for any given target are imported from ChEMBL and are therefore
     not independent evidence. Only rows curated by BindingDB staff, or drawn
     from patents, add anything ChEMBL does not already have.

  2. The patent share, since patents are a candidate stratum with no access
     constraint at all.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bxb import config, targets  # noqa: E402

# BindingDB document strata. A row is a patent row if it carries a patent
# number and no PMID; otherwise it is a literature row and is placed by the
# PMC index exactly as in p0_03.
STRATUM_SQL = """
CASE
  WHEN r.pmid IS NULL AND r.patent_number IS NOT NULL THEN 'patent'
  WHEN r.pmid IS NULL THEN 'no_pmid'
  WHEN p.pmcid_num IS NULL THEN 'unreachable'
  WHEN b.pmcid_num IS NULL THEN 'unreachable'
  WHEN p.manuscript_id IS NOT NULL THEN 'author_ms'
  ELSE 'oa_journal'
END
"""

# Rows whose Curation/DataSource is ChEMBL are not independent of candidate A.
INDEPENDENT = "r.data_source NOT LIKE 'ChEMBL%'"


def aggregate(con: sqlite3.Connection, uniprot: str,
              independent_only: bool) -> dict:
    where = "WHERE r.uniprot = ?"
    if independent_only:
        where += f" AND {INDEPENDENT}"

    base = f"""
        FROM bdb r
        LEFT JOIN pmc.pmc_ids p    ON p.pmid = r.pmid
        LEFT JOIN pmc.pmc_bucket_ids b ON b.pmcid_num = p.pmcid_num
        {where}
    """

    strata = {}
    for row in con.execute(
        f"""
        SELECT {STRATUM_SQL} AS stratum,
               COUNT(DISTINCT COALESCE(r.pmid, r.patent_number)),
               COUNT(DISTINCT r.inchikey),
               COUNT(*),
               SUM(CASE WHEN r.activity_type = 'IC50' AND r.relation = '='
                        THEN 1 ELSE 0 END),
               SUM(CASE WHEN r.activity_type = 'IC50' THEN 1 ELSE 0 END)
        {base}
        GROUP BY stratum
        """,
        (uniprot,),
    ):
        strata[row[0]] = {
            "documents": row[1], "compounds": row[2], "activities": row[3],
            "ic50_exact": row[4] or 0, "ic50_any_relation": row[5] or 0,
        }

    types: dict[str, dict[str, int]] = {}
    for stratum, atype, n in con.execute(
        f"SELECT {STRATUM_SQL} AS stratum, r.activity_type, COUNT(*) {base} "
        f"GROUP BY stratum, r.activity_type ORDER BY COUNT(*) DESC",
        (uniprot,),
    ):
        types.setdefault(stratum, {})[atype] = n

    sources = dict(con.execute(
        f"SELECT r.data_source, COUNT(*) {base} GROUP BY r.data_source "
        f"ORDER BY COUNT(*) DESC",
        (uniprot,),
    ).fetchall())

    return {"strata": strata, "activity_types": types,
            "data_sources": sources}


def main() -> None:
    bdb = config.INTERIM / "bindingdb_candidates.sqlite"
    if not bdb.exists():
        raise SystemExit("run p0_02_extract_bindingdb.py first")
    if not config.PMC_INDEX_DB.exists():
        raise SystemExit("run p0_01_build_pmc_index.py first")

    con = sqlite3.connect(f"file:{bdb}?mode=ro", uri=True)
    con.execute("ATTACH DATABASE ? AS pmc", (str(config.PMC_INDEX_DB),))

    report = {
        "bindingdb_release": config.BINDINGDB_RELEASE,
        "pmc_snapshot": config.PMC_SNAPSHOT_DATE,
        "targets": {},
    }
    for t in targets.TARGETS:
        report["targets"][t.key] = {
            "uniprot": t.uniprot, "gene": t.gene, "role": t.role,
            "all_sources": aggregate(con, t.uniprot, independent_only=False),
            "excluding_chembl_imports": aggregate(con, t.uniprot,
                                                  independent_only=True),
        }
        print(f"done: {t.gene}", flush=True)

    out = config.RESULTS / "phase0" / "bindingdb_overlap.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2))
    print(f"\nwrote {out}")
    con.close()


if __name__ == "__main__":
    main()
