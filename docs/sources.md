# Data sources, as verified on 2026-12-30

Every fact below was checked against the live service on 2026-12-30 rather than
taken from prior knowledge. Where the current interface differs from what is
commonly documented in the literature and tooling, the difference is stated.

## 1. ChEMBL 37 (reference standard, candidate A)

- Release: **ChEMBL 37**. Release notes state the database was "prepared on
  01/05/2026"; the files on the EBI FTP site are dated 2026-05-29.
- Contents, from `chembl_37_release_notes.txt`: 2,921,148 compounds;
  3,824,604 compound records; 24,527,044 activities; 1,970,438 assays;
  18,552 targets; 101,100 documents.
- Bulk file used: `chembl_37_sqlite.tar.gz` (5.4 GB), from
  `https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/latest/`.
  SHA256 `33c203740555f96067710cdfc1c3c55d890660e5908ec5cbf5817492c290d281`,
  verified locally against the published `checksums.txt`.
- The web API is deliberately not used for corpus-scale queries, per the brief.

## 2. BindingDB 202612 (reference standard, candidate B)

- Release: the download page labels the current files **202612** and dates them
  2026-12-10; the newest release note is dated 2026-12-23. The page does not
  use a "2026m12" style identifier.
- Reported size: "3,262,150 measurements, 1,458,776 compounds, 11,534 targets";
  of these, 1.6M measurements for 791K compounds and 4.8K targets are curated by
  BindingDB's own curators rather than imported.
- Files used, from `https://www.bindingdb.org/rwd/bind/downloads/`:
  - `BindingDB_All_202612_tsv.zip` (567 MB)
  - `BindingDB_All_Bin_202612_tsv.zip` (162 MB)
  - `BindingDB_All_NoBin_202612_tsv.zip` (434 MB)
- **Change from the commonly documented layout:** as of late 2026 the complete
  TSV has been split into a "NoBin" file (exact affinities) and a "Bin" file
  (affinities carrying `>` and/or `<` in the source, with lower and upper limit
  columns). Censored-value handling therefore depends on which file is read.
  This matters directly for the censored-value decision in Phase 5.
- Licence: data imported from ChEMBL are redistributed under ChEMBL's
  CC BY-SA 3.0 terms; data curated by BindingDB staff are under CC BY 4.0.
- The documented TSV column layout page
  (`https://www.bindingdb.org/bind/BindingDB-TSV-Format.jsp`) now returns 404.
  Column names in this repository are therefore read from the downloaded file's
  own header, not from documentation.

## 3. PMC (document source) — **the interface in the brief no longer exists**

This is the single largest deviation from the project brief's assumptions, and
it changes how the corpus is enumerated.

### What was retired

NLM announced the change on 2026-02-12 and completed it in August 2026. The
following, all assumed by the brief and by most published PMC tooling, are gone:

- `oa_file_list.csv`, `oa_comm_use_file_list.csv`,
  `oa_non_comm_use_file_list.csv` and the newer
  `oa_comm.filelist.csv` / `oa_noncomm.filelist.csv` manifests — all now 404.
- The `oa_comm/`, `oa_noncomm/`, `oa_other/` and `manuscript/` directory trees
  on the FTP service, and `manuscript/filelist.csv` — all now 404.
- The **PMC OA Web Service (`oa.fcgi`)**, the utility for locating individual
  article packages. The February 2026 announcement states it "will no longer be
  available".

`https://ftp.ncbi.nlm.nih.gov/pub/pmc/` now contains only `PMC-ids.csv.gz`,
`_PMC-ids.csv.gz` and `readme.txt`.

### What replaces it

A single world-readable S3 bucket, `s3://pmc-oa-opendata` (region us-east-1,
also reachable over HTTPS at `https://pmc-oa-opendata.s3.amazonaws.com`),
documented by the bucket's own `README.txt`, archived at
`data/raw/pmc/README.txt`.

- Roughly 8 million article *versions*, each stored under a prefix named
  `PMC<accession>.<version>`, e.g. `PMC13901.1/`.
- Each prefix contains `<prefix>.xml` (ANSI/NISO Z39.96-2015 JATS),
  `<prefix>.txt` (plain text), `<prefix>.json` (metadata), and, where the
  licence permits, the PDF, images and supplementary files.
