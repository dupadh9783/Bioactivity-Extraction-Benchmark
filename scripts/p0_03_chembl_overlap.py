"""Phase 0, step 3: ChEMBL overlap figures for every candidate target.

For each candidate target this reports, per document stratum:

  documents total / with a PMID / reachable in that stratum,
  distinct compounds, total activity records,
  exact IC50 records (standard_type='IC50' AND standard_relation='='),
  and the distribution of standard_type.

Strata are assigned from the PMC index built in step 1 plus ChEMBL's own
doc_type:

  oa_journal   PMCID present in the pmc-oa-opendata bucket, no author-manuscript
               identifier in PMC-ids.csv
  author_ms    PMCID present in the bucket, author-manuscript identifier present
  patent       ChEMBL doc_type = 'PATENT'
  unreachable  has a PMID but no PMCID, or a PMCID absent from the bucket
  no_pmid      no PubMed identifier at all

Targets are resolved from UniProt accession; the resolved ChEMBL target IDs and
pref_names are printed so the mapping can be checked by eye.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bxb import config, targets  # noqa: E402

STRATUM_SQL = """
CASE
  WHEN d.doc_type = 'PATENT' THEN 'patent'
  WHEN p.pmcid_num IS NULL THEN
       (CASE WHEN d.pubmed_id IS NULL THEN 'no_pmid' ELSE 'unreachable' END)
  WHEN b.pmcid_num IS NULL THEN 'unreachable'
  WHEN p.manuscript_id IS NOT NULL THEN 'author_ms'
  ELSE 'oa_journal'
