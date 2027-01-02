"""Build the Phase 2 language artefacts for the Transportation part (dual UKC + OEWN).

Inputs (JSON config files in DATA_DIR, defaulting to languages/transportation/):
  terms_transportation.json     term definitions and kind labels
  ukc_transportation.json       UKC lookup mappings, lookup/fetch dates, and shared IDs
  oewn_transportation.json      OEWN lookup mappings and lexicon metadata

Outputs (in OUT_DIR, defaulting to languages/transportation/):
  Language_Resource_Table.csv   one row per term (OEWN columns/notes optional via --oewn / --no-oewn)
  TT_Language.ttl               domain language as OWL (Turtle), to open in Protege

Every concept has two ids (D-26, same columns as the Territory part, so the two tables can be merged):
  - ConceptID: the UKC "conceptId" written UKC-<n> (https://ukc.datascientia.eu/concept), looked up on 2026-12-08
    and found again on 2026-12-30;
  - OEWN SynsetID: the Open English WordNet synset written oewn-<synset> (https://en-word.net/, CC-BY 4.0),
    matched on 2026-12-30 by comparing word and gloss (exactly one match for every UKC concept).
Custom concepts (not found in either resource) get the project id TTKG26-<nn> and point to a parent concept.

Scope: Transportation part only (D-21). The Territory terms (Municipality, HealthFacility, Hospital, CareType
and their properties) were handed over to the teammate; their custom ids TTKG26-02, -07, -08, -09, -10, -15, -18
are left to the Territory part, so the numbering has gaps on purpose (no id clash when the KGs are merged).

has_name, has_identifier, has_latitude and has_longitude are also used by the Territory part: their entry in the
TTL has to stay identical in both parts.

Run:
  .venv/Scripts/python "Phase 2 - Language Definition/scripts/build_language_transportation.py"
  python3 scripts/build_language_transportation.py --no-oewn
  python3 scripts/build_language_transportation.py --data-dir path/to/jsons --out-dir languages/transportation --oewn
"""
import argparse
import csv
import json
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
DEFAULT_DATA_DIR = DEFAULT_BASE_DIR / "languages" / "transportation"
DEFAULT_OUT_DIR = DEFAULT_BASE_DIR / "languages" / "transportation"

TERMS_FILE = "terms_mappings.json"
UKC_FILE = "ukc_mappings.json"
OEWN_FILE = "oewn_mappings.json"

BASE = "http://knowdive.disi.unitn.it/etype#"
UKC_SEARCH = "https://ukc.datascientia.eu/api/synsets/search/{}/1"

# Parents taken from the course LTLO (Phase 1 - Purpose Definition/Information Gathering/knowledge_resources/LTLO-KG.owl).
# D-24: Stop is placed under LTLO `transport`, next to LTLO bus_stop / bus_station / railway_station / railway_halt.
# D-26: has_name is placed under LTLO `name`, as in the Territory part. has_identifier is NOT placed under LTLO `code`:
# that property is the 4-digit OSM feature-class code, not an identifier of one thing.
LTLO_NS = "http://www.semanticweb.org/lixiaoyue/ontologies/2023/2/untitled-ontology-26#"
LTLO_PARENTS: dict[str, tuple[str, str]] = {
    "Stop": ("transport", "A transport related place, such as parking lot, petrol (gas) station, ..."),
}
LTLO_DP_PARENTS: dict[str, tuple[str, str]] = {
    "has_name": ("name", "OSM name data property"),
}

OWL_KIND: dict[str, str] = {
    "E": "owl:Class",
    "O": "owl:ObjectProperty",
    "D": "owl:DatatypeProperty",
}


def load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Missing required JSON config file: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected top-level JSON object in {path}")
    return data


