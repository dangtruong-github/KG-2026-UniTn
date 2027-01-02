"""Build the Phase 2 language artefacts for the Territory part (dual UKC + OEWN).

Inputs (JSON config files in DATA_DIR, defaulting to languages/territory/):
  terms_territory.json          term definitions and kind labels
  ukc_territory.json            UKC lookup mappings, fetch date, and reused IDs
  oewn_territory.json           OEWN lookup mappings and lexicon metadata

Outputs (in OUT_DIR, defaulting to languages/territory/):
  Language_Resource_Table.csv   one row per term (OEWN columns/notes optional via --oewn / --no-oewn)
  TT_Language.ttl               domain language as OWL (Turtle), to open in Protege

Dual alignment policy:
  - UKC placeholders ("UKC-TODO") and reused Transportation UKC IDs (e.g. UKC-2,
    UKC-38423, UKC-45423, UKC-45429) are preserved verbatim in the source JSON for
    backfill when ukc.datascientia.eu returns.
  - Open English WordNet (https://en-word.net/) substitutes as the active lexical
    resource via oewn_territory.json (keyed by lemma, one entry per unique concept).

Run:
  python3 scripts/build_language_territory.py
  python3 scripts/build_language_territory.py --no-oewn
  python3 scripts/build_language_territory.py --data-dir path/to/jsons --out-dir languages/territory --oewn
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
DEFAULT_DATA_DIR = DEFAULT_BASE_DIR / "languages" / "territory"
DEFAULT_OUT_DIR = DEFAULT_BASE_DIR / "languages" / "territory"

TERMS_FILE = "terms_mappings.json"
UKC_FILE = "ukc_mappings.json"
OEWN_FILE = "oewn_mappings.json"

BASE = "http://knowdive.disi.unitn.it/etype#"
UKC_SEARCH = "https://ukc.datascientia.eu/api/synsets/search/{}/1"

# Course LTLO parents verified from test.log (LTLO-KG.owl).
LTLO_NS = "http://www.semanticweb.org/lixiaoyue/ontologies/2023/2/untitled-ontology-26#"
_LTLO_CODE = ("code", "OSM generic identifier/code data property")
_LTLO_TYPE = ("type", "OSM generic type/category data property")

# Dispensary and RehabilitationStructure inherit ltlo:health via :HealthFacility
LTLO_PARENTS: dict[str, tuple[str, str]] = {
    "Municipality": (
        "places",
        "OSM place category; parent of city, county, town, village, hamlet, locality, region, suburb, etc.",
    ),
    "HealthFacility": (
        "health",
        "OSM health point of interest; parent of clinic, dentist, doctors, hospital, pharmacy, veterinary",
    ),
    "Hospital": ("hospital", "OSM hospital point of interest under health"),
    "CareStructure": ("nursing_home", "OSM nursing home point of interest under public"),
}

# Hierarchy among referenced LTLO-KG.owl stub classes
LTLO_SUBCLASS_OF: dict[str, str] = {
    "hospital": "health",
}

LTLO_DP_PARENTS: dict[str, tuple[str, str]] = {
    "has_name": ("name", "OSM name data property"),
    "has_resident_population": ("population", "OSM population data property"),
    "has_identifier": _LTLO_CODE,
    "has_vat_id": _LTLO_CODE,
    "has_asl_code": _LTLO_CODE,
    "has_care_type": _LTLO_TYPE,
    "has_management_type": _LTLO_TYPE,
    "has_dispensary_type": _LTLO_TYPE,
}

LTLO_LABELS: dict[str, str] = {
    "places": "place",
}

SUBCLASS_OF: dict[str, str] = {
    "Hospital": "HealthFacility",
    "Dispensary": "HealthFacility",
    "CareStructure": "HealthFacility",
    "RehabilitationStructure": "HealthFacility",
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
    for key in ("fetch_date", "reused_ukc", "mappings"):
        if key not in ukc_cfg:
            raise KeyError(f"{UKC_FILE} missing required key: {key!r}")
    for key in ("lexicon", "source_home", "mappings"):
        if key not in oewn_cfg:
            raise KeyError(f"{OEWN_FILE} missing required key: {key!r}")

    terms = terms_cfg["terms"]
    kind_labels = terms_cfg["kind_labels"]
    ukc_map = ukc_cfg["mappings"]
    ukc_fetch_date = ukc_cfg["fetch_date"]
    reused_ukc = set(ukc_cfg["reused_ukc"])
    oewn_map = oewn_cfg["mappings"]
    oewn_lexicon = oewn_cfg["lexicon"]
    oewn_home = oewn_cfg["source_home"]

    if not terms:
        raise ValueError(f"{TERMS_FILE} contains no terms")

    if set(ukc_map) != set(oewn_map):
        diff = sorted(set(ukc_map) ^ set(oewn_map))
        raise ValueError(f"Key mismatch between {UKC_FILE} and {OEWN_FILE}: {diff}")

    # Validate required fields on entries before building outputs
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
        lemma = entry.get("query_lemma") or (
            entry["ukc_ref"].split(" ", 2)[-1]
            if entry["ukc_ref"].startswith("parent")
            else entry["ukc_ref"]
        )
        if lemma not in ukc_map:
            raise KeyError(f"Lemma {lemma!r} (term {entry['term']!r}) missing from {UKC_FILE}")
        if lemma not in oewn_map:
            raise KeyError(f"Lemma {lemma!r} (term {entry['term']!r}) missing from {OEWN_FILE}")

    for lemma, ukc_entry in ukc_map.items():
        flag = ukc_entry.get("reused_from_transportation")
        expected = ukc_entry["concept_id"] in reused_ukc
        if flag is not None and bool(flag) != expected:
            raise ValueError(
                f"{UKC_FILE} mismatch for {lemma!r}: reused_from_transportation={flag} "
                f"but concept_id {ukc_entry['concept_id']!r} in reused_ukc is {expected}"
            )

    return terms, kind_labels, ukc_map, ukc_fetch_date, reused_ukc, oewn_map, oewn_lexicon, oewn_home


def label(term: str) -> str:
    if "_" in term:
        return term.replace("_", " ")
    out = ""
    for i, ch in enumerate(term):
        out += (" " + ch.lower()) if ch.isupper() and i else ch.lower()
    return out


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build Phase 2 Territory language artefacts from JSON configs.")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Directory containing terms_territory.json, ukc_territory.json, and oewn_territory.json",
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
        help="Include or exclude OEWN columns and verification notes in the CSV output (default: --oewn; TTL output is unaffected)",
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
        reused_ukc,
        oewn_map,
        oewn_lexicon,
        oewn_home,
    ) = load_inputs(data_dir)

    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    pending_oewn = 0
    ttl = [
        f"@prefix : <{BASE}> .",
        "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        f"@prefix ltlo: <{LTLO_NS}> .",
        "",
        f"<{BASE[:-1]}> a owl:Ontology ;",
        '    rdfs:label "Territory and Transportation KG - Territory part - domain language (LTLO subset)"@en ;',
        f'    rdfs:comment "Phase 2 output: language terms aligned to LTLO-KG.owl with dual UKC (UKC-TODO preserved) '
        f'and Open English WordNet ({oewn_lexicon}, en-word.net) references. Custom concepts use TTKG26-nn ids without colliding with Transportation."@en .',
        "",
    ]

    for name, gloss in sorted(set(LTLO_PARENTS.values())):
        lg = gloss.replace('"', '\\"')
        ltlo_label = LTLO_LABELS.get(name, name)
        lines = [f"ltlo:{name} a owl:Class ;"]
        if name in LTLO_SUBCLASS_OF:
            lines.append(f"    rdfs:subClassOf ltlo:{LTLO_SUBCLASS_OF[name]} ;")
        ttl += lines + [
            f'    rdfs:label "{ltlo_label}"@en ;',
            f'    rdfs:comment "{lg} (course LTLO-KG.owl)"@en .',
            "",
        ]
    for name, gloss in sorted(set(LTLO_DP_PARENTS.values())):
        lg = gloss.replace('"', '\\"')
        ltlo_label = LTLO_LABELS.get(name, name)
        ttl += [
            f"ltlo:{name} a owl:DatatypeProperty ;",
            f'    rdfs:label "{ltlo_label}"@en ;',
            f'    rdfs:comment "{lg} (course LTLO-KG.owl)"@en .',
            "",
        ]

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
        ukc_cid = ukc["concept_id"]
        ukc_lemma = ukc["matched_lemma"]
        ukc_query = ukc["search_query"]
        ukc_prov = ukc["provenance_id"]
        resolved_cid = cid if custom else ukc_cid
        resolved_ukc_parent = ukc_cid if custom else resolved_cid
        ukc_tag = ukc_lemma if ukc_lemma.lower() == lemma.lower() else f"{ukc_lemma}; queried: {lemma}"
        ukc_via = f" via '{ukc_lemma}'" if ukc_lemma.lower() != lemma.lower() else ""
        ukc_prov_note = f", prov={ukc_prov}" if ukc_prov != 1 else ""

        oewn = oewn_map[lemma]
        oewn_id = oewn["synset_id"]
        if oewn["ili_id"] is not None:
            oewn_ili = oewn["ili_id"]
        elif oewn.get("is_oewn_native"):
            oewn_ili = "none (OEWN-native)"
        else:
            oewn_ili = "none"
        oewn_url = oewn["synset_url"]
        oewn_lemma = oewn["matched_lemma"]
        oewn_tag = oewn_lemma if oewn_lemma == lemma else f"{oewn_lemma}; queried: {lemma}"
        oewn_field = f"parent {oewn_id} ({oewn_tag})" if custom else f"{oewn_id} ({oewn_tag})"
        oewn_link = oewn_url or oewn_home

        ltlo_ref = LTLO_PARENTS.get(term) or LTLO_DP_PARENTS.get(term)
        if ltlo_ref:
            ltlo_str = f"LTLO {ltlo_ref[0]}; "
        elif term in SUBCLASS_OF and SUBCLASS_OF[term] in LTLO_PARENTS:
            ltlo_str = f"LTLO {LTLO_PARENTS[SUBCLASS_OF[term]][0]} (via {SUBCLASS_OF[term]}); "
        else:
            ltlo_str = ""

        # Dual verification status
        if not custom and resolved_cid in reused_ukc:
            ukc_status = f"Reused from Transportation script; confirmed live in UKC API ({ukc_fetch_date})"
        elif custom and resolved_ukc_parent in reused_ukc:
            ukc_status = f"Parent {resolved_ukc_parent} reused from Transportation script; confirmed live in UKC API ({ukc_fetch_date})"
        elif not custom:
            ukc_status = f"Verified in UKC API ({ukc_fetch_date}{ukc_prov_note}){ukc_via}"
        else:
            ukc_status = f"Parent {resolved_ukc_parent}{ukc_via} verified in UKC API ({ukc_fetch_date}{ukc_prov_note})"

        if oewn_id != "OEWN-TODO":
            via = f" via '{oewn_lemma}'" if oewn_lemma != lemma else ""
            oewn_status = (
                f"Parent {oewn_id}{via} verified in OEWN ({oewn_lexicon})"
                if custom else f"Verified in OEWN ({oewn_lexicon}){via}"
            )
        else:
            oewn_status = "Pending OEWN alignment"
            pending_oewn += 1

        row = {
            "Term": term,
            "Kind (etype / object property / data property)": kind_labels[k],
            "Phase 1 name": p1,
            "Gloss": gloss,
            "Parent concept in LTLO / UKC": ltlo_str + (resolved_ukc_parent if custom else f"{resolved_cid} ({ukc_tag})"),
            "ConceptID": resolved_cid,
            "Source link": UKC_SEARCH.format(ukc_query.replace(" ", "%20")),
        }
        if include_oewn:
            row["OEWN SynsetID"] = oewn_field
            row["OEWN ILI"] = oewn_ili
            row["OEWN Source link"] = oewn_link
        row.update({
            "Custom (new) term?": "yes" if custom else "no",
            "Dataset columns": cols,
            "Verified by": f"{ukc_status}; {oewn_status}" if include_oewn else ukc_status,
        })
        rows.append(row)

        g = gloss.replace('"', '\\"')
        oewn_c_tag = oewn_lemma if oewn_lemma == lemma else f"{oewn_lemma}; queried: {lemma}"
        if custom:
            comment_meta = f"{resolved_cid}; UKC parent {resolved_ukc_parent} [{ukc_tag}{ukc_prov_note}]; OEWN parent {oewn_id} [{oewn_c_tag}]"
        else:
            comment_meta = f"{resolved_cid} [{ukc_tag}{ukc_prov_note}]; OEWN {oewn_id} [{oewn_c_tag}]"
        lines = [f":{term} a {OWL_KIND[k]} ;"]
        if term in SUBCLASS_OF:
            lines.append(f"    rdfs:subClassOf :{SUBCLASS_OF[term]} ;")
        if term in LTLO_PARENTS:
            comment_meta += f"; LTLO parent {LTLO_PARENTS[term][0]}"
            lines.append(f"    rdfs:subClassOf ltlo:{LTLO_PARENTS[term][0]} ;")
        if term in LTLO_DP_PARENTS:
            comment_meta += f"; LTLO parent {LTLO_DP_PARENTS[term][0]}"
            lines.append(f"    rdfs:subPropertyOf ltlo:{LTLO_DP_PARENTS[term][0]} ;")
        ttl += lines + [
            f'    rdfs:label "{label(term)}"@en ;',
            f'    rdfs:comment "{g} ({comment_meta})"@en .',
            "",
        ]

    csv_path = out_dir / "Language_Resource_Table.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    ttl_path = out_dir / "TT_Language.ttl"
    ttl_path.write_text("\n".join(ttl), encoding="utf-8")

    # Sanity checks
    id_counts = Counter(r["ConceptID"] for r in rows)
    dups = {cid: cnt for cid, cnt in id_counts.items() if cnt > 1}
    assert not dups, f"Duplicate ConceptIDs found: {dups}"
    assert all(r["ConceptID"] != "UKC-TODO" for r in rows), "Unresolved UKC-TODO ConceptID"
    assert all("UKC-TODO" not in r["Parent concept in LTLO / UKC"] for r in rows), "Unresolved UKC-TODO parent"
    assert pending_oewn == 0, "Unresolved OEWN-TODO"
    if include_oewn:
        assert all("OEWN-TODO" not in r["OEWN SynsetID"] for r in rows), "Unresolved OEWN-TODO"
    term_kinds = {t["term"]: t["kind"] for t in terms}
    assert all(term_kinds[t] == "E" for t in LTLO_PARENTS), "Non-etype in LTLO_PARENTS"
    assert all(term_kinds[t] == "D" for t in LTLO_DP_PARENTS), "Non-DP in LTLO_DP_PARENTS"
    ltlo_cls_names = {n for n, _ in LTLO_PARENTS.values()}
    assert all(c in ltlo_cls_names and p in ltlo_cls_names for c, p in LTLO_SUBCLASS_OF.items()), "Missing LTLO stub"

    n = {k: sum(1 for t in terms if t["kind"] == k) for k in kind_labels}
    c = {k: sum(1 for t in terms if t["kind"] == k and t["custom"]) for k in kind_labels}
    pending_ukc = sum(1 for r in rows if "Pending UKC API verification" in r["Verified by"])
    print(
        f"Wrote {csv_path.name} and {ttl_path.name} to {out_dir}\n"
        f"terms: {len(terms)}  etypes {n['E']} (custom {c['E']}), object props {n['O']} (custom {c['O']}), "
        f"data props {n['D']} (custom {c['D']})\n"
        f"csv OEWN: {'included' if include_oewn else 'excluded'} | "
        f"duplicate ConceptIDs: {dups or 'none'} | pending UKC: {pending_ukc} | pending OEWN: {pending_oewn} "
        f"({len(oewn_map)} unique lemmas)"
    )


if __name__ == "__main__":
    main()