END
"""


def resolve_targets(con: sqlite3.Connection) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for t in targets.TARGETS:
        rows = con.execute(
            """
            SELECT td.tid, td.chembl_id, td.pref_name, td.target_type,
                   td.organism
            FROM target_dictionary td
            JOIN target_components tc ON tc.tid = td.tid
            JOIN component_sequences cs ON cs.component_id = tc.component_id
            WHERE cs.accession = ?
            ORDER BY td.target_type, td.chembl_id
            """,
            (t.uniprot,),
        ).fetchall()
        out[t.key] = [
            {"tid": r[0], "chembl_id": r[1], "pref_name": r[2],
             "target_type": r[3], "organism": r[4]}
            for r in rows
        ]
    return out


def per_target(con: sqlite3.Connection, tids: list[int],
               hi_conf_only: bool) -> dict:
    """Aggregate ChEMBL activity for a set of tids, broken down by stratum."""
    placeholders = ",".join("?" * len(tids))
    conf = "AND a.confidence_score >= 8" if hi_conf_only else ""

    base = f"""
        FROM activities act
        JOIN assays a   ON a.assay_id = act.assay_id
        JOIN docs d     ON d.doc_id = act.doc_id
        LEFT JOIN pmc.pmc_ids p    ON p.pmid = d.pubmed_id
        LEFT JOIN pmc.pmc_bucket_ids b ON b.pmcid_num = p.pmcid_num
        WHERE a.tid IN ({placeholders}) {conf}
    """

    strata = {}
    rows = con.execute(
        f"""
        SELECT {STRATUM_SQL} AS stratum,
               COUNT(DISTINCT d.doc_id),
               COUNT(DISTINCT CASE WHEN d.pubmed_id IS NOT NULL
                                   THEN d.doc_id END),
               COUNT(DISTINCT act.molregno),
               COUNT(*),
               COUNT(DISTINCT CASE WHEN act.standard_type = 'IC50'
                                    AND act.standard_relation = '='
                                    AND act.standard_value IS NOT NULL
                                   THEN act.activity_id END),
               COUNT(DISTINCT CASE WHEN act.standard_type = 'IC50'
                                   THEN act.activity_id END),
               COUNT(DISTINCT CASE WHEN act.standard_type = 'IC50'
                                    AND act.standard_relation = '='
                                    AND act.standard_value IS NOT NULL
                                   THEN d.doc_id END)
        {base}
        GROUP BY stratum
        """,
        tids,
    ).fetchall()
    for r in rows:
        strata[r[0]] = {
            "documents": r[1], "documents_with_pmid": r[2],
            "compounds": r[3], "activities": r[4],
            "ic50_exact": r[5], "ic50_any_relation": r[6],
            "documents_ic50_exact": r[7],
        }

    st_rows = con.execute(
        f"""
        SELECT {STRATUM_SQL} AS stratum, act.standard_type, COUNT(*)
        {base}
        GROUP BY stratum, act.standard_type
        ORDER BY COUNT(*) DESC
        """,
        tids,
    ).fetchall()
    types: dict[str, dict[str, int]] = {}
    for stratum, stype, n in st_rows:
        types.setdefault(stratum, {})[stype or "(null)"] = n

    # Assay-homogeneity probe: how concentrated are the exact IC50 records in a
    # single assay description, and how do biochemical and cell-based split?
    assay_rows = con.execute(
        f"""
        SELECT a.assay_type, COUNT(*)
        {base} AND act.standard_type = 'IC50' AND act.standard_relation = '='
        GROUP BY a.assay_type ORDER BY COUNT(*) DESC
        """,
        tids,
    ).fetchall()

    return {"strata": strata, "standard_types": types,
            "assay_types": dict(assay_rows)}


def main() -> None:
    if not config.CHEMBL_SQLITE_PATH.exists():
        raise SystemExit(f"missing {config.CHEMBL_SQLITE_PATH}")
    if not config.PMC_INDEX_DB.exists():
        raise SystemExit("run p0_01_build_pmc_index.py first")

    con = sqlite3.connect(f"file:{config.CHEMBL_SQLITE_PATH}?mode=ro", uri=True)
    con.execute("ATTACH DATABASE ? AS pmc", (str(config.PMC_INDEX_DB),))

    resolved = resolve_targets(con)

    print(f"ChEMBL {config.CHEMBL_RELEASE} "
          f"(prepared {config.CHEMBL_PREPARED_DATE})")
    print(f"PMC snapshot {config.PMC_SNAPSHOT_DATE}, "
          f"inventory {config.PMC_INVENTORY_VERSION}\n")

    print("=" * 78)
    print("TARGET RESOLUTION (UniProt accession -> ChEMBL targets)")
    print("=" * 78)
    for t in targets.TARGETS:
        print(f"\n{t.gene} ({t.uniprot}) — {t.label} [{t.role}]")
        if not resolved[t.key]:
            print("  NO CHEMBL TARGET FOUND")
        for r in resolved[t.key]:
            print(f"  {r['chembl_id']:<14} {r['target_type']:<22} "
                  f"{(r['organism'] or '-'):<22} {r['pref_name']}")

    report: dict = {
        "chembl_release": config.CHEMBL_RELEASE,
        "pmc_snapshot": config.PMC_SNAPSHOT_DATE,
        "pmc_inventory": config.PMC_INVENTORY_VERSION,
        "targets": {},
    }

    for t in targets.TARGETS:
        # Human single protein only for the headline figures; everything else is
        # reported so the restriction is visible rather than silent.
        single = [r for r in resolved[t.key]
                  if r["target_type"] == "SINGLE PROTEIN"
                  and r["organism"] == "Homo sapiens"]
        tids = [r["tid"] for r in single]
        entry: dict = {
            "uniprot": t.uniprot, "gene": t.gene, "role": t.role,
            "note": t.note,
            "chembl_targets_all": resolved[t.key],
            "chembl_targets_used": single,
        }
        if tids:
            entry["all_assays"] = per_target(con, tids, hi_conf_only=False)
            entry["conf_ge_8"] = per_target(con, tids, hi_conf_only=True)
        report["targets"][t.key] = entry
        print(f"\ndone: {t.gene}", flush=True)

    out = config.RESULTS / "phase0" / "chembl_overlap.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2))
    print(f"\nwrote {out}")
    con.close()


if __name__ == "__main__":
    main()