- **There are no licence-partitioned prefixes.** Commercial-use,
  non-commercial-use, other-licence and author-manuscript content all share one
  bucket. The licence and the stratum are properties recorded in each article
  version's JSON metadata object, not in its location:
  - `license_code` — a Creative Commons code, or `TDM` for author manuscripts
    whose full text is available for text mining and where use is otherwise
    consistent with fair use;
  - `is_manuscript` — whether the version is an author manuscript;
  - `is_pmc_openaccess` — whether the version is in the PMC Open Access Subset;
  - also `pmid`, `doi`, `title`, `citation`, `is_retracted`,
    `is_historical_ocr`, and `xml_url` / `text_url` / `pdf_url` / `media_urls`.
- The JSON objects are additionally collected under a single `metadata/` prefix,
  which is what makes bulk enumeration practical.

Verified live on 2026-12-30 by fetching
`https://pmc-oa-opendata.s3.amazonaws.com/metadata/PMC<id>.<version>.json`
for sample articles of each kind. The object's keys are `pmcid`, `version`,
`pmid`, `mid`, `doi`, `title`, `citation`, `license_code`,
`is_pmc_openaccess`, `is_manuscript`, `is_historical_ocr`, `is_retracted`,
`xml_url`, `pdf_url`, `text_url`. Observed:

| Example | `license_code` | `is_pmc_openaccess` | `is_manuscript` |
|---|---|---|---|
| `PMC13900`, `PMC13901`, `PMC13902` | `null` | `true` | `false` |
| `PMC466934`, `PMC466935`, `PMC466936` | `TDM` | `false` | `true` |

Three things follow, all of which matter downstream:

1. **Author manuscripts are not in the Open Access Subset.** They carry
   `is_pmc_openaccess: false` and `license_code: "TDM"`. The brief's
   characterisation — minable for research, not redistributable — is exactly
   what the `TDM` code encodes, so shipping retrieval code rather than text is
   required, not merely cautious.
2. **The `Manuscript Id` column of `PMC-ids.csv` agreed with `is_manuscript` on
   every sample checked**, which is what licenses its use as the bulk proxy for
   the Phase 0 counts. The per-article flag remains authoritative and is used
   for the chosen corpus.
3. **`license_code` can be `null` on open-access articles.** It is therefore not
   safe to treat a missing licence as "not open access"; `is_pmc_openaccess` is
   the field that answers that question. How often it is null is measured for
   the chosen corpus in Phase 1.

One retrieval detail: `xml_url` and `text_url` are **`s3://` URLs carrying an
`?md5=` parameter**, e.g.
`s3://pmc-oa-opendata/PMC13900.1/PMC13900.1.xml?md5=42f0cc77...`.
They are not directly fetchable over HTTPS as given; the bucket, key and the
MD5 digest must be recombined into an HTTPS URL. The digest is useful — it lets
every cached document be integrity-checked.

**Consequence for this project's strata.** The brief's three document sources
were to be separated by *where* a document lives. Under the new layout they must
instead be separated by *metadata flags*: the "PMC Open Access Subset journal
article" stratum is `is_manuscript = false`, and the "Author Manuscript
Collection" stratum is `is_manuscript = true`. The distinction is preserved, and
arguably more reliably than before, but it is now a per-article lookup.

### Enumeration

- **Reachability** comes from the bucket's daily S3 inventory, a CSV listing one
  row per object under `metadata/`, at
  `s3://pmc-oa-opendata/inventory-reports/pmc-oa-opendata/metadata/<version>/`.
  Fields: Bucket, Key, LastModifiedDate, ETag.
  Inventory reports are **retained upstream for only 30 days**, so the parts used
  here are archived locally under `data/raw/pmc/inventory/`.
  - Snapshot used: **`2026-12-30T01-00Z`**, 11 gzipped parts, 262 MB,
    9,649,243 rows.
- **PMID to PMCID mapping** comes from `PMC-ids.csv.gz`
  (`https://ftp.ncbi.nlm.nih.gov/pub/pmc/PMC-ids.csv.gz`, 261 MB, snapshot
  2026-12-30), whose columns are
  `Journal Title, ISSN, eISSN, Year, Volume, Issue, Page, DOI, PMCID, PMID,
  Manuscript Id, Release Date`.
  - **Change from the brief:** the brief specifies converting PMIDs through the
    NCBI ID Converter API. That is unnecessary and worse here — this bulk file
    is authoritative, covers all of PMC, needs no rate limiting or API key, and
    additionally supplies journal title and year, which the Phase 1
    representativeness check needs. The ID Converter API is not used.
  - A non-empty `Manuscript Id` is a further, independent signal of author
    manuscript status, usable without a per-article JSON fetch.
