"""Build the Phase 2 language artefacts for the Territory part (dual UKC + OEWN).

Outputs (in languages/territory/):
  Language_Resource_Table.csv   one row per term with dual UKC and OEWN columns
  TT_Language.ttl               domain language as OWL (Turtle), to open in Protege

Dual alignment policy:
  - UKC placeholders ("UKC-TODO") and reused Transportation UKC IDs (UKC-2, UKC-38423,
    UKC-45423, UKC-45429) are preserved verbatim for backfill when ukc.datascientia.eu
    returns.
  - Open English WordNet (https://en-word.net/) substitutes as the active lexical
    resource via OEWN_MAP (keyed by lemma, one entry per unique concept).

Run:
  python3 scripts/build_language_territory.py
"""
import csv
from collections import Counter
from pathlib import Path

_HERE = Path(__file__).resolve().parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
OUT_DIR = DEFAULT_BASE_DIR / "languages" / "territory"
BASE = "http://knowdive.disi.unitn.it/etype#"
UKC_SEARCH = "https://ukc.datascientia.eu/api/synsets/search/{}/1"
OEWN_HOME = "https://en-word.net/"
OEWN_LEXICON = "oewn:2025+"

# (term, kind, phase-1 name, gloss, concept id, UKC lemma searched / parent, custom?, dataset columns)
# kind: E = etype, O = object property, D = data property
TERMS = [
    # ---------------- etypes ----------------
    ("Municipality", "E", "Municipality", "an administrative division of Trentino with a defined territorial boundary",
     "TTKG26-02", "parent UKC-TODO municipality", True, "T1 istat_limiti_2026_g.zip"),
    ("HealthFacility", "E", "Health Facility", "any physical location providing healthcare or pharmaceutical services",
     "TTKG26-07", "parent UKC-TODO medical facility", True, "T3/T4/T5 health_facilities_all.csv"),
    ("Hospital", "E", "Hospital", "a healthcare facility providing comprehensive medical and inpatient care",
     "UKC-TODO", "hospital", False, "T3 apss_ospedali.csv"),
    ("Dispensary", "E", "Dispensary", "a facility for dispensing medication (pharmacy or parapharmacy)",
     "TTKG26-08", "parent UKC-TODO pharmacy", True, "T4 apss_farmacie.csv / apss_parafarmacie.csv"),
    ("CareStructure", "E", "Care Structure", "a residential or semi-residential facility providing long-term or specialized care",
     "TTKG26-09", "parent UKC-TODO care facility", True, "T5 apss_strutture_sanitarie.csv"),
    ("RehabilitationStructure", "E", "Rehabilitation Structure", "a facility providing therapeutic and rehabilitation services",
     "TTKG26-10", "parent UKC-TODO rehabilitation", True, "T5 RIASTRUT001.csv"),
    ("ContactInformation", "E", "Contact Information", "contact details (phone, fax, email, website) for reaching a health facility",
     "TTKG26-20", "parent UKC-TODO contact", True, "T3/T5 contact_information.csv"),
    ("CareService", "E", "Care Service", "a type of specialized healthcare assistance offered by a care structure",
     "TTKG26-21", "parent UKC-TODO service", True, "T5 lookup_care_services.csv"),
    ("CapacityStatistics", "E", "Capacity Statistics", "annual bed, user, assistance day, admission, and discharge counts for a care structure",
     "TTKG26-22", "parent UKC-TODO statistic", True, "T5 t5_capacity_statistics.csv"),
    ("PopulationStatistics", "E", "Population Statistics", "annual resident population counts (total, male, female) for a municipality",
     "TTKG26-23", "parent UKC-TODO population", True, "T2 demo_istat_posas_2025_comuni.zip"),

    # ---------------- object properties ----------------
    ("has_municipality", "O", "locatedIn", "the municipality in which a health facility is located",
     "TTKG26-32", "parent UKC-TODO municipality", True, "T3/T4/T5 istatCode"),
    ("has_contact_information", "O", "hasContact", "contact details associated with a health facility",
     "TTKG26-33", "parent UKC-TODO contact", True, "contact_information.facilityId"),
    ("has_care_service", "O", "hasService", "specialized care service offered by a care structure",
     "TTKG26-34", "parent UKC-TODO service", True, "t5_facility_care_services.csv"),
    ("has_capacity_statistics", "O", "hasCapacity", "annual capacity metrics recorded for a care structure",
     "TTKG26-35", "parent UKC-TODO statistic", True, "t5_capacity_statistics.facilityId"),
    ("has_population_statistics", "O", "hasPopulation", "annual demographic metrics recorded for a municipality",
     "TTKG26-36", "parent UKC-TODO population", True, "t2_population_statistics.istatCode"),

    # ---------------- data properties ----------------
    ("has_identifier", "D", "facilityId / istatCode", "a symbol that establishes the identity of the one bearing it",
     "UKC-38423", "identifier", False, "facilityId; istatCode"),
    ("has_name", "D", "name", "a language unit by which a person or thing is known",
     "UKC-2", "name", False, "name; municipalityName; serviceNameEn"),
    ("has_latitude", "D", "latitude", "the angular distance north or south of the equator",
     "UKC-45423", "latitude", False, "latitude; centroidLat"),
    ("has_longitude", "D", "longitude", "the angular distance east or west of the prime meridian",
     "UKC-45429", "longitude", False, "longitude; centroidLon"),
    ("has_address", "D", "address", "the street address of a facility",
     "UKC-TODO", "address", False, "address"),
    ("has_postal_code", "D", "cap", "the postal code (CAP) of a facility address",
     "UKC-TODO", "postal code", False, "cap"),
    ("has_phone", "D", "phone", "the telephone number of a facility",
     "UKC-TODO", "telephone", False, "phone"),
    ("has_fax", "D", "fax", "the fax number of a facility",
     "UKC-TODO", "fax", False, "fax"),
    ("has_email", "D", "email", "the institutional email address of a facility (personal emails redacted)",
     "UKC-TODO", "email", False, "email"),
    ("has_website", "D", "website", "the official website URL of a facility",
     "UKC-TODO", "website", False, "website"),
    ("has_vat_id", "D", "vatId", "the Italian fiscal VAT identifier (Partita IVA) of a facility",
     "TTKG26-15", "parent UKC-38423 identifier", True, "vatId"),
    ("has_care_type", "D", "careType", "the care setting classification (residential, semi-residential, etc.)",
     "TTKG26-18", "parent UKC-TODO type", True, "careType"),
    ("has_management_type", "D", "managementTypeCode", "the administrative management model (direct public, non-direct, private, classified)",
     "TTKG26-24", "parent UKC-TODO management", True, "managementTypeCode"),
    ("has_asl_code", "D", "aslCode", "the local health authority (ASL/APSS) identifier code",
     "TTKG26-25", "parent UKC-38423 identifier", True, "aslCode"),
    ("has_dispensary_type", "D", "dispensaryType", "the category of dispensary (ordinary pharmacy, dispensary, parapharmacy, etc.)",
     "TTKG26-26", "parent UKC-TODO type", True, "dispensaryType; dispensaryCategory"),
    ("has_area_km2", "D", "areaKm2", "the surface area of a municipality in square kilometers",
     "UKC-TODO", "area", False, "areaKm2"),
    ("has_resident_population", "D", "residentPopulation", "total number of residents in a municipality for a reference year",
     "UKC-TODO", "population", False, "residentPopulation"),
    ("has_num_beds", "D", "numBeds", "total number of beds or places in a care structure",
     "TTKG26-27", "parent UKC-TODO capacity", True, "numBeds"),
    ("has_num_users", "D", "numUsers", "total number of assisted users in a care structure",
     "TTKG26-28", "parent UKC-TODO count", True, "numUsers"),
    ("has_num_assistance_days", "D", "numAssistanceDays", "total number of assistance days provided in a reference year",
     "TTKG26-29", "parent UKC-TODO duration", True, "numAssistanceDays"),
    ("has_num_admissions", "D", "numAdmissions", "total number of admissions during a reference year",
     "TTKG26-30", "parent UKC-TODO count", True, "numAdmissions"),
    ("has_num_discharges", "D", "numDischarges", "total number of discharges during a reference year",
     "TTKG26-31", "parent UKC-TODO count", True, "numDischarges"),
    ("has_reference_year", "D", "referenceYear", "the calendar year to which statistical data refers",
     "UKC-TODO", "year", False, "referenceYear"),
]

