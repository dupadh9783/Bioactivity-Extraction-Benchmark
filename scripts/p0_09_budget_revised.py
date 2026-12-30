"""Phase 0, step 9: cost of the revised, dataset-first plan.

Writes results/phase0/budget_revised.md.

Token sizes are assumptions and are replaced by measured counts in Phase 1
before any batch is launched. Document and record counts, by contrast, are
measured from ChEMBL 37 and the PMC snapshot, except the application corpus,
whose size Phase 1 determines - it is the one genuinely open quantity, so it is
costed across a range.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bxb import config  # noqa: E402
from bxb.budget import (BUDGET_CEILING_USD, MODELS,  # noqa: E402
                        PROVIDER_CREDENTIAL, estimate)

# Assumed per-document token sizes, to be measured in Phase 1.
TOK_JOURNAL_IN = 28_000
TOK_PATENT_IN = 75_000
TOK_ABSTRACT_IN = 900
OUT_PER_RECORD = 250        # one JSON record with a supporting quote
OUT_OVERHEAD = 1_500        # envelope, status, assay description
CACHE_PREFIX = 2_000        # instruction block held in the prompt cache


def doc_tokens(n_journal: int, n_patent: int, n_records: int,
               abstract_only: bool = False) -> tuple[int, int, int]:
    """Return (input_tokens, output_tokens, n_requests)."""
    n = n_journal + n_patent
    if abstract_only:
        tin = n * TOK_ABSTRACT_IN
    else:
        tin = n_journal * TOK_JOURNAL_IN + n_patent * TOK_PATENT_IN
    tout = n * OUT_OVERHEAD + n_records * OUT_PER_RECORD
    return tin, tout, n


# ---------------------------------------------------------------------------
# Measured corpus components. Journal = OA + author manuscript.
# ---------------------------------------------------------------------------
COMPONENTS = {
    # ALK labeled set, widened to IC50+Ki+Kd+EC50 any relation,
    # plus ALK fusion targets (68 docs).
    "alk_labeled": doc_tokens(n_journal=31, n_patent=37, n_records=1_996),
    # ALK labeled set as originally planned, IC50 '=' only (47 docs).
    "alk_labeled_narrow": doc_tokens(n_journal=19, n_patent=28, n_records=1_367),
    # EGFR control, all available documents (153).
    "egfr_153": doc_tokens(n_journal=63, n_patent=90, n_records=6_358),
    # EGFR control, 50 documents stratum-matched to ALK.
    "egfr_50": doc_tokens(n_journal=20, n_patent=30, n_records=2_080),
    # Pilot, 10 documents.
    "pilot": doc_tokens(n_journal=4, n_patent=6, n_records=300),
    # Ablation subset, 30 documents stratum-matched.
    "ablation_subset": doc_tokens(n_journal=12, n_patent=18, n_records=1_250),
    # Abstract-only arm, over the ALK labeled set.
    "abstract_only": doc_tokens(31, 37, 200, abstract_only=True),
}

# Application corpus: size set in Phase 1. Costed across a range.
APP_CORPUS = {
    200: doc_tokens(n_journal=125, n_patent=75, n_records=3_000),
    400: doc_tokens(n_journal=250, n_patent=150, n_records=6_000),
    800: doc_tokens(n_journal=500, n_patent=300, n_records=12_000),
}


def cost(model_key: str, comp: tuple[int, int, int]) -> float:
    tin, tout, n = comp
    return estimate(model_key, tin, tout, n_requests=n, batch=True,
                    cached_prefix_tokens=CACHE_PREFIX)["total_usd"]


def main() -> None:
    out: list[str] = []
    w = out.append

    w("# Phase 0 — revised cost envelope (dataset-first plan)")
    w("")
    w(f"Hard ceiling **${BUDGET_CEILING_USD:.2f}**. All figures assume the "
      f"Batch API (50% off, verified for all three providers) and a "
      f"{CACHE_PREFIX:,}-token cached instruction block.")
    w("")
    w("Document and record counts are measured from ChEMBL 37 and the "
      "2026-12-30 PMC snapshot. Per-document token sizes are assumptions "
      "(journal 28K, patent 75K input) replaced by measured counts in Phase 1 "
      "before any batch launches. The application corpus is the one open "
      "quantity, so it is costed across a range.")
    w("")

    # ---- model menu ----------------------------------------------------
    w("## Model menu, arranged as price tier against provider")
    w("")
    w("| Tier | Model | Provider | Input $/MTok | Output $/MTok | Cached in |")
    w("|---|---|---|---:|---:|---:|")
    for k in ("haiku-5.5", "gpt-6-luna", "sonnet-5.6", "gpt-6.2-sol",
              "opus-5.6", "gemini-4-carbon", "gemini-3.8-flash"):
        m = MODELS[k]
        w(f"| {m.tier} | `{m.model_id}` | {m.provider} | "
          f"{m.input_per_mtok:.2f} | {m.output_per_mtok:.2f} | "
          f"{m.cached_input_per_mtok:.3f} |")
    w("")
    w("The low and mid tiers price-match exactly across Anthropic and OpenAI, "
      "which is what makes the provider comparison an economic experiment "
      "rather than a ranking: at equal price, the question becomes which "
      "provider yields more validated datapoints per dollar.")
    w("")

    # ---- per-component cost by model -----------------------------------
    w("## Cost of each run component")
    w("")
    tiers = ("haiku-5.5", "gpt-6-luna", "sonnet-5.6", "opus-5.6")
    w("| Component | Docs | Input tok | Output tok | "
      + " | ".join(MODELS[k].label for k in tiers) + " |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|")
    labels = {
        "pilot": "Pilot (10 docs)",
        "alk_labeled_narrow": "ALK labeled, IC50 '=' only (47 docs)",
        "alk_labeled": "ALK labeled, widened (68 docs)",
        "egfr_50": "EGFR control, 50 docs",
        "egfr_153": "EGFR control, 153 docs (all)",
        "ablation_subset": "Ablation subset (30 docs), per model",
        "abstract_only": "Abstract-only arm (68 docs)",
    }
    for key, label in labels.items():
        tin, tout, n = COMPONENTS[key]
        cells = [f"${cost(k, COMPONENTS[key]):,.2f}" for k in tiers]
        w(f"| {label} | {n} | {tin:,} | {tout:,} | " + " | ".join(cells) + " |")
    for size, comp in APP_CORPUS.items():
        tin, tout, n = comp
        cells = [f"${cost(k, comp):,.2f}" for k in tiers]
        w(f"| Application corpus, {size} docs | {n} | {tin:,} | {tout:,} | "
          + " | ".join(cells) + " |")
    w("")

    # ---- the EGFR arm question specifically -----------------------------
    w("## What the EGFR control arm costs, and what it buys")
    w("")
    w("| EGFR docs | Detectable gap (ICC 0.05 / 0.10 / 0.20) | Haiku 5.5 | "
      "GPT-6 Luna | Sonnet 5.6 |")
    w("|---|---|---:|---:|---:|")
    w(f"| 50 | 9 / 11 / 16 pp | ${cost('haiku-5.5', COMPONENTS['egfr_50']):,.2f} "
      f"| ${cost('gpt-6-luna', COMPONENTS['egfr_50']):,.2f} "
      f"| ${cost('sonnet-5.6', COMPONENTS['egfr_50']):,.2f} |")
    w(f"| 153 | 7 / 9 / 13 pp | ${cost('haiku-5.5', COMPONENTS['egfr_153']):,.2f} "
      f"| ${cost('gpt-6-luna', COMPONENTS['egfr_153']):,.2f} "
      f"| ${cost('sonnet-5.6', COMPONENTS['egfr_153']):,.2f} |")
    w("")
    w("Going from 50 to 153 EGFR documents buys about 2 percentage points of "
      "resolution. On a low-tier model that costs under a dollar and is worth "
      "taking; on Sonnet it costs over five dollars, a quarter of the whole "
      "budget, and is not.")
    w("")

    # ---- whole-plan scenarios -------------------------------------------
    w("## Whole-project totals")
    w("")
    w("Every plan includes: pilot, ALK labeled set (widened, 68 docs), EGFR "
      "control (153 docs), the abstract-only arm, and the four-model ablation "
      "on a 30-document subset (Haiku, GPT-6 Luna, Sonnet, Opus — the "
      "comparison that sets the production model).")
    w("")

    def ablation_total() -> float:
        return sum(cost(k, COMPONENTS["ablation_subset"])
                   for k in ("haiku-5.5", "gpt-6-luna", "sonnet-5.6",
                             "opus-5.6"))

    fixed_parts = [
        ("Pilot (Sonnet 5.6)", cost("sonnet-5.6", COMPONENTS["pilot"])),
        ("Four-model ablation, 30 docs each", ablation_total()),
    ]

    w("| Production model | Pilot | Ablation | ALK labeled | EGFR 153 | "
      "Abstract-only | App. corpus 400 | **Total** | % ceiling |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    totals = {}
    for prod in ("haiku-5.5", "gpt-6-luna", "sonnet-5.6", "opus-5.6"):
        parts = dict(fixed_parts)
        parts["ALK labeled"] = cost(prod, COMPONENTS["alk_labeled"])
        parts["EGFR 153"] = cost(prod, COMPONENTS["egfr_153"])
        parts["Abstract-only"] = cost(prod, COMPONENTS["abstract_only"])
        parts["App 400"] = cost(prod, APP_CORPUS[400])
        tot = sum(parts.values())
        totals[prod] = tot
        flag = "" if tot <= BUDGET_CEILING_USD else " ⚠"
        w(f"| {MODELS[prod].label} | ${parts['Pilot (Sonnet 5.6)']:,.2f} | "
          f"${parts['Four-model ablation, 30 docs each']:,.2f} | "
          f"${parts['ALK labeled']:,.2f} | ${parts['EGFR 153']:,.2f} | "
          f"${parts['Abstract-only']:,.2f} | ${parts['App 400']:,.2f} | "
          f"**${tot:,.2f}**{flag} | {100 * tot / BUDGET_CEILING_USD:.0f}% |")
    w("")
    w("⚠ exceeds the ceiling.")
    w("")

    # ---- recommended plan ------------------------------------------------
    # A 25-document ceiling-reference subset for the expensive tiers.
    ceiling_subset = doc_tokens(n_journal=10, n_patent=15, n_records=1_040)

    rec_parts = [
        ("Pilot, 10 docs (Sonnet 5.6, prompt development)",
         cost("sonnet-5.6", COMPONENTS["pilot"])),
        ("ALK labeled set, 68 docs — Haiku 5.5",
         cost("haiku-5.5", COMPONENTS["alk_labeled"])),
        ("ALK labeled set, 68 docs — GPT-6 Luna",
         cost("gpt-6-luna", COMPONENTS["alk_labeled"])),
        ("Quality ceiling, 25 docs — Sonnet 5.6",
         cost("sonnet-5.6", ceiling_subset)),
        ("Quality ceiling, 25 docs — GPT-6.2 Sol",
         cost("gpt-6.2-sol", ceiling_subset)),
        ("Quality ceiling, 25 docs — Opus 5.6",
         cost("opus-5.6", ceiling_subset)),
        ("EGFR control, 153 docs — production model (Haiku 5.5)",
         cost("haiku-5.5", COMPONENTS["egfr_153"])),
        ("EGFR control, 153 docs — GPT-6 Luna",
         cost("gpt-6-luna", COMPONENTS["egfr_153"])),
        ("Abstract-only arm, 68 docs — Haiku 5.5",
         cost("haiku-5.5", COMPONENTS["abstract_only"])),
        ("Application corpus, 400 docs — production model",
         cost("haiku-5.5", APP_CORPUS[400])),
    ]
    w("## Recommended plan")
    w("")
    w("The structure follows from one correction. An earlier version of this "
      "plan ran the measured arms on Sonnet and the application corpus on a "
      "low-tier model, and came to $38.69 — nearly twice the ceiling, with the "
      "EGFR control arm alone at $17.63. That was a design error, not just an "
      "expensive choice: **the accuracy figure and the memorisation check have "
      "to be measured on whichever model actually produces the published "
      "dataset.** Measuring Sonnet's accuracy and then shipping a dataset "
      "extracted by something cheaper would attach the wrong error rate to the "
      "deliverable.")
    w("")
    w("So the full labeled set and the full EGFR control run on the **low "
      "tier, on both providers** — which is affordable precisely because that "
      "tier is cheap, and which yields the headline "
      "cost-per-validated-datapoint figure from complete arms rather than from "
      "a 30-document extrapolation. The expensive tiers appear only as a "
      "25-document quality ceiling, answering \"how much accuracy does the "
      "cheap tier give up?\" without paying to extract the whole corpus twice "
      "more.")
    w("")
    w("| Step | Cost |")
    w("|---|---:|")
    total = 0.0
    for label, c in rec_parts:
        total += c
        w(f"| {label} | ${c:,.2f} |")
    w(f"| **Total** | **${total:,.2f}** |")
    w(f"| Ceiling | ${BUDGET_CEILING_USD:,.2f} |")
    w(f"| **Headroom** | **${BUDGET_CEILING_USD - total:,.2f}** "
      f"({100 * total / BUDGET_CEILING_USD:.0f}% used) |")
    w("")
    w(f"Headroom covers one full re-run of the labeled set after a prompt fix, "
      f"which past experience says is the most likely unplanned cost.")
    w("")

    # ---- what the EGFR arm costs as a share ------------------------------
    w("## Credentials needed")
    w("")
    for prov, cred in PROVIDER_CREDENTIAL.items():
        w(f"- **{prov}** — {cred}")
    w("")

    path = config.RESULTS / "phase0" / "budget_revised.md"
    path.write_text("\n".join(out) + "\n")
    print(f"wrote {path}\n")

    print("Whole-project totals by production model:")
    for k, v in totals.items():
        print(f"  {MODELS[k].label:<20} ${v:>7.2f}  "
              f"({100 * v / BUDGET_CEILING_USD:>5.0f}% of ceiling)")
    print(f"\nRecommended plan total: ${total:.2f} "
          f"({100 * total / BUDGET_CEILING_USD:.0f}% of ceiling), "
          f"headroom ${BUDGET_CEILING_USD - total:.2f}")
    print("\nEGFR control arm cost:")
    for k in ("haiku-5.5", "gpt-6-luna", "sonnet-5.6"):
        print(f"  {MODELS[k].label:<20} 50 docs ${cost(k, COMPONENTS['egfr_50']):>6.2f}"
              f"   153 docs ${cost(k, COMPONENTS['egfr_153']):>6.2f}")


if __name__ == "__main__":
    main()
