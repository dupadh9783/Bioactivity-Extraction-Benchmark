# Project brief — ALK inhibitor bioactivity dataset

**Revision 2, 2026-12-30.** Supersedes revision 1. Rewritten after Phase 0 to
change the primary deliverable from an accuracy figure to a dataset, and to
replace the assumptions revision 1 made about data access with what the live
services actually provide. Decisions are recorded in `DECISIONS.md`; verified
source facts in `docs/sources.md`; Phase 0 measurements in `results/phase0/`.

## Objective

Publish a dataset: **ALK inhibitor structure-activity data extracted from
documents that no existing database curates, with a measured and documented
error rate.**

The accuracy work is the quality guarantee attached to that dataset, not the end
in itself. The application corpus — uncurated literature and patents — is the
point. The labeled set exists to put a defensible error bar on it.

The secondary question the project answers is economic: **what does a validated
datapoint cost?** Reported per model and per provider, as the basis for judging
whether automated literature extraction is viable at scale. This is an economic
analysis, not a leaderboard.

## Deliverables

1. **The dataset.** ALK structure-activity records with compound structures,
   activity values normalised to nanomolar, assay context, source document, and
   a verbatim supporting quote for every value.
2. **A single self-contained static page** presenting it: searchable and
   sortable table, structures rendered from SMILES, filters on potency and assay
   type, a link from every row to its source document, and a summary panel
   showing corpus size, measured accuracy with its interval, and the error
   taxonomy. It must stand alone and look finished. This is the artifact to
   show people.
3. **A methods write-up** of roughly 1,500 words, in plain declarative prose.
4. **The repository**: pipeline code, `DECISIONS.md`, manifests, reference
   tables, all raw API responses, result tables and figures.

## Constraints

- **Hard budget ceiling: $20.** A real constraint. Current plan spends $16.52.
- **Eight weeks** to a finished front-end and write-up. If anything threatens
  that, cut scope and say what was cut rather than extending.
- Undergraduate independent research project. Favour correctness and
  reproducibility over speed or cleverness.

## Operating rules

Stop and wait for approval at three points: after Phase 0 (done), after the
ten-paper pilot, and before any batch job costing more than $5. At each stop,
explain the design choices made and the alternatives rejected, in plain language,
then record each non-trivial choice in `DECISIONS.md` as it is made rather than
reconstructing it later.

Where a phase turns on a judgement that is the author's rather than the
assistant's — the agreement threshold, structure-matching granularity, treatment
of censored values, which unmatched extractions enter the adjudication sample —
put the options with a recommendation instead of deciding silently.

**Never invent a value.** An extraction that yields nothing produces an empty
record. "No data in the paper", "extraction failed" and "document not
retrievable" are stored distinctly. Never fill a missing structure by guessing a
SMILES from a compound name; use a named resolver and record which resolver
produced each structure.

**If an API, schema field or file format differs from what this brief assumes,
verify against current documentation and say what changed rather than working
around it silently.** Revision 1 was wrong about three such things; see below.

Python. Every dependency pinned. ChEMBL release and PMC snapshot date pinned.
Temperature 0, exact model ID and a hash of the extraction prompt recorded with
every result. Every downloaded document cached on disk and never re-downloaded.
Raw API responses written to JSONL keyed by request hash, so every downstream
number is traceable to the response that produced it. Deterministic seeds
wherever sampling occurs.

---

## What Phase 0 established

### Three access assumptions in revision 1 were wrong

1. **PMC's bulk distribution was retired in August 2026.** `oa_file_list.csv`,
   the per-licence manifests, the `oa_comm`/`oa_noncomm`/`manuscript` directory
   trees and the OA Web Service (`oa.fcgi`) all return 404. PMC now ships one
   S3 bucket, `pmc-oa-opendata`, in which every article version is a prefix and
   **licence and author-manuscript status are per-article metadata flags, not
   directory locations**. Enumeration goes through the bucket's daily inventory
   (snapshot `2026-12-30T01-00Z`, 9,482,117 distinct PMCIDs). The two PMC strata
   survive as `is_manuscript` false/true.
2. **The NCBI ID Converter API is unnecessary.** `PMC-ids.csv.gz` is
   authoritative, covers all of PMC, needs no rate limiting, and additionally
   supplies journal title, year and DOI.
3. **SureChEMBL's bulk distribution contains no patent text** — only
   compound-to-patent annotations and bibliographic metadata. Its *undocumented*
   REST API (`GET /api/patent/get_patent/{ucid}`) does return description and
   claims **with CALS table markup intact**, verified live. This is what makes
   the patent stratum usable, and patents turn out to carry most of the labeled
   records.

### Target and reference standard

