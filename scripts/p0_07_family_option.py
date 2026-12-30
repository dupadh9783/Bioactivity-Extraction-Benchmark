"""Phase 0, step 7: size the brief's fallback option of broadening to a family.

The brief says that if no single target reaches roughly 2,000 labeled records,
one route is "broadening from a single target to a target or gene family". This
script attaches a number to that option instead of leaving it rhetorical, using
ChEMBL's own protein classification rather than a hand-made list of targets.

Reported per family, restricted to human SINGLE PROTEIN targets and to the
document strata that can actually be retrieved as full text.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bxb import config  # noqa: E402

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

# Family names taken verbatim from ChEMBL's protein_classification table, not
# guessed. Levels: L3 Protein Kinase, L4 TK protein kinase group,
# L5 individual kinase families.
#
# NOTE a ChEMBL classification quirk found while checking these: ALK
# (CHEMBL4247) is linked to "TKL protein kinase STKR Type 1 subfamily" (L6),
# not to the "Tyrosine protein kinase Alk family" class (L5) that exists for it.
# Family-based target selection via protein_classification is therefore
# unreliable for ALK specifically, and the EGFR family is used as the worked
# example instead.
FAMILIES = [
    ("Tyrosine protein kinase EGFR family", 5),
    ("Tyrosine protein kinase Alk family", 5),
    ("Tyrosine protein kinase Src family", 5),
    ("Tyrosine protein kinase VEGFR family", 5),
    ("TK protein kinase group", 4),
    ("Protein Kinase", 3),
]


def family_counts(con: sqlite3.Connection, pref_name: str) -> dict:
    rows = con.execute(
        f"""
        SELECT {STRATUM_SQL} AS stratum,
               COUNT(DISTINCT d.doc_id),
               COUNT(DISTINCT td.tid),
               COUNT(DISTINCT act.molregno),
               COUNT(DISTINCT CASE WHEN act.standard_type='IC50'
                                    AND act.standard_relation='='
                                    AND act.standard_value IS NOT NULL
                                   THEN act.activity_id END)
        FROM protein_classification pc
        JOIN component_class cc        ON cc.protein_class_id = pc.protein_class_id
        JOIN target_components tc      ON tc.component_id = cc.component_id
        JOIN target_dictionary td      ON td.tid = tc.tid
        JOIN assays a                  ON a.tid = td.tid
        JOIN activities act            ON act.assay_id = a.assay_id
        JOIN docs d                    ON d.doc_id = act.doc_id
        LEFT JOIN pmc.pmc_ids p        ON p.pmid = d.pubmed_id
        LEFT JOIN pmc.pmc_bucket_ids b ON b.pmcid_num = p.pmcid_num
        WHERE pc.pref_name = ?
          AND td.target_type = 'SINGLE PROTEIN'
          AND td.organism = 'Homo sapiens'
        GROUP BY stratum
        """,
        (pref_name,),
    ).fetchall()
    return {
        r[0]: {"documents": r[1], "targets": r[2], "compounds": r[3],
               "ic50_exact": r[4]}
        for r in rows
    }


def main() -> None:
    con = sqlite3.connect(f"file:{config.CHEMBL_SQLITE_PATH}?mode=ro", uri=True)
    con.execute("ATTACH DATABASE ? AS pmc", (str(config.PMC_INDEX_DB),))

    # Show what classification names exist near our targets, so the chosen
    # family names can be checked rather than trusted.
    print("Classification path for the candidate targets:")
    for cid in ("CHEMBL203", "CHEMBL4247", "CHEMBL205", "CHEMBL340"):
        rows = con.execute(
            """
            SELECT pc.protein_class_id, pc.pref_name, pc.class_level
            FROM target_dictionary td
            JOIN target_components tc ON tc.tid = td.tid
            JOIN component_class cc   ON cc.component_id = tc.component_id
            JOIN protein_classification pc
                 ON pc.protein_class_id = cc.protein_class_id
            WHERE td.chembl_id = ?
            ORDER BY pc.class_level
            """,
            (cid,),
        ).fetchall()
        print(f"  {cid}: " + " / ".join(f"L{r[2]}:{r[1]}" for r in rows))

    out = {}
    print("\nFamily option, exact IC50 in retrievable strata:")
    print(f"  {'family':<34}{'targets':>8}{'docs':>7}{'OA':>7}{'MS':>7}"
          f"{'patent':>8}{'LABELED':>9}")
    for name, _lvl in FAMILIES:
        c = family_counts(con, name)
        if not c:
            print(f"  {name:<34}  (no rows - name not in classification)")
            continue
        labeled = sum(c.get(s, {}).get("ic50_exact", 0)
                      for s in ("oa_journal", "author_ms", "patent"))
        docs = sum(c.get(s, {}).get("documents", 0)
                   for s in ("oa_journal", "author_ms", "patent"))
        ntarg = max((v["targets"] for v in c.values()), default=0)
        print(f"  {name:<34}{ntarg:>8}{docs:>7}"
              f"{c.get('oa_journal', {}).get('ic50_exact', 0):>7}"
              f"{c.get('author_ms', {}).get('ic50_exact', 0):>7}"
              f"{c.get('patent', {}).get('ic50_exact', 0):>8}{labeled:>9}")
        out[name] = {"strata": c, "labeled_set": labeled,
                     "retrievable_documents": docs}

    path = config.RESULTS / "phase0" / "family_option.json"
    path.write_text(json.dumps(out, indent=2))
    print(f"\nwrote {path}")
    con.close()


if __name__ == "__main__":
    main()
