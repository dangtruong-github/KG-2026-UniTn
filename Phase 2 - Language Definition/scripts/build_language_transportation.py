"""Build the Phase 2 language artefacts from one term list (single source of truth).

Outputs (in languages/transportation/):
  Language_Resource_Table.csv   one row per term, with its UKC concept and its WordNet synset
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

Run:  .venv/Scripts/python "Phase 2 - Language Definition/scripts/build_language_transportation.py"
"""
import csv
from pathlib import Path

_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
OUT_DIR = DEFAULT_BASE_DIR / "languages" / "transportation"
BASE = "http://knowdive.disi.unitn.it/etype#"
UKC_SEARCH = "https://ukc.datascientia.eu/api/synsets/search/{}/1"
OEWN_LINK = "https://en-word.net/view/synset/{}"

# (term, kind, phase-1 name, gloss, concept id, UKC lemma searched / parent, custom?, dataset columns)
# kind: E = etype, O = object property, D = data property
TERMS = [
    # ---------------- etypes ----------------
    ("Stop", "E", "Stop", "a place where public transport vehicles (bus, train, cable car) stop to let passengers get on and off",
     "TTKG26-01", "parent UKC-45672 stop", True, "D1 stops.txt"),
    ("Route", "E", "Route", "a line providing public transit",
     "UKC-24387", "transit line", False, "D1 routes.txt"),
    ("TransportMode", "E", "Transport Mode", "the kind of vehicle used on a public transport route (bus, train, cable car)",
     "TTKG26-03", "parent UKC-16402 conveyance/transport", True, "D1 routes.txt route_type"),
    ("Trip", "E", "Trip", "one scheduled run of a public transport vehicle along a route, at given times",
     "TTKG26-04", "parent UKC-1474 journey", True, "D1 trips.txt"),
    ("StopTime", "E", "Stop Time", "the scheduled arrival and departure of a trip at one of its stops",
     "TTKG26-05", "parent UKC-56 event", True, "D1 stop_times.txt"),
    ("ServiceCalendar", "E", "Service Calendar", "the days of the week and the period of validity in which a set of trips runs",
     "TTKG26-06", "parent UKC-34204 schedule", True, "D1 calendar.txt"),
    # ---------------- object properties ----------------
    ("has_transport_mode", "O", "hasMode", "the transport mode used on a route",
     "TTKG26-03", "parent UKC-16402 conveyance/transport", True, "D1 routes.route_type"),
    ("has_route", "O", "belongsTo", "the route a trip runs on",
     "UKC-24387", "transit line", False, "D1 trips.route_id"),
    ("has_service_calendar", "O", "runsOn", "the service calendar that says on which days a trip runs",
     "TTKG26-06", "parent UKC-34204 schedule", True, "D1 trips.service_id"),
    ("has_trip", "O", "partOf", "the trip a stop time belongs to",
     "TTKG26-04", "parent UKC-1474 journey", True, "D1 stop_times.trip_id"),
    ("has_stop", "O", "atStop", "the stop where a stop time takes place",
     "TTKG26-01", "parent UKC-45672 stop", True, "D1 stop_times.stop_id"),
    # ---------------- data properties ----------------
    ("has_name", "D", "name", "a language unit by which a person or thing is known",
     "UKC-2", "name", False, "stop_name; route_type (mode name)"),
    ("has_identifier", "D", "stopId / routeId / tripId / serviceId / routeTypeCode",
     "a symbol that establishes the identity of the one bearing it",
     "UKC-38423", "identifier", False, "stop_id; route_id; trip_id; service_id; route_type"),
    ("has_latitude", "D", "latitude", "the angular distance between an imaginary line around a heavenly body parallel to its equator and the equator itself",
     "UKC-45423", "latitude", False, "stop_lat"),
    ("has_longitude", "D", "longitude", "the angular distance between a point on any meridian and the prime meridian at Greenwich",
     "UKC-45429", "longitude", False, "stop_lon"),
    ("has_wheelchair_boarding", "D", "wheelchairBoarding", "whether wheelchair users can board vehicles at a stop",
     "TTKG26-11", "parent UKC-73864 accessible", True, "stops.wheelchair_boarding (urbano only)"),
    ("has_short_name", "D", "shortName", "the short public name of a route, usually its number (e.g. 5, B401, R35)",
     "TTKG26-12", "parent UKC-2 name", True, "route_short_name"),
    ("has_long_name", "D", "longName", "the full public name of a route, usually listing its main places",
     "TTKG26-13", "parent UKC-2 name", True, "route_long_name"),
    ("has_headsign", "D", "headsign", "the destination shown on the vehicle for a trip",
     "TTKG26-14", "parent UKC-45287 destination", True, "trip_headsign"),
    ("has_direction", "D", "directionId", "the spatial relation between something and the course along which it points or moves",
     "UKC-65812", "direction", False, "direction_id"),
    ("has_arrival_time", "D", "arrivalTime", "the time at which a public conveyance is scheduled to arrive at a given destination",
     "UKC-73119", "arrival time", False, "arrival_time"),
    ("has_departure_time", "D", "departureTime", "the time at which a public conveyance is scheduled to depart from a given point of origin",
     "UKC-73120", "departure time", False, "departure_time"),
    ("has_stop_sequence", "D", "stopSequence", "the position of a stop in the ordered list of stops of a trip",
     "TTKG26-19", "parent UKC-44849 sequence", True, "stop_sequence"),
    ("has_monday", "D", "monday", "the second day of the week; the first working day",
     "UKC-73032", "monday", False, "calendar.monday"),
    ("has_tuesday", "D", "(monday … sunday)", "the third day of the week; the second working day",
     "UKC-73033", "tuesday", False, "calendar.tuesday"),
    ("has_wednesday", "D", "(monday … sunday)", "the fourth day of the week; the third working day",
     "UKC-73034", "wednesday", False, "calendar.wednesday"),
    ("has_thursday", "D", "(monday … sunday)", "the fifth day of the week; the fourth working day",
     "UKC-73035", "thursday", False, "calendar.thursday"),
    ("has_friday", "D", "(monday … sunday)", "the sixth day of the week; the fifth working day",
     "UKC-73036", "friday", False, "calendar.friday"),
    ("has_saturday", "D", "saturday", "the seventh and last day of the week; observed as the Sabbath by Jews and some Christians",
     "UKC-73037", "saturday", False, "calendar.saturday"),
    ("has_sunday", "D", "sunday", "first day of the week; observed as a day of rest and worship by most Christians",
     "UKC-73031", "sunday", False, "calendar.sunday"),
    ("has_start_date", "D", "startDate", "the first day on which a service calendar is valid",
     "TTKG26-16", "parent UKC-73014 date", True, "calendar.start_date"),
    ("has_end_date", "D", "endDate", "the last day on which a service calendar is valid",
     "TTKG26-17", "parent UKC-73014 date", True, "calendar.end_date"),
]

