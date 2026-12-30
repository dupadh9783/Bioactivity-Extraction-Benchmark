# Bioactivity extraction benchmark — Phase 0 feasibility report

**Status: closed at the end of Phase 0. No API tokens were spent. Total cost: $0.**

This repository contains a feasibility analysis for a benchmark that was not
built. The analysis is the result. It establishes that the study as designed
cannot measure what it would need to measure, and quantifies by how much.

Everything below was measured against pinned data sources and is reproducible
from the scripts in `scripts/`. Design choices and rejected alternatives are
recorded in [DECISIONS.md](DECISIONS.md); verified upstream facts, with dates, in
[docs/sources.md](docs/sources.md); measurements in `results/phase0/`.

---

## What this result is, and what it is not

**This is a negative result about measurability, not about LLM extraction.**

Nothing here shows that automated extraction of bioactivity data is inaccurate.
No extraction was run and no accuracy was measured. What Phase 0 establishes is
that *this design, against the data that currently exists, cannot establish how
accurate extraction is* — because it cannot rule out the one failure mode that
would make a measured accuracy meaningless.

Read as "LLMs extract bioactivity data badly", this report says something it does not support. Read as "here is what the curated-reference approach can and
cannot resolve, measured", it says what it means.

## Findings that transfer

Most of what follows is specific to ALK, EGFR and ChEMBL 37. These four are not,
and are the reason this analysis is worth publishing at all:

1. **Patents, not papers, are where this data lives** — 87–88% of the labeled
   records for the two largest targets — and patent full text is reachable only
   through an undocumented endpoint. Any plan scoped to open-access journal
   articles is scoped to a small minority of the data. (§1)
2. **PMC's bulk distribution was retired in August 2026.** Licence and
   author-manuscript status are now per-article metadata, not directory paths.
   Pipelines that sort documents by path need rewriting, not reconfiguring. (§2)
3. **BindingDB is not independent of ChEMBL** — 71% of its values for these
   targets are ChEMBL re-imports. Treating the two as independent standards
   manufactures false confidence. (§3)
4. **The percentile bootstrap over documents over-rejects badly** at these sample
   sizes — 7–12% against a nominal 5%. This applies to any study that clusters
   by document, which is any study of this shape. (§7)

---

## The question

How accurately does an LLM extract quantitative bioactivity data — compound
structures and their measured potency — from primary medicinal-chemistry
literature?

The design: take documents that expert curators have already read and recorded
in ChEMBL, extract the same documents automatically, and compare. Agreement with
the curated record gives a measured error rate. Apply the validated extractor to
documents no database curates, and publish the resulting dataset with that error
rate attached.

The reason to want it: curated bioactivity databases lag the literature by years
and cover a fraction of it. If extraction were accurate enough, the uncurated
remainder could be opened up cheaply. The question is whether "accurate enough"
is reachable and measurable.

Phase 0 was scoped to answer the measurability half before spending anything.

---

## What Phase 0 established

### 1. Patents are where the data is, and patent text has no supported bulk source

This is the finding most likely to matter to anyone attempting this work, and it
was not anticipated by the design.

Patents supply **88% of ALK's and 87% of EGFR's retrievable labeled records**.
The journal strata — open-access articles and author manuscripts, the obvious
safe scope for a reproducible project — are a small minority of the available
data for every viable target.

And **SureChEMBL's bulk distribution contains no patent text at all**: only
compound-to-patent annotations and bibliographic metadata. This is easy to
discover late, because the bulk files are large, well documented, and look like
what you want until you read them.

Patent text *is* available from SureChEMBL's **undocumented** REST API
(`GET /api/patent/get_patent/{ucid}`), which returns description and claims with
table markup intact — verified live on `US-8592440-B2`: 54,572 characters of
description, 10 tables, 115 table rows preserved. Table structure surviving
matters more than it sounds, because structure-activity data lives in tables; an
endpoint that flattened them would be useless here.

The consequence for project design: the stratum carrying ~87% of the data rests
on an endpoint with no documentation, no versioning and no stability guarantee.
That is a live dependency risk for anyone building on it, and a reason to budget
for the endpoint changing underneath you.

### 2. Two further data-access assumptions were already stale

Both verified live rather than assumed:

- **PMC's bulk distribution was retired in August 2026.** `oa_file_list.csv`,
  the per-licence manifests, the `oa_comm` / `oa_noncomm` / `manuscript`
  directory trees and the OA Web Service (`oa.fcgi`) all return 404. PMC now
  publishes a single S3 bucket, `pmc-oa-opendata`, in which every article
  version is a prefix and **licence and author-manuscript status are per-article
  metadata flags rather than directory locations**. Any pipeline that sorted
  documents by directory path needs rewriting, not reconfiguring.
- **The NCBI ID Converter API is unnecessary.** `PMC-ids.csv.gz` is
  authoritative, covers all of PMC, needs no rate limiting, and additionally
  carries journal title, year and DOI.

