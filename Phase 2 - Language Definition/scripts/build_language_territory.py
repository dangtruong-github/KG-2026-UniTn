"""Build the Phase 2 language artefacts for the Territory part (single source of truth).

Outputs (in languages/territory/):
  Language_Resource_Table.csv   one row per term, with its UKC concept or custom concept
  TT_Language.ttl               domain language as OWL (Turtle), to open in Protege

Reuses the custom IDs reserved by build_language_transportation.py:
  TTKG26-02, TTKG26-07, TTKG26-08, TTKG26-09, TTKG26-10, TTKG26-15, TTKG26-18
(plus TTKG26-20..TTKG26-36 for territory-specific terms; cross-check against
build_language_transportation.py to confirm no collisions).

Shared UKC IDs (UKC-2, UKC-38423, UKC-45423, UKC-45429) are reused from the
Transportation script. Remaining UKC lookups are marked "UKC-TODO" until verified.

Run:
  python3 scripts/build_language_territory.py
"""
import csv
from collections import Counter
from pathlib import Path

_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
OUT_DIR = DEFAULT_BASE_DIR / "languages" / "territory"
BASE = "http://knowdive.disi.unitn.it/etype#"
UKC_SEARCH = "https://ukc.datascientia.eu/api/synsets/search/{}/1"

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
    # Distinct custom IDs (TTKG26-32..36) avoid duplicating the corresponding etype IDs.
    # Cross-check against build_language_transportation.py before finalizing.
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

# Course LTLO parents verified from test.log (LTLO-KG.owl).
# Shared (local_name, gloss) tuples ensure set(...values()) declares each ltlo: term once.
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

# Exact rdfs:label overrides where LTLO-KG.owl differs from the local name
LTLO_LABELS: dict[str, str] = {
    "places": "place",
}

# Subclass hierarchy within Territory
SUBCLASS_OF = {
    "Hospital": "HealthFacility",
    "Dispensary": "HealthFacility",
    "CareStructure": "HealthFacility",
    "RehabilitationStructure": "HealthFacility",
}

KIND = {"E": "etype", "O": "object property", "D": "data property"}
OWL_KIND = {"E": "owl:Class", "O": "owl:ObjectProperty", "D": "owl:DatatypeProperty"}


def label(term: str) -> str:
    """Human label: HealthFacility -> health facility, has_postal_code -> has postal code."""
    if "_" in term:
        return term.replace("_", " ")
    out = ""
    for i, ch in enumerate(term):
        out += (" " + ch.lower()) if ch.isupper() and i else ch.lower()
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for term, k, p1, gloss, cid, ref, custom, cols in TERMS:
        lemma = ref.split(" ", 2)[-1] if ref.startswith("parent") else ref
        parent = ref.split(" ")[1] if ref.startswith("parent") else cid
        ltlo_ref = LTLO_PARENTS.get(term) or LTLO_DP_PARENTS.get(term)
        if ltlo_ref:
            ltlo_str = f"LTLO {ltlo_ref[0]}; "
        elif term in SUBCLASS_OF and SUBCLASS_OF[term] in LTLO_PARENTS:
            ltlo_str = f"LTLO {LTLO_PARENTS[SUBCLASS_OF[term]][0]} (via {SUBCLASS_OF[term]}); "
        else:
            ltlo_str = ""
        if cid.startswith("UKC-") and cid != "UKC-TODO":
            verified = "Reused from Transportation script (UKC API 2026-12-08)"
        elif custom and parent.startswith("UKC-") and parent != "UKC-TODO":
            verified = f"Parent {parent} reused from Transportation script (UKC API 2026-12-08)"
        else:
            verified = "Pending UKC API verification"
        rows.append({
            "Term": term,
            "Kind (etype / object property / data property)": KIND[k],
            "Phase 1 name": p1,
            "Gloss": gloss,
            "Parent concept in LTLO / UKC": ltlo_str
                                            + (parent if custom else f"{cid} ({lemma})"),
            "ConceptID": cid,
            "Source link": UKC_SEARCH.format(lemma.split("/")[0].replace(" ", "%20")),
            "Custom (new) term?": "yes" if custom else "no",
            "Dataset columns": cols,
            "Verified by": verified,
        })

    csv_path = OUT_DIR / "Language_Resource_Table.csv"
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
        '    rdfs:label "Territory and Transportation KG - Territory part - domain language (LTLO subset)"@en ;',
        '    rdfs:comment "Phase 2 output: language terms aligned to UKC (pending full verification) and LTLO-KG.owl. '
        'Custom concepts use TTKG26-nn ids without colliding with Transportation."@en .',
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
    for term, k, _, gloss, cid, ref, custom, _ in TERMS:
        g = gloss.replace('"', '\\"')
        extra = f"; parent {ref.split(' ')[1]}" if custom else ""
        lines = [f":{term} a {OWL_KIND[k]} ;"]
        if term in SUBCLASS_OF:
            lines.append(f"    rdfs:subClassOf :{SUBCLASS_OF[term]} ;")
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

    ttl_text = "\n".join(ttl)
    ttl_path = OUT_DIR / "TT_Language.ttl"
    ttl_path.write_text(ttl_text, encoding="utf-8")

    # Sanity checks
    id_counts = Counter(t[4] for t in TERMS if t[4] != "UKC-TODO")
    dups = {cid: cnt for cid, cnt in id_counts.items() if cnt > 1}
    term_kinds = {t[0]: t[1] for t in TERMS}
    assert all(term_kinds[t] == "E" for t in LTLO_PARENTS), "Non-etype in LTLO_PARENTS"
    assert all(term_kinds[t] == "D" for t in LTLO_DP_PARENTS), "Non-DP in LTLO_DP_PARENTS"

    try:
        import rdflib
        g = rdflib.Graph()
        g.parse(data=ttl_text, format="turtle")
        ttl_check = f"rdflib OK ({len(g)} triples)"
    except ImportError:
        ttl_check = "rdflib not installed (validate in Protege)"

    n = {k: sum(1 for t in TERMS if t[1] == k) for k in "EOD"}
    c = {k: sum(1 for t in TERMS if t[1] == k and t[6]) for k in "EOD"}
    pending = sum(1 for r in rows if r["Verified by"] == "Pending UKC API verification")
    print(
        f"Wrote {csv_path.name} and {ttl_path.name} to {OUT_DIR}\n"
        f"terms: {len(TERMS)}  etypes {n['E']} (custom {c['E']}), object props {n['O']} (custom {c['O']}), "
        f"data props {n['D']} (custom {c['D']})\n"
        f"LTLO links: {len(LTLO_PARENTS)} classes, {len(LTLO_DP_PARENTS)} data properties | "
        f"duplicate ConceptIDs: {dups or 'none'} | pending UKC rows: {pending}\n"
        f"Turtle validation: {ttl_check}"
    )


if __name__ == "__main__":
    main()
    