# Decisions

One entry per non-trivial choice: what was chosen, what was rejected, and why.
Maintained as the work proceeds. Entries are numbered so they can be cited from
the methods write-up.

---

## Phase 0 — Feasibility and target selection

### D0.1 — Reference-standard snapshots are pinned to specific releases, held locally

**Chosen.** ChEMBL **37** (prepared 2026-05-01, files dated 2026-05-29),
downloaded as `chembl_37_sqlite.tar.gz` and verified against the published
SHA256. BindingDB **202612** (files dated 2026-12-10), downloaded as the
complete TSV plus its `Bin`/`NoBin` split.

**Rejected.** Paging the ChEMBL web API, and the BindingDB REST API. Both return
whatever the server holds on the day they are called, so a number produced in
January could not be reproduced in March. Local dumps with recorded release
identifiers and checksums make every downstream figure re-derivable.

**Why it matters.** The brief requires a third party to reproduce every number.
That is only possible if the reference standard is a fixed artefact.

---

### D0.2 — PMC is enumerated from the S3 Cloud Service, because the interface the brief assumes no longer exists

**Chosen.** Reachability is determined from the daily **S3 inventory** of
`s3://pmc-oa-opendata`, snapshot **`2026-12-30T01-00Z`** (11 parts, 262 MB,
9,649,243 article-version rows, 9,482,117 distinct PMCIDs). The inventory parts
are archived in `data/raw/pmc/inventory/` because upstream retains them for only
30 days.

**Rejected / unavailable.** `oa_file_list.csv`, the per-licence
`oa_comm`/`oa_noncomm` manifests, the `manuscript/filelist.csv`, the
licence-partitioned FTP directory trees, and the PMC OA Web Service (`oa.fcgi`).
NLM announced their retirement on 2026-02-12 and completed it in August 2026.
All now return HTTP 404; this was verified directly, not assumed.

**Why it matters.** This is the largest deviation from the brief's assumptions.
It does not reduce what can be measured, but it changes *how* the strata are
defined — see D0.3. Details and verbatim sources are in `docs/sources.md`.

---

### D0.3 — Document strata are assigned from metadata flags, not from file location

**Chosen.** The brief's first two strata — "PMC Open Access Subset journal
articles" and "PMC Author Manuscript Collection" — are separated by the
`is_manuscript` flag in each article version's JSON metadata object, with the
non-empty `Manuscript Id` column of `PMC-ids.csv` as a cheap bulk proxy for the
Phase 0 counts.

**Rejected.** Separating them by directory, which is what the brief describes.
The new bucket holds commercial, non-commercial, other-licence and author
manuscript content under one undifferentiated set of `PMC<id>.<version>`
prefixes, with no licence or stratum in the path.

**Why it matters.** The distinction the brief cares about — published version
versus accepted manuscript, which differ in table formatting and supplementary
completeness — is preserved, and is now carried by an explicit flag rather than
inferred from a file path.

---

### D0.4 — PMID→PMCID mapping comes from the bulk cross-reference file, not the ID Converter API

**Chosen.** `PMC-ids.csv.gz` (snapshot 2026-12-30, 261 MB), parsed into a local
SQLite index of 9,482,117 bucket-resident PMCIDs, of which 9,050,234 carry a
PMID and 1,054,212 carry an author-manuscript identifier.

**Rejected.** The NCBI ID Converter API, which the brief specifies.

**Why.** The bulk file is authoritative, covers all of PMC rather than only the
open subsets, requires no rate limiting or API key, and additionally supplies
journal title, year and DOI — three of the six properties the Phase 1
representativeness check needs. Converting roughly 100,000 PMIDs through a
rate-limited API to obtain strictly less information would be slower and no more
correct.

---

### D0.5 — Targets are identified by UniProt accession, not by name or by ChEMBL target ID

**Chosen.** Each candidate is specified by its UniProt accession; ChEMBL target
IDs are resolved from the accession at query time and the resolved `pref_name`
is printed for visual checking. Headline figures are restricted to
`target_type = 'SINGLE PROTEIN'` and `organism = 'Homo sapiens'`, with every
other matching ChEMBL target reported alongside so the restriction is visible.

**Rejected.** Hard-coding ChEMBL target IDs, and matching on target names.
ChEMBL IDs would have to be taken on trust and can be reassigned between
releases; names match protein families, non-human orthologues and complexes,
which would silently inflate every count.