# UKC lemma used in TERMS -> (WordNet synset, ILI id, WordNet word)
OEWN_MAP = {
    "accessible":            ("oewn-00019169-a", "i90", "accessible"),
    "arrival time":          ("oewn-15205769-n", "i116987", "arrival time"),
    "conveyance/transport":  ("oewn-03105141-n", "i52319", "conveyance"),
    "date":                  ("oewn-15184779-n", "i116879", "date"),
    "departure time":        ("oewn-15205929-n", "i116988", "departure time"),
    "destination":           ("oewn-08585406-n", "i82007", "destination"),
    "direction":             ("oewn-13849639-n", "i109570", "direction"),
    "event":                 ("oewn-00029677-n", "i35586", "event"),
    "friday":                ("oewn-15189510-n", "i116904", "Friday"),
    "identifier":            ("oewn-07285306-n", "i74891", "identifier"),
    "journey":               ("oewn-00307252-n", "i37014", "journey"),
    "latitude":              ("oewn-08613087-n", "i82148", "latitude"),
    "longitude":             ("oewn-08614224-n", "i82155", "longitude"),
    "monday":                ("oewn-15189026-n", "i116900", "Monday"),
    "name":                  ("oewn-06344646-n", "i69761", "name"),
    "saturday":              ("oewn-15189617-n", "i116905", "Saturday"),
    "schedule":              ("oewn-06507319-n", "i70591", "schedule"),
    "sequence":              ("oewn-08476263-n", "i81509", "sequence"),
    "stop":                  ("oewn-08674524-n", "i82458", "stop"),
    "sunday":                ("oewn-15188844-n", "i116899", "Sunday"),
    "thursday":              ("oewn-15189401-n", "i116903", "Thursday"),
    "transit line":          ("oewn-04479333-n", "i60479", "transit line"),
    "tuesday":               ("oewn-15189152-n", "i116901", "Tuesday"),
    "wednesday":             ("oewn-15189280-n", "i116902", "Wednesday"),
}