**ALK (UniProt Q9UM73, CHEMBL4247)**, against **ChEMBL 37** (prepared
2026-05-01, SHA256-verified local SQLite dump).

ChEMBL rather than BindingDB because 71% of BindingDB's values for these targets
are re-imported ChEMBL rows, and because Phases 5 and 6 are specified in terms of
fields — assay description, `standard_relation`, `pchembl_value`,
`data_validity_comment`, per-assay confidence — that BindingDB's TSV does not
carry. BindingDB is retained as a secondary cross-check on the patent stratum,
where its independent curation is genuinely larger.

No target named in revision 1 reached the ~2,000-record threshold; the journal
strata alone reached it for no target at all. ALK was chosen over EGFR despite
EGFR's larger labeled set, because EGFR is the most heavily published kinase in
medicinal chemistry and therefore the most exposed to memorisation — which makes
it the control, not the subject.

### The labeled set is smaller than revision 1 assumed

Document counts in the Phase 0 table counted documents with *any* activity.
Documents actually carrying extractable records are far fewer:

| ALK record definition | Documents | Records |
|---|---:|---:|
| IC50, relation `=` only | 47 | 1,367 |
| IC50, any relation | 58 | 1,609 |
| **IC50+Ki+Kd+EC50, any relation** | **68** | **1,996** |
| Any `standard_type` with a value | 113 | 2,249 |

Adding ALK fusion constructs (EML4-ALK, NPM-ALK) adds almost nothing: 47 → 49.

**The widened definition is adopted**: IC50, Ki, Kd and EC50, including censored
values, giving **68 documents and 1,996 records**. This is both better for the
dataset — medicinal chemistry papers report Ki alongside IC50, and `>10 µM` is
real information — and the only lever that materially improves precision.
Censored and exact values are stored distinctly and never averaged together.

---

## Phases

Reordered so the dataset is the spine. Phases 1–3 build it, 4–6 measure it,
7–8 present it.

### Phase 1 — Corpus construction

Assemble two corpora for ALK, kept separate and separately reported at every
downstream step.

**Labeled set**: the 68 ChEMBL-curated documents above, plus the 153-document
EGFR control set.

**Application corpus**: every ALK document reachable that ChEMBL does *not*
curate. Journal articles via the PMC bucket; patents via SureChEMBL. Determining
its size is the first task of this phase and the main open quantity in the plan.

Retrieve journal full text as JATS XML from the bucket and patents through the
SureChEMBL REST API. Parse body text and, critically, tables — most
structure-activity data lives in tables, and a pipeline that loses them measures
nothing. Keep table structure intact in whatever serialisation reaches the model,
and record per document whether its tables parsed. Strip the reference list
before extraction. Store each document as both raw XML and parsed text, with a
manifest recording identifier, stratum, PMID, DOI, journal or patent authority,
year, licence, token count and table count.

Replace the assumed token sizes (journal 28K, patent 75K input) with measured
counts and re-cost before any batch launches.

**Representativeness check.** The labeled set is not a random sample of the
application corpus. Compare them on every property measurable without ground
truth — publication year, journal or patent authority, document length, tables
per document, compounds per document, mix of activity types — and report where
and by how much they diverge. State the resulting generalisation caveat in the
results and on the front-end summary panel, not buried in a limitations
paragraph. This is what lets the measured error rate transfer to the uncurated
corpus.

### Phase 2 — Reference standard

Build the ALK reference table from ChEMBL, restricted to corpus documents. Retain
document, assay, assay description, target, compound (molregno and ChEMBL ID),
canonical SMILES, standard InChIKey, `standard_type`, `standard_relation`,
`standard_value`, `standard_units`, `pchembl_value` and the activity comment.

Normalise concentrations to nanomolar, recording the normalisation applied to
each row so unit handling is auditable.

Document the reference standard's known limitations: curators are selective and
do not record every reported number; one paper's data may be split across assay
definitions; some values carry their own transcription errors; censored values
are recorded differently from exact ones. This is what keeps the benchmark from
overclaiming, and it also bounds what "error rate" can mean.

### Phase 3 — Extraction schema and provider abstraction

Strict JSON schema, enforced on output. Per record: `compound_label`,
`compound_name`, `smiles`, `structure_source`, `target_as_stated`,
`activity_type`, `relation`, `value`, `units`, `assay_type`,
`assay_description`, `source_location`, `supporting_quote` (verbatim, at most 15
words, containing the value), `confidence`. Per document: `extraction_status`
(`ok` / `no_data_in_paper` / `parse_failure` / `refused`).

`supporting_quote` exists so every extracted number can be checked mechanically
against the source text. A validation step confirms the quote appears in the
document and flags records where it does not.

