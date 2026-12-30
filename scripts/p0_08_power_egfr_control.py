"""Phase 0, step 8: power for the EGFR memorisation-control arm.

The question: how many EGFR documents are needed to detect a 5-percentage-point
EGFR-minus-ALK accuracy gap at 80% power, given that accuracy is measured on
records but inference is clustered by document?

The short answer is that no number of EGFR documents achieves it. The binding
constraint is the ALK arm, which ChEMBL 37 caps at 47-113 documents depending on
how a labeled record is defined, and the comparison cannot be more precise than
its smaller arm.

Why this is not a textbook two-proportion calculation
-----------------------------------------------------
Records are nested in documents, and whether the extractor reads a given
document correctly is largely a property of that document - its table markup,
its layout, whether its data sits in prose or in a figure. Record-level outcomes
within a document are therefore strongly correlated, and the effective sample
size is much closer to the document count than to the record count. The analysis
plan bootstraps by document, so this simulates that estimator directly rather
than applying a design-effect correction to a closed-form formula.

Two features of the corpus make it worse than a document count alone suggests:

  * Records per document are severely skewed (ALK: median 10, mean 29,
    max 266), so a handful of dense patents dominate any record-weighted
    estimate and inflate the bootstrap variance.
  * 28 of ALK's 47 labeled documents are patents, carrying 1,208 of its 1,367
    records - 88%.

Parameterisation
----------------
Accuracy is centred on a 90% midpoint: ALK = 0.90 - gap/2, EGFR = 0.90 + gap/2.
An earlier version fixed ALK at 0.90 and raised EGFR, which silently capped the
detectable gap at 10 points because accuracy cannot exceed 1. The midpoint form
leaves headroom in both directions and is the standard way to state a two-sided
minimum detectable effect.

Document d has latent accuracy p_d ~ Beta(a, b) with the arm's mean and
intraclass correlation rho, where rho = 1 / (1 + a + b) for the beta-binomial.
Its record count n_d is drawn from the empirical ChEMBL distribution for its
stratum. Successes are Binomial(n_d, p_d). EGFR documents are drawn
stratum-matched to ALK's mix, so a measured gap is not confounded by stratum.

rho is unknown until the pilot measures it, so every result is reported across a
range of it. Estimating rho is a named Phase 4 deliverable.
"""

from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bxb import config  # noqa: E402

RNG_SEED = config.RANDOM_SEED

MIDPOINT = 0.90       # ALK = MIDPOINT - gap/2, EGFR = MIDPOINT + gap/2
GAP = 0.05            # the gap the brief asks to detect
ALPHA = 0.05
TARGET_POWER = 0.80

N_SIM = 2500

ICCS = (0.05, 0.10, 0.20, 0.30)
GAP_LADDER = (0.05, 0.07, 0.09, 0.11, 0.13, 0.16)

STRATA = ("oa_journal", "author_ms", "patent")

# (n_alk_docs, n_egfr_docs, label). ALK arm sizes correspond to how a labeled
# record is defined - see results/phase0/records_per_document.json.
CONFIGS = (
    (47, 50, "ALK 47 / EGFR 50 — IC50 '=' only, as planned"),
    (68, 50, "ALK 68 / EGFR 50 — IC50+Ki+Kd+EC50, any relation, incl. fusion targets"),
    (68, 153, "ALK 68 / EGFR 153 — widened ALK incl. fusion targets, all EGFR"),
    (113, 153, "ALK 113 / EGFR 153 — every available document"),
)

# Type I error of the planned test, specified in DECISIONS.md D0.24: the same
# configurations and ICCs as the power tables, plus ICC 0 as a reference.
TYPE_I_ICCS = (0.0, *ICCS)
TYPE_I_N_SIM = 10_000
TYPE_I_N_BOOT = 1_000


def clamp(v: float) -> float:
    return min(max(v, 0.02), 0.98)


def beta_params(mean: float, icc: float) -> tuple[float, float]:
    s = (1.0 - icc) / icc
    return mean * s, (1.0 - mean) * s


def simulate_arm(rng, counts_pool, n_docs, mean, icc):
    n_d = rng.choice(counts_pool, size=n_docs, replace=True)
    if icc <= 0:
        p_d = np.full(n_docs, mean)
    else:
        a, b = beta_params(clamp(mean), icc)
        p_d = rng.beta(a, b, size=n_docs)
    return rng.binomial(n_d, p_d), n_d