The PMC index built from the current interfaces: **9,649,243 article versions,
9,482,117 distinct PMCIDs**, 9,050,234 with a PMID, 1,054,212 author manuscripts
(snapshot 2026-12-30).

### 3. BindingDB is not an independent reference standard

BindingDB was intended as a second, independent source of curated values. It is
largely not one. Across the eight candidate targets, **62,399 of 87,728 activity
values — 71% — are re-imported from ChEMBL**. Only **3,632** come from
BindingDB's own literature curation.

Any agreement between the two databases is therefore mostly agreement of ChEMBL
with itself. Using them as independent standards, or averaging them, would
manufacture false confidence in a reference standard.

Separating the independent fraction requires the `Curation/DataSource` column,
which is easy to miss and is not mentioned in most descriptions of the dataset.
Anyone using BindingDB as a cross-check on ChEMBL should filter on it first and
see how much data survives — here, 4%. The full breakdown across all 3,247,008
rows of the distribution is in
[`results/phase0/p0_02_extract_bindingdb.log`](results/phase0/p0_02_extract_bindingdb.log).

### 4. No target reaches the record count the design needed

The design called for roughly 2,000 labeled records per target. Measured against
ChEMBL 37:

| Target | Retrievable labeled records (exact IC50) | From patents |
|---|---:|---:|
| EGFR | 6,358 | 87% |
| ALK | 1,367 | 88% |
| CYP3A4 | 1,316 | 67% |
| CYP2D6 | 600 | 69% |
| CYP2C9 | 555 | 54% |
| ACHE | 391 | 27% |
| CA2 | 205 | 81% |
| HPSE | 90 | 0% |

Two consequences beyond the headline. **The journal-only strata reach 2,000
records for no target at all**, so a study restricted to open-access journal
articles has no viable target — this is §1 restated as a number. And **HPSE, the
most appealing target on novelty grounds, is dead**: 506 records in all of
ChEMBL, 90 of them retrievable. Novelty and data availability pull against each
other, which is intrinsic to the problem rather than an accident of this target
list.

### 5. The reference standard is thinner than its headline counts suggest

ChEMBL document counts in the common summary form count documents contributing
*any* activity record. Documents actually carrying extractable exact-IC50
records are far fewer — **ALK 47 rather than 113, EGFR 153 rather than 267**.

The record counts are unaffected. The document counts are what drive precision,
because accuracy has to be bootstrapped over documents rather than records: two
extractions from the same paper are not independent evidence. A project sized
off record counts will overestimate its own precision, and this discrepancy is
not visible unless you query for it specifically.

Widening the record definition to IC50, Ki, Kd and EC50 including censored values
raises ALK to **68 documents / 1,996 records**, and that is the ceiling. Adding
ALK fusion constructs (EML4-ALK, NPM-ALK) moves it from 47 to 49.

### 6. The memorisation control cannot be run

This is what closed the project.

The concern the control addresses: a model may reproduce structure-activity data
it memorised during training rather than reading it from the document in front of
it. Measured accuracy would then be partly recall, and would not transfer to the
uncurated literature the dataset is drawn from — which is precisely the data the
project exists to produce. The check is to compare accuracy on a heavily
published target (EGFR) against a less published one (ALK) and look for a gap.

**No number of EGFR documents detects a 5-percentage-point gap at 80% power.**
The constraint is the ALK arm, which cannot be grown past 68 documents. Even
using every available document in both arms:

**Power to detect a 5 pp gap** (0.80 is the conventional target):

| Configuration | ICC 0.05 | ICC 0.10 | ICC 0.20 | ICC 0.30 |
|---|---:|---:|---:|---:|
| ALK 47 / EGFR 50 (as designed) | 0.37 | 0.23 | 0.16 | 0.11 |
| ALK 68 / EGFR 153 | 0.60 | 0.36 | 0.21 | 0.14 |
| ALK 113 / EGFR 153 (everything) | 0.73 | 0.50 | 0.32 | 0.20 |

**Smallest gap actually detectable at 80% power:**

| Configuration | ICC 0.05 | ICC 0.10 | ICC 0.20 | ICC 0.30 |
|---|---:|---:|---:|---:|
| ALK 47 / EGFR 50 (as designed) | 9 pp | 13 pp | 16 pp | >16 pp |
| ALK 68 / EGFR 153 | 7 pp | 9 pp | 13 pp | 16 pp |
| ALK 113 / EGFR 153 (everything) | 7 pp | 9 pp | 11 pp | 13 pp |

ICC is the intraclass correlation of extraction accuracy within a document — how
much the errors on one paper cluster together. It is unknown until measured, and
it determines which column applies.

So the arm could support *"no memorisation effect larger than about 9–11
points"*. It cannot support *"no 5-point effect"*. A 9-point memorisation effect
is large enough to invalidate the dataset's error rate, which means the control
cannot rule out the failure it exists to rule out.

