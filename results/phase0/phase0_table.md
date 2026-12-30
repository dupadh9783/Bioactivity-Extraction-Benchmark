# Phase 0 — overlap between curated bioactivity data and retrievable full text

- ChEMBL release **37** (prepared 2026-05-01)
- BindingDB release **202612** (files dated 2026-12-10)
- PMC snapshot **2026-12-30**, S3 inventory `2026-12-30T01-00Z`

`IC50=` counts activity records with `standard_type = 'IC50'` and `standard_relation = '='`. **Labeled set** is the sum of `IC50=` over the three retrievable strata (OA journal, author manuscript, patent); `unreachable` and `no_pmid` documents cannot be fetched as full text and so cannot contribute labels.

Two notes on the figures, both established by checking rather than assumption:

- The `ChEMBL (conf>=8)` and `ChEMBL (all)` rows are **identical for every target**. This is not a bug: restricting to human `SINGLE PROTEIN` targets already excludes every low-confidence assay, because assays on those targets carry `confidence_score` 8 or 9 exclusively. Lower-confidence assays attach to `PROTEIN FAMILY` and `SELECTIVITY GROUP` targets, which the restriction removes. Both rows are kept so the redundancy is visible rather than hidden.
- The ChEMBL totals were cross-checked against the ChEMBL web API, which is an independent code path over the same release. Summing `IC50=` across all strata reproduces the API's count exactly for HPSE (506), CYP2D6 (3,435), CYP2C9 (3,155), ALK (3,803), CA2 (1,225) and ACHE (7,901), and to within 11 records for CYP3A4 (6,744 vs 6,755) and 3 for EGFR (19,716 vs 19,719) — the small gaps are rows with a null `standard_value`, which this query excludes and the API does not.

- **Correction (revision 2).** The document counts in the table below count documents contributing *any* activity record for the target. Documents carrying extractable exact-IC50 records are far fewer: ALK 47 rather than 113, EGFR 153 rather than 267. The `IC50=` record counts are unaffected. The power analysis in `power_egfr_control.md` uses the corrected document counts.

## Per target and reference standard

| Target | Role | Standard | OA journal | Author MS | Patent | Unreachable | No PMID | **Labeled set** | ±95% CI at p=0.9 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| HPSE | candidate | ChEMBL (conf>=8) | 0 | 90 | 0 | 416 | 0 | **90** | 6.3 pp |
| HPSE | candidate | ChEMBL (all) | 0 | 90 | 0 | 416 | 0 | **90** | 6.3 pp |
| HPSE | candidate | BindingDB (all src) | 0 | 90 | 34 | 416 | 0 | **124** | 5.3 pp |
| HPSE | candidate | BindingDB (non-ChEMBL) | 0 | 0 | 34 | 0 | 0 | **34** | 10.4 pp |
| | | | | | | | | | |
| CYP3A4 | candidate | ChEMBL (conf>=8) | 179 | 261 | 876 | 5,272 | 156 | **1,316** | 1.6 pp |
| CYP3A4 | candidate | ChEMBL (all) | 179 | 261 | 876 | 5,272 | 156 | **1,316** | 1.6 pp |
| CYP3A4 | candidate | BindingDB (all src) | 112 | 239 | 1,059 | 4,414 | 0 | **1,410** | 1.6 pp |
| CYP3A4 | candidate | BindingDB (non-ChEMBL) | 2 | 0 | 1,059 | 64 | 0 | **1,061** | 1.8 pp |
| | | | | | | | | | |
| CYP2D6 | candidate | ChEMBL (conf>=8) | 78 | 107 | 415 | 2,749 | 86 | **600** | 2.4 pp |
| CYP2D6 | candidate | ChEMBL (all) | 78 | 107 | 415 | 2,749 | 86 | **600** | 2.4 pp |
| CYP2D6 | candidate | BindingDB (all src) | 44 | 102 | 401 | 2,512 | 0 | **547** | 2.5 pp |
| CYP2D6 | candidate | BindingDB (non-ChEMBL) | 2 | 0 | 401 | 12 | 0 | **403** | 2.9 pp |
| | | | | | | | | | |
| CYP2C9 | candidate | ChEMBL (conf>=8) | 131 | 125 | 299 | 2,534 | 66 | **555** | 2.5 pp |
| CYP2C9 | candidate | ChEMBL (all) | 131 | 125 | 299 | 2,534 | 66 | **555** | 2.5 pp |
| CYP2C9 | candidate | BindingDB (all src) | 88 | 121 | 331 | 2,279 | 0 | **540** | 2.5 pp |
| CYP2C9 | candidate | BindingDB (non-ChEMBL) | 0 | 0 | 331 | 20 | 0 | **331** | 3.2 pp |
| | | | | | | | | | |
| ALK | candidate | ChEMBL (conf>=8) | 53 | 106 | 1,208 | 2,398 | 38 | **1,367** | 1.6 pp |
| ALK | candidate | ChEMBL (all) | 53 | 106 | 1,208 | 2,398 | 38 | **1,367** | 1.6 pp |
| ALK | candidate | BindingDB (all src) | 53 | 124 | 1,342 | 2,404 | 0 | **1,519** | 1.5 pp |
| ALK | candidate | BindingDB (non-ChEMBL) | 0 | 0 | 1,342 | 28 | 0 | **1,342** | 1.6 pp |
| | | | | | | | | | |
| EGFR | calibration | ChEMBL (conf>=8) | 268 | 583 | 5,507 | 12,869 | 489 | **6,358** | 0.7 pp |
| EGFR | calibration | ChEMBL (all) | 268 | 583 | 5,507 | 12,869 | 489 | **6,358** | 0.7 pp |
| EGFR | calibration | BindingDB (all src) | 284 | 412 | 11,820 | 11,716 | 189 | **12,516** | 0.5 pp |
| EGFR | calibration | BindingDB (non-ChEMBL) | 0 | 8 | 11,820 | 1,071 | 0 | **11,828** | 0.5 pp |
| | | | | | | | | | |
| CA2 | calibration | ChEMBL (conf>=8) | 9 | 29 | 167 | 1,009 | 11 | **205** | 4.1 pp |
| CA2 | calibration | ChEMBL (all) | 9 | 29 | 167 | 1,009 | 11 | **205** | 4.1 pp |
| CA2 | calibration | BindingDB (all src) | 9 | 8 | 195 | 964 | 0 | **212** | 4.1 pp |
| CA2 | calibration | BindingDB (non-ChEMBL) | 0 | 0 | 195 | 300 | 0 | **195** | 4.2 pp |
| | | | | | | | | | |
| ACHE | calibration | ChEMBL (conf>=8) | 116 | 168 | 107 | 7,162 | 348 | **391** | 3.0 pp |
| ACHE | calibration | ChEMBL (all) | 116 | 168 | 107 | 7,162 | 348 | **391** | 3.0 pp |
| ACHE | calibration | BindingDB (all src) | 104 | 168 | 106 | 7,028 | 255 | **378** | 3.0 pp |
| ACHE | calibration | BindingDB (non-ChEMBL) | 0 | 1 | 106 | 558 | 27 | **107** | 5.8 pp |
| | | | | | | | | | |

