# Process Log

Chronological record of every step, finding and decision, so the report (and the qualitative
evaluation of each phase) can be written from it. Each decision states who decided and why.

---

## 2026-11-11 — Setup
- Repository created from the official template `KG-2026-UniTn-ProjectGitRepoTemplate` (same folders, `info.md` kept).
- Report template unzipped into `Documentation/Report/`; title set to *Territory and Transportation KG*.
- Python venv `.venv/` created (pandas, shapely, openpyxl; see `requirements.txt`).

## 2026-11-11 — Phase 1: Information Gathering

### Sources explored
| Source | Link | Result |
|---|---|---|
| Previous project `vahanpetrosian/TrentinoUrbanTransportation` (KDI 2022) | https://github.com/vahanpetrosian/TrentinoUrbanTransportation | Only urban transport, already in RDF, data from 2022 → used only as reference, not as input data |
| dati.trentino.it — *Trasporti pubblici del Trentino (formato GTFS)* | https://dati.trentino.it/dataset/trasporti-pubblici-del-trentino-formato-gtfs | Current GTFS feeds (urbano + extraurbano), valid 2026-09-10 → 2027-06 → **selected (D1)** |
| OpenStreetMap (Overpass) — admin_level=8 boundaries in IT-TN | https://overpass-api.de/api/interpreter | 166 municipalities with ISTAT code, population, Wikidata, boundary → **selected (D2)** |
| dati.trentino.it — *Strutture sanitarie pubbliche e accreditate* (APSS) | https://dati.trentino.it/dataset/strutture-sanitarie-dell-azienda-sanitaria-e-convenzionate | 224 health facilities, ISTAT municipality code, coordinates, CC-BY 4.0, updated 2026-03-31 → **selected (D3)** |
| dati.trentino.it — *Farmacie nella Provincia di Trento* | https://dati.trentino.it/dataset/farmacie-pat | Has coordinates but last updated 2021 → not selected (team decision) |
| dati.trentino.it — *Istituzioni scolastiche del Trentino* | https://dati.trentino.it/dataset/istituzioni-scolastiche-trentino | XML export from 2014 → not selected (outdated) |
| OSM lakes / peaks | https://www.openstreetmap.org | Not selected (team decision) |
| Course Google Drive (KTLO, LTLO, reference fragments) | https://drive.google.com/drive/folders/1P6mqXZVkrJTMq8YcwsG_p9DXrcBjyjpp | Not accessible from the command line → **team must download it** for Phases 2–3 |

### Downloads (2026-11-11, into `Phase 1 - Purpose Definition/Information Gathering/raw/`)
| File | Source | Dataset page | Licence | Size |
|---|---|---|---|---|
| `gtfs_urbano.zip` | https://www.trentinotrasporti.it/opendata/google_transit_urbano_tte.zip | https://dati.trentino.it/dataset/trasporti-pubblici-del-trentino-formato-gtfs | CC-BY 4.0 | 1.2 MB |
| `gtfs_extraurbano.zip` | https://www.trentinotrasporti.it/opendata/google_transit_extraurbano_tte.zip | https://dati.trentino.it/dataset/trasporti-pubblici-del-trentino-formato-gtfs | CC-BY 4.0 | 11.1 MB |
| `apss_strutture_sanitarie.csv` | https://servizi.apss.tn.it/opendata/SANSTRUT001.csv | https://dati.trentino.it/dataset/strutture-sanitarie-dell-azienda-sanitaria-e-convenzionate | CC-BY 4.0 | 94 KB |
| `osm_comuni_trentino.json` | https://overpass-api.de/api/interpreter — query `[out:json][timeout:180];area["ISO3166-2"="IT-TN"]->.a;relation["boundary"="administrative"]["admin_level"="8"](area.a);out geom;` | https://www.openstreetmap.org | ODbL (© OpenStreetMap contributors) | 5.0 MB |

