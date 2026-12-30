# Bioactivity extraction benchmark: Phase 0 feasibility report

This repo checks whether you can measure how accurately an LLM extracts compound structures and potency values from medicinal-chemistry papers and patents, using ChEMBL as the answer key. It is for anyone planning a similar benchmark, or building on ChEMBL, BindingDB, SureChEMBL or PMC full text.

For the design I had in mind, the answer is no. I stopped after Phase 0, before building the extractor. No API tokens were spent, and the total cost was $0.

This is a negative result about measurability, not about LLMs. I ran no extraction and measured no accuracy, so nothing here says LLMs are bad at this task.

The scripts in `scripts/` reproduce the analysis from pinned data sources. [DECISIONS.md](DECISIONS.md) records design choices and rejected alternatives. [docs/sources.md](docs/sources.md) lists upstream facts with the dates I checked them. Measurements are in `results/phase0/`.

## Why I looked at this

Curated bioactivity databases lag the literature by years and cover only part of it. If LLM extraction were accurate enough, it could open up the rest cheaply.

The plan was to extract documents that ChEMBL curators had already read, compare the results, and get an error rate. The extractor would then run on uncurated documents, and the resulting dataset would ship with that error rate attached. Phase 0 asked whether the error rate could be measured at all, before spending money on it.

## Findings

The numbers are specific to eight targets in ChEMBL 37, mostly ALK and EGFR. Four findings apply more widely: the patent share, the PMC changes, the BindingDB overlap and the bootstrap problem.

### Most of the data is in patents, and patent text has no supported bulk source

Patents supply 88% of ALK's and 87% of EGFR's retrievable labeled records. A project limited to open-access papers and author manuscripts misses most of the data for these targets.

SureChEMBL's bulk files contain no patent text, only compound-to-patent annotations and bibliographic metadata. That is easy to miss until you open them.

The text is available from SureChEMBL's undocumented REST API (`GET /api/patent/get_patent/{ucid}`). It returns the description and claims with table markup intact, which matters because structure-activity data lives in tables. A live check on `US-8592440-B2` returned 54,572 characters of description and 10 tables with 115 rows.

The endpoint has no documentation, versioning or stability guarantee. If you build on it, expect it to change.

### PMC's old bulk distribution is gone

PMC retired it in August 2026. `oa_file_list.csv`, the per-licence manifests, the `oa_comm` / `oa_noncomm` / `manuscript` directory trees and the OA Web Service (`oa.fcgi`) all return 404.

The replacement is a single S3 bucket, `pmc-oa-opendata`, with one prefix per article version. Licence and author-manuscript status are now per-article metadata flags. Pipelines that sort documents by directory path need a rewrite, not a config change.

You also don't need the NCBI ID Converter API. `PMC-ids.csv.gz` is authoritative, covers all of PMC, has no rate limit, and includes journal title, year and DOI.

The index built from these sources (snapshot 2026-12-30) has 9,649,243 article versions and 9,482,117 distinct PMCIDs. Of these, 9,050,234 have a PMID and 1,054,212 are author manuscripts.

### BindingDB is not independent of ChEMBL

I planned to use BindingDB as a second reference. Across the eight targets, 62,399 of its 87,728 activity values (71%) are ChEMBL re-imports. Only 3,632 (4%) come from BindingDB's own literature curation.

Agreement between the two is therefore mostly ChEMBL agreeing with itself. Filter on the `Curation/DataSource` column before using BindingDB as a cross-check. The breakdown for all 3,247,008 rows is in [`results/phase0/p0_02_extract_bindingdb.log`](results/phase0/p0_02_extract_bindingdb.log).

### Most targets have too few labeled records

The design needed about 2,000 labeled records per target. Only EGFR has that many in ChEMBL 37:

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

Without patents, no target reaches 2,000. HPSE was the most interesting target for novelty, but ChEMBL has only 506 exact-IC50 records for it, 90 of them retrievable.

### Document counts are lower than they look

The usual ChEMBL summary counts documents with any activity record. Far fewer contain retrievable exact-IC50 records: 47 rather than 113 for ALK, and 153 rather than 267 for EGFR.

This matters because values from the same paper are not independent, so accuracy has to be bootstrapped over documents. If you size a study from record counts, you will overestimate its precision.

Including Ki, Kd, EC50 and censored values raises ALK to 66 documents and 1,749 records. Adding ALK fusion targets as well gives 68 documents and 1,996 records, with all of the increase from EML4-ALK. That is the ceiling for comparable potency values. Adding those targets to the original definition only moves it from 47 documents to 49.

### The memorisation control doesn't have enough power

This is what ended the project. A model might recall published values from training instead of reading them from the document. Its measured accuracy would then not carry over to uncurated literature. The planned check compared accuracy on a heavily published target (EGFR) with a less published one (ALK).

No number of EGFR documents gives 80% power to detect a 5-percentage-point gap, because there are too few ALK documents.

Power to detect a 5 pp gap (0.80 is the usual target):

| Configuration | ICC 0.05 | ICC 0.10 | ICC 0.20 | ICC 0.30 |
|---|---:|---:|---:|---:|
| ALK 47 / EGFR 50 (as designed) | 0.37 | 0.23 | 0.16 | 0.11 |
| ALK 68 / EGFR 153 | 0.60 | 0.36 | 0.21 | 0.14 |
| ALK 113 / EGFR 153 (everything) | 0.73 | 0.50 | 0.32 | 0.20 |

Smallest gap detectable at 80% power:

| Configuration | ICC 0.05 | ICC 0.10 | ICC 0.20 | ICC 0.30 |
|---|---:|---:|---:|---:|
| ALK 47 / EGFR 50 (as designed) | 9 pp | 13 pp | 16 pp | >16 pp |
| ALK 68 / EGFR 153 | 7 pp | 9 pp | 13 pp | 16 pp |
| ALK 113 / EGFR 153 (everything) | 7 pp | 9 pp | 11 pp | 13 pp |

ICC is the intraclass correlation of extraction accuracy within a document: how much errors cluster by paper. It is unknown until you run the extraction. The 68-document row uses the widened definition with fusion targets. The 113-document row is a best case that counts every ALK document with any activity record.

At best, the control could support "no memorisation effect larger than about 9–11 points". An effect of 9 points would already invalidate the dataset's error rate.

These figures come from simulating the planned analysis, with 2,500 experiments per cell. It uses pooled record-level accuracy and a bootstrap over documents. Records per document follow the empirical ChEMBL distribution, and EGFR documents are stratum-matched to ALK's mix.

### The planned bootstrap rejects too often

With a true gap of zero, the percentile bootstrap over documents rejects 6–9% of the time instead of the nominal 5%. Stronger clustering makes it worse. Even with no clustering it rejects about 6% of the time.

I simulated the planned test: resample whole documents within each arm, then reject when the 95% percentile interval for the EGFR-minus-ALK gap excludes zero. Both arms have 90% true accuracy. The sample sizes and ICCs match the power simulation, plus ICC 0 as a reference. Each cell is 10,000 simulated experiments with 1,000 bootstrap resamples. The full table is in [`results/phase0/power_egfr_control.md`](results/phase0/power_egfr_control.md), and [DECISIONS.md](DECISIONS.md) (D0.24) explains the design.

Other studies that cluster by document at similar sample sizes should check for this.

The power figures above use a size-calibrated test to correct for it. That test simulates its own null, so it doesn't depend on these results. A real analysis should use a BCa or studentized bootstrap.

## Why I stopped

The dataset was only worth publishing with an error rate that holds for uncurated documents. That requires ruling out memorisation, and the available data can't do it at a useful resolution. A precise-looking error rate I couldn't defend would be worse than no dataset.

More money wouldn't help. The plan came to $16.52 against a $20 ceiling. The limit is how many ALK documents ChEMBL has curated.

If you want to pick this up, three changes could make it viable:

- Use targets with more curated documents on both sides. Gene families go further than single proteins: the EGFR family has 7,340 records across 294 documents, and VEGFR has 5,462 across 262. The cost is more varied assays, which need their own handling.
- Hand-label a sample of documents. This removes the dependence on what curators recorded, but takes a lot of time.
- Use a different memorisation control. A within-document comparison needs only one target, for example values that do and don't appear in the abstract. You could also compare documents from before and after a training cutoff. I would try this first.

## Reproducing the analysis

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
bash scripts/p0_00_fetch_chembl.sh     # ~5.8 GB, SHA256-verified, resumable
bash scripts/p0_00_chembl_unpack.sh
bash scripts/p0_00_fetch_sources.sh    # BindingDB + PMC index inputs
.venv/bin/python scripts/p0_01_build_pmc_index.py
.venv/bin/python scripts/p0_02_extract_bindingdb.py
.venv/bin/python scripts/p0_03_chembl_overlap.py
.venv/bin/python scripts/p0_04_bindingdb_overlap.py
.venv/bin/python scripts/p0_05_summary_table.py
.venv/bin/python scripts/p0_06_records_per_document.py
.venv/bin/python scripts/p0_07_family_option.py
.venv/bin/python scripts/p0_08_power_egfr_control.py
.venv/bin/python scripts/p0_09_budget_revised.py
```

I haven't verified `p0_00_fetch_chembl.sh` as a single uninterrupted download. In the clean-checkout test, most of the archive was fetched separately over parallel connections, and the script then confirmed its SHA256.

No step calls a model API. `data/` is gitignored and can be rebuilt from the sources pinned in `src/bxb/config.py`:

- ChEMBL 37, prepared 2026-05-01, SHA256 `33c20374…c290d281`
- BindingDB 202612, files dated 2026-12-10
- PMC snapshot 2026-12-30, S3 inventory `2026-12-30T01-00Z`

The seed is 20261230 throughout.

**The pinned PMC snapshot expires around 2027-01-29.** PMC keeps S3 inventory reports for only 30 days. After that, the fetch script uses the newest snapshot available and tells you so. PMC article counts will then differ, because the bucket keeps growing. The journal and author-manuscript counts per target can shift too, since the scripts use the PMC index to decide which documents are retrievable, and the power simulation samples from those documents. ChEMBL and BindingDB are versioned releases, so counts that don't use the PMC index reproduce exactly.

I checked the ChEMBL totals in `results/phase0/phase0_table.md` against the ChEMBL web API. Six of eight targets match exactly, and the other two are within 11 records. The gaps are rows with a null `standard_value`, which the local query excludes and the API includes.

## Layout

| Path | Contents |
|---|---|
| `DECISIONS.md` | Design choices, rejected alternatives and reasons |
| `docs/sources.md` | Upstream facts with dates, including retired interfaces |
| `results/phase0/` | Measurements, power analysis, budget estimate |
| `scripts/` | Phase 0 analysis, numbered in execution order |
| `src/bxb/` | Pinned source versions, target definitions, cost model |