# Dual OEWN alignment table (27 unique lemmas -> (synset_id, ili_id, synset_url, matched_lemma)).
# Populated from local oewn_candidates.json (lexicon: oewn:2025+).
# Browser URL format: https://en-word.net/view/synset/<offset-pos>
# (spot-check oewn-83993005-n in a browser, as it is an OEWN-native synset with no legacy ILI).
OEWN_MAP: dict[str, tuple[str, str, str, str]] = {
    "address":          ("oewn-06800007-n", "i72154",             "https://en-word.net/view/synset/06800007-n", "address"),
    "area":             ("oewn-05135784-n", "i63937",             "https://en-word.net/view/synset/05135784-n", "area"),
    "capacity":         ("oewn-13801586-n", "i109322",            "https://en-word.net/view/synset/13801586-n", "capacity"),
    "care facility":    ("oewn-03745009-n", "i56117",             "https://en-word.net/view/synset/03745009-n", "health facility"),
    "contact":          ("oewn-06271913-n", "i69410",             "https://en-word.net/view/synset/06271913-n", "contact"),
    "count":            ("oewn-13612964-n", "i108120",            "https://en-word.net/view/synset/13612964-n", "count"),
    "duration":         ("oewn-15158573-n", "i116723",            "https://en-word.net/view/synset/15158573-n", "duration"),
    "email":            ("oewn-83993005-n", "none (OEWN-native)", "https://en-word.net/view/synset/83993005-n", "email"),
    "fax":              ("oewn-03321050-n", "i53562",             "https://en-word.net/view/synset/03321050-n", "fax"),
    "hospital":         ("oewn-03545775-n", "i54936",             "https://en-word.net/view/synset/03545775-n", "hospital"),
    "identifier":       ("oewn-07285306-n", "i74891",             "https://en-word.net/view/synset/07285306-n", "identifier"),
    "latitude":         ("oewn-08613087-n", "i82148",             "https://en-word.net/view/synset/08613087-n", "latitude"),
    "longitude":        ("oewn-08614224-n", "i82155",             "https://en-word.net/view/synset/08614224-n", "longitude"),
    "management":       ("oewn-01135602-n", "i41343",             "https://en-word.net/view/synset/01135602-n", "management"),
    "medical facility": ("oewn-03745009-n", "i56117",             "https://en-word.net/view/synset/03745009-n", "health facility"),
    "municipality":     ("oewn-08643858-n", "i82317",             "https://en-word.net/view/synset/08643858-n", "municipality"),
    "name":             ("oewn-06344646-n", "i69761",             "https://en-word.net/view/synset/06344646-n", "name"),
    "pharmacy":         ("oewn-03254045-n", "i53208",             "https://en-word.net/view/synset/03254045-n", "pharmacy"),
    "population":       ("oewn-13802016-n", "i109324",            "https://en-word.net/view/synset/13802016-n", "population"),
    "postal code":      ("oewn-06367112-n", "i69881",             "https://en-word.net/view/synset/06367112-n", "postal code"),
    "rehabilitation":   ("oewn-00701513-n", "i39118",             "https://en-word.net/view/synset/00701513-n", "rehabilitation"),
    "service":          ("oewn-01212066-n", "i41723",             "https://en-word.net/view/synset/01212066-n", "service"),
    "statistic":        ("oewn-06030848-n", "i68423",             "https://en-word.net/view/synset/06030848-n", "statistic"),
    "telephone":        ("oewn-06437781-n", "i70266",             "https://en-word.net/view/synset/06437781-n", "phone number"),
    "type":             ("oewn-05848697-n", "i67565",             "https://en-word.net/view/synset/05848697-n", "type"),
    "website":          ("oewn-06370600-n", "i69898",             "https://en-word.net/view/synset/06370600-n", "website"),
    "year":             ("oewn-15228587-n", "i117116",            "https://en-word.net/view/synset/15228587-n", "year"),
}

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