For compounds given only as IUPAC names, resolve with OPSIN and mark
`resolved_from_iupac_name`. For Markush scaffold plus substituent table, attempt
enumeration and mark accordingly; if enumeration is unreliable, leave SMILES
null rather than guessing. Never resolve a trivial name against the model's own
knowledge.

**The provider is a config change, not a rewrite.** One interface; per-provider
adapters handling authentication, batch submission, schema enforcement and usage
accounting. All three target providers support batch at a 50% discount, a 24-hour
window, and JSON-schema-enforced structured output, so the abstraction is thin.

### Phase 4 — Pilot

Ten documents spanning the corpus: two with large SAR tables, two with data only
in prose, two with Markush-plus-substituent tables, four at random. Inspect by
hand against the sources. Report what the schema failed to capture and what the
prompt got wrong.

**Also estimate the intraclass correlation of extraction accuracy within
documents.** Every precision claim in the project depends on it and it is
currently unknown — see the power analysis below. **Stop for approval.**

### Phase 5 — Extraction

Batch API throughout, prompt caching on the instruction block. Estimate cost from
measured token counts before each batch and refuse to launch if the estimate
would push cumulative spend past $20. Log actual spend after every batch and
maintain a running total in the repository. Retries with backoff for transient
failures; schema-invalid output recorded as a failure, never silently repaired.

### Phase 6 — Matching, evaluation and error analysis

Match extracted records to reference records **through structure, not names**.
Generate standard InChIKeys with RDKit and match on the first block, making
matching insensitive to stereochemical assignment; report separately how often
full-InChIKey matching would have succeeded.

A tuple is (compound, activity type, relation, value in nM). A value agrees when
the absolute base-10 log ratio of extracted to reference is at most 0.3 — within
two-fold. Also report five-fold and exact equality, so sensitivity to that choice
is visible.

Report precision, recall and F1 at tuple and compound level. Report
unit-normalisation errors and relation errors as their own categories:
conflating `>` with `=` is a different failure from misreading a number.

**Bootstrap by document, not by record** — and use a **BCa or studentized**
bootstrap, not the plain percentile interval. Phase 0 established that the
percentile bootstrap over documents runs at 7–12% Type I error against a nominal
5% at these sample sizes, worst where clustering is strong and documents few,
which is this study's regime.

**Unmatched extractions.** Records with no ChEMBL counterpart are not
automatically false positives, because curators are selective. Partition into:
compound absent from ChEMBL; compound present but activity type absent; both
present but value disagreeing. Draw a stratified random sample of at least 100
across those partitions, write it to CSV with the source quote and a document
link, and present it for manual adjudication. Report headline accuracy twice —
once treating all unmatched extractions as errors, once corrected by the
adjudicated sample — and state plainly that the true figure lies between them.

Report accuracy per stratum as well as pooled, never pooled without the
per-stratum breakdown beside it. Lower recall on author manuscripts or patents
is a finding about document quality, not about the model, and is stated that way.

**Error taxonomy**, with counts and representative examples: unit errors;
relation errors; compound identity errors including table row misalignment and
unresolved labels; assay confusion; invalid or chemically wrong SMILES;
fabricated records, meaning those whose supporting quote is absent from the
source; and missed data, split by whether the value lived in a table, in prose,
in a figure, or in supplementary material. The figure-only and
supplementary-only categories are failures of the corpus, not the model, and
conflating them understates what the approach can do.

### Phase 7 — The two ablations

Only two are kept. Report cost alongside accuracy for each.

1. **Model tier and provider**, for the economic analysis. Arranged as price
   tier against provider rather than as a ranking, which is possible because
   OpenAI's tiers price-match Anthropic's almost exactly — so holding price
   constant isolates capability from vendor:

   | Tier ($/MTok in/out) | Anthropic | OpenAI |
   |---|---|---|
   | 0.10 / 0.50 | `claude-haiku-5-5` | `gpt-6-luna` |
   | 2.00 / 10.00 | `claude-sonnet-5-6` | `gpt-6.2-sol` |
   | 4.00 / 20.00 | `claude-opus-5-6` | — |

   The headline number is **cost per validated datapoint**: dollars spent
   divided by records surviving validation, per model.

2. **Full text versus abstract only.** Quantifies how much data lives in tables,
   which is what justifies the whole approach.

Dropped: schema-constrained versus free-form, single versus two-pass
verification, table pre-extraction.

### Phase 8 — Front-end and write-up

The static page described under Deliverables, plus figures: extracted against
reference values on log axes with the two-fold band marked, error taxonomy
counts, and accuracy against cost per model.

The README states the result in its first two sentences, distinguishes labeled
set from application corpus and gives the size of each, provides exact
reproduction instructions including reference-standard release and snapshot
dates, and reports total cost.

