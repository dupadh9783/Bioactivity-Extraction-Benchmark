"""Phase 0, step 5: render the single comparison table the brief asks for.

Merges results/phase0/chembl_overlap.json and bindingdb_overlap.json into one
Markdown table at results/phase0/phase0_table.md, reporting per candidate
target, per reference standard and per stratum:

  documents reachable, distinct compounds, total activity records,
  exact IC50 records, and the labeled-set size that implies.

"Labeled set" means exact IC50 records in the strata that can actually be
retrieved. That is the number the brief's ~2,000-record threshold applies to.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bxb import config, targets  # noqa: E402

# Strata that can actually be retrieved as full text.
REACHABLE = ("oa_journal", "author_ms", "patent")
ALL_STRATA = ("oa_journal", "author_ms", "patent", "unreachable", "no_pmid")


def wilson_halfwidth(p: float, n: int, z: float = 1.96) -> float:
    """Half-width of the Wilson score interval, in percentage points.

    Used to answer the brief's actual question - how tight an accuracy estimate
    a given number of labeled records buys - rather than asserting it.
    """
    if n <= 0:
        return float("nan")
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z / denom) * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5)
    lo, hi = max(0.0, centre - half), min(1.0, centre + half)
    return 100 * (hi - lo) / 2


def chembl_rows(rep: dict, key: str, conf: str) -> dict:
    t = rep["targets"].get(key, {})
    block = t.get(conf)
    if not block:
        return {}
    return block["strata"]


def main() -> None:
    p0 = config.RESULTS / "phase0"
    ch_path = p0 / "chembl_overlap.json"
    bd_path = p0 / "bindingdb_overlap.json"
    if not ch_path.exists():
        raise SystemExit("run p0_03_chembl_overlap.py first")
    if not bd_path.exists():
        raise SystemExit("run p0_04_bindingdb_overlap.py first")

    ch = json.loads(ch_path.read_text())
    bd = json.loads(bd_path.read_text())

    out: list[str] = []
    w = out.append

    w("# Phase 0 — overlap between curated bioactivity data and retrievable full text")
    w("")
    w(f"- ChEMBL release **{ch['chembl_release']}** "
      f"(prepared {config.CHEMBL_PREPARED_DATE})")
    w(f"- BindingDB release **{bd['bindingdb_release']}** "
      f"(files dated {config.BINDINGDB_FILE_DATE})")
    w(f"- PMC snapshot **{ch['pmc_snapshot']}**, "
      f"S3 inventory `{ch['pmc_inventory']}`")
    w("")
    w("`IC50=` counts activity records with `standard_type = 'IC50'` and "
      "`standard_relation = '='`. **Labeled set** is the sum of `IC50=` over "
      "the three retrievable strata (OA journal, author manuscript, patent); "
      "`unreachable` and `no_pmid` documents cannot be fetched as full text "
      "and so cannot contribute labels.")
    w("")
    w("Two notes on the figures, both established by checking rather than "
      "assumption:")
    w("")
    w("- The `ChEMBL (conf>=8)` and `ChEMBL (all)` rows are **identical for "
      "every target**. This is not a bug: restricting to human "
      "`SINGLE PROTEIN` targets already excludes every low-confidence assay, "
      "because assays on those targets carry `confidence_score` 8 or 9 "
      "exclusively. Lower-confidence assays attach to `PROTEIN FAMILY` and "
      "`SELECTIVITY GROUP` targets, which the restriction removes. Both rows "
      "are kept so the redundancy is visible rather than hidden.")
    w("- The ChEMBL totals were cross-checked against the ChEMBL web API, "
      "which is an independent code path over the same release. Summing "
      "`IC50=` across all strata reproduces the API's count exactly for "
      "HPSE (506), CYP2D6 (3,435), CYP2C9 (3,155), ALK (3,803), CA2 (1,225) "
      "and ACHE (7,901), and to within 11 records for CYP3A4 (6,744 vs 6,755) "
      "and 3 for EGFR (19,716 vs 19,719) — the small gaps are rows with a null "
      "`standard_value`, which this query excludes and the API does not.")
    w("")

    def docs(key: str, field: str) -> int:
        rows = chembl_rows(ch, key, "conf_ge_8")
        return sum(rows.get(s, {}).get(field, 0) for s in REACHABLE)

    w("- **Correction (revision 2).** The document counts in the table below "
      "count documents contributing *any* activity record for the target. "
      "Documents carrying extractable exact-IC50 records are far fewer: "
      f"ALK {docs('alk', 'documents_ic50_exact')} rather than "
      f"{docs('alk', 'documents')}, "
      f"EGFR {docs('egfr', 'documents_ic50_exact')} rather than "
      f"{docs('egfr', 'documents')}. The `IC50=` record counts are "
      "unaffected. The power analysis in `power_egfr_control.md` uses the "
      "corrected document counts.")
    w("")

    # ---- main table -------------------------------------------------------
    w("## Per target and reference standard")
    w("")
    hdr = ("| Target | Role | Standard | OA journal | Author MS | Patent "
           "| Unreachable | No PMID | **Labeled set** | ±95% CI at p=0.9 |")
    w(hdr)
    w("|---|---|---|---|---:|---:|---:|---:|---:|---:|".replace(
        "|---|---|---|---|", "|---|---|---|---:|"))

    summary: dict[str, dict[str, int]] = {}

    for t in targets.TARGETS:
        for std, rows in (
            ("ChEMBL (conf>=8)", chembl_rows(ch, t.key, "conf_ge_8")),
            ("ChEMBL (all)", chembl_rows(ch, t.key, "all_assays")),
            ("BindingDB (all src)",
             bd["targets"][t.key]["all_sources"]["strata"]),
            ("BindingDB (non-ChEMBL)",
             bd["targets"][t.key]["excluding_chembl_imports"]["strata"]),
        ):
            cells = []
            for s in ALL_STRATA:
                cells.append(rows.get(s, {}).get("ic50_exact", 0))
            labeled = sum(rows.get(s, {}).get("ic50_exact", 0)
                          for s in REACHABLE)
            ci = wilson_halfwidth(0.9, labeled)
            ci_txt = "—" if labeled == 0 else f"{ci:.1f} pp"
            w(f"| {t.gene} | {t.role} | {std} | "
              + " | ".join(f"{c:,}" for c in cells)
              + f" | **{labeled:,}** | {ci_txt} |")
            summary.setdefault(t.key, {})[std] = labeled
        w("| | | | | | | | | | |")

    # ---- document counts --------------------------------------------------
    w("")
    w("## Documents reachable as full text (ChEMBL, confidence >= 8)")
    w("")
    w("| Target | OA journal docs | Author MS docs | Patent docs "
      "| Total retrievable docs | Unreachable docs |")
    w("|---|---:|---:|---:|---:|---:|")
    for t in targets.TARGETS:
        rows = chembl_rows(ch, t.key, "conf_ge_8")
        oa = rows.get("oa_journal", {}).get("documents", 0)
        ms = rows.get("author_ms", {}).get("documents", 0)
        pt = rows.get("patent", {}).get("documents", 0)
        un = rows.get("unreachable", {}).get("documents", 0)
        w(f"| {t.gene} | {oa:,} | {ms:,} | {pt:,} | {oa + ms + pt:,} | {un:,} |")

    # ---- assay homogeneity ------------------------------------------------
    w("")
    w("## Assay homogeneity (ChEMBL conf>=8, exact IC50 records by assay type)")
    w("")
    w("| Target | " + " | ".join(["B (biochemical)", "F (functional)",
                                  "A (ADME)", "T (toxicity)", "U (unassigned)",
                                  "other"]) + " |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for t in targets.TARGETS:
        block = ch["targets"].get(t.key, {}).get("conf_ge_8")
        at = (block or {}).get("assay_types", {})
        known = {"B", "F", "A", "T", "U"}
        other = sum(v for k, v in at.items() if k not in known)
        w(f"| {t.gene} | " + " | ".join(
            f"{at.get(k, 0):,}" for k in ["B", "F", "A", "T", "U"]
        ) + f" | {other:,} |")

    # ---- standard_type distribution ---------------------------------------
    w("")
    w("## Distribution of `standard_type` (ChEMBL conf>=8, retrievable strata)")
    w("")
    for t in targets.TARGETS:
        block = ch["targets"].get(t.key, {}).get("conf_ge_8")
        if not block:
            continue
        agg: dict[str, int] = {}
        for s in REACHABLE:
            for k, v in block["standard_types"].get(s, {}).items():
                agg[k] = agg.get(k, 0) + v
        if not agg:
            w(f"- **{t.gene}**: no records in retrievable strata")
            continue
        top = sorted(agg.items(), key=lambda kv: -kv[1])[:8]
        total = sum(agg.values())
        w(f"- **{t.gene}** ({total:,} records): "
          + ", ".join(f"{k} {v:,} ({100 * v / total:.0f}%)" for k, v in top))

    path = p0 / "phase0_table.md"
    path.write_text("\n".join(out) + "\n")
    print(f"wrote {path}")

    print("\nLabeled-set sizes (exact IC50 in retrievable strata):")
    for t in targets.TARGETS:
        s = summary[t.key]
        print(f"  {t.gene:8s} " + "  ".join(
            f"{k}={v:,}" for k, v in s.items()))


if __name__ == "__main__":
    main()