def load_inputs(data_dir: Path) -> tuple[
    list[dict[str, Any]],
    dict[str, str],
    dict[str, dict[str, Any]],
    str,
    str,
    set[str],
    dict[str, dict[str, Any]],
    str,
    str,
]:
    terms_cfg = load_json(data_dir / TERMS_FILE)
    ukc_cfg = load_json(data_dir / UKC_FILE)
    oewn_cfg = load_json(data_dir / OEWN_FILE)

    for key in ("kind_labels", "terms"):
        if key not in terms_cfg:
            raise KeyError(f"{TERMS_FILE} missing required key: {key!r}")
    for key in ("fetch_date", "team_verified_date", "shared_ukc", "mappings"):
        if key not in ukc_cfg:
            raise KeyError(f"{UKC_FILE} missing required key: {key!r}")
    for key in ("lexicon", "source_home", "mappings"):
        if key not in oewn_cfg:
            raise KeyError(f"{OEWN_FILE} missing required key: {key!r}")

    terms = terms_cfg["terms"]
    kind_labels = terms_cfg["kind_labels"]
    ukc_map = ukc_cfg["mappings"]
    ukc_fetch_date = ukc_cfg["fetch_date"]
    team_verified_date = ukc_cfg["team_verified_date"]
    shared_ukc = set(ukc_cfg["shared_ukc"])
    oewn_map = oewn_cfg["mappings"]
    oewn_lexicon = oewn_cfg["lexicon"]
    oewn_home = oewn_cfg["source_home"]

    if not terms:
        raise ValueError(f"{TERMS_FILE} contains no terms")

    if set(ukc_map) != set(oewn_map):
        diff = sorted(set(ukc_map) ^ set(oewn_map))
        raise ValueError(f"Key mismatch between {UKC_FILE} and {OEWN_FILE}: {diff}")

    required_term_keys = {
        "term", "kind", "phase1_name", "gloss", "concept_id",
        "ukc_ref", "custom", "dataset_columns",
    }
    for entry in terms:
        missing = required_term_keys - set(entry)
        if missing:
            raise KeyError(f"Term entry {entry.get('term', '<unknown>')} missing keys: {sorted(missing)}")
        if entry["kind"] not in kind_labels or entry["kind"] not in OWL_KIND:
            raise ValueError(f"Unknown kind {entry['kind']!r} for term {entry['term']!r}")
        ref = entry["ukc_ref"]
        lemma = entry.get("query_lemma") or (ref.split(" ", 2)[-1] if ref.startswith("parent") else ref)
        if lemma not in ukc_map:
            raise KeyError(f"Lemma {lemma!r} (term {entry['term']!r}) missing from {UKC_FILE}")
        if lemma not in oewn_map:
            raise KeyError(f"Lemma {lemma!r} (term {entry['term']!r}) missing from {OEWN_FILE}")
        expected_ukc_id = ref.split(" ")[1] if ref.startswith("parent") else entry["concept_id"]
        if expected_ukc_id != ukc_map[lemma]["concept_id"]:
            raise ValueError(
                f"UKC ConceptID mismatch for term {entry['term']!r} ({lemma!r}): "
                f"terms file has {expected_ukc_id!r}, {UKC_FILE} has {ukc_map[lemma]['concept_id']!r}"
            )

    for lemma, ukc_entry in ukc_map.items():
        flag = ukc_entry.get("shared_with_territory")
        expected = ukc_entry["concept_id"] in shared_ukc
        if flag is not None and bool(flag) != expected:
            raise ValueError(
                f"{UKC_FILE} mismatch for {lemma!r}: shared_with_territory={flag} "
                f"but concept_id {ukc_entry['concept_id']!r} in shared_ukc is {expected}"
            )

    return (
        terms,
        kind_labels,
        ukc_map,
        ukc_fetch_date,
        team_verified_date,
        shared_ukc,
        oewn_map,
        oewn_lexicon,
        oewn_home,
    )


