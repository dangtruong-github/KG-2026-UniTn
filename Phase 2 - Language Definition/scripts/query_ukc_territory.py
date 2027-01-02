"""Query the live UKC API for all Territory lemmas and save raw + summary JSON.

Uses only the Python standard library (no pip install needed).

Run from the project root (or inside scripts/):
  python3 scripts/resolve_ukc.py

Output:
  languages/territory/ukc_candidates.json

Optional flags:
  --timeout 20     per-request timeout in seconds (default: 15)
  --delay 0.3      pause between requests in seconds (default: 0.25)
  --no-alternates  query only the 27 exact build_language_territory.py lemmas
  --insecure       disable TLS verification (only if a cert chain error occurs)
  --out PATH       custom output JSON path
"""
import argparse
import json
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

_HERE = Path(__file__).resolve().parent
BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
DEFAULT_OUT = BASE_DIR / "languages" / "territory" / "ukc_candidates.json"

UKC_SEARCH = "https://ukc.datascientia.eu/api/synsets/search/{}/1"

# Exact 27 unique lemmas from build_language_territory.py:
#   - 10 direct UKC-TODO
#   - 13 parent-only UKC-TODO (population appears in both direct and parent-only = 23 pending)
#   - 4 reused Transportation UKC-* IDs (verified live below)
EXACT_LEMMAS = [
    # Direct UKC-TODO (10)
    "hospital", "address", "postal code", "telephone", "fax",
    "email", "website", "area", "population", "year",
    # Parent-only UKC-TODO (13)
    "municipality", "medical facility", "pharmacy", "care facility",
    "rehabilitation", "contact", "service", "statistic", "type",
    "management", "capacity", "count", "duration",
    # Reused from Transportation script (4)
    "identifier", "name", "latitude", "longitude",
]

# Extra phrasings that help with 0-match or device-only senses
ALTERNATE_LEMMAS = [
    "phone number",
    "telephone number",
    "email address",
    "zip code",
    "facility",
    "health facility",
    "nursing home",
    "url",
    "fax number",
]

# Expected reused IDs from build_language_territory.py (also referenced by has_vat_id & has_asl_code)
EXPECTED_REUSED_IDS = {
    "identifier": "38423",
    "name": "2",
    "latitude": "45423",
    "longitude": "45429",
}


