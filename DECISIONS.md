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

## Open judgements reserved for the project's author

Recorded here so they are not decided silently. Each is put with a
recommendation at the Phase 0 approval point.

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
