# Phase 2 — Language Definition (Transportation part)

Work done on 2026-12-08, reduced to the Transportation part on 2026-12-09 (D-21), and aligned to the Open English WordNet next to the UKC on 2026-12-30 (D-25, D-26). Material for report Section 4.

## 1. Choices
| Topic | Choice | Decided by |
|---|---|---|
| Language teleontology | Terms aligned to the **UKC** and to the **Open English WordNet** (https://en-word.net/), both ids kept side by side (section 7). `Stop` and `has_name` are also placed under the course LTLO (section 6). | Professor (D-25); Team (D-24, D-26) |
| Etype names | PascalCase: `StopTime`, `ServiceCalendar` | Team |
| Property names | `has_` + snake_case: `has_route`, `has_short_name` (lecture L19/L21 style) | Team (D-16) |
| Object property concept | Each OP is aligned to the concept of its range noun (e.g. `has_route` → transit line UKC-24387, oewn-04479333-n) | Team |
| Identifiers | One shared `has_identifier` (UKC-38423, oewn-07285306-n) for all GTFS ids | Team (D-19) |
| Stop | New concept *transit stop* (TTKG26-01), parent *stop* UKC-45672, oewn-08674524-n; in the course LTLO it is placed under `transport` (D-24). *Bus stop* (UKC-45118, oewn-08534954-n) is too narrow because stops also include train and cable-car stations. | Team (D-17) |
| Transport Mode | Kept as an etype; its values align to bus UKC-15393, oewn-02927500-n, train UKC-24368, oewn-04475240-n, aerial tramway UKC-24378, oewn-04477048-n (Funivia Trento–Sardagna) | Team (D-18) |
| Custom concept ids | `TTKG26-nn` (lecture example: `OKG25-01`). The ids 02, 07, 08, 09, 10, 15 and 18 belong to the Territory part, so there is no clash at merge time. | Team |
| IRI | `http://knowdive.disi.unitn.it/etype#<Term>`; `rdfs:comment` = gloss + `(UKC-id; OEWN oewn-id [word])` or `(TTKG26-nn; UKC parent …; OEWN parent …)` | Lecture L17 |

## 2. Outputs
| File | Content |
|---|---|
| `Language_Resource_Table.csv` | 32 terms: kind, Phase 1 name, gloss, concept id, parent, source link, dataset columns |
| `TT_Language.ttl` | Same terms as OWL (Turtle, 107 triples, parses with rdflib; `Stop` ⊂ LTLO `transport`). Open it in Protégé to check it and take screenshots. |
| `cleaned/transportation/*.csv` | 6 cleaned files, one per etype, with English column names = terms without `has_` |
| `cleaned/transportation/REPORT.txt` | Counts printed by the alignment script |
| `scripts/build_language_transportation.py` | Generates the table and the TTL from one term list |
| `scripts/align_transportation.py` | Generates `cleaned/transportation/` from the output of `Phase 1 - Purpose Definition/scripts/clean_transportation.py`, which reads the GTFS zips in `raw/transportation/` |

## 3. Qualitative evaluation (lecture table: initially / finally / aligned)
| Kind | Initially (Phase 1) | Finally | Aligned to an existing concept (UKC and WordNet) | New concepts (TTKG26) |
|---|---|---|---|---|
| Etypes | 6 | 6 | 1 (Route) | 5 |
| Object properties | 5 | 5 | 1 (`has_route`) | 4 |
| Data properties | 26 distinct names | 21 | 14 | 7 |
| **Total** | 37 | 32 | 16 | 16 |

Data properties go from 26 to 21 for two reasons:
- The 5 identifier attributes (`stopId`, `routeId`, `tripId`, `serviceId`, `routeTypeCode`) are merged into `has_identifier`.
- `stopCode` is dropped because no CQ uses it.

Phase 1 relations renamed:
| Phase 1 | Phase 2 |
|---|---|
| `hasMode` | `has_transport_mode` |
| `belongsTo` | `has_route` |
| `runsOn` | `has_service_calendar` |
| `partOf` | `has_trip` |
| `atStop` | `has_stop` |

## 4. Data layer: raw column → cleaned column (D1 GTFS)
| GTFS file | Raw → cleaned | Dropped |
|---|---|---|
| `stops.txt` | `stop_id` → `identifier` (prefixed `U_`/`E_`), `stop_name` → `name`, `stop_lat` / `stop_lon` → `latitude` / `longitude`, `wheelchair_boarding` (1/2/0) → `true`/`false`/empty | `stop_code`, `stop_desc`, `zone_id` |
| `routes.txt` | `route_id` → `identifier`, `route_short_name` → `short_name`, `route_long_name` → `long_name`, `route_type` → `transport_mode` | `agency_id`, colours |
| `trips.txt` | `trip_id` → `identifier`, `route_id` → `route`, `service_id` → `service_calendar`, `trip_headsign` → `headsign`, `direction_id` → `direction` | `shape_id`, `wheelchair_accessible` (urbano only) |
| `stop_times.txt` | `trip_id` → `trip`, `stop_id` → `stop`, `stop_sequence`, `arrival_time`, `departure_time` (zero-padded) | — |
| `calendar.txt` | `service_id` → `identifier`, `monday` … `sunday` (0/1 → false/true), `start_date` / `end_date` (`YYYYMMDD` → `YYYY-MM-DD`) | — |
| `calendar_dates.txt`, `agency.txt` | — | whole file (D-15; only one agency) |

## 5. Cleaning results (`cleaned/transportation/REPORT.txt`)
- 3,973 stops: 379 wheelchair accessible, 520 not accessible, 3,074 unknown.
- 165 routes, 3 transport modes, 6,896 trips, 128 service calendars, 163,251 stop times.
- 33 stop times have no time. This is allowed in GTFS for stops that are not timepoints.
- 98 stop times are after midnight (e.g. `24:35:00`).
- All references between files are consistent; the script checks this with asserts.

## 6. Comparison with the course LTLO / KTLO (2026-12-09)
The course files `LTLO-KG.owl` and `KTLO-KG.owl` were downloaded (`Phase 1 - Purpose Definition/Information Gathering/knowledge_resources/`).
- Both are an **OpenStreetMap place ontology**: 829 classes under `openstreetmap_place`, with labels and glosses but no concept ids.
- The KTLO adds domains and ranges, and imports schema.org.

Mapping of our terms to the LTLO:
- `Stop` matches the LTLO transport places `bus_stop`, `bus_station`, `railway_station` and `railway_halt`, all subclasses of `transport`.
  Our `Stop` covers all of them, so it fits as an enrichment directly under `transport`.
- `has_name` matches the LTLO data property `name`; it is now `rdfs:subPropertyOf ltlo:name` (D-26).
- `has_identifier` is **not** linked to the LTLO property `code`: its definition is "4 digit code (between 1000 and 9999) defining the feature class", not an identifier of one thing.
- Coordinates: the LTLO uses a geometry (`st_astext`) instead of latitude / longitude.
- `Route`, `Trip`, `StopTime`, `ServiceCalendar` and `TransportMode`, and their properties, are **not in the LTLO**.
  This confirms they are enrichments of the LTLO, as L17 asks ("enrich the LTLO where no concept exists").
- LTLO `cable_car` is a kind of `railways`, i.e. the cable line itself, not a transport mode.

Decision D-24: `Stop` is now `rdfs:subClassOf` LTLO `transport`, next to LTLO `bus_stop`, `bus_station`, `railway_station` and `railway_halt`.
The UKC and WordNet parents (UKC-45672, oewn-08674524-n) are kept in the comment. `TT_Language.ttl` declares `ltlo:transport` with its LTLO label and gloss, so Protégé shows the hierarchy.

## 7. Two ids per concept: UKC and Open English WordNet (2026-12-30, D-25 and D-26)
The UKC website was down (HTTP 503) and the professor told the team to use https://en-word.net/. The UKC came back the same day, so both ids are kept.
The table has the same 13 columns as the Territory part (branch `territory` of the shared repository), so the two tables can be merged.

| Column | Content | Example (*stop*) |
|---|---|---|
| `Parent concept in LTLO / UKC`, `ConceptID`, `Source link` | UKC concept, or `TTKG26-nn` with its UKC parent | UKC-45672 |
| `OEWN SynsetID` | WordNet synset (`parent …` for a custom concept) | oewn-08674524-n |
| `OEWN ILI` | Interlingual index id, not tied to one WordNet edition | i82458 |
| `OEWN Source link` | Page of the synset | https://en-word.net/view/synset/08674524-n |

- **How the ids were matched**: for each UKC concept, the synset with the same word and the same gloss. All of them have exactly one match, so no meaning changed.
- **Custom concepts**: the `TTKG26-nn` ids are unchanged.
- **Gloss changed**: `has_saturday` now has the full gloss (it was shortened before).

## 8. Still to do in this phase
- [x] A team member opens every UKC and WordNet link in the table and confirms the chosen sense (2026-12-31).
- [x] Compare with the course LTLO from the Drive (section 6); `Stop` linked to LTLO `transport` (D-24).
- [ ] Open `TT_Language.ttl` in Protégé and take screenshots for the report.
- [ ] Agree with the teammate on the naming style (D-16) and the shared keys, so that the two KGs merge cleanly.
- [ ] Write report Section 4.
