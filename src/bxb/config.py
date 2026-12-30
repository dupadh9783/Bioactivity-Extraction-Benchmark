"""Pinned data-source versions and canonical paths.

Every number in this repository is traceable to the snapshots named here.
Changing any value in this file invalidates the cached derived artefacts in
data/interim and results/.
"""

from __future__ import annotations

from pathlib import Path

# --------------------------------------------------------------------------
# Repository layout
# --------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[2]

DATA = REPO_ROOT / "data"
RAW = DATA / "raw"
INTERIM = DATA / "interim"
CACHE = DATA / "cache"
RESULTS = REPO_ROOT / "results"

RAW_CHEMBL = RAW / "chembl"
RAW_PMC = RAW / "pmc"
RAW_BINDINGDB = RAW / "bindingdb"

# --------------------------------------------------------------------------
# Pinned reference-standard releases
# --------------------------------------------------------------------------

# ChEMBL. Release notes state the database was "prepared on 01/05/2026";
# the files on the EBI FTP site are dated 2026-05-29.
CHEMBL_RELEASE = "37"
CHEMBL_PREPARED_DATE = "2026-05-01"
CHEMBL_FTP_DATE = "2026-05-29"
CHEMBL_SQLITE_URL = (
    "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/latest/"
    "chembl_37_sqlite.tar.gz"
)
CHEMBL_SQLITE_SHA256 = (
    "33c203740555f96067710cdfc1c3c55d890660e5908ec5cbf5817492c290d281"
)
# The tarball unpacks to chembl_37/chembl_37_sqlite/chembl_37.db; the extra
# leading component is the directory it was extracted into.
CHEMBL_SQLITE_PATH = (
    RAW_CHEMBL / "chembl_37" / "chembl_37" / "chembl_37_sqlite" / "chembl_37.db"
)

# BindingDB. Monthly release; the download page labels the files 202612 and
# dates them 2026-12-10.
BINDINGDB_RELEASE = "202612"
BINDINGDB_FILE_DATE = "2026-12-10"
BINDINGDB_BASE_URL = "https://www.bindingdb.org/rwd/bind/downloads"
BINDINGDB_ALL_TSV_ZIP = RAW_BINDINGDB / "BindingDB_All_202612_tsv.zip"

# --------------------------------------------------------------------------
# PMC snapshot
# --------------------------------------------------------------------------
#
# NOTE ON A CHANGED UPSTREAM INTERFACE (verified 2026-12-30):
# The legacy PMC FTP bulk distribution assumed by much published tooling -
# oa_file_list.csv, oa_comm.filelist.csv, oa_noncomm.filelist.csv,
# manuscript/filelist.csv, the oa_comm/oa_noncomm/oa_other directory tree, and
# the PMC OA Web Service (oa.fcgi) - was retired in August 2026. PMC now
# distributes article data through a single world-readable S3 bucket,
# s3://pmc-oa-opendata, in which every article *version* is a prefix named
# PMC<id>.<version>, and licence/stratum information lives in a per-article
# JSON metadata object rather than in a licence-partitioned directory tree.
# See data/raw/pmc/README.txt (fetched from the bucket) and docs/sources.md.

PMC_BUCKET = "pmc-oa-opendata"
PMC_BUCKET_HTTPS = f"https://{PMC_BUCKET}.s3.amazonaws.com"

# The S3 inventory report used as the reachability snapshot. Inventory reports
# are retained upstream for only 30 days, so the parts are archived locally.
PMC_INVENTORY_VERSION = "2026-12-30T01-00Z"
PMC_SNAPSHOT_DATE = "2026-12-30"
PMC_INVENTORY_DIR = RAW_PMC / "inventory"
PMC_INVENTORY_MANIFEST = RAW_PMC / "manifest.json"

# PMID / PMCID / DOI cross-reference, still maintained on the PMC FTP service.
# Columns: Journal Title, ISSN, eISSN, Year, Volume, Issue, Page, DOI, PMCID,
# PMID, Manuscript Id, Release Date.
PMC_IDS_URL = "https://ftp.ncbi.nlm.nih.gov/pub/pmc/PMC-ids.csv.gz"
PMC_IDS_PATH = RAW_PMC / "PMC-ids.csv.gz"
PMC_IDS_SNAPSHOT_DATE = "2026-12-30"

# Derived index built by scripts/p0_01_build_pmc_index.py
PMC_INDEX_DB = INTERIM / "pmc_index.sqlite"

# --------------------------------------------------------------------------
# Determinism
# --------------------------------------------------------------------------

RANDOM_SEED = 20261230
