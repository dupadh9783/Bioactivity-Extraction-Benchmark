# Bioactivity extraction benchmark — Phase 0 feasibility report

**Status: closed at the end of Phase 0. No API tokens were spent. Total cost: $0.**

This repository contains a feasibility analysis for a benchmark that was not
built. The analysis is the result. It establishes that the study as designed
cannot be run at the precision it would need, and it quantifies by how much.

Everything below was measured against pinned data sources and is reproducible
from the scripts in `scripts/`. Design choices and rejected alternatives are
recorded in [DECISIONS.md](DECISIONS.md); verified upstream facts, with dates, in
[docs/sources.md](docs/sources.md); measurements in `results/phase0/`.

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

### 1. Three of the design's data-access assumptions were already stale

The project was specified against interfaces that no longer exist. Each was
verified live, not assumed:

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
- **SureChEMBL's bulk distribution contains no patent text at all** — only
  compound-to-patent annotations and bibliographic metadata. Its *undocumented*
  REST API does return description and claims with table markup intact
  (verified on `US-8592440-B2`: 54,572 characters of description, 10 tables, 115
  table rows preserved). This matters because patents turn out to carry most of
  the available data, so the whole patent stratum rests on an undocumented
  endpoint with no stability guarantee.

The PMC index built from the current interfaces: **9,649,243 article versions,
9,482,117 distinct PMCIDs**, 9,050,234 with a PMID, 1,054,212 author manuscripts
(snapshot 2026-12-30).

### 2. BindingDB is not an independent reference standard

BindingDB was intended as a second, independent source of curated values. It
is largely not one. Across the eight candidate targets, **62,399 of 87,728
activity values — 71% — are re-imported from ChEMBL**. Only **3,632** come from
BindingDB's own literature curation.

Any agreement between the two databases is therefore mostly agreement of ChEMBL
with itself. Using them as independent standards, or averaging them, would
manufacture false confidence. Separating the independent fraction requires the
`Curation/DataSource` column, which is easy to miss and is not mentioned in most
descriptions of the dataset.

### 3. No target reaches the record count the design needed, and patents carry
the data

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

Two consequences. **The journal-only strata reach 2,000 records for no target at
all** — so a study restricted to open-access journal articles, the obvious safe
scope, has no viable target. And **HPSE, the most appealing target on
novelty grounds, is dead**: 506 records in all of ChEMBL, 90 of them retrievable.

The dependence on patents is the awkward finding. Patents are where the data is,
and patents are reachable only through the undocumented endpoint in §1.

### 4. The reference standard is thinner than its headline counts suggest

ChEMBL document counts in the common summary form count documents contributing
*any* activity record. Documents actually carrying extractable exact-IC50
records are far fewer — **ALK 47 rather than 113, EGFR 153 rather than 267**.
The record counts are unaffected; the document counts are what drive precision,
because accuracy has to be bootstrapped over documents rather than records. Two
extractions from the same paper are not independent evidence.

Widening the record definition to IC50, Ki, Kd and EC50 including censored
values raises ALK to **68 documents / 1,996 records**, and that is the ceiling.
Adding ALK fusion constructs (EML4-ALK, NPM-ALK) moves it from 47 to 49.

### 5. The memorisation control cannot be run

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

| Configuration | ICC 0.05 | ICC 0.10 | ICC 0.20 | ICC 0.30 |
|---|---:|---:|---:|---:|
| **Power at a 5 pp gap** | | | | |
| ALK 47 / EGFR 50 (as designed) | 0.37 | 0.23 | 0.16 | 0.11 |
| ALK 68 / EGFR 153 | 0.60 | 0.36 | 0.21 | 0.14 |
| ALK 113 / EGFR 153 (everything) | 0.73 | 0.50 | 0.32 | 0.20 |
| **Smallest gap detectable at 80% power** | | | | |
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

### 6. The planned statistical test over-rejects

Found while checking the above, and worth recording separately because it
applies to any study of this shape.

The percentile bootstrap over documents does not hold its nominal 5% size at
these sample sizes. Against a true gap of zero it rejects **7–12% of the time**,
worst where clustering is strong and documents are few — exactly this regime.
Every power figure above is therefore computed for a size-calibrated test. A
real analysis would need a BCa or studentized bootstrap, and the naive version
would have reported roughly half again as much confidence as it had earned.

---

## Why the project stopped here

The dataset was to be published with a measured error rate attached. That error
rate is only meaningful if it transfers to the uncurated documents the dataset is
drawn from, and it only transfers if memorisation is ruled out. The available
data cannot rule it out at a useful resolution, and no amount of money fixes
that — the binding constraint is the number of ALK documents ChEMBL has curated,
not the budget. The $20 ceiling was never reached; the plan came to $16.52.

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
  happened to record. Expensive in time rather than tokens, and the obvious
  route for a project with more of the former than the latter.
- **A different memorisation control.** The published-volume contrast is weak
  because it needs two matched arms. A within-document control — comparing
  accuracy on values that do and do not appear in the abstract, or on documents
  before and after a training cutoff — needs only one.

---

## Reproducing the analysis

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
bash data/raw/chembl/fetch.sh          # ~5.8 GB, SHA256-verified, resumable
bash scripts/p0_00_chembl_unpack_then_analyze.sh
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

Two figures in `results/phase0/phase0_table.md` were verified against an
independent code path: ChEMBL totals were cross-checked against the ChEMBL web
API, reproducing the API's count exactly for six of eight targets and to within
11 records for the other two (the gaps being rows with null `standard_value`,
which the local query excludes and the API does not).

## Layout

| Path | Contents |
|---|---|
| `DECISIONS.md` | Every non-trivial choice: what was chosen, what was rejected, why |
| `docs/sources.md` | Verified upstream facts with dates, including the retired interfaces |
| `prompts/project_brief.md` | The design as it stood when Phase 0 closed |
| `results/phase0/` | Measurements, power analysis, budget, run logs |
| `scripts/` | Phase 0 analysis, numbered in execution order |
| `src/bxb/` | Pinned source versions, target definitions, cost model |