def _diff_draws(rng, alk_pool, egfr_pool, n_alk, n_egfr, gap, icc, n_sim):
    a_mean, e_mean = clamp(MIDPOINT - gap / 2), clamp(MIDPOINT + gap / 2)
    out = np.empty(n_sim)
    for i in range(n_sim):
        x1, n1 = simulate_arm(rng, alk_pool, n_alk, a_mean, icc)
        x2, n2 = simulate_arm(rng, egfr_pool, n_egfr, e_mean, icc)
        out[i] = x2.sum() / max(n2.sum(), 1) - x1.sum() / max(n1.sum(), 1)
    return out


def size_calibrated_power(rng, alk_pool, egfr_pool, n_alk, n_egfr, gap, icc,
                          n_sim=N_SIM):
    """Power of a test calibrated to exactly 5% size.

    Critical values are the percentiles of the statistic's own null
    distribution, so 5% means 5%. This is an upper bound on any real procedure,
    which must estimate that null rather than be handed it. The naive percentile
    bootstrap over documents - the estimator the analysis plan names - instead
    over-rejects here (see type_i_error), so its apparent power is partly false positives.
    """
    null = _diff_draws(rng, alk_pool, egfr_pool, n_alk, n_egfr, 0.0, icc, n_sim)
    lo, hi = np.quantile(null, [ALPHA / 2, 1 - ALPHA / 2])
    alt = _diff_draws(rng, alk_pool, egfr_pool, n_alk, n_egfr, gap, icc, n_sim)
    return float(np.mean((alt < lo) | (alt > hi)))


def bootstrap_accuracy(rng, x, n, n_boot):
    """Pooled record accuracy over n_boot resamples of whole documents."""
    idx = rng.integers(0, len(n), size=(n_boot, len(n)), dtype=np.uint16)
    return x[idx].sum(axis=1) / np.maximum(n[idx].sum(axis=1), 1)


def type_i_error(alk_pool, egfr_pool, n_alk, n_egfr, icc,
                 n_sim=TYPE_I_N_SIM, n_boot=TYPE_I_N_BOOT):
    """How often the planned test rejects when the true gap is zero.

    Documents are resampled within each arm, and the test rejects when the 95%
    percentile interval for the EGFR-minus-ALK gap excludes zero. Each cell has
    its own generator, so results do not depend on the order cells run in and
    cannot disturb the power figures.
    """
    rng = np.random.default_rng(
        [RNG_SEED, n_alk, n_egfr, int(round(icc * 100))])
    rejected = 0
    for _ in range(n_sim):
        x1, n1 = simulate_arm(rng, alk_pool, n_alk, MIDPOINT, icc)
        x2, n2 = simulate_arm(rng, egfr_pool, n_egfr, MIDPOINT, icc)
        diff = (bootstrap_accuracy(rng, x2, n2, n_boot)
                - bootstrap_accuracy(rng, x1, n1, n_boot))
        lo, hi = np.quantile(diff, [ALPHA / 2, 1 - ALPHA / 2])
        rejected += bool(lo > 0 or hi < 0)
    return rejected / n_sim


def ci_halfwidth(rng, pool, n_docs, mean, icc, n_sim=800, n_boot=400):
    widths = []
    for _ in range(n_sim):
        x, n = simulate_arm(rng, pool, n_docs, mean, icc)
        idx = rng.integers(0, n_docs, size=(n_boot, n_docs))
        acc = x[idx].sum(axis=1) / np.maximum(n[idx].sum(axis=1), 1)
        lo, hi = np.quantile(acc, [ALPHA / 2, 1 - ALPHA / 2])
        widths.append((hi - lo) / 2)
    return float(np.mean(widths)) * 100


def build_pools(rng):
    alk = json.loads((config.INTERIM / "recs_per_doc_ALK.json").read_text())
    egfr = json.loads((config.INTERIM / "recs_per_doc_EGFR.json").read_text())
    alk_pool = np.array([n for s in STRATA for n in alk[s]], dtype=int)
    frac = {s: len(alk[s]) / sum(len(alk[t]) for t in STRATA) for s in STRATA}
    parts = [
        rng.choice(np.array(egfr[s], dtype=int),
                   size=max(1, int(round(frac[s] * 1000))), replace=True)
        for s in STRATA
    ]
    return alk_pool, np.concatenate(parts), frac