- NLM states that the Cloud Service, OAI-PMH, E-Utilities and the BioC API "are
  the only services that may be used for automated retrieval of PMC content" and
  that systematic retrieval by any other automated process is prohibited. All
  retrieval in this repository goes through the Cloud Service bucket.

### Terms

- Author manuscripts distributed through the Cloud Service are stated by the
  PMC AWS FAQ to be "available for commercial reuse regardless of license".
  None of the current pages draws the redistribution-versus-mining distinction
  the brief assumes. This repository nevertheless ships **retrieval code rather
  than document text** for every stratum, which is the conservative choice and
  is required anyway for the non-commercial and `TDM` licence codes.

## 4. SureChEMBL (patent full text)

The brief's assumption — that patent full text is openly available through
SureChEMBL — **holds, but not by the route most people would take.**

### The bulk FTP distribution is annotations, not text

`https://ftp.ebi.ac.uk/pub/databases/chembl/SureChEMBL/bulk_data/latest/`
(snapshot 2026-11-03, regenerated fortnightly) contains Parquet files:
`patents.parquet` (5.8 GB), `patent_compound_map.parquet` (4.8 GB),
`compounds.parquet` (4.0 GB), `biomedical_entities.parquet`,
`biomedical_locations.parquet` (1.6 GB), `fields.parquet`, `biomedical_types.parquet`,
and `fpsim2_fingerprints.h5` (1.3 GB).

`patents.parquet` carries only bibliographic columns — `id`, `patent_number`,
`country`, `publication_date`, `family_id`, `cpc`, `ipcr`, `ipc`, `ecla`,
`assignee`, `title`. **There is no description, claims or abstract column
anywhere in the bulk distribution.** `fields.parquet` maps a `field_id` to the
*section a compound was found in* (1 Description, 2 Claims, 3 Abstract, 4 Title,
5 Image, 6 MOL attachments) — which section, not the text of it.

So the bulk data answers "which compounds appear in which patent, and in which
section", and cannot be used to extract activity values.

### The REST API does serve full text, with table markup intact

Undocumented in the GitBook pages (whose linked Swagger URL 404s), but present
and working. The OpenAPI spec is at
`https://www.surechembl.org/api/openapi.json` (FastAPI, "SureChEMBL REST API
0.1.0"). The relevant endpoints:

- `GET /api/patent/get_patent/{ucid}` — returns a `PatentDetails` object with
  `title`, `abstract_text`, `description` and `claims`, each a list of
  `{language, text}` blocks, plus `published_date`, `parties`,
  `classifications`, `citations`, `priority_claims`, `drawings`.
  UCID format is e.g. `US-8592440-B2`.
- `GET /api/patent/pdf/{ucid}`, `GET /api/patent/leadmine/{ucid}`,
  `POST /api/patent/analyze_sections_with_leadmine`,
  `GET /api/search/content`, `POST /api/search/structure`,
  `GET /api/search/documents_for_structures`, `GET /api/chemical/id`,
  `POST /api/crossref/for-compound`.

Verified live on 2026-12-30 against the documented example `US-8592440-B2`:
HTTP 200, 67 KB of JSON, description 54,572 characters, claims 3,386
characters. **Tables are returned as CALS/OASIS XML** — that one patent's
description contains 10 `<table>` elements with 20 `<tgroup>`, 115 `<row>` and
255 `<entry>` elements, alongside `<heading>`, `<p num="...">`, `<img>` and
`<chemistry>` elements.

This is the single most important technical finding for stratum selection: the
patent stratum can be retrieved with its **table structure preserved**, which is
the property the brief identifies as essential ("a pipeline that loses them
measures nothing useful").

No authentication is required and no rate limit is documented. Because none is
documented, retrieval in this repository will be rate-limited conservatively and
cached on disk, and the absence of a published limit is itself recorded as a
risk.

### Caveats

- The licence statement is inconsistent upstream: `bulk_data/README.txt` says
  CC BY 4.0, while the legacy `data/README` says CC BY-SA 3.0. This affects the
  bulk annotation files; it is not a statement about the REST API.
- SureChEMBL is built on the IFI Claims Global Patent Database. Its
  "available data sources" table lists full text for EP, WO, US and CN, and
  bibliographic data only for JP.
- The API is version 0.1.0 and is not covered by the public documentation, so it
  should be treated as liable to change. Every retrieved document is cached.