This was simulated under the analysis actually planned — pooled record-level
accuracy, interval by bootstrap over documents, records per document drawn from
the empirical ChEMBL distribution, EGFR documents stratum-matched to ALK's mix —
rather than by applying a design-effect correction to a formula. 2,500 simulated
experiments per cell.

### 7. The planned statistical test over-rejects

Found while checking the above, and recorded separately because it applies to any
study that clusters by document rather than by record.

The percentile bootstrap over documents does not hold its nominal 5% size at
these sample sizes. Against a true gap of zero it rejects **7–12% of the time**,
worst where clustering is strong and documents are few — exactly this regime.
Every power figure above is therefore computed for a size-calibrated test. A real
analysis would need a BCa or studentized bootstrap; the naive version would have
reported roughly half again as much confidence as it had earned.

---

## Why the project stopped here

The dataset was to be published with a measured error rate attached. That error
rate is only meaningful if it transfers to the uncurated documents the dataset is
drawn from, and it only transfers if memorisation is ruled out. The available
data cannot rule it out at a useful resolution, and **no amount of money fixes
that** — the binding constraint is the number of ALK documents ChEMBL has
curated, not the budget. The $20 ceiling was never reached; the plan came to
$16.52.

Continuing would have produced a dataset carrying a precise-looking error rate
that could not be defended, which is worse than no dataset. Phase 0 was scoped
specifically to surface that before any money was spent, and it did.

What would make the study viable, for anyone picking it up:

- **A target pair with more curated documents on both sides.** The method is
  sound; ALK and EGFR are simply too thin. A gene family rather than a single
  protein reaches further — the EGFR family gives 7,340 records across 294
  documents, VEGFR 5,462 across 262 — at the cost of assay heterogeneity that
  would need its own handling.
- **Hand-labelling a document sample**, removing the dependence on what curators
  happened to record. Expensive in time rather than tokens, and the obvious route
  for a project with more of the former than the latter.
- **A different memorisation control.** The published-volume contrast is weak
  because it needs two matched arms, and §6 is the cost of that. A
  within-document control needs only one — comparing accuracy on values that do
  and do not appear in the abstract, or on documents before and after a training
  cutoff. If one finding here changes how someone designs this study, it should
  probably be this one.

---

## Reproducing the analysis

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
bash scripts/p0_00_fetch_chembl.sh     # ~5.8 GB, SHA256-verified, resumable
bash scripts/p0_00_chembl_unpack.sh
bash scripts/p0_00_fetch_sources.sh    # BindingDB + PMC index inputs
.venv/bin/python scripts/p0_01_build_pmc_index.py
.venv/bin/python scripts/p0_02_extract_bindingdb.py
.venv/bin/python scripts/p0_03_chembl_overlap.py
.venv/bin/python scripts/p0_04_bindingdb_overlap.py
.venv/bin/python scripts/p0_05_summary_table.py
.venv/bin/python scripts/p0_07_family_option.py
.venv/bin/python scripts/p0_08_power_egfr_control.py
.venv/bin/python scripts/p0_09_budget_revised.py
```

No step contacts a model API. `data/` is gitignored and regenerable from the
pinned sources in `src/bxb/config.py`.

Pinned sources: **ChEMBL 37** (prepared 2026-05-01, SHA256
`33c20374…c290d281`), **BindingDB 202612** (files dated 2026-12-10), **PMC
snapshot 2026-12-30** (S3 inventory `2026-12-30T01-00Z`). Seed 20261230
throughout.

**One caveat on exact reproduction.** ChEMBL and BindingDB are versioned
releases, so every figure derived from them reproduces exactly. PMC is not: its
S3 inventory reports are retained upstream for only 30 days, so the pinned
`2026-12-30T01-00Z` snapshot becomes unfetchable around 2027-01-29. The fetch
script resolves the snapshot from the bucket's own manifest rather than
hardcoding part keys, and falls back to the newest available while saying so, so
a later run reproduces the *method* exactly and the PMC article counts
approximately — the bucket only grows. Nothing in the two findings that closed
the project (§6, §7) depends on the PMC counts.

The ChEMBL totals in `results/phase0/phase0_table.md` were cross-checked against
the ChEMBL web API — an independent code path over the same release —
reproducing the API's count exactly for six of eight targets and to within 11
records for the other two (the gaps being rows with null `standard_value`, which
the local query excludes and the API does not).

## Layout

| Path | Contents |
|---|---|
| `DECISIONS.md` | Every non-trivial choice: what was chosen, what was rejected, why |
| `docs/sources.md` | Verified upstream facts with dates, including the retired interfaces |
| `results/phase0/` | Measurements, power analysis, budget estimate |
| `scripts/` | Phase 0 analysis, numbered in execution order |
| `src/bxb/` | Pinned source versions, target definitions, cost model |