**Why it matters.** The accession is the only identifier ChEMBL and BindingDB
both carry, so it is the only basis on which the two candidate reference
standards can be compared on equal terms.

---

### D0.6 — Two extra calibration targets, chosen to contrast on assay homogeneity

**Chosen.** **EGFR** (P00533) and **carbonic anhydrase II** (P00918) as the two
calibration targets the brief asks for, with **acetylcholinesterase** (P22303)
reported as a third. EGFR is the canonical data-rich kinase but is measured by a
mixture of biochemical kinase assays and cell proliferation assays; CA-II is
data-rich and measured almost entirely by one stopped-flow readout.

**Rejected.** Picking the two largest targets by record count alone.

**Why.** The brief's second selection criterion is assay homogeneity. A pair
chosen to differ on exactly that axis shows what the criterion costs, rather
than only what "data-rich" looks like.

---

### D0.7 — BindingDB rows imported from ChEMBL are counted separately from BindingDB's own curation

**Chosen.** Every BindingDB figure is reported twice: over all sources, and
excluding rows whose `Curation/DataSource` is ChEMBL.

**Rejected.** Reporting BindingDB's headline totals as if they were independent
of ChEMBL, which is how the brief frames the comparison ("whose overlap with
open full text may simply be better").

**Why it matters.** Across the eight candidate targets, 62,399 of 87,728
BindingDB activity values — 71% — are imported from ChEMBL, and only 3,632 come
from BindingDB's own literature curation. Treating the two as alternative
reference standards without this split would double-count the same curation and
overstate what choosing BindingDB would add.

---

### D0.8 — Censoring convention established from the data, not assumed

**Chosen.** Relations are parsed from the text of BindingDB's affinity cells in
the combined `BindingDB_All` TSV, where they appear as a prefix inside the
numeric column. Across the whole file all 3,249,231 non-empty affinity cells
parsed, giving 2,595,874 exact values, 427,263 `>` and 226,094 `<`.

**Rejected.** Assuming a separate relation column, and relying on the
documentation, whose TSV-format page now returns 404.

**Why it matters.** As of late 2026 BindingDB additionally ships the file split
into `NoBin` (exact) and `Bin` (censored, as lower/upper bound column *pairs*).
Which file is read therefore changes what censoring looks like, and the
treatment of censored values is one of the judgement calls reserved for the
brief's author in Phase 5.

---

### D0.9 — ChEMBL figures cross-checked against an independent code path

**Chosen.** Every ChEMBL per-target total from the local SQLite dump was
re-derived through the ChEMBL web API before being reported. The two agree
exactly for six of the eight targets and to within 11 records for the other two;
the residual is rows with a null `standard_value`, which the SQL excludes and
the API does not.

**Rejected.** Reporting the SQL figures unchecked.

**Why it matters.** The whole Phase 0 recommendation rests on these counts, and
a silently wrong join — the wrong `tid`, a dropped stratum, a double-counted
activity — would not announce itself. The check cost one API call per target and
caught a real issue earlier in development (a `version = 1` join that made 49,359
PMCIDs look unreachable).

---

### D0.10 — Assay-confidence filtering reported, found redundant, and kept visible

**Chosen.** Figures are reported both unfiltered and restricted to
`confidence_score >= 8`, even though the two are identical for all eight targets.

**Why.** Restricting to human `SINGLE PROTEIN` targets already removes every
low-confidence assay: assays on those targets carry confidence 8 or 9 only, and
the weaker assignments live on `PROTEIN FAMILY` and `SELECTIVITY GROUP` targets
that D0.5's restriction excludes. Deleting the redundant column would hide the
fact that the check was made.

---

### D0.11 — Patent full text is retrieved from the SureChEMBL REST API, not its bulk files

**Chosen.** `GET /api/patent/get_patent/{ucid}`, which returns description and
claims with CALS/OASIS table markup intact (verified live: 10 tables, 115 rows,
255 cells in the documented example patent).

**Rejected.** The SureChEMBL bulk Parquet distribution, which the brief's phrase
"retrieved through SureChEMBL" would most naturally point at. It contains
compound-to-patent annotations and bibliographic metadata only — there is no
description, claims or abstract column anywhere in it, so it cannot support
value extraction.

**Why it matters.** Without this finding the patent stratum looks impossible,
and patents turn out to carry most of the labeled records for every viable
target. The API is undocumented (its own GitBook links to a 404 Swagger page)
and versioned 0.1.0, so it is treated as liable to change and every retrieved
document is cached.

---

### D0.12 — Phase 7's model tier list checked against current models

**Finding, not yet a decision.** The brief names Haiku 5.5, Sonnet 5.5 and
Opus 5.5. All three are still served, so the ablation can run as written.
However, Opus 5.6 and Sonnet 5.6 are now the current Opus and Sonnet, **at
identical prices** to the 5.5 models. Running the brief's list as written would
compare one current model against two superseded ones at no saving.

**Proposed.** Substitute Sonnet 5.6 and Opus 5.6, keeping Haiku 5.5 (which is
current). Deferred to the Phase 0 approval.

---

### D0.13 — The ~2,000-record threshold is not met by any target the brief names

**Finding.** Exact IC50 records in the strata that can actually be retrieved:

| Target | OA journal | Author MS | Patent | **Labeled set** | Journals only |
|---|---:|---:|---:|---:|---:|
| HPSE | 0 | 90 | 0 | **90** | 90 |
| CYP3A4 | 179 | 261 | 876 | **1,316** | 440 |
| CYP2D6 | 78 | 107 | 415 | **600** | 185 |
| CYP2C9 | 131 | 125 | 299 | **555** | 256 |
| ALK | 53 | 106 | 1,208 | **1,367** | 159 |
| EGFR *(calibration)* | 268 | 583 | 5,507 | **6,358** | 851 |
| CA2 *(calibration)* | 9 | 29 | 167 | **205** | 38 |
| ACHE *(calibration)* | 116 | 168 | 107 | **391** | 284 |

Three things follow. First, **no target named in the brief reaches roughly
2,000**; the best is ALK at 1,367. Second, the only target that does is EGFR, a
calibration target added here, not one of the candidates. Third, and most
consequential, **the journal strata alone reach 2,000 for no target at all** —
EGFR, the richest, yields 851. Patents supply 87% of EGFR's labeled set and 88%
of ALK's.

HPSE, the brief's lead candidate, has 506 exact IC50 records in the whole of
ChEMBL and 90 retrievable, all of them in three author manuscripts. It is not
viable at any corpus size.

---

### D0.14 — ChEMBL recommended as the reference standard, not BindingDB

**Chosen.** ChEMBL 37.

**Rejected.** BindingDB 202612, despite it yielding a *larger* labeled set for
EGFR (11,828 against 6,358, almost entirely from patents).

**Why.** Three reasons, in order. (1) Independence: 71% of BindingDB's values
for these targets are re-imported ChEMBL rows, so the two are not alternatives
so much as overlapping views. (2) Schema: the benchmark needs assay description,
`standard_relation`, normalised units, `pchembl_value`, `data_validity_comment`
and a confidence score per assay — Phases 2, 5 and 6 are all specified in terms
of fields BindingDB's TSV does not carry. (3) Auditability: ChEMBL ships one
versioned SQLite dump with a published checksum; BindingDB currently ships a
combined TSV plus a `NoBin`/`Bin` split with inconsistent licence statements and
a 404 format page.

BindingDB is retained as a **secondary cross-check** for the patent stratum,
where its independent curation is genuinely larger than ChEMBL's.

---

### D0.15 — Family broadening sized, so the fallback is a number rather than a suggestion

**Chosen.** The brief's fallback option was measured, using ChEMBL's own
`protein_classification` tree rather than a hand-made target list:

| Family (ChEMBL L5 class) | Targets | Retrievable docs | **Labeled set** |
|---|---:|---:|---:|
| Tyrosine protein kinase EGFR family | 4 | 294 | **7,340** |
| Tyrosine protein kinase VEGFR family | 3 | 262 | **5,462** |
| Tyrosine protein kinase Src family | 10 | 269 | **4,571** |

**Incidental finding worth recording.** ALK (CHEMBL4247) is linked in ChEMBL 37
to `TKL protein kinase STKR Type 1 subfamily`, not to the
`Tyrosine protein kinase Alk family` class that exists for it — so that class
returns 7 records. Family-based selection through `protein_classification` is
unreliable for ALK, and any family option must be checked target-by-target
rather than trusted.

---

---

## Revision 2 — dataset-first re-scope (2026-12-30)

### D0.16 — ALK over EGFR, with EGFR demoted to a control

**Chosen.** ALK (Q9UM73, CHEMBL4247) as both labeled set and application corpus.
EGFR becomes the memorisation control only.

**Rejected.** EGFR as the subject, despite its labeled set being roughly four
times larger.

**Why.** EGFR is the most heavily published kinase in medicinal chemistry, which
is exactly what makes it unsuitable as the subject and ideal as the control: any
accuracy measured on it is confounded with recall of memorised
structure-activity data. ALK is well enough covered to support a dataset and far
less exposed.

---

### D0.17 — The labeled record definition is widened to IC50, Ki, Kd and EC50, including censored values, and ALK fusion targets are added

**Chosen.** 68 ALK documents, 1,996 records. Widening the record types alone
gives 66 documents and 1,749 records; the ALK fusion targets supply the rest,
all of it from EML4-ALK.

**Rejected.** IC50 with `standard_relation = '='` only (47 documents, 1,367
records), which revision 1 implied; and any `standard_type` with a non-null
value, fusion targets included (113 documents, 2,249 records), which would sweep
in percent-inhibition and other non-comparable readouts.

**Corrected in revision 3.** This entry originally credited 68 / 1,996 to the
wider record types alone, and did not say that 2,249 included fusion targets or
excluded null values. All of these counts are now generated by
`scripts/p0_06_records_per_document.py`.

**Why.** Three reasons. It is better for the dataset, because medicinal
chemistry papers report Ki alongside IC50 and a censored `>10 µM` is real
information. It is the only lever that materially improves precision — adding
ALK fusion constructs (EML4-ALK, NPM-ALK) moves the document count from 47 only
to 49. And it moves the ALK accuracy interval from ±3.4 pp to ±3.0 pp under mild
clustering, and ±6.1 to ±5.2 under moderate, which is what brings the brief's
±5 pp target within reach. Censored and exact values are stored distinctly and
never averaged.

---

### D0.18 — A 5-point memorisation gap is not detectable; the arm is reported as a bound

**Finding.** Simulating the actual estimator — pooled record accuracy, interval
by bootstrap over documents, records per document drawn from the empirical
ChEMBL distribution — shows no EGFR document count reaches 80% power at a 5 pp
gap. Every available document in both arms (ALK 113, EGFR 153) gives 0.73 power
under mild clustering and 0.50 under moderate. The constraint is the ALK arm,
which cannot be grown.

**Chosen.** All 153 EGFR documents, and the arm reported as a bounded check —
*"no memorisation effect larger than roughly 9–11 points"* — with its interval,
rather than as a hypothesis test.

**Rejected.** The 50-document figure revision 1 named, which bounds only effects
of 9–16 pp depending on clustering; and abandoning the arm, which would leave
the memorisation risk unquantified rather than merely loosely bounded.

**Why 153 rather than 50.** On the low-tier production model the full arm costs
$0.88 against $0.29, so the 2 points of extra resolution are nearly free. The
same arm on Sonnet would cost $17.63 and would not be worth it — which is itself
part of the reason for D0.20.

---

### D0.19 — The percentile bootstrap is replaced by BCa or studentized

**Finding.** The plain percentile bootstrap over documents — the estimator the
analysis plan named — runs at 6–9% Type I error against a nominal 5% at this
study's sample sizes, and is worse with stronger clustering. Naive power figures
are therefore partly false positives. All reported power is computed for a
size-calibrated test.

**Corrected in revision 3.** This entry originally said 7–12%, from a simulation
whose code is lost. The current figure comes from the design in D0.24.

**Chosen.** A BCa or studentized bootstrap in Phase 6, with its size checked by
simulation before any interval is published.

**Why it matters.** Without this the headline interval on the dataset would miss
the true value more often than its stated 5%, which would undercut the one claim
the whole project exists to make.

---

### D0.20 — Everything that carries a measured claim runs on the production model

**Chosen.** The full labeled set and the full EGFR control run on the low tier,
on both providers. The expensive tiers appear only as a 25-document quality
ceiling drawn as a paired subset of the labeled set.

**Rejected.** An earlier version of this plan — mine — which ran the measured
arms on Sonnet and the application corpus on a cheap model, and came to $38.69
against a $20 ceiling.

**Why.** That was a design error, not merely an expensive choice. The accuracy
figure and the memorisation bound have to be measured on whichever model
actually produces the published dataset; measuring Sonnet's accuracy and then
shipping a dataset extracted by something cheaper would attach the wrong error
rate to the deliverable. Running complete arms on the cheap tier is also
*better*, because the headline cost-per-validated-datapoint figure then comes
from full arms rather than a 30-document extrapolation.

---

### D0.21 — OpenAI as the second provider, arranged as price tier against provider

**Chosen.** OpenAI, `gpt-6-luna` at the low tier and `gpt-6.2-sol` at the mid
tier, which **price-match `claude-haiku-5-5` and `claude-sonnet-5-6` exactly**
($0.10/$0.50 and $2.00/$10.00 per MTok). Credential: `OPENAI_API_KEY`, $5 of
credit for the Build tier.

**Rejected.** Google Gemini. Its Flash prices double on 2027-01-01
(`gemini-3.8-flash`, $0.75/$3.75 → $1.50/$7.50), which makes a $20 ceiling hard
to plan against, and its Batch mode is unavailable on the free tier, so the free
tier does not help.

**Why the price-matching matters.** It converts the provider comparison from a
leaderboard into a controlled experiment: at identical price, the question
becomes which provider yields more validated datapoints per dollar — which is
the question the revised brief actually asks. All three providers offer batch at
50% off with a 24-hour window and JSON-schema-enforced structured output, so the
provider abstraction stays thin.

---

### D0.22 — Document counts in the Phase 0 table were documents with *any* activity

**Correction.** The Phase 0 summary table's document counts included documents
contributing any activity record for the target; documents carrying extractable
IC50 records are far fewer — ALK 47 rather than 113, EGFR 153 rather than 267.
The record counts were always correct. The power analysis uses the corrected
document counts throughout, and the discrepancy is noted in
`results/phase0/phase0_table.md`.

---

### D0.23 — The project is closed at the end of Phase 0

**Chosen.** Stop after Phase 0. Publish the feasibility analysis as the result.
No API tokens spent; total cost $0 against the $20 ceiling.

**Rejected.** Proceeding to Phase 1 with the memorisation control reported as a
loose bound (D0.18), which was the plan as of the Phase 0 approval point.

**Why.** The deliverable was a dataset published with a measured error rate. That
error rate is only meaningful if it transfers to the uncurated documents the
dataset is drawn from, and it only transfers if memorisation is ruled out. D0.18
establishes that the available data bounds memorisation only at 9-11 points, and
an effect that large would itself invalidate the error rate — so the control
cannot rule out the failure it exists to rule out. The binding constraint is the
number of ALK documents ChEMBL has curated (D0.17), which no amount of budget
changes.

Shipping a dataset carrying a precise-looking error rate that could not be
defended would be worse than shipping no dataset. Phase 0 was scoped to surface
exactly this before money was spent.

**What would make it viable** is recorded in the README: a target pair with more
curated documents on both sides (a gene family rather than a single protein), a
hand-labelled document sample, or a within-document memorisation control that
needs only one arm rather than two matched ones.

---

## Revision 3 — reproducibility pass (2026-12-30)

### D0.24 — The Type I error simulation is a fresh specification, not a reproduction

**Context.** The code behind the original Type I error table was never committed
and is lost; only the table survived, pasted into `p0_08` as a string. Its
design was not recorded either. An interim rewrite inferred a design by fitting
candidates to the old table. That was discarded: matching a table nobody can
explain is not a reason to choose a design.

**Question.** Does the percentile bootstrap over documents hold its nominal 5%
size at the sample sizes this study would have used?

**Chosen.** This design was written down before it was run, though after seeing
the old table and the interim one.

- *Test.* The one the analysis plan names. Resample whole documents with
  replacement, independently within each arm; compute pooled record-level
  accuracy per arm; reject when the two-sided 95% percentile interval for the
  EGFR-minus-ALK gap excludes zero.
- *Null.* Both arms have true accuracy 90%, the midpoint used for the power
  figures.
- *Sample sizes.* The four ALK/EGFR configurations in the power tables, and no
  others, so each over-rejection figure sits beside the power figure it
  qualifies.
- *Clustering.* The ICCs in the power tables (0.05 to 0.30), plus 0 as a
  reference showing how much over-rejection remains without clustering.
- *Data model.* The same record-count pools and beta-binomial model as the
  power simulation.
- *Precision.* 10,000 simulated experiments per cell with 1,000 bootstrap
  resamples each, for a Monte Carlo standard error of about 0.003 at most.

**Rejected.** A sweep of EGFR document counts, which includes sizes the study
would never use; and equal-sized arms, which the study does not have.

**Effect on the power figures: none.** The size-calibrated test takes its
critical values from its own simulated null, not from this table, and the two
use separate random generators.

**Result.** 6.2–8.7% across the clustered cells, highest at ALK 68 / EGFR 50 with
ICC 0.30, and 5.8–6.3% without clustering. The test over-rejects, by less than
the 7–12% first published. Every power and detectable-gap figure is unchanged.

---

### D0.25 — Published results must be generated, not edited

**Finding.** Preparing for a run from a clean checkout showed that two published
results had been corrected by hand and never regenerated:

- The headline of `power_egfr_control.md` gave power of 0.73 and 0.50. The
  script that writes the file still had 0.77 and 0.51 typed into its text.
- The correction note in `phase0_table.md` (ALK 47 documents rather than 113,
  EGFR 153 rather than 267) was not in the script that writes that file.

The published values were right in both cases. But rerunning the scripts would
have restored the wrong headline and deleted the correction, with no error.

The same exercise found that the power simulation read two input files no script
created, that the Type I error table was a pasted string (D0.24), and that two
counts in D0.17 were mislabeled.

**Chosen.** These values are now computed by the scripts that report them, and
the missing input files have a script (`p0_06`). A figure that needs correcting
is corrected in the script and regenerated.

**Why it matters.** None of this was visible from the results or from a working
copy that already held the intermediate files. Requiring the sequence to run
from a clean checkout is what exposed it.

---

### D0.26 — Why the Type I error range changed twice in one day

The over-rejection range for the percentile bootstrap (README, "The planned
bootstrap rejects too often"; D0.19) had three values on 2026-12-30:

| Range | Source | Status |
|---|---|---|
| 7–12% | Original table, pasted into `p0_08` as a string | Withdrawn: the code that produced it is lost |
| 6–13% | Reconstruction: 47 ALK documents against 25 to 153 EGFR documents, 2,500 experiments per cell | Rejected before it was committed |
| 6–9% | The design in D0.24, 10,000 experiments per cell | Current |

**Why the reconstruction was rejected.** Its design was judged by how closely it
matched the old table. That is fitting to an artifact: a good match would not
show that the design answers the question, only that it resembles a table nobody
can explain.

**Why the ranges differ.** They are not three estimates of one quantity. The
reconstruction included ICC 0.50 and arms as small as 25 EGFR documents, where
over-rejection is strongest, and its smaller simulations add noise that widens a
minimum-to-maximum range. The current range covers only the sample sizes and
non-zero ICCs in the power tables. The original table had the same ICC rows and
document-count columns as the reconstruction, but the rest of its design is
unknown.

**What did not change.** The test over-rejects under all three, and no power or
detectable-gap figure moved, because the size-calibrated test does not read this
table (D0.24).

---

## Open judgements — closed unresolved

These were reserved for the project's author and were to be put with
recommendations at the Phase 0 approval point. The project closed at that point
(D0.23), so none was decided. They are kept because they are the live questions
for anyone picking the work up, not because they await an answer here.

J1 (target and memorisation risk) was effectively answered by D0.16 and then
made moot by D0.18 — the memorisation risk it names is the reason the project
stopped. J3 (activity-type scope) was answered by D0.17 in the course of trying
to enlarge the ALK arm. J2, J4 and J5 were never reached.

- **J1 — Target.** EGFR is the only single target clearing the threshold, but it
  is also the most heavily published kinase in medicinal chemistry, which raises
  a memorisation risk specific to this benchmark: the model may recall EGFR
  structure-activity data rather than read it. ALK at 1,367 records is less
  exposed to that but misses the threshold.
- **J2 — Primary stratum.** Patents supply most of the labeled records for every
  viable target. Making them primary inverts the brief's ordering, which treats
  them as secondary.
- **J3 — Activity-type scope.** The threshold is defined on exact IC50. CA-II is
  measured predominantly by Ki (2,281 IC50 against 19,691 total activities), so
  an IC50-only rule discards most of the data for some enzyme targets.
- **J4 — Confidence interval.** 2,000 records buys roughly ±1.3 pp at p=0.9;
  1,367 buys ±1.6 pp. Whether the smaller set is defensible is a judgement about
  what the write-up must claim.
- **J5 — Model tier list** (see D0.12).
