# Phase 0 — power for the EGFR memorisation-control arm

## Answer

**There is no number of EGFR documents that detects a 5 pp gap at 80% power.** The constraint is the ALK arm, which ChEMBL 37 caps at 47 documents under the planned record definition and 113 under the widest defensible one. Using every available document in both arms (ALK 113, EGFR 153) reaches 0.73 power under the mildest plausible clustering and 0.50 under moderate clustering.

Simulated under the analysis plan actually proposed: pooled record-level accuracy, interval by bootstrap over documents. 2,500 simulated experiments per cell, seed 20261230. Accuracy is centred on a 90% midpoint (ALK = mid − gap/2, EGFR = mid + gap/2).

EGFR documents are drawn stratum-matched to ALK's mix (17% OA / 23% manuscript / 60% patent) so a measured gap is not confounded by stratum. Records per document come from the empirical ChEMBL distribution.

## A correction that has to come first: the planned test over-rejects

The percentile bootstrap over documents does not hold its nominal 5% size at these sample sizes. Simulated Type I error with a true gap of zero:

| Configuration | ICC 0.00 | ICC 0.05 | ICC 0.10 | ICC 0.20 | ICC 0.30 |
|---|---:|---:|---:|---:|---:|
| ALK 47 / EGFR 50 — IC50 '=' only, as planned | 0.060 | 0.073 | 0.076 | 0.081 | 0.083 |
| ALK 68 / EGFR 50 — IC50+Ki+Kd+EC50, any relation, incl. fusion targets | 0.063 | 0.069 | 0.073 | 0.082 | 0.087 |
| ALK 68 / EGFR 153 — widened ALK incl. fusion targets, all EGFR | 0.061 | 0.073 | 0.076 | 0.074 | 0.084 |
| ALK 113 / EGFR 153 — every available document | 0.058 | 0.062 | 0.068 | 0.069 | 0.071 |

Each cell is 10,000 simulated experiments with 1,000 bootstrap resamples, both arms at 90% true accuracy. The test resamples documents within each arm and rejects when the 95% percentile interval for the gap excludes zero. The design is specified in DECISIONS.md, D0.24.

Against a nominal 0.05, the test rejects at 0.062–0.087 across the clustered cells, highest at ALK 68 / EGFR 50 with ICC 0.30. Without clustering it rejects at 0.058–0.063. The power figures below therefore use a **size-calibrated** test, which simulates its own null and does not read this table. A real analysis would need a BCa or studentized bootstrap, with its size checked the same way.

## Power to detect a 5% gap

| Configuration | ICC 0.05 | ICC 0.10 | ICC 0.20 | ICC 0.30 |
|---|---:|---:|---:|---:|
| ALK 47 / EGFR 50 — IC50 '=' only, as planned | 0.37 | 0.23 | 0.16 | 0.11 |
| ALK 68 / EGFR 50 — IC50+Ki+Kd+EC50, any relation, incl. fusion targets | 0.48 | 0.29 | 0.16 | 0.11 |
| ALK 68 / EGFR 153 — widened ALK incl. fusion targets, all EGFR | 0.60 | 0.36 | 0.21 | 0.14 |
| ALK 113 / EGFR 153 — every available document | 0.73 | 0.50 | 0.32 | 0.20 |

## Smallest gap the arm can actually detect at 80% power

| Configuration | ICC 0.05 | ICC 0.10 | ICC 0.20 | ICC 0.30 |
|---|---:|---:|---:|---:|
| ALK 47 / EGFR 50 — IC50 '=' only, as planned | 9 pp | 13 pp | 16 pp | >16 pp |
| ALK 68 / EGFR 50 — IC50+Ki+Kd+EC50, any relation, incl. fusion targets | 9 pp | 11 pp | 16 pp | >16 pp |
| ALK 68 / EGFR 153 — widened ALK incl. fusion targets, all EGFR | 7 pp | 9 pp | 13 pp | 16 pp |
| ALK 113 / EGFR 153 — every available document | 7 pp | 9 pp | 11 pp | 13 pp |

Read this as the claim the arm can support. At the recommended configuration the honest statement is *"no memorisation effect larger than about 9–11 points"*, not *"no 5-point effect"*.

## The ALK arm's own accuracy interval — the data-quality statement

Half-width of the 95% document-bootstrap interval on ALK accuracy. This is the number attached to the published dataset, and it is a much easier target than the gap test:

| ICC | ALK 47 docs | ALK 68 docs | ALK 113 docs |
|---|---:|---:|---:|
| 0.05 | ±3.4 pp | ±3.0 pp | ±2.4 pp |
| 0.10 | ±4.5 pp | ±3.9 pp | ±3.3 pp |
| 0.20 | ±6.1 pp | ±5.2 pp | ±4.3 pp |
| 0.30 | ±7.2 pp | ±6.1 pp | ±5.3 pp |

The brief accepts ±5 pp for the data-quality statement. That is met at 47 documents only if ICC is below roughly 0.15, and at 113 documents for every ICC up to 0.30. Widening the ALK arm buys the headline claim directly, which is a stronger reason to widen it than the gap test is.