### Profiling (`scripts/profile_datasets.py` → `profiling/`)
- GTFS: 3,973 stops (1,116 urbano + 2,857 extraurbano), 165 routes (163 bus, 1 rail, 1 cable car), 6,896 trips, 163,251 stop times.
- **`stop_id` values collide between the two feeds (350 shared ids)** → stops need a feed prefix (`U_`, `E_`).
- Rail: only *Ferrovia Trento–Malè–Mezzana* (route_type 2); it serves 19 municipalities. Trenitalia lines are not in the data.
- Cable car: *Funivia Trento–Sardagna* (route_type 5).
- `wheelchair_boarding` exists only in the urbano feed (13 municipalities, mainly Trento and Rovereto).
- 102 extraurbano stops are outside Trentino.
- 3 municipalities have no stop: Samone, Massimeno, Cavizzana.
- 112 municipalities are reachable from Trento without changing route.
- APSS: 258 rows = 224 facilities × service type (`ASSISTENZA`); 55 municipalities have ≥1 facility.
- APSS: 24 facilities whose `COD_COMUNE` differs from the municipality containing their coordinates:
  - 10 with **latitude and longitude swapped**;
  - 4 with **ISTAT codes of municipalities that no longer exist** after mergers
    (022041 Carano → Ville di Fiemme, 022088 Fondo → Borgo d'Anaunia, 022145 Pozza di Fassa and
    022217 Vigo di Fassa → San Giovanni di Fassa);
  - ~10 whose coordinates fall in a neighbouring municipality (border cases or geocoding errors).
- 22 of 224 facilities have no stop within 500 m (raw coordinates). **Phase 2 update:** 11 after fixing the swapped coordinates.
- No explicit "hospital" field in APSS; 12 facilities have *OSPEDAL* in their name.

### Decisions
| # | Decision | Decided by | Reason |
|---|---|---|---|
| D-01 | Scope = whole Trentino, both GTFS feeds | Team | Needed for inter-town CQs and the train CQ |
| D-02 | Places in the KG: only APSS health facilities (no pharmacies, schools, lakes, mountains) | Team | Data quality / currency; keeps the scope manageable |
| D-03 | Proposal CQ5 (natural places near a town) is **dropped** | Consequence of D-02 | No natural-feature dataset |
| D-04 | Facility → municipality uses `COD_COMUNE`; obsolete codes are remapped to the current municipality; coordinates only for distances | To be confirmed by the team | `COD_COMUNE` is the official administrative attribution; coordinates contain geocoding errors |
| D-05 | Swapped lat/lon in APSS are swapped back during cleaning | To be confirmed by the team | Values are clearly out of range for Trentino (lat ≈ 11, lon ≈ 46) |
| D-06 | Stops outside Trentino are kept, without a `locatedIn` municipality | Team | Routes would otherwise be cut |
| D-07 | Train CQ limited to the Trento–Malè–Mezzana railway; limitation reported in Open Issues | Team | Trenitalia GTFS is not openly available |
| D-08 | Hospital = APSS facility whose name contains *OSPEDAL* (12) | Team | No explicit type in the data |
| D-09 | Stop identifiers get a feed prefix (`U_` / `E_`) | Team | Required: ids collide between feeds |
| D-10 | "Near" threshold = 500 m (to be confirmed in Phase 3) | To be confirmed by the team (provisional) | Common walking-distance threshold |

## 2026-12-08 — Review of the course lectures for Phases 2–4
New lecture slides added by the team (in the parent folder, not in the repo):
`KG-L17 Language Definition`, `KG-L19 Knowledge Definition`, `KG-L21 Entity Definition`.
What they require, and what it means for this project:

**L17 Language Definition (Phase 2)**
- Pick the Language Teleontology (LTLO) and align every etype / property to a UKC concept
  (https://ukc.datascientia.eu/concept). When the UKC has no concept, create a new one with a custom id.
- Build the language OWL in Protégé. IRI `http://knowdive.disi.unitn.it/etype#<Term>`, `rdfs:label` = term,
  `rdfs:comment` = gloss + `(UKC-<id>)` or the custom id.
- Data layer: rename Italian column headers to English LTLO terms and standardise types.
- Report tables per etype / object property / data property: Term | Initially? | Finally? | Aligned.
- The worked example in the slides is the **Territory+Health KG'25** project. It overlaps a lot with ours:
  HealthFacility, Hospital, Municipality, `structureCode`, `has_municipality`.

**L19 Knowledge Definition (Phase 3)**
- The teleology is built by composing small ontology fragments, aligned to the Knowledge Teleontology (KTLO, schema.org-based).
- Etypes go under `owl:Thing`; every object property has a domain and range; every data property has an xsd datatype; property names use the `has_` prefix.
- `rdfs:isDefinedBy` points to the schema.org term used for alignment (e.g. `has_municipality` → `schema:containedInPlace`).
- The final teleology is **flat**: only leaf etypes that carry data, with parent properties pushed down.

**L21 Entity Definition (Phase 4)**
- Entity matching: conflicts are solved with metadata (author, organisation, dates) and the purpose.
- Entity identification: one identifier per etype (table Etype | Primary | Secondary), or an *identifying set* when there is none.
- Entity mapping in Karma: set the identifier column as **"uri of Class"** with the radio button selected, otherwise Karma creates blank nodes (genids).
- Outputs: the R2RML mapping model (.ttl) and the KG (.ttl) for each dataset.
- Validate in GraphDB with Class relationships, Class hierarchy and Visual graph.
- Karma tricks: open the exported graph in Protégé and resave it to fix prefixes; delete `rdf:type` and annotation properties before import.
- The Territory+Health KG'25 project used municipality **names** as IRIs, which gave encoded IRIs like `PERGINE%20VALSUG…`. We use ISTAT codes instead, so we avoid this.
- Practice material: https://drive.google.com/drive/folders/10gw-czVLCym1hgA92u51B8HbTQQsbezl
- LTLO example: https://github.com/Frederick-abichahine/Oncovirus-Knowledge-Graph/blob/main/phase_3_language_definition/oncovirus_KG_language_teleontology.owl

**Identifier check on our data (done for L21)**
| Etype | Primary identifier | Note |
|---|---|---|
| Municipality | ISTAT code (`ref:ISTAT`, `COD_COMUNE`) | stable, numeric string; keep leading zeros |
| Health Facility / Hospital | `COD_STRUTTURA` (224 unique; 258 rows because of one row per care type) | |
| Stop | `U_`/`E_` + `stop_id` | see D-09 |
| Route | `U_`/`E_` + `route_id` | **4 route_id collisions** between the feeds → D-11 |
| Trip | `trip_id` | 0 collisions (prefix anyway for uniformity) |
| Service Calendar | `service_id` | 0 collisions (prefix anyway) |
| Stop Time | identifying set (feed, `trip_id`, `stop_sequence`) | 0 duplicates |
| Transport Mode | GTFS `route_type` code (3, 2, 5) | |
| Care Type | care-type code / name from APSS | to be fixed in Phase 2 |

| # | Decision | Decided by | Reason |
|---|---|---|---|
| D-11 | Every GTFS id (stop, route, trip, service) gets the feed prefix `U_` / `E_` | Team | 4 `route_id` collisions found; one uniform rule is less error-prone |

## 2026-12-08 — Phase 2: Language Definition
Summary and tables: `Phase 2 - Language Definition/Language_Definition.md`.

**Inputs**
- No LTLO / KTLO file from the course Drive was found in the project folder.
- Terms were therefore aligned directly to the UKC, using the search API behind https://ukc.datascientia.eu/concept
  (`GET https://ukc.datascientia.eu/api/synsets/search/<word>/1`, English).
- The id format `UKC-<conceptId>` was checked against the lecture example (Virus = UKC-6543).

**Steps**
1. Listed the Phase 1 etypes, relations and attributes (`05_Concept_Identification.csv`, `06_ER_Model.md`).
2. Looked up about 90 English words in the UKC and kept the sense whose gloss matches our meaning.
   Example: municipality has two senses. We use UKC-45537 (*urban district with self-government*), not UKC-43688 (*the people living there*).
3. Asked the team three naming questions (see D-16 .. D-18).
4. `scripts/build_language.py` → `Language_Resource_Table.csv` (49 terms) and `TT_Language.ttl`.
   The TTL parses with rdflib (installed in .venv; also needed in Phase 3).
5. `scripts/clean_datasets.py` → `Cleaned Data/` (10 CSV) and `cleaning_report.txt`.
6. Back-propagated the CQ17 result to Phase 1: 22 → 11 facilities without a stop within 500 m.
   The Phase 1 count used the swapped coordinates.

**Results**
- 10 etypes, 8 object properties, 31 data properties.
- 25 terms are aligned to existing UKC concepts and 24 are new `TTKG26-nn` concepts, each with a UKC parent.

**Decisions**
| # | Decision | Decided by | Reason |
|---|---|---|---|
| D-12 | Care-type names: the APSS backtick accent `ATTIVITA\`` is written as `ATTIVITÀ`; names stay in Italian (data values) | To be confirmed by the team | Encoding artefact; translating values is not needed by any CQ |
| D-13 | `wheelchair_boarding`: 1 → true, 2 → false, 0 / missing → empty (unknown) | Team | GTFS semantics; CQ7 needs a yes/no |
| D-14 | Stop times kept as zero-padded `HH:MM:SS` strings, values ≥ 24:00:00 kept (98 rows); 33 rows without time kept | Team | GTFS times after midnight are not valid `xsd:time`; datatype to be fixed in Phase 3 |
| D-15 | `calendar_dates` exceptions (4,925 rows) are **not** modelled; only the weekly pattern of `calendar.txt` | Team (confirmed by D-27) | CQ8 / CQ9 ask about weekdays / Sundays, not about dates; limitation → Open Issues |
| D-16 | Property names `has_` + snake_case; etypes PascalCase | Team | Lecture style (L19/L21) |
| D-17 | Stop = new concept *transit stop* (TTKG26-01), parent *stop* UKC-45672 | Team | *bus stop* would exclude train and cable-car stops |
| D-18 | Transport Mode stays an etype | Team | Keeps the ER model; each mode aligns to a UKC concept |
| D-19 | One `has_identifier` for internal codes; `has_istat_code` separate; `stopCode` dropped | Team | Fewer custom concepts; ISTAT code joins datasets; no CQ uses `stopCode` |
| D-20 | Route aligned to *transit line* UKC-24387 (not *route* UKC-45485) | Team | Closest gloss to a GTFS route ("a line providing public transit") |

**Data findings in this phase**
- APSS facility 040104 is swapped in only one of its rows. Facility 050406 has two coordinate pairs about 10 m apart; the first one is kept.

## 2026-12-09 — Project split: this repository = Transportation part (D-21)
The team split the group project. This student does **Transportation** (GTFS). A teammate does **Territory**
(municipalities, health facilities) in a separate repository. The two KGs are merged at the end.

**Team answers**
- What to do with the Territory work already done here? "Xoá phần Territory" (delete it).
  The files were moved, not deleted, to `E:/Trento/Knowledge Graph/Territory_handoff/` (outside the repo).
  That folder has no git history, so this keeps a copy for the teammate.
- Who builds the links between the two parts? The team asked "what if we start with Transportation first?"
  → Transportation first. The links are built at merge time (see `Phase 1 - Purpose Definition/06_ER_Model.md`, "Integration point").
- One repository or two? One per person, merged later.
- The CQs that needed municipalities were rewritten at stop / route level, so that this repository can answer all its CQs alone.

**Moved to `Territory_handoff/`**
- `raw/`: `apss_strutture_sanitarie.csv`, `osm_comuni_trentino.json`, and a copy of `DOWNLOAD_DATE.txt`.
- `profiling/`: `comuni_summary.csv`, `health_facility_comune_mismatch.csv`, `health_facility_nearest_stop.csv`, and a copy of the old `profiling_output.txt`.
- `cleaned/`: `municipality.csv`, `health_facility.csv`, `care_type.csv`, `health_facility_care_type.csv`.
  These are already cleaned with D-04, D-05, D-08 and D-12.
- `scripts_reference/`: the full versions of `profile_datasets.py`, `clean_datasets.py` and `build_language.py`.
- `docs_before_split/`: Phase 1–2 documents and this log as they were before the split.
- `HANDOFF.md`: notes for the teammate.

**Changed in this repository**
- Phase 1 was rewritten for Transportation only:
  - domain and context;
  - personas P1–P5 (reduced to their transport needs; P3 and P4 lost their health needs);
  - scenarios S1–S5 (S3 and S5 reworded);
  - CQs: 18 → **14**;
  - PFsheet: 6 etypes;
  - ER model: 6 etypes, relations already named `has_…`, plus an "Integration point" section;
  - `Sources.md`: D1 only.
- CQ changes in detail (table in `04_Competency_Questions.md`):
  - kept: CQ1, CQ2 (formerly CQ6), CQ7 (formerly CQ8);
  - rewritten at stop / route level: CQ3, CQ5, CQ6, CQ9;
  - new: CQ4, CQ8, CQ10, CQ11, CQ12, CQ13, CQ14;
  - moved to Territory or kept as integration CQs: 11 CQs.
- `profile_datasets.py` was rewritten to check the 14 CQs on GTFS only. Every CQ returns data (`profiling/profiling_output.txt`).
  Real stop names used in the checks: `Trento. Autostaz. Dante`, `Cles Ferrovia`, `Trento Ftm`.
- Phase 2 terms: 49 → **32** (6 etypes, 5 object properties, 21 data properties; 16 aligned to existing UKC concepts, 16 new).
  The custom ids of the Territory terms (TTKG26-02, -07, -08, -09, -10, -15, -18) are left to the teammate. No renumbering, so there is no clash when merging.
- Cleaned data: 6 GTFS CSVs. `stop.csv` no longer has a `municipality` column; that link is added at merge time.
- Decisions D-01 .. D-05, D-08 and D-12 now concern only the Territory part. D-06 (stops outside Trentino) applies at merge time.

| # | Decision | Decided by | Reason |
|---|---|---|---|
| D-21 | This repository covers only the Transportation part; Territory is done by a teammate in another repository; merge at the end via stop ids and ISTAT codes | Team | Division of work in the group |
| D-22 | CQs that needed municipalities are rewritten at stop / route level; the original ones become integration CQs for the merged KG | Team | The Transportation KG must answer its own CQs before the merge |
| D-23 | Territory files are moved out of the repository (`Territory_handoff/`) instead of being deleted | Team | No git history: moving keeps a copy for the teammate |

## 2026-12-09 — Check of every link in Lecture 13 (project 1)
Triggered by the team question: "have all the L13 links been checked?" The answer was **no**. Before this check:
- the course Drive and the two example reports had not been opened;
- the schema.org LOV page was missing from `Sources.md`;
- the KGE Catalog had not been reviewed;
- the GTFS, Time and schema.org vocabularies were only marked "to review in Phase 3".

L13 links for project 1 and their status now (details in `Sources.md`):
| L13 link | Status |
|---|---|
| Course Drive "KG Composable Fragments" | Public; contains `LTLO-KG.owl`, `KTLO-KG.owl`, `GTFS.n3`, `time.n3` and schema.org fragments. Listed, **not downloaded** (team approval needed). |
| TrentinoUrbanTransportation `/Datasets/Inception` | 6 RDF files from 2022–23. They use the same `etype#` + `has_` naming as ours. Data outdated. |
| comune.trento.it cartographic data | Now belongs to the Territory part (only the city of Trento). |
| schema.org + schema.org LOV | Checked: `BusStop`, `TrainStation`, `BusTrip`, `TrainTrip`, `Schedule` (`byDay`), `DayOfWeek`. No class for a transit line. |
| GTFS reference | Used since Phase 1. |
| GTFS LOV (`vocab.gtfs.org/terms#`) | Checked: classes match our etypes 1:1 → main fragment for Phase 3. |
| GTFS ontology (Subhashis) | Checked: hierarchy `stop` / `busStop` / `railwayStation` / `cableCarStation`, and `bus` / `train` / `cableCar`. |
| Geospatial ontology (Subhashis) | Territory part. |
| Time ontology (OWL-Time) | Checked: `time:DayOfWeek` with `time:Monday` … `time:Sunday`, plus `time:Interval`. |
| Open Data Trentino | Used since Phase 1. |
| KGE Catalog | Checked: 6 transport KGs. The closest is **KGE 2024 "Trentino Territory and Transportation"**, which uses the same GTFS source. |
| Example reports (Oncovirus, Territory and Health 2025) | Territory and Health opened (structure of the report); full text not read. |
| Registration sheet, template repository, Overleaf | Template used. The PDF link points to the old `KG-2025-26-…` repository, which redirects. Registration: still a TODO in `README.md`. |

**Finding to discuss**
- The KGE 2024 project modelled `calendar_dates` as an etype `Transportation_special_schedule`. We dropped it (D-15).
- Keeping it would make the Sunday and holiday answers exact. It adds 4,925 rows.
- → Team decision before Phase 3.

## 2026-12-09 — Course knowledge resources downloaded
The team approved ("Tải 6 file"). Six files were downloaded from the course Drive into
`Phase 1 - Purpose Definition/Information Gathering/knowledge_resources/`: `LTLO-KG.owl`, `KTLO-KG.owl`, `GTFS.n3`,
`time.n3`, `place-schema-org.owl` and `intangible-schema-org.owl`. Sizes match the Drive listing, and all six parse with rdflib (`SOURCE.md`).

Findings:
- The course LTLO and KTLO are an OSM place ontology (829 classes under `openstreetmap_place`, no UKC ids). The KTLO adds domains and ranges, and imports schema.org.
- For Transportation, the LTLO only covers stops: `bus_stop`, `bus_station`, `railway_station` and `railway_halt` under `transport`. It also has the data property `name`.
- Route, Trip, StopTime, ServiceCalendar and TransportMode are not in the LTLO → they stay enrichments (Phase 2 terms unchanged).
- `GTFS.n3` is the same GTFS vocabulary as on LOV (`vocab.gtfs.org/terms#`) → main fragment for Phase 3, together with `time.n3` and the schema.org Intangible fragment (Trip, Schedule, DayOfWeek).

## 2026-12-09 — Stop linked to the course LTLO
The team chose "gắn thêm" (attach `Stop` to the course LTLO as well).

| # | Decision | Decided by | Reason |
|---|---|---|---|
| D-24 | `Stop rdfs:subClassOf` LTLO `transport` (`…/untitled-ontology-26#transport`); the UKC parent UKC-45672 stays in the gloss | Team | L17 asks to reuse and enrich the course LTLO. LTLO `bus_stop`, `bus_station`, `railway_station` and `railway_halt` are already under `transport`. |

Implementation:
- `build_language.py` now has `LTLO_PARENTS`.
- The table shows "LTLO transport; UKC-45672".
- The TTL declares `ltlo:transport` and has 103 triples. It was checked that the IRI exists in `LTLO-KG.owl`.

## 2026-12-19 — Report draft for Sections 2, 3 and 4
The team asked for a report of the work done so far, written in plain style ("humanizer" rules: no em dashes, no filler), and a zip of the work.
- `Documentation/Report/section/S2.tex`, `S3.tex` and `S4.tex` now hold the text of Project Design, Purpose Definition and Language Definition. The template guidance text in these three files was replaced; the original is still in the template repository and in `Documentation/reference/Template_KG2026_report-pdf.pdf`.
- The draft is based on the repository files (Phase 1 and 2 documents, `Sources.md`, this log); all numbers come from those files. The team must review it. LLM use is declared in the report ("Remarks on LLM usage", Appendix A).
- Compiled locally with XeLaTeX (MiKTeX); preview saved as `Documentation/Report/Report_draft_S2-S4.pdf`. The template needs XeLaTeX or LuaLaTeX (it loads fontspec). The `\noident` typos and citation warnings in S5–S8 come from the template, not from the new text.
- Still to add by the team: ER figure (draw.io) in S3, Protégé screenshot in S4, author names, Appendix A answers.
- Zip of the repository (without `.venv`) saved next to the repository folder.

## 2026-12-30 — Transportation part: UKC and WordNet ids, CQ12 corrected
Only Transportation files were changed. The professor told the team to use the Open English WordNet: https://en-word.net/ (CC-BY 4.0). The UKC website (https://ukc.datascientia.eu/concept) was offline for a part of the day and then worked again.

| # | Decision | Decided by | Reason |
|---|---|---|---|
| D-25 | Every term is aligned to the Open English WordNet | Professor | The UKC website was offline |
| D-26 | Every term keeps **both ids**: `ConceptID` = UKC id (or `TTKG26-nn`), with `OEWN SynsetID`, `OEWN ILI` and `OEWN Source link` next to it. Same 13 columns as the Territory table. | Team | The two tables can be merged |
| D-27 | Confirms D-15: the `calendar_dates` exceptions (4,925 rows) are not modelled | Team | All 14 MCQs can be answered with the weekly pattern; answers are approximate on public holidays |

- **Language files**: `build_language_transportation.py`, `Language_Resource_Table.csv` (32 terms) and `TT_Language.ttl` (107 triples) updated. All 32 rows were compared with both websites (ids, ILI, and same gloss in both). The team checked the senses on 2026-12-31.
- **LTLO parents**: `has_name` is `rdfs:subPropertyOf ltlo:name`. `has_identifier` is not linked to `ltlo:code`, because the LTLO defines `code` as "4 digit code (between 1000 and 9999) defining the feature class".
- **MCQ12 corrected**: the profiling script counted routes by short name, so line 1 of Trento and line 1 of Rovereto were added together. Routes are now counted by `route_id`: 162 routes, median 20, max 191 (before: 152 and 240). MCQ2 and MCQ9 are counted in the same way now; their results did not change.
- **`align_transportation.py`**: the input folder was a path of one computer (`/home/...`). It is now found from the repository, and `--in-dir` works.
- **Check**: `clean_transportation.py`, `align_transportation.py` and `profile_transportation.py` were run again from the same GTFS files (sha256 `92a213956dc4`, `2978d677a5e3`). The six cleaned files have the same rows as before.
- **Added**: `Sources_transportation.md` (links and licences of all the sources) and `ER_Model_transportation.png` / `.tex` (coloured figure).

## 2026-12-31 — Columns "Verified by" and "Decided by" corrected
- `Verified by` in the Transportation table: the team reported on 2026-12-31 that the check of the 32 terms is done, so the column now says "Team (2026-12-31)" and how the ids were found.
- `Decided by`: the team confirmed the open Transportation choices ("Đồng ý cả"): D-09, D-11, D-13, D-14, D-19, D-20, the custom id format and the rule for object property concepts. D-15 was already confirmed (D-27). The Territory choices D-04, D-05, D-10 and D-12 are still to be confirmed by the teammate.

## Open questions for later phases
- Keep all 163k stop times, or filter (e.g., one representative week) for Karma / GraphDB performance? → decide in Phase 4.
- Agree with the teammate on naming (D-16), the IRI base, and the shared keys before Phase 3. → team.
- Repository name `KG2026-Territory-and-Transportation`: keep it, or rename it to a Transportation name? → team.