def extract_items(payload):
    """Best-effort extraction of the synset list from an unknown JSON envelope."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("synsets", "results", "data", "items", "concepts", "entries"):
            val = payload.get(key)
            if isinstance(val, list):
                return val
        return [payload]
    return []


def pick_field(item: dict, candidates: tuple[str, ...]):
    for key in candidates:
        if key in item and item[key] not in (None, "", []):
            return item[key]
    return None


def summarize_item(item) -> str:
    if not isinstance(item, dict):
        return str(item)[:140]
    sid = pick_field(item, ("id", "ukc_id", "concept_id", "conceptId", "synset_id", "synsetId", "globalId"))
    pos = pick_field(item, ("pos", "part_of_speech", "partOfSpeech", "category"))
    gloss = pick_field(item, ("gloss", "definition", "description", "meaning"))
    words = pick_field(item, ("words", "lemmas", "senses", "labels", "terms", "synonyms"))
    if isinstance(words, list):
        cleaned = []
        for w in words[:5]:
            if isinstance(w, dict):
                cleaned.append(str(pick_field(w, ("lemma", "word", "text", "label", "name")) or w))
            else:
                cleaned.append(str(w))
        words_str = ", ".join(cleaned)
    else:
        words_str = str(words)[:80] if words else ""
    parts = [p for p in [f"id={sid}" if sid is not None else None,
                         f"pos={pos}" if pos is not None else None,
                         f"words=[{words_str}]" if words_str else None] if p]
    line = " | ".join(parts) if parts else f"keys={list(item.keys())[:8]}"
    if gloss:
        line += f"\n      gloss: {str(gloss).strip()[:160]}"
    return line


def find_expected_id(payload, expected_num: str) -> dict:
    """Check whether expected_num appears in an ID-like field (avoiding substring false hits)."""
    id_field_hit = False
    target_strs = {expected_num, f"UKC-{expected_num}", f"ukc-{expected_num}"}

    def walk(obj):
        nonlocal id_field_hit
        if id_field_hit:
            return
        if isinstance(obj, dict):
            for k, v in obj.items():
                kl = str(k).lower()
                if any(tok in kl for tok in ("id", "concept", "synset")):
                    if str(v).strip() in target_strs:
                        id_field_hit = True
                        return
                walk(v)
        elif isinstance(obj, list):
            for elem in obj:
                walk(elem)

    walk(payload)
    # Fallback strict token match (useful if UKC encodes IDs inside strings/URIs)
    token_hit = bool(re.search(rf"(?<!\d){re.escape(expected_num)}(?!\d)", json.dumps(payload)))
    return {
        "expected": f"UKC-{expected_num}",
        "id_field_match": id_field_hit,
        "token_match": token_hit,
    }


def fetch_lemma(lemma: str, timeout: int, ctx) -> dict:
    url = UKC_SEARCH.format(urllib.parse.quote(lemma, safe=""))
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "TTKG26-resolve-ukc/1.0 (+python-urllib)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            http_code = getattr(resp, "status", resp.getcode())
            ctype = resp.headers.get("Content-Type", "")
            raw_text = resp.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError:
            return {
                "url": url,
                "status": "non_json",
                "http_code": http_code,
                "content_type": ctype,
                "body_preview": raw_text[:400],
            }
        items = extract_items(payload)
        return {
            "url": url,
            "status": "ok",
            "http_code": http_code,
            "content_type": ctype,
            "match_count": len(items),
            "raw": payload,
        }
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")[:400]
        except Exception:
            pass
        return {
            "url": url,
            "status": "http_error",
            "http_code": exc.code,
            "error": str(exc.reason),
            "body_preview": body,
        }
    except Exception as exc:
        return {
            "url": url,
            "status": "network_error",
            "error": f"{type(exc).__name__}: {exc}",
        }


def main() -> None:
    ap = argparse.ArgumentParser(description="Query UKC API for Territory lemmas.")
    ap.add_argument("--timeout", type=int, default=15)
    ap.add_argument("--delay", type=float, default=0.25)
    ap.add_argument("--no-alternates", action="store_true")
    ap.add_argument("--insecure", action="store_true")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    ctx = ssl._create_unverified_context() if args.insecure else ssl.create_default_context()
    lemmas = EXACT_LEMMAS if args.no_alternates else EXACT_LEMMAS + ALTERNATE_LEMMAS

    results = {}
    first_ok_printed = False

    print(f"Querying {len(lemmas)} lemmas via {UKC_SEARCH}")
    if args.insecure:
        print("WARNING: TLS certificate verification disabled (--insecure).")
    print()

    for idx, lemma in enumerate(lemmas):
        if idx > 0 and args.delay > 0:
            time.sleep(args.delay)
        tag = "exact" if lemma in EXACT_LEMMAS else "alternate"
        entry = fetch_lemma(lemma, timeout=args.timeout, ctx=ctx)
        entry["group"] = tag
        if entry["status"] == "ok":
            items = extract_items(entry["raw"])
            if lemma in EXPECTED_REUSED_IDS:
                entry["reused_id_check"] = find_expected_id(entry["raw"], EXPECTED_REUSED_IDS[lemma])
            if not first_ok_printed and items:
                first_ok_printed = True
                sample_keys = list(items[0].keys()) if isinstance(items[0], dict) else type(items[0]).__name__
                print(f"[schema probe on '{lemma}'] top_type={type(entry['raw']).__name__}, item_keys={sample_keys}\n")
            print(f"=== [{tag}] {lemma} (HTTP {entry['http_code']}, {len(items)} items) ===")
            if not items:
                print("  (0 matches)")
            for i, it in enumerate(items[:5], 1):
                print(f"  [{i}] {summarize_item(it)}")
            if len(items) > 5:
                print(f"  ... ({len(items) - 5} more saved in JSON)")
            if "reused_id_check" in entry:
                chk = entry["reused_id_check"]
                print(f"  -> reused ID check {chk['expected']}: id_field_match={chk['id_field_match']}, token_match={chk['token_match']}")
        else:
            code_str = f"HTTP {entry['http_code']}" if "http_code" in entry else entry["status"]
            print(f"=== [{tag}] {lemma} ({code_str}) ===")
            detail = entry.get("error") or entry.get("body_preview", "")[:160]
            print(f"  ! {detail}")
        results[lemma] = entry
        print()

    out_obj = {
        "source": UKC_SEARCH,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "total_queried": len(lemmas),
        "results": results,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out_obj, indent=2, ensure_ascii=False), encoding="utf-8")

    ok_exact = [l for l in EXACT_LEMMAS if results[l]["status"] == "ok"]
    zero_exact = [l for l in ok_exact if results[l]["match_count"] == 0]
    err_exact = [l for l in EXACT_LEMMAS if results[l]["status"] != "ok"]
    reused_status = {
        l: results[l].get("reused_id_check")
        for l in EXPECTED_REUSED_IDS
        if l in results
    }

    print("=" * 60)
    print(f"Saved full output to {args.out}")
    print(f"Exact lemmas OK: {len(ok_exact)}/{len(EXACT_LEMMAS)}")
    print(f"Exact lemmas with 0 matches ({len(zero_exact)}): {zero_exact or 'none'}")
    print(f"Exact lemmas with errors ({len(err_exact)}): {err_exact or 'none'}")
    print("Reused Transportation UKC ID checks:")
    for l, chk in reused_status.items():
        print(f"  {l:12s} ({EXPECTED_REUSED_IDS[l]}): {chk or 'not retrieved'}")
    if len(ok_exact) == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
