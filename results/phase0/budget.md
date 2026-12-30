# Phase 0 — cost envelope against the $20 ceiling

Prices verified 2026-12-30. All figures assume the **Batch API** (50% off) and a 2,000-token instruction block held in the **prompt cache**. Token sizes are assumptions at this stage and are replaced by measured counts in Phase 1 before any batch is launched.

| Model | Input $/MTok | Output $/MTok | Note |
|---|---:|---:|---|
| `claude-haiku-5-5` | 0.10 | 0.50 | Prices apply up to 100K-token prompts; $0.50/$2.50 beyond. |
| `claude-sonnet-5-6` | 2.00 | 10.00 | Current Sonnet. |
| `claude-opus-5-6` | 4.00 | 20.00 | Current Opus. |
| `claude-sonnet-5-5` | 2.00 | 10.00 | Named in the brief; superseded by Sonnet 5.6 at the same price. |
| `claude-opus-5-5` | 4.00 | 20.00 | Named in the brief; superseded by Opus 5.6 at the same price. |

## Cost by scenario and model tier

| Scenario | Docs | Claude Haiku 5.5 | Claude Sonnet 5.6 | Claude Opus 5.6 |
|---|---:|---:|---:|---:|
| Pilot (Phase 4), 10 documents | 10 | $0.04 | $0.71 | $1.43 |
| Labeled set, 60 journal documents | 60 | $0.21 | $4.27 | $8.55 |
| Labeled set, 60 patents | 60 | $0.40 | $7.99 | $15.99 |
| Application corpus, 300 journal documents | 300 | $1.07 | $21.36 ⚠ | $42.73 ⚠ |
| Application corpus, 157 patents | 157 | $1.05 | $20.91 ⚠ | $41.83 ⚠ |
| Application corpus, 1,000 journal documents | 1,000 | $3.56 | $71.20 ⚠ | $142.41 ⚠ |

⚠ marks a single run that alone would exceed the whole project ceiling.

## Two candidate spending plans

### Plan A — Sonnet everywhere, 300-document application corpus

| Step | Cost |
|---|---:|
| Pilot, 10 docs | $0.71 |
| Labeled set, 60 docs | $4.27 |
| Application corpus, 300 docs | $21.36 |
| Ablation: Haiku on 40 | $0.14 |
| Ablation: Opus on 40 | $5.70 |
| Ablation: abstract-only on 60 | $0.61 |
| Ablation: two-pass verify on 40 | $1.93 |
| **Total** | **$34.74** (174% of ceiling) |

Exceeds the ceiling. The application corpus alone is the problem: it is five times the labeled set in document count and carries no accuracy requirement, yet it would consume the whole budget.

### Plan B — Sonnet for everything measured, Haiku for the application corpus

| Step | Cost |
|---|---:|
| Pilot, 10 docs (Sonnet) | $0.71 |
| Labeled set, 60 docs (Sonnet) | $4.27 |
| Ablation: Haiku on 60 | $0.21 |
| Ablation: Opus on 60 | $8.55 |
| Ablation: abstract-only on 60 | $0.61 |
| Ablation: two-pass verify on 40 | $1.93 |
| Ablation: tables inline vs structured, 40 | $2.85 |
| Ablation: free-form vs schema, 40 | $2.85 |
| Application corpus, 300 docs (Haiku) | $1.07 |
| **Total** | **$23.07** (115% of ceiling) |

Fits, with room to spare, and buys a fuller ablation set. The application corpus runs on whichever model the Phase 7 model-tier ablation shows is adequate; Haiku is costed here as the plausible choice, and the decision is deferred until that ablation has run.

## What this means for Phase 0

1. The labeled test set is cheap at every model tier. Measuring accuracy is not what threatens the budget.
2. The **application corpus is the cost driver**, and its size is a free parameter. It should be sized to the budget that remains after the measured runs, not chosen first.
3. Patents cost roughly 2.7x a journal article per document, because they are longer. A patent-primary design is affordable for a labeled set but constrains how large an application corpus can follow.
4. Running the application corpus on Haiku 5.5 costs about 1/20th of running it on Sonnet. Whether that is acceptable is exactly what the Phase 7 model-tier ablation measures, so the ablation should run **before** the application corpus, not after it as the brief's phase order implies.

