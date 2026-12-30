"""Phase 0, step 6: labeled records per document for the two control arms.

The power simulation in step 8 clusters by document, so it needs the empirical
distribution of record counts per document, not just the totals from step 3.
This writes, for ALK and EGFR:

  data/interim/recs_per_doc_<GENE>.json   {stratum: [records in doc 1, ...]}
  results/phase0/records_per_document.json  document and record counts under
                                            each record definition

The per-document lists use the planned definition of a labeled record:
standard_type = 'IC50', standard_relation = '=', non-null standard_value, human
SINGLE PROTEIN target, assay confidence >= 8. Only the retrievable strata are
included. For ALK the summary also reports the definitions in DECISIONS.md D0.17
that add its fusion proteins (ChEMBL target type CHIMERIC PROTEIN). Strata and target resolution are imported from step 3 so the two
cannot drift apart, and the totals are checked against step 3's output.

Lists are ordered by ChEMBL doc_id. The simulation samples them by position, so
the order is part of what makes a seeded run repeatable.
"""

from __future__ import annotations

import json
import sqlite3
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bxb import config  # noqa: E402
from p0_03_chembl_overlap import STRATUM_SQL, resolve_targets  # noqa: E402

ARMS = ("alk", "egfr")
STRATA = ("oa_journal", "author_ms", "patent")

EXACT_IC50 = "exact_ic50"
DEFINITIONS = {
    EXACT_IC50: ("act.standard_type = 'IC50' AND act.standard_relation = '=' "
                 "AND act.standard_value IS NOT NULL"),
    "ic50_ki_kd_ec50_any_relation": (
        "act.standard_type IN ('IC50', 'Ki', 'Kd', 'EC50') "
        "AND act.standard_value IS NOT NULL"),
    "any_activity": "1 = 1",
}
FUSION_DEFINITIONS = {
    "exact_ic50_with_fusions": DEFINITIONS[EXACT_IC50],
    "ic50_ki_kd_ec50_any_relation_with_fusions":
        DEFINITIONS["ic50_ki_kd_ec50_any_relation"],
    "any_type_with_value_with_fusions": "act.standard_value IS NOT NULL",
}


def records_per_doc(con: sqlite3.Connection, tids: list[int], where: str,
                    min_confidence: int) -> dict[str, list[int]]:
    placeholders = ",".join("?" * len(tids))
    rows = con.execute(
        f"""
        SELECT {STRATUM_SQL} AS stratum, d.doc_id,
               COUNT(DISTINCT act.activity_id)
        FROM activities act
        JOIN assays a   ON a.assay_id = act.assay_id
        JOIN docs d     ON d.doc_id = act.doc_id
        LEFT JOIN pmc.pmc_ids p        ON p.pmid = d.pubmed_id
        LEFT JOIN pmc.pmc_bucket_ids b ON b.pmcid_num = p.pmcid_num
        WHERE a.tid IN ({placeholders}) AND a.confidence_score >= ?
          AND {where}
        GROUP BY stratum, d.doc_id
        ORDER BY d.doc_id
        """,
        (*tids, min_confidence),
    ).fetchall()
    out: dict[str, list[int]] = {s: [] for s in STRATA}
    for stratum, _doc_id, n in rows:
        if stratum in out:
            out[stratum].append(n)
    return out


def main() -> None:
    overlap_path = config.RESULTS / "phase0" / "chembl_overlap.json"
    if not overlap_path.exists():
        raise SystemExit("run p0_03_chembl_overlap.py first")
    overlap = json.loads(overlap_path.read_text())["targets"]

    con = sqlite3.connect(f"file:{config.CHEMBL_SQLITE_PATH}?mode=ro", uri=True)
    con.execute("ATTACH DATABASE ? AS pmc", (str(config.PMC_INDEX_DB),))
    resolved = resolve_targets(con)

    summary: dict = {}
    for key in ARMS:
        gene = key.upper()
        human = [r for r in resolved[key] if r["organism"] == "Homo sapiens"]
        single = [r["tid"] for r in human
                  if r["target_type"] == "SINGLE PROTEIN"]
        runs = [(name, single, where, 8)
                for name, where in DEFINITIONS.items()]
        if key == "alk":
            # ChEMBL scores assays on fusions below 8 by design, so the
            # confidence filter would silently remove the targets added here.
            fusions = [r["tid"] for r in human
                       if r["target_type"] == "CHIMERIC PROTEIN"]
            runs += [(name, single + fusions, where, 0)
                     for name, where in FUSION_DEFINITIONS.items()]
        summary[gene] = {}
        for name, tids, where, min_conf in runs:
            per_doc = records_per_doc(con, tids, where, min_conf)
            counts = [n for s in STRATA for n in per_doc[s]]
            summary[gene][name] = {
                "documents": len(counts),
                "records": sum(counts),
                "documents_by_stratum": {s: len(per_doc[s]) for s in STRATA},
                "records_by_stratum": {s: sum(per_doc[s]) for s in STRATA},
                "median_records_per_document": statistics.median(counts),
                "max_records_per_document": max(counts),
            }
            print(f"{gene:<5} {name:<42} {len(counts):>4} documents "
                  f"{sum(counts):>7,} records")

            if name != EXACT_IC50:
                continue
            strata = overlap[key]["conf_ge_8"]["strata"]
            for s in STRATA:
                expected = strata.get(s, {}).get("ic50_exact", 0)
                if sum(per_doc[s]) != expected:
                    raise SystemExit(
                        f"{gene} {s}: {sum(per_doc[s])} records here, "
                        f"{expected} in chembl_overlap.json")
            path = config.INTERIM / f"recs_per_doc_{gene}.json"
            path.write_text(json.dumps(per_doc, indent=2) + "\n")
            print(f"      wrote {path}")
    con.close()

    path = config.RESULTS / "phase0" / "records_per_document.json"
    path.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
