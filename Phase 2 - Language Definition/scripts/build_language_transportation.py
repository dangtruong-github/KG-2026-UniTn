"""Build the Phase 2 language artefacts from one term list (single source of truth).

Outputs (in the Phase 2 folder):
  Language_Resource_Table.csv   one row per term, with its UKC concept or custom concept
  TT_Language.ttl               domain language as OWL (Turtle), to open in Protege

UKC concept ids were looked up on 2026-12-08 with the UKC search API used by
https://ukc.datascientia.eu/concept  (GET /api/synsets/search/<word>/1, English).
The id written as UKC-<n> is the UKC "conceptId" (same format as the lecture examples, e.g. Virus = UKC-6543).
Custom concepts (not found in UKC) get the project id TTKG26-<nn> and point to a UKC parent concept.

Scope: Transportation part only (D-21). The Territory terms (Municipality, HealthFacility, Hospital, CareType
and their properties) were handed over to the teammate; their custom ids TTKG26-02, -07, -08, -09, -10, -15, -18
are left to the Territory part, so the numbering has gaps on purpose (no id clash when the KGs are merged).

Run:  .venv/Scripts/python "Phase 2 - Language Definition/scripts/build_language.py"
"""
import csv
from pathlib import Path

_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
OUT_DIR = DEFAULT_BASE_DIR / "languages" / "transportation"
BASE = "http://knowdive.disi.unitn.it/etype#"
UKC_SEARCH = "https://ukc.datascientia.eu/api/synsets/search/{}/1"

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
    ("has_saturday", "D", "saturday", "the seventh and last day of the week",
     "UKC-73037", "saturday", False, "calendar.saturday"),
    ("has_sunday", "D", "sunday", "first day of the week; observed as a day of rest and worship by most Christians",
     "UKC-73031", "sunday", False, "calendar.sunday"),
    ("has_start_date", "D", "startDate", "the first day on which a service calendar is valid",
     "TTKG26-16", "parent UKC-73014 date", True, "calendar.start_date"),
    ("has_end_date", "D", "endDate", "the last day on which a service calendar is valid",
     "TTKG26-17", "parent UKC-73014 date", True, "calendar.end_date"),
]

# Parents taken from the course LTLO (Phase 1 - Purpose Definition/Information Gathering/knowledge_resources/LTLO-KG.owl).
# D-24: Stop is placed under LTLO `transport`, next to LTLO bus_stop / bus_station / railway_station / railway_halt.
LTLO_NS = "http://www.semanticweb.org/lixiaoyue/ontologies/2023/2/untitled-ontology-26#"
LTLO_PARENTS = {"Stop": ("transport", "A transport related place, such as parking lot, petrol (gas) station, ...")}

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
        rows.append({
            "Term": term,
            "Kind (etype / object property / data property)": KIND[k],
            "Phase 1 name": p1,
            "Gloss": gloss,
            "Parent concept in LTLO / UKC": (f"LTLO {LTLO_PARENTS[term][0]}; " if term in LTLO_PARENTS else "")
                                            + (parent if custom else f"{cid} ({lemma})"),
            "ConceptID": cid,
            "Source link": UKC_SEARCH.format(lemma.split("/")[0].replace(" ", "%20")),
            "Custom (new) term?": "yes" if custom else "no",
            "Dataset columns": cols,
            "Verified by": "Claude via UKC API 2026-12-08 (team to re-check)",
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
        '    rdfs:comment "Phase 2 output: language terms aligned to the UKC and to the course LTLO (LTLO-KG.owl). '
        'Custom concepts use TTKG26-nn ids."@en .',
        "",
    ]
    for name, gloss in sorted(set(LTLO_PARENTS.values())):  # declare the reused LTLO classes
        ttl += [f"ltlo:{name} a owl:Class ;",
                f'    rdfs:label "{name}"@en ;',
                f'    rdfs:comment "{gloss} (course LTLO-KG.owl)"@en .', ""]
    for term, k, _, gloss, cid, ref, custom, _ in TERMS:
        g = gloss.replace('"', '\\"')
        extra = f"; parent {ref.split(' ')[1]}" if custom else ""
        lines = [f":{term} a {OWL_KIND[k]} ;"]
        if term in LTLO_PARENTS:
            extra += f"; LTLO parent {LTLO_PARENTS[term][0]}"
            lines.append(f"    rdfs:subClassOf ltlo:{LTLO_PARENTS[term][0]} ;")
        ttl += lines + [f'    rdfs:label "{label(term)}"@en ;',
                        f'    rdfs:comment "{g} ({cid}{extra})"@en .', ""]
    (OUT_DIR / "TT_Language.ttl").write_text("\n".join(ttl), encoding="utf-8")

    n = {k: sum(1 for t in TERMS if t[1] == k) for k in "EOD"}
    c = {k: sum(1 for t in TERMS if t[1] == k and t[6]) for k in "EOD"}
    print(f"terms: {len(TERMS)}  etypes {n['E']} (custom {c['E']}), object props {n['O']} (custom {c['O']}), "
          f"data props {n['D']} (custom {c['D']})")


if __name__ == "__main__":
    main()
