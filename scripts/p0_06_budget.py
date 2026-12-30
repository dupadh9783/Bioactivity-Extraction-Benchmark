"""Phase 0, step 6: cost envelope against the $20 ceiling.

Writes results/phase0/budget.md. Token sizes are stated assumptions here and are
replaced by measured counts in Phase 1, before any batch is launched; the point
of this step is to establish, before committing to a target, whether the project
fits the ceiling at all and which part of it dominates.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bxb import config  # noqa: E402
from bxb.budget import BUDGET_CEILING_USD, MODELS, estimate  # noqa: E402

# Assumed token sizes, to be replaced by measured counts in Phase 1.
DOC_IN = 28_000      # JATS body + tables of a medicinal-chemistry paper
DOC_OUT = 9_000      # ~40 records of structured JSON with quotes
PAT_IN = 75_000      # patent description + claims
PAT_OUT = 12_000
CACHE = 2_000        # instruction block held in the prompt cache

TIERS = ("haiku-5.5", "sonnet-5.6", "opus-5.6")

SCENARIOS = [
    ("Pilot (Phase 4), 10 documents", 10, DOC_IN, DOC_OUT),
    ("Labeled set, 60 journal documents", 60, DOC_IN, DOC_OUT),
    ("Labeled set, 60 patents", 60, PAT_IN, PAT_OUT),
    ("Application corpus, 300 journal documents", 300, DOC_IN, DOC_OUT),
    ("Application corpus, 157 patents", 157, PAT_IN, PAT_OUT),
    ("Application corpus, 1,000 journal documents", 1000, DOC_IN, DOC_OUT),
]


def main() -> None:
    out: list[str] = []
    w = out.append

    w("# Phase 0 — cost envelope against the $20 ceiling")
    w("")
    w("Prices verified 2026-12-30. All figures assume the **Batch API** (50% "
      "off) and a 2,000-token instruction block held in the **prompt cache**. "
      "Token sizes are assumptions at this stage and are replaced by measured "
      "counts in Phase 1 before any batch is launched.")
    w("")
    w("| Model | Input $/MTok | Output $/MTok | Note |")
    w("|---|---:|---:|---|")
    for k in TIERS + ("sonnet-5.5", "opus-5.5"):
        m = MODELS[k]
        w(f"| `{m.model_id}` | {m.input_per_mtok:.2f} | "
          f"{m.output_per_mtok:.2f} | {m.note} |")
    w("")

    w("## Cost by scenario and model tier")
    w("")
    w("| Scenario | Docs | " + " | ".join(MODELS[k].label for k in TIERS) + " |")
    w("|---|---:|---:|---:|---:|")
    for name, n, ti, to in SCENARIOS:
        cells = []
        for k in TIERS:
            e = estimate(k, n, ti, to, batch=True, cached_prefix_tokens=CACHE)
            flag = "" if e["total_usd"] <= BUDGET_CEILING_USD else " ⚠"
            cells.append(f"${e['total_usd']:,.2f}{flag}")
        w(f"| {name} | {n:,} | " + " | ".join(cells) + " |")
    w("")
    w("⚠ marks a single run that alone would exceed the whole project ceiling.")
    w("")

    # ---- two candidate plans ---------------------------------------------
    w("## Two candidate spending plans")
    w("")

    plan_a = [
        ("Pilot, 10 docs", estimate("sonnet-5.6", 10, DOC_IN, DOC_OUT, True, CACHE)),
        ("Labeled set, 60 docs", estimate("sonnet-5.6", 60, DOC_IN, DOC_OUT, True, CACHE)),
        ("Application corpus, 300 docs", estimate("sonnet-5.6", 300, DOC_IN, DOC_OUT, True, CACHE)),
        ("Ablation: Haiku on 40", estimate("haiku-5.5", 40, DOC_IN, DOC_OUT, True, CACHE)),
        ("Ablation: Opus on 40", estimate("opus-5.6", 40, DOC_IN, DOC_OUT, True, CACHE)),
        ("Ablation: abstract-only on 60", estimate("sonnet-5.6", 60, 900, 2_000, True, CACHE)),
        ("Ablation: two-pass verify on 40", estimate("sonnet-5.6", 40, 30_000, 4_000, True, CACHE)),
    ]
    plan_b = [
        ("Pilot, 10 docs (Sonnet)", estimate("sonnet-5.6", 10, DOC_IN, DOC_OUT, True, CACHE)),
        ("Labeled set, 60 docs (Sonnet)", estimate("sonnet-5.6", 60, DOC_IN, DOC_OUT, True, CACHE)),
        ("Ablation: Haiku on 60", estimate("haiku-5.5", 60, DOC_IN, DOC_OUT, True, CACHE)),
        ("Ablation: Opus on 60", estimate("opus-5.6", 60, DOC_IN, DOC_OUT, True, CACHE)),
        ("Ablation: abstract-only on 60", estimate("sonnet-5.6", 60, 900, 2_000, True, CACHE)),
        ("Ablation: two-pass verify on 40", estimate("sonnet-5.6", 40, 30_000, 4_000, True, CACHE)),
        ("Ablation: tables inline vs structured, 40", estimate("sonnet-5.6", 40, DOC_IN, DOC_OUT, True, CACHE)),
        ("Ablation: free-form vs schema, 40", estimate("sonnet-5.6", 40, DOC_IN, DOC_OUT, True, CACHE)),
        ("Application corpus, 300 docs (Haiku)", estimate("haiku-5.5", 300, DOC_IN, DOC_OUT, True, CACHE)),
    ]

    for title, plan, comment in (
        ("Plan A — Sonnet everywhere, 300-document application corpus",
         plan_a,
         "Exceeds the ceiling. The application corpus alone is the problem: "
         "it is five times the labeled set in document count and carries no "
         "accuracy requirement, yet it would consume the whole budget."),
        ("Plan B — Sonnet for everything measured, Haiku for the application corpus",
         plan_b,
         "Fits, with room to spare, and buys a fuller ablation set. The "
         "application corpus runs on whichever model the Phase 7 model-tier "
         "ablation shows is adequate; Haiku is costed here as the plausible "
         "choice, and the decision is deferred until that ablation has run."),
    ):
        w(f"### {title}")
        w("")
        w("| Step | Cost |")
        w("|---|---:|")
        total = 0.0
        for label, e in plan:
            total += e["total_usd"]
            w(f"| {label} | ${e['total_usd']:,.2f} |")
        pct = 100 * total / BUDGET_CEILING_USD
        w(f"| **Total** | **${total:,.2f}** ({pct:.0f}% of ceiling) |")
        w("")
        w(comment)
        w("")

    w("## What this means for Phase 0")
    w("")
    w("1. The labeled test set is cheap at every model tier. Measuring "
      "accuracy is not what threatens the budget.")
    w("2. The **application corpus is the cost driver**, and its size is a "
      "free parameter. It should be sized to the budget that remains after "
      "the measured runs, not chosen first.")
    w("3. Patents cost roughly 2.7x a journal article per document, because "
      "they are longer. A patent-primary design is affordable for a labeled "
      "set but constrains how large an application corpus can follow.")
    w("4. Running the application corpus on Haiku 5.5 costs about 1/20th of "
      "running it on Sonnet. Whether that is acceptable is exactly what the "
      "Phase 7 model-tier ablation measures, so the ablation should run "
      "**before** the application corpus, not after it as the brief's phase "
      "order implies.")
    w("")

    path = config.RESULTS / "phase0" / "budget.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
