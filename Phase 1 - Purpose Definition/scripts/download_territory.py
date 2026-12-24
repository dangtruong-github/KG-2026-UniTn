#!/usr/bin/env python3
"""
Download raw Territory datasets (T1-T5) for the Trentino Territory & Transportation KG.

Layout follows info.md:
  Phase 1 - Purpose Definition/Information Gathering/
    scripts/download_datasets.py
    raw/                        <- unmodified downloads, DOWNLOAD_DATE.txt, manifest JSON

No third-party packages required (Python 3.8+ standard library only).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

USER_AGENT = "UniTn-KG2026-Territory-Downloader/1.0 (+https://dati.trentino.it)"
CHUNK_SIZE = 1024 * 256

# Exact Overpass query from PROCESS_LOG.md (admin_level=8 municipalities in IT-TN)
OVERPASS_QUERY = (
    '[out:json][timeout:180];'
    'area["ISO3166-2"="IT-TN"]->.a;'
    'relation["boundary"="administrative"]["admin_level"="8"](area.a);'
    'out geom;'
)

CKAN_SEARCH_URL = "https://dati.trentino.it/api/3/action/package_search"
ALLOWED_CKAN_FORMATS = {"CSV", "PDF", "JSON", "GEOJSON", "ZIP", "SHP", "XLSX", "XLS"}
DISCOVERY_KEYWORDS = (
    "semiresidenziale",
    "riabilitazion",
    "poliambulator",
    "ambulator",
    "ricovero",
    "ospedal",
    "residenziale",
    "farmac",
    "strutture sanitarie",
)

# Direct, verified download targets mapped to provisional slots T1-T5
DIRECT_DOWNLOADS: list[dict[str, str]] = [
    {
        "slot": "T1",
        "filename": "istat_limiti_2026_g.zip",
        "url": "https://www.istat.it/storage/cartografia/confini_amministrativi/generalizzati/2026/Limiti01012026_g.zip",
        "dataset_page": "https://www.istat.it/notizia/confini-delle-unita-amministrative-a-fini-statistici-al-1-gennaio-2018-2/",
        "license": "CC BY 4.0",
        "note": "ISTAT administrative boundaries 2026-01-01 (generalised, WGS84 UTM32N shapefile)",
    },
    {
        "slot": "T2",
        "filename": "demo_istat_posas_2025_comuni.zip",
        "url": "https://demo.istat.it/data/posas/POSAS_2025_it_Comuni.zip",
        "dataset_page": "https://demo.istat.it/app/?i=POS",
        "license": "CC BY 4.0 (verify on portal)",
        "note": "Verified 2025 direct ZIP. For 2026-01-01 population, inspect demo.istat.it/?i=POS and pass --posas-url.",
    },
    {
        "slot": "T3",
        "filename": "apss_ospedali.csv",
        "url": "https://servizi.apss.tn.it/opendata/OSPEDALI001.csv",
        "dataset_page": "https://dati.trentino.it/dataset/strutture-di-ricovero-e-cura",
        "license": "CC BY 4.0 (verify via CKAN)",
        "note": "APSS hospital facilities (verify file timestamp during profiling)",
    },
    {
        "slot": "T3-doc",
        "filename": "apss_ospedali_doc.pdf",
        "url": "https://servizi.apss.tn.it/opendata/OSPEDALI001_documentazione.pdf",
        "dataset_page": "https://dati.trentino.it/dataset/strutture-di-ricovero-e-cura",
        "license": "CC BY 4.0 (verify via CKAN)",
        "note": "Field documentation for OSPEDALI001.csv (HSP11 metadata)",
    },
    {
        "slot": "T4",
        "filename": "apss_farmacie.csv",
        "url": "https://servizi.apss.tn.it/opendata/FARM001.csv",
        "dataset_page": "https://dati.trentino.it/dataset/farmacie-pat",
        "license": "CC BY 4.0 (verify via CKAN)",
        "note": "APSS active pharmacies in Province of Trento (flagged 2021 in PROCESS_LOG.md)",
    },
    {
        "slot": "T4",
        "filename": "apss_parafarmacie.csv",
        "url": "https://servizi.apss.tn.it/opendata/PARAFARM001.csv",
        "dataset_page": "https://servizi.apss.tn.it/opendata/",
        "license": "CC BY 4.0 (verify via CKAN)",
        "note": "APSS parapharmacies (directory listing showed 2018 timestamp; verify currency)",
    },
    {
        "slot": "T5",
        "filename": "apss_strutture_sanitarie.csv",
        "url": "https://servizi.apss.tn.it/opendata/SANSTRUT001.csv",
        "dataset_page": "https://dati.trentino.it/dataset/strutture-sanitarie-dell-azienda-sanitaria-e-convenzionate",
        "license": "CC BY 4.0",
        "note": "APSS public & accredited health facilities (STS.11; updated 2026-03-31 per PROCESS_LOG.md)",
    },
    {
        "slot": "T5-doc",
        "filename": "apss_strutture_sanitarie_doc.pdf",
        "url": "http://servizi.apss.tn.it/opendata/SANSTRUT001_documentazione.pdf",
        "dataset_page": "https://dati.trentino.it/dataset/strutture-sanitarie-dell-azienda-sanitaria-e-convenzionate",
        "license": "CC BY 4.0",
        "note": "Field documentation for SANSTRUT001.csv",
    },
    {
        "slot": "T5",
        "filename": "apss_assistenza_residenziale.csv",
        "url": "https://servizi.apss.tn.it/opendata/ASSRESIDENZIALE001.csv",
        "dataset_page": "https://dati.trentino.it/en/dataset/assistenza-residenziale/resource/6beecbb3-4d12-4069-a284-4faa1a00d83c",
        "license": "CC BY 4.0 (verify via CKAN)",
        "note": "APSS residential care activity dataset",
    },
]

DETAILED_ISTAT_ITEM = {
    "slot": "T1-detailed",
    "filename": "istat_limiti_2026_detailed.zip",
    "url": "https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2026/Limiti01012026.zip",
    "dataset_page": "https://www.istat.it/notizia/confini-delle-unita-amministrative-a-fini-statistici-al-1-gennaio-2018-2/",
    "license": "CC BY 4.0",
    "note": "ISTAT administrative boundaries 2026-01-01 (non-generalised, detailed WGS84 UTM32N shapefile)",
}


def normalize_url(url: str) -> str:
    """Normalize URL for duplicate detection across http/https APSS links."""
    parsed = urllib.parse.urlsplit(url.strip())
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    if netloc == "servizi.apss.tn.it" and scheme == "http":
        scheme = "https"
    path = parsed.path.rstrip("/")
    return urllib.parse.urlunsplit((scheme, netloc, path, parsed.query, ""))


def sanitize_filename(name: str, fallback: str = "resource") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("._")
    return cleaned or fallback


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def make_request(url: str, data: bytes | None = None) -> urllib.request.Request:
    headers = {"User-Agent": USER_AGENT}
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded; charset=utf-8"
    return urllib.request.Request(url, data=data, headers=headers)


def fetch_json(url: str, timeout: int = 60, retries: int = 3) -> Any:
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(make_request(url), timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            last_err = err
            if err.code in {429, 500, 502, 503, 504} and attempt < retries:
                time.sleep(2 ** attempt)
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as err:
            last_err = err
            if attempt < retries:
                time.sleep(2 ** attempt)
                continue
            raise
    raise RuntimeError(f"Failed to fetch JSON from {url}: {last_err}")


def download_file(
    url: str,
    dest: Path,
    slot: str,
    dataset_page: str = "",
    license_name: str = "",
    note: str = "",
    data: bytes | None = None,
    force: bool = False,
    timeout: int = 180,
    retries: int = 3,
) -> dict[str, Any]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    record: dict[str, Any] = {
        "slot": slot,
        "filename": dest.name,
        "path": str(dest),
        "url": url,
        "dataset_page": dataset_page,
        "license": license_name,
        "note": note,
        "status": "pending",
        "bytes": 0,
        "sha256": None,
        "content_type": None,
        "last_modified": None,
        "error": None,
    }

    if dest.exists() and dest.stat().st_size > 0 and not force:
        record["status"] = "skipped"
        record["bytes"] = dest.stat().st_size
        record["sha256"] = sha256_file(dest)
        print(f"  [SKIP] {slot:12s} {dest.name} (already exists, {record['bytes']:,} bytes)")
        return record

    tmp = dest.with_name(dest.name + ".part")
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            digest = hashlib.sha256()
            total = 0
            with urllib.request.urlopen(make_request(url, data=data), timeout=timeout) as resp:
                record["content_type"] = resp.headers.get("Content-Type")
                record["last_modified"] = resp.headers.get("Last-Modified")
                with tmp.open("wb") as fh:
                    for chunk in iter(lambda: resp.read(CHUNK_SIZE), b""):
                        fh.write(chunk)
                        digest.update(chunk)
                        total += len(chunk)

            if total == 0:
                raise ValueError("Downloaded empty file (0 bytes)")

            tmp.replace(dest)
            record["status"] = "ok"
            record["bytes"] = total
            record["sha256"] = digest.hexdigest()

            ctype = (record["content_type"] or "").lower()
            if "text/html" in ctype and dest.suffix.lower() in {".csv", ".zip", ".json", ".pdf"}:
                record["note"] = (record["note"] + " | WARNING: received text/html! Check URL.").strip(" |")
                print(f"  [WARN] {slot:12s} {dest.name} ({total:,} bytes) returned text/html!")
            else:
                print(f"  [OK]   {slot:12s} {dest.name} ({total:,} bytes)")
            return record

        except urllib.error.HTTPError as err:
            last_err = err
            if err.code in {429, 500, 502, 503, 504} and attempt < retries:
                wait = 2 ** attempt
                print(f"  [RETRY {attempt}/{retries}] {dest.name}: HTTP {err.code}, waiting {wait}s...")
                time.sleep(wait)
                continue
            break
        except (urllib.error.URLError, TimeoutError, ValueError) as err:
            last_err = err
            if attempt < retries:
                wait = 2 ** attempt
                print(f"  [RETRY {attempt}/{retries}] {dest.name}: {err}, waiting {wait}s...")
                time.sleep(wait)
                continue
            break
        finally:
            if tmp.exists() and record["status"] != "ok":
                tmp.unlink(missing_ok=True)

    record["status"] = "error"
    record["error"] = str(last_err)
    print(f"  [FAIL] {slot:12s} {dest.name}: {last_err}")
    return record


def query_ckan_catalog(out_dir: Path) -> list[dict[str, Any]]:
    """Query Open Data Trentino CKAN API for APSS datasets, poliambulatori, and ospedali."""
    queries = [
        {"fq": "organization:azienda-provinciale-per-i-servizi-sanitari", "rows": "100"},
        {"q": "poliambulatori", "rows": "50"},
        {"q": "ospedali", "rows": "50"},
    ]
    seen_ids: set[str] = set()
    packages: list[dict[str, Any]] = []

    for params in queries:
        url = f"{CKAN_SEARCH_URL}?{urllib.parse.urlencode(params)}"
        print(f"  Querying CKAN: {url}")
        payload = fetch_json(url, timeout=60, retries=3)
        if not payload.get("success"):
            print(f"  [WARN] CKAN returned success=False for {params}")
            continue
        for pkg in payload.get("result", {}).get("results", []):
            pid = pkg.get("id")
            if pid and pid not in seen_ids:
                seen_ids.add(pid)
                packages.append(
                    {
                        "id": pid,
                        "name": pkg.get("name"),
                        "title": pkg.get("title"),
                        "organization": (pkg.get("organization") or {}).get("title"),
                        "organization_name": (pkg.get("organization") or {}).get("name"),
                        "license_title": pkg.get("license_title"),
                        "metadata_modified": pkg.get("metadata_modified"),
                        "dataset_page": f"https://dati.trentino.it/dataset/{pkg.get('name')}",
                        "resources": [
                            {
                                "id": r.get("id"),
                                "name": r.get("name"),
                                "format": r.get("format"),
                                "url": r.get("url"),
                                "last_modified": r.get("last_modified") or r.get("created"),
                            }
                            for r in pkg.get("resources", [])
                        ],
                    }
                )

    catalog_path = out_dir / "ckan_apss_catalog.json"
    catalog_path.write_text(json.dumps(packages, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  Saved {len(packages)} unique CKAN package records to {catalog_path.name}")
    return packages


def download_ckan_discoveries(
    packages: list[dict[str, Any]],
    out_dir: Path,
    already_downloaded: set[str],
    force: bool,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    discovered_dir = out_dir / "ckan_discovered"

    for pkg in packages:
        haystack = f"{pkg.get('title', '')} {pkg.get('name', '')}".lower()
        is_apss = pkg.get("organization_name") == "azienda-provinciale-per-i-servizi-sanitari"
        matches_kw = any(kw in haystack for kw in DISCOVERY_KEYWORDS)
        if not (is_apss or matches_kw):
            continue

        for res in pkg.get("resources", []):
            res_url = (res.get("url") or "").strip()
            res_fmt = (res.get("format") or "").strip().upper()
            if not res_url or not res_url.startswith(("http://", "https://")):
                continue
            if res_fmt and res_fmt not in ALLOWED_CKAN_FORMATS:
                continue
            if normalize_url(res_url) in already_downloaded:
                continue

            parsed_path = Path(urllib.parse.urlsplit(res_url).path)
            raw_name = parsed_path.name or f"{res.get('name') or 'resource'}.{res_fmt.lower() or 'dat'}"
            if not Path(raw_name).suffix and res_fmt:
                raw_name = f"{raw_name}.{res_fmt.lower()}"
            fname = sanitize_filename(f"{pkg.get('name', 'pkg')}__{raw_name}")
            if len(fname) > 150:
                stem, ext = Path(fname).stem[:135], Path(fname).suffix
                fname = f"{stem}{ext}"

            rec = download_file(
                url=res_url,
                dest=discovered_dir / fname,
                slot="CKAN-auto",
                dataset_page=pkg.get("dataset_page", ""),
                license_name=pkg.get("license_title") or "",
                note=f"{pkg.get('title')} (CKAN modified: {pkg.get('metadata_modified')})",
                force=force,
            )
            records.append(rec)
            already_downloaded.add(normalize_url(res_url))

    return records


def write_logs(out_dir: Path, records: list[dict[str, Any]], timestamp_iso: str) -> None:
    manifest_path = out_dir / "download_manifest.json"
    manifest = {
        "downloaded_at_utc": timestamp_iso,
        "output_dir": str(out_dir),
        "records": records,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        f"Download timestamp (UTC): {timestamp_iso}",
        "",
        "FILES",
        "-----",
    ]
    for r in records:
        sha_short = r["sha256"][:12] if r["sha256"] else "-"
        lines.append(
            f"[{r['status'].upper():7s}] {r['slot']:12s} | {r['filename']} | "
            f"{r['bytes']:,} B | sha256:{sha_short} | {r['url']}"
        )
        if r.get("error"):
            lines.append(f"          ERROR: {r['error']}")
        elif r.get("note"):
            lines.append(f"          NOTE:  {r['note']}")

    lines.extend(
        [
            "",
            "MANUAL CHECKS / PENDING ITEMS",
            "-----------------------------",
            "- T2 (2026 population): https://demo.istat.it/app/?i=POS and https://statweb.provincia.tn.it/annuario/default.aspx?t=dp&c=3",
            "- T4 (fresh national pharmacy/parapharmacy CSVs): https://www.dati.gov.it/view-dataset?organization=ministero-della-salute&groups=economia%7Csalute%7Cgiustizia%7Cgoverno%7Ccultura&page=2",
            "- Course Drive (LTLO/KTLO/fragments): https://drive.google.com/drive/folders/1P6mqXZVkrJTMq8YcwsG_p9DXrcBjyjpp",
        ]
    )
    (out_dir / "DOWNLOAD_DATE.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    _HERE = Path(__file__).resolve().parent.parent
    DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
    default_out = DEFAULT_BASE_DIR / "raw/territory"
    parser = argparse.ArgumentParser(
        description="Download raw Territory datasets (T1-T5) for the Trentino KG project."
    )
    parser.add_argument("--output-dir", type=Path, default=default_out, help="Target raw/ directory.")
    parser.add_argument(
        "--include-detailed",
        action="store_true",
        help="Also download non-generalised ISTAT Limiti01012026.zip (larger file).",
    )
    parser.add_argument(
        "--posas-url",
        type=str,
        default=None,
        help="Override T2 Demo ISTAT URL (e.g., if you copy the exact 2026 CSV-in-ZIP link).",
    )
    parser.add_argument("--skip-overpass", action="store_true", help="Skip OSM Overpass municipality query.")
    parser.add_argument("--skip-ckan", action="store_true", help="Skip Open Data Trentino CKAN discovery.")
    parser.add_argument(
        "--discover-only",
        action="store_true",
        help="Save ckan_apss_catalog.json without downloading extra discovered CKAN resources.",
    )
    parser.add_argument("--force", action="store_true", help="Re-download and overwrite existing files.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    out_dir: Path = args.output_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamp_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    print(f"Target raw directory: {out_dir}")
    print(f"Timestamp (UTC):      {timestamp_iso}\n")

    items = [dict(item) for item in DIRECT_DOWNLOADS]
    if args.posas_url:
        for item in items:
            if item["slot"] == "T2":
                item["url"] = args.posas_url
                item["filename"] = sanitize_filename(Path(urllib.parse.urlsplit(args.posas_url).path).name, "istat_pop.zip")
                item["note"] = "Custom Demo ISTAT population URL supplied via --posas-url"
    if args.include_detailed:
        items.append(DETAILED_ISTAT_ITEM)

    records: list[dict[str, Any]] = []
    downloaded_urls: set[str] = set()

    print("=== Step 1: Direct dataset downloads (T1-T5) ===")
    for item in items:
        rec = download_file(
            url=item["url"],
            dest=out_dir / item["filename"],
            slot=item["slot"],
            dataset_page=item["dataset_page"],
            license_name=item["license"],
            note=item["note"],
            force=args.force,
        )
        records.append(rec)
        downloaded_urls.add(normalize_url(item["url"]))

    if not args.skip_overpass:
        print("\n=== Step 2: OpenStreetMap Overpass query (T1 cross-check) ===")
        overpass_body = urllib.parse.urlencode({"data": OVERPASS_QUERY}).encode("utf-8")
        rec = download_file(
            url="https://overpass-api.de/api/interpreter",
            dest=out_dir / "osm_comuni_trentino.json",
            slot="T1-OSM",
            dataset_page="https://www.openstreetmap.org",
            license_name="ODbL (© OpenStreetMap contributors)",
            note="166 Trentino municipalities (admin_level=8, IT-TN) with ISTAT code, population, Wikidata",
            data=overpass_body,
            force=args.force,
            timeout=240,
        )
        records.append(rec)

    if not args.skip_ckan:
        print("\n=== Step 3: Open Data Trentino CKAN discovery (T5 extras + poliambulatori) ===")
        try:
            packages = query_ckan_catalog(out_dir)
            for pkg in packages:
                print(f"    - {pkg.get('title')} [{pkg.get('name')}] (mod: {str(pkg.get('metadata_modified'))[:10]})")
            if not args.discover_only:
                ckan_records = download_ckan_discoveries(
                    packages=packages,
                    out_dir=out_dir,
                    already_downloaded=downloaded_urls,
                    force=args.force,
                )
                records.extend(ckan_records)
        except Exception as err:
            print(f"  [FAIL] CKAN discovery failed: {err}")
            records.append(
                {
                    "slot": "CKAN-meta",
                    "filename": "ckan_apss_catalog.json",
                    "path": str(out_dir / "ckan_apss_catalog.json"),
                    "url": CKAN_SEARCH_URL,
                    "dataset_page": "https://dati.trentino.it",
                    "license": "",
                    "note": "CKAN metadata discovery failed",
                    "status": "error",
                    "bytes": 0,
                    "sha256": None,
                    "content_type": None,
                    "last_modified": None,
                    "error": str(err),
                }
            )

    write_logs(out_dir, records, timestamp_iso)

    ok_count = sum(1 for r in records if r["status"] == "ok")
    skip_count = sum(1 for r in records if r["status"] == "skipped")
    err_count = sum(1 for r in records if r["status"] == "error")
    print(f"\nDone: {ok_count} downloaded, {skip_count} skipped, {err_count} failed.")
    print(f"Logs written to {out_dir / 'DOWNLOAD_DATE.txt'} and {out_dir / 'download_manifest.json'}")
    return 1 if err_count else 0


if __name__ == "__main__":
    sys.exit(main())
