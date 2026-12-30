"""Fetch and cache per-article PMC metadata from the Cloud Service bucket.

Under the post-August-2026 layout, an article's licence and its stratum
(author manuscript versus published open-access article) live in a per-article
JSON object, not in its location. This module fetches those objects over HTTPS
and caches them on disk, so no object is ever downloaded twice.

Metadata objects are small (a few hundred bytes) and are collected under a
single `metadata/` prefix, so this is a cheap lookup per article.

HTTP goes through `requests`, which verifies against the pinned `certifi`
bundle. The standard library's `urllib` fails on this machine with
CERTIFICATE_VERIFY_FAILED because it looks for a system issuer store that is
not populated.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from . import config

USER_AGENT = "bioactivity-extraction-benchmark/0.1 (academic research)"

# No rate limit is published for the bucket. Retrieval is throttled
# conservatively and cached, and the absence of a published limit is recorded
# as a risk in docs/sources.md.
MIN_INTERVAL_S = 0.05

_last_request = 0.0
_session: requests.Session | None = None


def session() -> requests.Session:
    global _session
    if _session is None:
        s = requests.Session()
        s.headers["User-Agent"] = USER_AGENT
        retry = Retry(
            total=5,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
            raise_on_status=False,
        )
        s.mount("https://", HTTPAdapter(max_retries=retry, pool_maxsize=16))
        _session = s
    return _session


@dataclass(frozen=True)
class PmcMeta:
    pmcid: str
    version: int
    pmid: int | None
    doi: str | None
    title: str | None
    citation: str | None
    license_code: str | None
    is_pmc_openaccess: bool | None
    is_manuscript: bool | None
    is_retracted: bool | None
    is_historical_ocr: bool | None
    xml_url: str | None
    text_url: str | None
    raw: dict

    @property
    def stratum(self) -> str:
        """The brief's document stratum, from the metadata flags."""
        return "author_ms" if self.is_manuscript else "oa_journal"


def _cache_path(pmcid: str, version: int) -> Path:
    # Shard by the last two digits so no directory holds too many files.
    shard = pmcid[-2:] if len(pmcid) >= 2 else "00"
    return config.CACHE / "pmc_metadata" / shard / f"{pmcid}.{version}.json"


def fetch_metadata(pmcid: str, version: int = 1,
                   timeout: int = 30) -> dict | None:
    """Return the raw metadata dict, from cache when present.

    Returns None if the object does not exist (HTTP 404), meaning that article
    version is not in the bucket. Absences are cached too.
    """
    global _last_request

    if not pmcid.startswith("PMC"):
        pmcid = f"PMC{pmcid}"

    path = _cache_path(pmcid, version)
    if path.exists():
        text = path.read_text()
        return None if text == "" else json.loads(text)

    url = f"{config.PMC_BUCKET_HTTPS}/metadata/{pmcid}.{version}.json"

    wait = MIN_INTERVAL_S - (time.time() - _last_request)
    if wait > 0:
        time.sleep(wait)
    resp = session().get(url, timeout=timeout)
    _last_request = time.time()

    path.parent.mkdir(parents=True, exist_ok=True)
    if resp.status_code == 404:
        path.write_text("")
        return None
    resp.raise_for_status()
    data = resp.json()
    path.write_text(json.dumps(data))
    return data


def get(pmcid: str, version: int = 1) -> PmcMeta | None:
    raw = fetch_metadata(pmcid, version)
    if raw is None:
        return None
    pmid_raw = str(raw.get("pmid") or "")
    return PmcMeta(
        pmcid=raw.get("pmcid") or pmcid,
        version=int(raw.get("version") or version),
        pmid=int(pmid_raw) if pmid_raw.isdigit() else None,
        doi=raw.get("doi"),
        title=raw.get("title"),
        citation=raw.get("citation"),
        license_code=raw.get("license_code"),
        is_pmc_openaccess=raw.get("is_pmc_openaccess"),
        is_manuscript=raw.get("is_manuscript"),
        is_retracted=raw.get("is_retracted"),
        is_historical_ocr=raw.get("is_historical_ocr"),
        xml_url=raw.get("xml_url"),
        text_url=raw.get("text_url"),
        raw=raw,
    )
