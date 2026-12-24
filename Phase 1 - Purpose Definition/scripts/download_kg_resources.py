import hashlib
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError

BASE_URL = "https://drive.usercontent.google.com/download?id={file_id}&export=download"
_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
OUTPUT_DIR = Path(DEFAULT_BASE_DIR) / "knowledge_resources"

# (filename, drive_file_id, expected_size_bytes)
FILES = [
    ("LTLO-KG.owl", "1rzHcSql8FBAGsNiTTJoHwM8hJk2F0Dmb", 532875),
    ("KTLO-KG.owl", "10Lu7s5y9bZ-lumUBpHMM4f6XQhpUe1Sd", 536564),
    ("GTFS.n3", "1ylaUUB1lBxxNrY2cIfH5lJSU349o-Jty", 35262),
    ("time.n3", "13Rk9WgERSgiYB_Ou7gjQtd1DPGYhCuyN", 61850),
    ("place-schema-org.owl", "1cDvr5Q2MejNbxPTSiCMn45DLv0r29sS_", 43892),
    ("intangible-schema-org.owl", "1Pot4hSG-pMAQJ8skY9zAljt-VVrX-3YM", 182199),
]


def download_file(filename: str, file_id: str, expected_size: int) -> dict[str, Any]:
    url = BASE_URL.format(file_id=file_id)
    dest_path = OUTPUT_DIR / filename
    record: dict[str, Any] = {
        "slot": "KG-res",
        "filename": filename,
        "url": url,
        "status": "pending",
        "bytes": 0,
        "sha256": None,
        "note": "",
        "error": None,
    }

    print(f"Downloading {filename} ...")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            content_type = response.headers.get("Content-Type", "")
            data = response.read()
    except (HTTPError, URLError) as e:
        record["status"] = "error"
        record["error"] = str(e)
        print(f"  [ERROR] Failed to download {filename}: {e}")
        return record

    # Catch cases where Drive returns a login/permission HTML page instead of the file
    if "text/html" in content_type.lower():
        msg = "Received HTML instead of file (check sharing permissions or Drive quota)."
        record["status"] = "error"
        record["error"] = msg
        print(f"  [ERROR] {msg}")
        return record

    dest_path.write_bytes(data)

    actual_size = len(data)
    record["status"] = "ok"
    record["bytes"] = actual_size
    record["sha256"] = hashlib.sha256(data).hexdigest()

    if actual_size == expected_size:
        print(f"  [OK] {dest_path} ({actual_size:,} bytes)")
    else:
        warn = f"Expected {expected_size:,} bytes, got {actual_size:,} bytes"
        record["note"] = warn
        print(f"  [WARN] {dest_path} ({actual_size:,} bytes, expected {expected_size:,} bytes)")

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
            f"[{r['status'].upper():7s}] {r['slot']:8s} | {r['filename']} | "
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
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    timestamp_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    records = [download_file(name, fid, size) for name, fid, size in FILES]
    write_download_date(OUTPUT_DIR, records, timestamp_iso)

    succeeded = sum(1 for r in records if r["status"] == "ok")
    print(f"\nFinished: {succeeded}/{len(FILES)} files downloaded to '{OUTPUT_DIR}/'.")


if __name__ == "__main__":
    main()