def label(term: str) -> str:
    """Human label: HealthFacility -> health facility, has_postal_code -> has postal code."""
    if "_" in term:
        return term.replace("_", " ")
    out = ""
    for i, ch in enumerate(term):
        out += (" " + ch.lower()) if ch.isupper() and i else ch.lower()
    return out


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build Phase 2 Transportation language artefacts from JSON configs.")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Directory containing terms_transportation.json, ukc_transportation.json, and oewn_transportation.json",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Directory where Language_Resource_Table.csv and TT_Language.ttl will be written",
    )
    parser.add_argument(
        "--oewn",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Include or exclude OEWN columns and en-word.net notes in the CSV output (default: --oewn; TTL output is unaffected)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data_dir = args.data_dir.resolve()
    out_dir = args.out_dir.resolve()
    include_oewn = args.oewn

    (
        terms,
        kind_labels,
        ukc_map,
        ukc_fetch_date,
        team_verified_date,
        shared_ukc,
        oewn_map,
        _oewn_lexicon,
        oewn_home,
    ) = load_inputs(data_dir)

    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    verified_by = (
        f"Team ({team_verified_date}); ids found with the UKC API and the en-word.net API ({ukc_fetch_date})"
        if include_oewn
        else f"Team ({team_verified_date}); ids found with the UKC API ({ukc_fetch_date})"
    )

    for entry in terms:
        term = entry["term"]
        k = entry["kind"]
        p1 = entry["phase1_name"]
        gloss = entry["gloss"]
        cid = entry["concept_id"]
        ref = entry["ukc_ref"]
        custom = entry["custom"]
        cols = "; ".join(entry["dataset_columns"])
        lemma = entry.get("query_lemma") or (ref.split(" ", 2)[-1] if ref.startswith("parent") else ref)

        ukc = ukc_map[lemma]
        parent = ukc["concept_id"] if custom else cid
        ukc_query = ukc["search_query"]

        oewn = oewn_map[lemma]
        synset = oewn["synset_id"]
        ili = oewn["ili_id"] if oewn["ili_id"] is not None else ("none (OEWN-native)" if oewn.get("is_oewn_native") else "none")
        word = oewn["matched_lemma"]
        oewn_url = oewn["synset_url"] or oewn_home

        ltlo = LTLO_PARENTS.get(term) or LTLO_DP_PARENTS.get(term)
        row = {
            "Term": term,
            "Kind (etype / object property / data property)": kind_labels[k],
            "Phase 1 name": p1,
            "Gloss": gloss,
            "Parent concept in LTLO / UKC": (f"LTLO {ltlo[0]}; " if ltlo else "")
                                            + (parent if custom else f"{cid} ({lemma})"),
            "ConceptID": cid,
            "Source link": UKC_SEARCH.format(ukc_query.replace(" ", "%20")),
        }
        if include_oewn:
            row["OEWN SynsetID"] = f"parent {synset} ({word})" if custom else f"{synset} ({word})"
            row["OEWN ILI"] = ili
            row["OEWN Source link"] = oewn_url
        row.update({
            "Custom (new) term?": "yes" if custom else "no",
            "Dataset columns": cols,
            "Verified by": verified_by,
        })
        rows.append(row)

    csv_path = out_dir / "Language_Resource_Table.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    ttl = [
        f"@prefix : <{BASE}> .",
        "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        f"@prefix ltlo: <{LTLO_NS}> .",
        "",
        f"<{BASE[:-1]}> a owl:Ontology ;",
        '    rdfs:label "Territory and Transportation KG - Transportation part - domain language (LTLO subset)"@en ;',
        '    rdfs:comment "Phase 2 output: language terms aligned to the UKC, the Open English WordNet and the course LTLO (LTLO-KG.owl). '
        'Custom concepts use TTKG26-nn ids."@en .',
        "",
    ]
    for name, gloss in sorted(set(LTLO_PARENTS.values())):  # declare the reused LTLO classes
        ttl += [
            f"ltlo:{name} a owl:Class ;",
            f'    rdfs:label "{name}"@en ;',
            f'    rdfs:comment "{gloss} (course LTLO-KG.owl)"@en .',
            "",
        ]
    for name, gloss in sorted(set(LTLO_DP_PARENTS.values())):
        ttl += [
            f"ltlo:{name} a owl:DatatypeProperty ;",
            f'    rdfs:label "{name}"@en ;',
            f'    rdfs:comment "{gloss} (course LTLO-KG.owl)"@en .',
            "",
        ]
    for entry in terms:
        term = entry["term"]
        k = entry["kind"]
        gloss = entry["gloss"]
        cid = entry["concept_id"]
        ref = entry["ukc_ref"]
        custom = entry["custom"]
        g = gloss.replace('"', '\\"')
        lemma = entry.get("query_lemma") or (ref.split(" ", 2)[-1] if ref.startswith("parent") else ref)
        parent = ukc_map[lemma]["concept_id"]
        oewn = oewn_map[lemma]
        synset = oewn["synset_id"]
        word = oewn["matched_lemma"]
        extra = (
            f"; UKC parent {parent}; OEWN parent {synset} [{word}]"
            if custom
            else f"; OEWN {synset} [{word}]"
        )
        lines = [f":{term} a {OWL_KIND[k]} ;"]
        if term in LTLO_PARENTS:
            extra += f"; LTLO parent {LTLO_PARENTS[term][0]}"
            lines.append(f"    rdfs:subClassOf ltlo:{LTLO_PARENTS[term][0]} ;")
        if term in LTLO_DP_PARENTS:
            extra += f"; LTLO parent {LTLO_DP_PARENTS[term][0]}"
            lines.append(f"    rdfs:subPropertyOf ltlo:{LTLO_DP_PARENTS[term][0]} ;")
        ttl += lines + [
            f'    rdfs:label "{label(term)}"@en ;',
            f'    rdfs:comment "{g} ({cid}{extra})"@en .',
            "",
        ]
    ttl_path = out_dir / "TT_Language.ttl"
    ttl_path.write_text("\n".join(ttl), encoding="utf-8", newline="\n")

    # Sanity checks
    term_kinds = {t["term"]: t["kind"] for t in terms}
    assert all(term_kinds[t] == "E" for t in LTLO_PARENTS), "Non-etype in LTLO_PARENTS"
    assert all(term_kinds[t] == "D" for t in LTLO_DP_PARENTS), "Non-DP in LTLO_DP_PARENTS"
    assert all(r["ConceptID"] != "UKC-TODO" for r in rows), "Unresolved UKC-TODO ConceptID"
    if include_oewn:
        assert all("OEWN-TODO" not in r["OEWN SynsetID"] for r in rows), "Unresolved OEWN-TODO"

    n = {k: sum(1 for t in terms if t["kind"] == k) for k in kind_labels}
    c = {k: sum(1 for t in terms if t["kind"] == k and t["custom"]) for k in kind_labels}
    print(
        f"Wrote {csv_path.name} and {ttl_path.name} to {out_dir}\n"
        f"terms: {len(terms)}  etypes {n['E']} (custom {c['E']}), object props {n['O']} (custom {c['O']}), "
        f"data props {n['D']} (custom {c['D']})\n"
        f"csv OEWN: {'included' if include_oewn else 'excluded'} | "
        f"shared UKC IDs: {len(shared_ukc)} | unique lemmas: {len(oewn_map)}"
    )


if __name__ == "__main__":
    main()
