# Phase 0 — revised cost envelope (dataset-first plan)

Hard ceiling **$20.00**. All figures assume the Batch API (50% off, verified for all three providers) and a 2,000-token cached instruction block.

Document and record counts are measured from ChEMBL 37 and the 2026-12-30 PMC snapshot. Per-document token sizes are assumptions (journal 28K, patent 75K input) replaced by measured counts in Phase 1 before any batch launches. The application corpus is the one open quantity, so it is costed across a range.

## Model menu, arranged as price tier against provider

| Tier | Model | Provider | Input $/MTok | Output $/MTok | Cached in |
|---|---|---|---:|---:|---:|
| low | `claude-haiku-5-5` | anthropic | 0.10 | 0.50 | 0.010 |
| low | `gpt-6-luna` | openai | 0.10 | 0.50 | 0.010 |
| mid | `claude-sonnet-5-6` | anthropic | 2.00 | 10.00 | 0.100 |
| mid | `gpt-6.2-sol` | openai | 2.00 | 10.00 | 0.100 |
| high | `claude-opus-5-6` | anthropic | 4.00 | 20.00 | 0.200 |
| high | `gemini-4-carbon` | google | 4.00 | 20.00 | 0.200 |
| low-mid | `gemini-3.8-flash` | google | 0.75 | 3.75 | 0.075 |

The low and mid tiers price-match exactly across Anthropic and OpenAI, which is what makes the provider comparison an economic experiment rather than a ranking: at equal price, the question becomes which provider yields more validated datapoints per dollar.

## Cost of each run component

| Component | Docs | Input tok | Output tok | Claude Haiku 5.5 | GPT-6 Luna | Claude Sonnet 5.6 | Claude Opus 5.6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pilot (10 docs) | 10 | 562,000 | 90,000 | $0.05 | $0.05 | $1.02 | $2.03 |
| ALK labeled, IC50 '=' only (47 docs) | 47 | 2,632,000 | 412,250 | $0.24 | $0.24 | $4.70 | $9.40 |
| ALK labeled, widened (68 docs) | 68 | 3,643,000 | 601,000 | $0.33 | $0.33 | $6.66 | $13.31 |
| EGFR control, 50 docs | 50 | 2,810,000 | 595,000 | $0.29 | $0.29 | $5.79 | $11.59 |
| EGFR control, 153 docs (all) | 153 | 8,514,000 | 1,819,000 | $0.88 | $0.88 | $17.63 | $35.25 |
| Ablation subset (30 docs), per model | 30 | 1,686,000 | 357,500 | $0.17 | $0.17 | $3.48 | $6.96 |
| Abstract-only arm (68 docs) | 68 | 61,200 | 152,000 | $0.04 | $0.04 | $0.83 | $1.66 |
| Application corpus, 200 docs | 200 | 9,125,000 | 1,050,000 | $0.72 | $0.72 | $14.40 | $28.80 |
| Application corpus, 400 docs | 400 | 18,250,000 | 2,100,000 | $1.44 | $1.44 | $28.79 | $57.59 |
| Application corpus, 800 docs | 800 | 36,500,000 | 4,200,000 | $2.88 | $2.88 | $57.58 | $115.17 |

## What the EGFR control arm costs, and what it buys

| EGFR docs | Detectable gap (ICC 0.05 / 0.10 / 0.20) | Haiku 5.5 | GPT-6 Luna | Sonnet 5.6 |
|---|---|---:|---:|---:|
| 50 | 9 / 11 / 16 pp | $0.29 | $0.29 | $5.79 |
| 153 | 7 / 9 / 13 pp | $0.88 | $0.88 | $17.63 |

Going from 50 to 153 EGFR documents buys about 2 percentage points of resolution. On a low-tier model that costs under a dollar and is worth taking; on Sonnet it costs over five dollars, a quarter of the whole budget, and is not.

## Whole-project totals

Every plan includes: pilot, ALK labeled set (widened, 68 docs), EGFR control (153 docs), the abstract-only arm, and the four-model ablation on a 30-document subset (Haiku, GPT-6 Luna, Sonnet, Opus — the comparison that sets the production model).

| Production model | Pilot | Ablation | ALK labeled | EGFR 153 | Abstract-only | App. corpus 400 | **Total** | % ceiling |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Claude Haiku 5.5 | $1.02 | $10.79 | $0.33 | $0.88 | $0.04 | $1.44 | **$14.50** | 72% |
| GPT-6 Luna | $1.02 | $10.79 | $0.33 | $0.88 | $0.04 | $1.44 | **$14.50** | 72% |
| Claude Sonnet 5.6 | $1.02 | $10.79 | $6.66 | $17.63 | $0.83 | $28.79 | **$65.71** ⚠ | 329% |
| Claude Opus 5.6 | $1.02 | $10.79 | $13.31 | $35.25 | $1.66 | $57.59 | **$119.61** ⚠ | 598% |

⚠ exceeds the ceiling.

## Recommended plan

The structure follows from one correction. An earlier version of this plan ran the measured arms on Sonnet and the application corpus on a low-tier model, and came to $38.69 — nearly twice the ceiling, with the EGFR control arm alone at $17.63. That was a design error, not just an expensive choice: **the accuracy figure and the memorisation check have to be measured on whichever model actually produces the published dataset.** Measuring Sonnet's accuracy and then shipping a dataset extracted by something cheaper would attach the wrong error rate to the deliverable.

So the full labeled set and the full EGFR control run on the **low tier, on both providers** — which is affordable precisely because that tier is cheap, and which yields the headline cost-per-validated-datapoint figure from complete arms rather than from a 30-document extrapolation. The expensive tiers appear only as a 25-document quality ceiling, answering "how much accuracy does the cheap tier give up?" without paying to extract the whole corpus twice more.

| Step | Cost |
|---|---:|
| Pilot, 10 docs (Sonnet 5.6, prompt development) | $1.02 |
| ALK labeled set, 68 docs — Haiku 5.5 | $0.33 |
| ALK labeled set, 68 docs — GPT-6 Luna | $0.33 |
| Quality ceiling, 25 docs — Sonnet 5.6 | $2.90 |
| Quality ceiling, 25 docs — GPT-6.2 Sol | $2.90 |
| Quality ceiling, 25 docs — Opus 5.6 | $5.79 |
| EGFR control, 153 docs — production model (Haiku 5.5) | $0.88 |
| EGFR control, 153 docs — GPT-6 Luna | $0.88 |
| Abstract-only arm, 68 docs — Haiku 5.5 | $0.04 |
| Application corpus, 400 docs — production model | $1.44 |
| **Total** | **$16.52** |
| Ceiling | $20.00 |
| **Headroom** | **$3.48** (83% used) |

Headroom covers one full re-run of the labeled set after a prompt fix, which past experience says is the most likely unplanned cost.

## Credentials needed

- **anthropic** — ANTHROPIC_API_KEY (or `ant auth login`)
- **openai** — OPENAI_API_KEY, from platform.openai.com; $5 of credit needed to reach the Build usage tier
- **google** — GEMINI_API_KEY, from aistudio.google.com/api-keys; billing must be enabled before Batch mode can be used