SUBCLASS_OF = {
    "Hospital": "HealthFacility",
    "Dispensary": "HealthFacility",
    "CareStructure": "HealthFacility",
    "RehabilitationStructure": "HealthFacility",
}

KIND = {"E": "etype", "O": "object property", "D": "data property"}
OWL_KIND = {"E": "owl:Class", "O": "owl:ObjectProperty", "D": "owl:DatatypeProperty"}


def label(term: str) -> str:
    if "_" in term:
        return term.replace("_", " ")
    out = ""
    for i, ch in enumerate(term):
        out += (" " + ch.lower()) if ch.isupper() and i else ch.lower()
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    ttl = [
        f"@prefix : <{BASE}> .",
        "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        f"@prefix ltlo: <{LTLO_NS}> .",
        "",
        f"<{BASE[:-1]}> a owl:Ontology ;",
        '    rdfs:label "Territory and Transportation KG - Territory part - domain language (LTLO subset)"@en ;',
        f'    rdfs:comment "Phase 2 output: language terms aligned to LTLO-KG.owl with dual UKC (UKC-TODO preserved) '
        f'and Open English WordNet ({OEWN_LEXICON}, en-word.net) references. Custom concepts use TTKG26-nn ids without colliding with Transportation."@en .',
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

    for term, k, p1, gloss, cid, ref, custom, cols in TERMS:
        lemma = ref.split(" ", 2)[-1] if ref.startswith("parent") else ref
        ukc_parent = ref.split(" ")[1] if ref.startswith("parent") else cid
        oewn_id, oewn_ili, oewn_url, oewn_lemma = OEWN_MAP[lemma]
        oewn_tag = oewn_lemma if oewn_lemma == lemma else f"{oewn_lemma}; queried: {lemma}"
        oewn_field = f"parent {oewn_id} ({oewn_tag})" if custom else f"{oewn_id} ({oewn_tag})"
        oewn_link = oewn_url or OEWN_HOME

        ltlo_ref = LTLO_PARENTS.get(term) or LTLO_DP_PARENTS.get(term)
        if ltlo_ref:
            ltlo_str = f"LTLO {ltlo_ref[0]}; "
        elif term in SUBCLASS_OF and SUBCLASS_OF[term] in LTLO_PARENTS:
            ltlo_str = f"LTLO {LTLO_PARENTS[SUBCLASS_OF[term]][0]} (via {SUBCLASS_OF[term]}); "
        else:
            ltlo_str = ""

        # Dual verification status
        if cid.startswith("UKC-") and cid != "UKC-TODO":
            ukc_status = "Reused from Transportation script (UKC API 2026-12-08)"
        elif custom and ukc_parent.startswith("UKC-") and ukc_parent != "UKC-TODO":
            ukc_status = f"Parent {ukc_parent} reused from Transportation script (UKC API 2026-12-08)"
        else:
            ukc_status = "Pending UKC API verification"

        if oewn_id != "OEWN-TODO":
            via = f" via '{oewn_lemma}'" if oewn_lemma != lemma else ""
            oewn_status = (
                f"Parent {oewn_id}{via} verified in OEWN ({OEWN_LEXICON})"
                if custom else f"Verified in OEWN ({OEWN_LEXICON}){via}"
            )
        else:
            oewn_status = "Pending OEWN alignment"

        rows.append({
            "Term": term,
            "Kind (etype / object property / data property)": KIND[k],
            "Phase 1 name": p1,
            "Gloss": gloss,
            "Parent concept in LTLO / UKC": ltlo_str + (ukc_parent if custom else f"{cid} ({lemma})"),
            "ConceptID": cid,
            "Source link": UKC_SEARCH.format(lemma.split("/")[0].replace(" ", "%20")),
            "OEWN SynsetID": oewn_field,
            "OEWN ILI": oewn_ili,
            "OEWN Source link": oewn_link,
            "Custom (new) term?": "yes" if custom else "no",
            "Dataset columns": cols,
            "Verified by": f"{ukc_status}; {oewn_status}",
        })

        # Turtle comment keeps both UKC and OEWN references
        g = gloss.replace('"', '\\"')
        oewn_c_tag = oewn_lemma if oewn_lemma == lemma else f"{oewn_lemma}; queried: {lemma}"
        if custom:
            comment_meta = f"{cid}; UKC parent {ukc_parent}; OEWN parent {oewn_id} [{oewn_c_tag}]"
        else:
            comment_meta = f"{cid}; OEWN {oewn_id} [{oewn_c_tag}]"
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

    csv_path = OUT_DIR / "Language_Resource_Table.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    ttl_text = "\n".join(ttl)
    ttl_path = OUT_DIR / "TT_Language.ttl"
    ttl_path.write_text(ttl_text, encoding="utf-8")

    # Sanity checks
    id_counts = Counter(t[4] for t in TERMS if t[4] != "UKC-TODO")
    dups = {cid: cnt for cid, cnt in id_counts.items() if cnt > 1}
    term_kinds = {t[0]: t[1] for t in TERMS}
    assert all(term_kinds[t] == "E" for t in LTLO_PARENTS), "Non-etype in LTLO_PARENTS"
    assert all(term_kinds[t] == "D" for t in LTLO_DP_PARENTS), "Non-DP in LTLO_DP_PARENTS"
    ltlo_cls_names = {n for n, _ in LTLO_PARENTS.values()}
    assert all(c in ltlo_cls_names and p in ltlo_cls_names for c, p in LTLO_SUBCLASS_OF.items()), "Missing LTLO stub"

    n = {k: sum(1 for t in TERMS if t[1] == k) for k in "EOD"}
    c = {k: sum(1 for t in TERMS if t[1] == k and t[6]) for k in "EOD"}
    pending_ukc = sum(1 for r in rows if "Pending UKC API verification" in r["Verified by"])
    pending_oewn = sum(1 for r in rows if "Pending OEWN alignment" in r["Verified by"])
    print(
        f"Wrote {csv_path.name} and {ttl_path.name} to {OUT_DIR}\n"
        f"terms: {len(TERMS)}  etypes {n['E']} (custom {c['E']}), object props {n['O']} (custom {c['O']}), "
        f"data props {n['D']} (custom {c['D']})\n"
        f"duplicate ConceptIDs: {dups or 'none'} | pending UKC: {pending_ukc} | pending OEWN: {pending_oewn} "
        f"({len(OEWN_MAP)} unique lemmas)"
    )


if __name__ == "__main__":
    main()