Close with what to do next given more time or budget, and which of the
limitations a reader should weigh most heavily.

---

## The EGFR control arm: what it can and cannot show

Revision 1's instruction was 50 EGFR documents; the amendment asked for a power
calculation instead. The calculation was run by simulating the actual estimator
— pooled record-level accuracy, interval by bootstrap over documents — rather
than applying a design-effect correction to a formula.

**No number of EGFR documents detects a 5-point gap at 80% power.** The binding
constraint is the ALK arm, which ChEMBL caps at 68 documents under the adopted
record definition. Using every available document in both arms (ALK 113, EGFR
153) reaches 0.73 power under the mildest plausible clustering and 0.50 under
moderate clustering.

Smallest gap detectable at 80% power:

| Configuration | ICC 0.05 | ICC 0.10 | ICC 0.20 | ICC 0.30 |
|---|---:|---:|---:|---:|
| ALK 47 / EGFR 50 (revision 1) | 9 pp | 13 pp | 16 pp | >16 pp |
| ALK 68 / EGFR 50 | 9 pp | 11 pp | 16 pp | >16 pp |
| **ALK 68 / EGFR 153 (adopted)** | **7 pp** | **9 pp** | **13 pp** | **16 pp** |
| ALK 113 / EGFR 153 | 7 pp | 9 pp | 11 pp | 13 pp |

**Adopted: all 153 EGFR documents.** On the low-tier production model the whole
arm costs $0.88, so the 2-point resolution gained over a 50-document arm is
worth taking; on Sonnet the same arm would cost $17.63 and would not be.

**The claim the arm supports** is therefore *"no memorisation effect larger than
roughly 9–11 points"*, not *"no 5-point effect"*. It is reported as a bounded
check with its interval, not as a hypothesis test, and the bound is stated on the
front-end summary panel. If the pilot finds ICC above about 0.2, the arm bounds
only much larger effects and that is reported as such.

The ALK arm's own accuracy interval — the number attached to the dataset — is an
easier target: ±3.0 pp at 68 documents under mild clustering, ±5.2 pp under
moderate. The brief accepts ±5 pp, so widening the ALK record definition buys
the headline claim directly.

---

## Budget

$16.52 of $20. The full table is in `results/phase0/budget_revised.md`.

| Step | Cost |
|---|---:|
| Pilot, 10 docs (Sonnet 5.6, prompt development) | $1.02 |
| ALK labeled set, 68 docs — Haiku 5.5 | $0.33 |
| ALK labeled set, 68 docs — GPT-6 Luna | $0.33 |
| Quality ceiling, 25 docs — Sonnet 5.6 | $2.90 |
| Quality ceiling, 25 docs — GPT-6.2 Sol | $2.90 |
| Quality ceiling, 25 docs — Opus 5.6 | $5.79 |
| EGFR control, 153 docs — Haiku 5.5 | $0.88 |
| EGFR control, 153 docs — GPT-6 Luna | $0.88 |
| Abstract-only arm, 68 docs — Haiku 5.5 | $0.04 |
| Application corpus, 400 docs — production model | $1.44 |
| **Total** | **$16.52** |
| **Headroom** | **$3.48** |

The accuracy figure and the memorisation check are measured on whichever model
actually produces the published dataset. Measuring Sonnet's accuracy and then
shipping a dataset extracted by something cheaper would attach the wrong error
rate to the deliverable. The expensive tiers therefore appear only as a
25-document quality ceiling — a paired subset of the labeled set — answering how
much accuracy the cheap tier gives up, without extracting the whole corpus twice
more.

Headroom is thin but adequately placed: the expensive arms run last, after the
pilot has frozen the prompt, and the arms likely to need re-running cost under a
dollar each.

**Cut list, in order, if the budget or the eight weeks come under pressure:**

1. The Opus 5.6 quality ceiling arm ($5.79) — the single largest line, and the
   least load-bearing, since the economic argument concerns cheap models.
2. The GPT-6.2 Sol ceiling arm ($2.90) — keeps the provider comparison at the
   low tier, where it matters.
3. Application corpus from 400 documents to 200 — reduces the dataset but not
   the error bar on it.

The labeled set, the EGFR control, the supporting-quote validation, the
adjudication sample and the front-end are not on the cut list.

## Credentials needed

- `ANTHROPIC_API_KEY`, or `ant auth login`. Already held.
- **`OPENAI_API_KEY`** — needed. Created at platform.openai.com; $5 of credit
  buys the Build usage tier, which is ample here. OpenAI is recommended over
  Google as the second provider because its tiers price-match Anthropic's
  exactly, making the comparison controlled, whereas Gemini Flash pricing
  doubles on 2027-01-01 and Gemini batch mode is unavailable on the free tier.