## Documents reachable as full text (ChEMBL, confidence >= 8)

| Target | OA journal docs | Author MS docs | Patent docs | Total retrievable docs | Unreachable docs |
|---|---:|---:|---:|---:|---:|
| HPSE | 0 | 3 | 0 | 3 | 26 |
| CYP3A4 | 161 | 195 | 64 | 420 | 3,008 |
| CYP2D6 | 135 | 179 | 55 | 369 | 2,458 |
| CYP2C9 | 131 | 172 | 56 | 359 | 2,336 |
| ALK | 22 | 49 | 42 | 113 | 438 |
| EGFR | 48 | 110 | 109 | 267 | 1,594 |
| CA2 | 22 | 16 | 11 | 49 | 761 |
| ACHE | 26 | 37 | 10 | 73 | 753 |

## Assay homogeneity (ChEMBL conf>=8, exact IC50 records by assay type)

| Target | B (biochemical) | F (functional) | A (ADME) | T (toxicity) | U (unassigned) | other |
|---|---:|---:|---:|---:|---:|---:|
| HPSE | 506 | 0 | 0 | 0 | 0 | 0 |
| CYP3A4 | 894 | 0 | 5,861 | 0 | 0 | 0 |
| CYP2D6 | 457 | 0 | 2,978 | 0 | 0 | 0 |
| CYP2C9 | 292 | 0 | 2,863 | 0 | 0 | 0 |
| ALK | 3,795 | 8 | 0 | 0 | 0 | 0 |
| EGFR | 18,454 | 745 | 498 | 22 | 0 | 0 |
| CA2 | 1,136 | 51 | 38 | 0 | 0 | 0 |
| ACHE | 7,720 | 19 | 132 | 30 | 0 | 0 |

## Distribution of `standard_type` (ChEMBL conf>=8, retrievable strata)

- **HPSE** (106 records): IC50 90 (85%), Inhibition 10 (9%), Activity 6 (6%)
- **CYP3A4** (4,798 records): IC50 2,669 (56%), Inhibition 605 (13%), k_off 499 (10%), kon 499 (10%), Activity 150 (3%), Kcat 36 (1%), Km 36 (1%), K 33 (1%)
- **CYP2D6** (3,343 records): IC50 1,511 (45%), k_off 593 (18%), kon 593 (18%), Inhibition 499 (15%), Activity 49 (1%), INH 21 (1%), Drug metabolism 20 (1%), TDI 12 (0%)
- **CYP2C9** (2,451 records): IC50 1,284 (52%), Inhibition 472 (19%), k_off 282 (12%), kon 282 (12%), Activity 39 (2%), Ki 26 (1%), INH 21 (1%), TDI 12 (0%)
- **ALK** (3,488 records): IC50 1,611 (46%), k_off 735 (21%), kon 735 (21%), Activity 129 (4%), Inhibition 122 (3%), Kd 78 (2%), Ki 60 (2%), Ratio IC50 12 (0%)
- **EGFR** (24,562 records): IC50 9,140 (37%), k_off 6,802 (28%), kon 6,802 (28%), Inhibition 756 (3%), Kd 373 (2%), Activity 244 (1%), EC50 202 (1%), AC50 86 (0%)
- **CA2** (1,328 records): Ki 507 (38%), IC50 302 (23%), k_off 248 (19%), kon 248 (19%), Inhibition 17 (1%), Activity 5 (0%), Delta Tm 1 (0%)
- **ACHE** (2,472 records): AC50 1,006 (41%), IC50 465 (19%), Activity 329 (13%), Inhibition 208 (8%), K 140 (6%), Ki 128 (5%), k_off 49 (2%), kon 49 (2%)