def main() -> None:
    rng = np.random.default_rng(RNG_SEED)
    alk_pool, egfr_pool, frac = build_pools(rng)

    out: list[str] = []
    w = out.append
    w("# Phase 0 — power for the EGFR memorisation-control arm")
    w("")
    w("## Answer")
    w("")
    w("**There is no number of EGFR documents that detects a 5 pp gap at 80% "
      "power.** The constraint is the ALK arm, which ChEMBL 37 caps at 47 "
      "documents under the planned record definition and 113 under the widest "
      "defensible one. Using every available document in both arms "
      "(ALK 113, EGFR 153) reaches {best_mild:.2f} power under the mildest "
      "plausible clustering and {best_moderate:.2f} under moderate "
      "clustering.")
    answer_line = len(out) - 1  # filled in once the power table is computed
    w("")
    w(f"Simulated under the analysis plan actually proposed: pooled "
      f"record-level accuracy, interval by bootstrap over documents. "
      f"{N_SIM:,} simulated experiments per cell, seed {RNG_SEED}. Accuracy is "
      f"centred on a {MIDPOINT:.0%} midpoint (ALK = mid − gap/2, "
      f"EGFR = mid + gap/2).")
    w("")
    w(f"EGFR documents are drawn stratum-matched to ALK's mix "
      f"({frac['oa_journal']:.0%} OA / {frac['author_ms']:.0%} manuscript / "
      f"{frac['patent']:.0%} patent) so a measured gap is not confounded by "
      f"stratum. Records per document come from the empirical ChEMBL "
      f"distribution.")
    w("")

    w("## A correction that has to come first: the planned test over-rejects")
    w("")
    w("The percentile bootstrap over documents does not hold its nominal 5% "
      "size at these sample sizes. Simulated Type I error with a true gap of "
      "zero:")
    w("")
    w("| Configuration | "
      + " | ".join(f"ICC {i:.2f}" for i in TYPE_I_ICCS) + " |")
    w("|---|" + "---:|" * len(TYPE_I_ICCS))
    cells_i = [(a, e, i) for a, e, _ in CONFIGS for i in TYPE_I_ICCS]
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) // 2)) \
            as pool:
        futures = [pool.submit(type_i_error, alk_pool, egfr_pool, *c)
                   for c in cells_i]
        type_i_res = {c: f.result() for c, f in zip(cells_i, futures)}
    for n_alk, n_egfr, label in CONFIGS:
        cells = [f"{type_i_res[(n_alk, n_egfr, i)]:.3f}" for i in TYPE_I_ICCS]
        w(f"| {label} | " + " | ".join(cells) + " |")
        print(f"  type I {label}: " + "  ".join(cells), flush=True)
    w("")
    clustered = {c: v for c, v in type_i_res.items() if c[2] > 0}
    unclustered = [v for c, v in type_i_res.items() if c[2] == 0]
    worst = max(clustered, key=clustered.get)
    w(f"Each cell is {TYPE_I_N_SIM:,} simulated experiments with "
      f"{TYPE_I_N_BOOT:,} bootstrap resamples, both arms at "
      f"{MIDPOINT:.0%} true accuracy. The test resamples documents within each "
      f"arm and rejects when the 95% percentile interval for the gap excludes "
      f"zero. The design is specified in DECISIONS.md, D0.24.")
    w("")
    w(f"Against a nominal {ALPHA:.2f}, the test rejects at "
      f"{min(clustered.values()):.3f}–{max(clustered.values()):.3f} across the "
      f"clustered cells, highest at ALK {worst[0]} / EGFR {worst[1]} with ICC "
      f"{worst[2]:.2f}. Without clustering it rejects at "
      f"{min(unclustered):.3f}–{max(unclustered):.3f}. The power figures below "
      f"therefore use a **size-calibrated** test, which simulates its own null "
      f"and does not read this table. A real analysis would need a BCa or "
      f"studentized bootstrap, with its size checked the same way.")
    w("")

    w(f"## Power to detect a {GAP:.0%} gap")
    w("")
    w("| Configuration | " + " | ".join(f"ICC {i:.2f}" for i in ICCS) + " |")
    w("|---|" + "---:|" * len(ICCS))
    power_res = {}
    for n_alk, n_egfr, label in CONFIGS:
        cells = []
        for icc in ICCS:
            pw = size_calibrated_power(rng, alk_pool, egfr_pool, n_alk,
                                       n_egfr, GAP, icc)
            power_res[(n_alk, n_egfr, icc)] = pw
            cells.append(f"{pw:.2f}{' ✅' if pw >= TARGET_POWER else ''}")
        w(f"| {label} | " + " | ".join(cells) + " |")
        print(f"  power {label}: " + "  ".join(
            f"{i:.2f}→{power_res[(n_alk, n_egfr, i)]:.2f}" for i in ICCS),
            flush=True)
    w("")

    n_alk, n_egfr, _ = CONFIGS[-1]
    out[answer_line] = out[answer_line].format(
        best_mild=power_res[(n_alk, n_egfr, 0.05)],
        best_moderate=power_res[(n_alk, n_egfr, 0.10)])

    w("## Smallest gap the arm can actually detect at 80% power")
    w("")
    w("| Configuration | " + " | ".join(f"ICC {i:.2f}" for i in ICCS) + " |")
    w("|---|" + "---:|" * len(ICCS))
    mde_res = {}
    for n_alk, n_egfr, label in CONFIGS:
        cells = []
        for icc in ICCS:
            found = None
            for g in GAP_LADDER:
                if size_calibrated_power(rng, alk_pool, egfr_pool, n_alk,
                                         n_egfr, g, icc,
                                         n_sim=1500) >= TARGET_POWER:
                    found = g
                    break
            mde_res[(n_alk, n_egfr, icc)] = found
            cells.append(f"{found * 100:.0f} pp" if found else ">16 pp")
        w(f"| {label} | " + " | ".join(cells) + " |")
        print(f"  MDE {label}: " + "  ".join(
            f"{i:.2f}→{mde_res[(n_alk, n_egfr, i)]}" for i in ICCS), flush=True)
    w("")
    w("Read this as the claim the arm can support. At the recommended "
      "configuration the honest statement is *\"no memorisation effect larger "
      "than about 9–11 points\"*, not *\"no 5-point effect\"*.")
    w("")

    w("## The ALK arm's own accuracy interval — the data-quality statement")
    w("")
    w("Half-width of the 95% document-bootstrap interval on ALK accuracy. This "
      "is the number attached to the published dataset, and it is a much easier "
      "target than the gap test:")
    w("")
    w("| ICC | ALK 47 docs | ALK 68 docs | ALK 113 docs |")
    w("|---|---:|---:|---:|")
    for icc in ICCS:
        cells = [f"±{ci_halfwidth(rng, alk_pool, n, MIDPOINT, icc):.1f} pp"
                 for n in (47, 68, 113)]
        w(f"| {icc:.2f} | " + " | ".join(cells) + " |")
        print(f"  ALK CI ICC {icc:.2f}: " + " ".join(cells), flush=True)
    w("")
    w("The brief accepts ±5 pp for the data-quality statement. That is met at "
      "47 documents only if ICC is below roughly 0.15, and at 113 documents "
      "for every ICC up to 0.30. Widening the ALK arm buys the headline claim "
      "directly, which is a stronger reason to widen it than the gap test is.")
    w("")

    path = config.RESULTS / "phase0" / "power_egfr_control.md"
    path.write_text("\n".join(out) + "\n")
    print(f"\nwrote {path}")

    json.dump(
        {"power": {f"alk{a}_egfr{e}_icc{i}": v
                   for (a, e, i), v in power_res.items()},
         "mde": {f"alk{a}_egfr{e}_icc{i}": v
                 for (a, e, i), v in mde_res.items()},
         "type_i_error": {f"alk{a}_egfr{e}_icc{i}": v
                          for (a, e, i), v in type_i_res.items()}},
        open(config.RESULTS / "phase0" / "power_egfr_control.json", "w"),
        indent=2,
    )


if __name__ == "__main__":
    main()