# Parents taken from the course LTLO (Phase 1 - Purpose Definition/Information Gathering/knowledge_resources/LTLO-KG.owl).
# D-24: Stop is placed under LTLO `transport`, next to LTLO bus_stop / bus_station / railway_station / railway_halt.
# D-26: has_name is placed under LTLO `name`, as in the Territory part. has_identifier is NOT placed under LTLO `code`:
# that property is the 4-digit OSM feature-class code, not an identifier of one thing.
LTLO_NS = "http://www.semanticweb.org/lixiaoyue/ontologies/2023/2/untitled-ontology-26#"
LTLO_PARENTS = {"Stop": ("transport", "A transport related place, such as parking lot, petrol (gas) station, ...")}
LTLO_DP_PARENTS = {"has_name": ("name", "OSM name data property")}

KIND = {"E": "etype", "O": "object property", "D": "data property"}
OWL_KIND = {"E": "owl:Class", "O": "owl:ObjectProperty", "D": "owl:DatatypeProperty"}


def label(term):
    """Human label: HealthFacility -> health facility, has_postal_code -> has postal code."""
    if "_" in term:
        return term.replace("_", " ")
    out = ""
    for i, ch in enumerate(term):
        out += (" " + ch.lower()) if ch.isupper() and i else ch.lower()
    return out


def main():
    rows = []
    for term, k, p1, gloss, cid, ref, custom, cols in TERMS:
        lemma = ref.split(" ", 2)[-1] if ref.startswith("parent") else ref
        parent = ref.split(" ")[1] if ref.startswith("parent") else cid
        synset, ili, word = OEWN_MAP[lemma]
        ltlo = LTLO_PARENTS.get(term) or LTLO_DP_PARENTS.get(term)
        rows.append({
            "Term": term,
            "Kind (etype / object property / data property)": KIND[k],
            "Phase 1 name": p1,
            "Gloss": gloss,
            "Parent concept in LTLO / UKC": (f"LTLO {ltlo[0]}; " if ltlo else "")
                                            + (parent if custom else f"{cid} ({lemma})"),
            "ConceptID": cid,
            "Source link": UKC_SEARCH.format(lemma.split("/")[0].replace(" ", "%20")),
            "OEWN SynsetID": f"parent {synset} ({word})" if custom else f"{synset} ({word})",
            "OEWN ILI": ili,
            "OEWN Source link": OEWN_LINK.format(synset[len("oewn-"):]),
            "Custom (new) term?": "yes" if custom else "no",
            "Dataset columns": cols,
            "Verified by": "Team (2026-12-31); ids found with the UKC API and the en-word.net API (2026-12-30)",
        })
    with open(OUT_DIR / "Language_Resource_Table.csv", "w", newline="", encoding="utf-8") as f:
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
        ttl += [f"ltlo:{name} a owl:Class ;",
                f'    rdfs:label "{name}"@en ;',
                f'    rdfs:comment "{gloss} (course LTLO-KG.owl)"@en .', ""]
    for name, gloss in sorted(set(LTLO_DP_PARENTS.values())):
        ttl += [f"ltlo:{name} a owl:DatatypeProperty ;",
                f'    rdfs:label "{name}"@en ;',
                f'    rdfs:comment "{gloss} (course LTLO-KG.owl)"@en .', ""]
    for term, k, _, gloss, cid, ref, custom, _ in TERMS:
        g = gloss.replace('"', '\\"')
        lemma = ref.split(" ", 2)[-1] if ref.startswith("parent") else ref
        synset, _, word = OEWN_MAP[lemma]
        extra = (f"; UKC parent {ref.split(' ')[1]}; OEWN parent {synset} [{word}]" if custom
                 else f"; OEWN {synset} [{word}]")
        lines = [f":{term} a {OWL_KIND[k]} ;"]
        if term in LTLO_PARENTS:
            extra += f"; LTLO parent {LTLO_PARENTS[term][0]}"
            lines.append(f"    rdfs:subClassOf ltlo:{LTLO_PARENTS[term][0]} ;")
        if term in LTLO_DP_PARENTS:
            extra += f"; LTLO parent {LTLO_DP_PARENTS[term][0]}"
            lines.append(f"    rdfs:subPropertyOf ltlo:{LTLO_DP_PARENTS[term][0]} ;")
        ttl += lines + [f'    rdfs:label "{label(term)}"@en ;',
                        f'    rdfs:comment "{g} ({cid}{extra})"@en .', ""]
    (OUT_DIR / "TT_Language.ttl").write_text("\n".join(ttl), encoding="utf-8", newline="\n")

    n = {k: sum(1 for t in TERMS if t[1] == k) for k in "EOD"}
    c = {k: sum(1 for t in TERMS if t[1] == k and t[6]) for k in "EOD"}
    print(f"terms: {len(TERMS)}  etypes {n['E']} (custom {c['E']}), object props {n['O']} (custom {c['O']}), "
          f"data props {n['D']} (custom {c['D']})")


if __name__ == "__main__":
    main()
