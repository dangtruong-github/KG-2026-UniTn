import hashlib
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError

DATASET_SLUG = "trasporti-pubblici-del-trentino-formato-gtfs"
CKAN_API_URL = f"https://dati.trentino.it/api/3/action/package_show?{urllib.parse.urlencode({'id': DATASET_SLUG})}"

# Maps a case-insensitive substring of the CKAN resource name to (slot, local_filename)
TARGETS = {
    "gtfs urbano tte": ("GTFS-urb", "gtfs_urbano.zip"),
    "gtfs extraurbano tte": ("GTFS-ext", "gtfs_extraurbano.zip"),
}

DOWNLOAD_FILES = True  # Set to True to download the ZIPs after printing the URLs
CHUNK_SIZE = 1024 * 256

_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
OUTPUT_DIR = Path(DEFAULT_BASE_DIR) / "raw" / "transportation"


def fetch_gtfs_urls() -> list[dict[str, str]]:
    """Query the CKAN API and return matching target metadata."""
    req = urllib.request.Request(
        CKAN_API_URL,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))

    if not payload.get("success"):
        raise RuntimeError(f"CKAN API error: {payload.get('error', 'Unknown error')}")

    resources = payload.get("result", {}).get("resources", [])
    found: list[dict[str, str]] = []

    for res in resources:
        name = (res.get("name") or "").strip().lower()
        url = res.get("url")
        if not url:
            continue
        for target_key, (slot, local_name) in TARGETS.items():
            if target_key in name:
                found.append(
                    {
                        "slot": slot,
                        "filename": local_name,
                        "url": url,
                        "note": res.get("name") or "",
                    }
                )

    return found


def download_file(item: dict[str, str], dest_path: Path) -> dict[str, Any]:
    record: dict[str, Any] = {
        "slot": item["slot"],
        "filename": item["filename"],
        "path": str(dest_path),
        "url": item["url"],
        "status": "pending",
        "bytes": 0,
        "sha256": None,
        "content_type": None,
        "last_modified": None,
        "note": item.get("note", ""),
        "error": None,
    }

    print(f"Downloading {dest_path} from {item['url']} ...")
    req = urllib.request.Request(item["url"], headers={"User-Agent": "Mozilla/5.0"})
    digest = hashlib.sha256()
    total = 0

    try:
        with urllib.request.urlopen(req, timeout=120) as response, dest_path.open("wb") as out_file:
            record["content_type"] = response.headers.get("Content-Type")
            record["last_modified"] = response.headers.get("Last-Modified")
            while chunk := response.read(CHUNK_SIZE):
                out_file.write(chunk)
                digest.update(chunk)
                total += len(chunk)

        if total == 0:
            raise ValueError("Downloaded empty file (0 bytes)")

        record["status"] = "ok"
        record["bytes"] = total
        record["sha256"] = digest.hexdigest()
        print(f"Saved: {dest_path} ({total / 1024:.1f} KB)")
    except (HTTPError, URLError, ValueError) as e:
        record["status"] = "error"
        record["error"] = str(e)
        print(f"Failed to download {item['filename']}: {e}")

    return record


def write_download_date(out_dir: Path, records: list[dict[str, Any]], timestamp_iso: str) -> None:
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

    log_path = out_dir / "DOWNLOAD_DATE.txt"
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Log written to {log_path}")


def main() -> None:
    timestamp_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    try:
        items = fetch_gtfs_urls()
    except (HTTPError, URLError, RuntimeError, json.JSONDecodeError) as e:
        print(f"Failed to query CKAN API: {e}")
        return

    if not items:
        print("No matching GTFS resources found in the dataset.")
        return

    print("Found GTFS download URLs:")
    for item in items:
        print(f"  {item['filename']}: {item['url']}")

    if DOWNLOAD_FILES:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        records = [download_file(item, OUTPUT_DIR / item["filename"]) for item in items]
        write_download_date(OUTPUT_DIR, records, timestamp_iso)


if __name__ == "__main__":
    main()
