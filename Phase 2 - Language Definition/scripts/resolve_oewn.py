"""Look up candidate Open English WordNet (en-word.net) synsets for Territory lemmas.

Setup (run once):
  pip install wn
  python3 -m wn download oewn:2025+

Run from the project root (or inside scripts/):
  python3 scripts/resolve_oewn.py

Prints noun synset candidates (ID, ILI, lemmas, definition, hypernyms) and saves
them to languages/territory/oewn_candidates.json for manual sense selection.
"""
import json
from pathlib import Path

import wn

_HERE = Path(__file__).resolve().parent
BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
OUT_PATH = BASE_DIR / "languages" / "territory" / "oewn_candidates.json"

# Exact 27 unique lemmas used as keys in OEWN_MAP inside build_language_territory.py
OEWN_MAP_LEMMAS = [
    # Direct (10)
    "hospital", "address", "postal code", "telephone", "fax",
    "email", "website", "area", "population", "year",
    # Parent-only (13)
    "municipality", "medical facility", "pharmacy", "care facility",
    "rehabilitation", "contact", "service", "statistic", "type",
    "management", "capacity", "count", "duration",
    # Currently reused from Transportation as UKC-* (4)
    "identifier", "name", "latitude", "longitude",
]

# Extra fallback phrasings if an exact lemma returns 0 matches or device-only senses
ALTERNATE_LEMMAS = [
    "phone number",
    "telephone number",
    "email address",
    "zip code",
    "facility",
    "health facility",
]


def get_oewn_lexicon() -> str:
    installed = []
    for lex in wn.lexicons():
        spec = lex.specifier()
        if "oewn" in spec.lower() or "ewn" in spec.lower():
            installed.append(spec)
    if not installed:
        raise SystemExit(
            "No local OEWN lexicon found. Run: python3 -m wn download oewn:2025+"
        )
    return sorted(installed)[-1]


def main() -> None:
    lex = get_oewn_lexicon()
    print(f"Using lexicon: {lex}\n")
    wordnet = wn.Wordnet(lex)
    results = {}

    for lemma in OEWN_MAP_LEMMAS + ALTERNATE_LEMMAS:
        synsets = wordnet.synsets(lemma, pos="n")
        entries = []
        for s in synsets[:8]:
            ili = s.ili
            ili_id = ili.id if hasattr(ili, "id") else ili
            entries.append({
                "id": s.id,
                "ili": ili_id,
                "lemmas": list(s.lemmas()),
                "definition": s.definition(),
                "hypernyms": [
                    f"{h.id} ({', '.join(h.lemmas()[:3])})"
                    for h in s.hypernyms()
                ],
            })
        tag = "exact" if lemma in OEWN_MAP_LEMMAS else "alternate"
        results[lemma] = {"group": tag, "total_matches": len(synsets), "candidates": entries}
        print(f"=== [{tag}] {lemma} ({len(synsets)} noun synsets) ===")
        if not entries:
            print("  (no exact match — check alternate phrasings or pick a hypernym)")
        for i, e in enumerate(entries, 1):
            print(f"  [{i}] {e['id']} | ili={e['ili']} | {e['lemmas'][:4]}")
            print(f"      def: {e['definition']}")
            if e["hypernyms"]:
                print(f"      hyper: {e['hypernyms'][:2]}")
        print()

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps({"lexicon": lex, "results": results}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    missing = [l for l in OEWN_MAP_LEMMAS if not results[l]["candidates"]]
    print(f"Saved candidates to {OUT_PATH}")
    print(f"Exact OEWN_MAP lemmas with 0 matches ({len(missing)}): {missing or 'none'}")


if __name__ == "__main__":
    main()
