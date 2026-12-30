# Information Gathering — Sources of the Transportation part

Structure follows report Section 3: KG/KnowDive sources vs External sources, each split into Knowledge layer
and Data layer, classified as common / core / contextual. Decisions (D-xx) are in `../PROCESS_LOG.md`.

**Scope:** the Transportation part (dataset D1). The sources of the Territory part are listed in `PROCESS_LOG.md` and in `scripts/download_territory.py`.

## Selected datasets

| # | Dataset | Publisher | Licence | Version / date | Files (in `raw/transportation/`) | Content | Focus |
|---|---|---|---|---|---|---|---|
| D1 | Trasporti pubblici del Trentino (GTFS) — urbano + extraurbano | Trentino Trasporti S.p.A. via dati.trentino.it | CC-BY 4.0 | feed_version 20261111 (U), 20261019 (E); valid 2026-09-10 → 2027-06 | `gtfs_urbano.zip`, `gtfs_extraurbano.zip` | 3,973 stops, 165 routes, 6,896 trips, 163,251 stop times, 128 service calendars | Core / Contextual |

### Links
| # | Dataset page | Download URL(s) used | Licence |
|---|---|---|---|
| D1 | https://dati.trentino.it/dataset/trasporti-pubblici-del-trentino-formato-gtfs | https://www.trentinotrasporti.it/opendata/google_transit_urbano_tte.zip <br> https://www.trentinotrasporti.it/opendata/google_transit_extraurbano_tte.zip | [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| D1 (docs) | GTFS reference: https://gtfs.org/schedule/reference/ | MITT Open Data manual v.7: https://dati.trentino.it/dataset/6d5c2000-972e-4c21-aef6-fdbba94418a8/resource/3394a64e-b7a6-4b6f-87ec-03f06ff7f2b7/download/mittopendatav7.pdf | — |

Catalogue searches were done with the CKAN API of Open Data Trentino: `https://dati.trentino.it/api/3/action/package_search?q=<keyword>`.

### Identifying attributes (from the datasets)
| Etype | Identifying attribute | Note |
|---|---|---|
| Stop | `stop_id` + feed prefix | ids collide between feeds (D-09) |
| Route / Trip / Service | `route_id` / `trip_id` / `service_id` + feed prefix | |

### How the dataset interrelates
- Inside D1: `trips.route_id`, `trips.service_id`, `stop_times.trip_id`, `stop_times.stop_id`.
- With the Territory part: stop coordinates → municipality boundary (point-in-polygon), done at merge time (see `06_ER_Model.md`).

### Known data issues (to fix in the data-layer cleaning)
| Issue | Rows | Handling |
|---|---|---|
| GTFS stops outside Trentino | 102 | kept; no municipality link (D-06) |
| `wheelchair_boarding` missing in extraurbano; 217 empty in urbano | — | MCQ3 limited to urbano |
| `stop_id` / `route_id` collide between feeds | 350 / 4 | feed prefix `U_` / `E_` on every id (D-09, D-11) |
| Times after midnight (e.g. `24:35:00`); stop times without time | 98 / 33 | kept (D-14) |
| `calendar_dates` exceptions | 4,925 | not modelled (D-15) |

## A. KG / KnowDive sources (formal)

### Knowledge layer
| Resource | Link | Use | Status |
|---|---|---|---|
| UKC (Universal Knowledge Core) | https://ukc.datascientia.eu/concept | Phase 2 term alignment | used (search API); offline for part of 2026-12-30, back online the same day; ids kept next to the WordNet ids (D-26) |
| Open English WordNet | https://en-word.net/ (API: `https://en-word.net/api/lemma/<word>`, downloads: https://en-word.net/downloads) | Phase 2 term alignment | used (D-25, D-26), CC-BY 4.0 |
| Course knowledge resources "KG Composable Fragments" (KTLO, LTLO, reference fragments) | https://drive.google.com/drive/folders/1P6mqXZVkrJTMq8YcwsG_p9DXrcBjyjpp | Phases 2–3. Relevant here: `LTLO-KG.owl` (520 kB), `KTLO-KG.owl` (524 kB), `GTFS.n3` (34 kB), `time.n3` (60 kB), `place-schema-org.owl` (43 kB), `intangible-schema-org.owl` (178 kB); also `full-schema-org.owl`, `osm.owl`, `foaf.n3`, `dublincore.owl`, other schema.org fragments, `schema_ontologies-zip.zip` | folder is public (opens without login). 6 files **downloaded 2026-12-09** into `knowledge_resources/` (see `knowledge_resources/SOURCE.md`) |
| GTFS ontology (LOV) | https://lov.linkeddata.es/dataset/lov/vocabs/gtfs (namespace `http://vocab.gtfs.org/terms#`, version 2014-10-27) | Classes `Stop`, `Station`, `Route`, `RouteType`, `Trip`, `StopTime`, `Service`, `CalendarRule`, `CalendarDateRule`, `WheelchairBoardingStatus`; properties `arrivalTime`, `departureTime`, `stopSequence`, `headsign`, `shortName`, `longName`, `monday`…`sunday`, `direction`, `route`, `trip`, `stop`, `service` | reviewed 2026-12-09: maps 1:1 to our etypes → main fragment for Phase 3 |
| GTFS ontology (Subhashis) | https://github.com/subhashishhh/GTFSOntology (`GTFSOWL2017Nov.owl`, based on the EU INSPIRE directive + GTFS) | 85 classes incl. `stop`, `busStop`, `railwayStation`, `cableCarStation`, `route`, `trip`, `railroadTrip`, `bus`, `train`, `cableCar`, `conveyance`, `transportAgency`; 257 properties | reviewed 2026-12-09: useful for the Stop / TransportMode hierarchy |
| Time ontology (LOV) — W3C OWL-Time | https://lov.linkeddata.es/dataset/lov/vocabs/time (`http://www.w3.org/2006/time#`) | `time:DayOfWeek` with individuals `time:Monday`…`time:Sunday`, `time:Instant`, `time:Interval`, `time:Duration` | reviewed 2026-12-09: for ServiceCalendar days and validity interval |
| schema.org | https://schema.org/docs/full.html | `BusStop`, `BusStation`, `TrainStation` (⊂ CivicStructure), `Trip` ⊃ `BusTrip`, `TrainTrip`; `Schedule` (`byDay`, `startDate`, `endDate`); `DayOfWeek`; `departureTime`, `arrivalTime`, `departureBusStop`, `arrivalBusStop`, `busNumber`, `trainNumber`, `latitude`, `longitude`, `name`, `identifier`. No class for a transit line/route. | reviewed 2026-12-09 (checked on schemaorg-current) |
| schema.org (LOV) | https://lov.linkeddata.es/dataset/lov/vocabs/schema | same vocabulary as above | reviewed 2026-12-09 |
| GTFS static reference | https://gtfs.org/schedule/reference/ | Meaning of GTFS fields | used in Phase 1 |

### Data layer
| Resource | Link | Use | Status |
|---|---|---|---|
| TrentinoUrbanTransportation (KDI 2022) — semi-formal resource of L13 | https://github.com/vahanpetrosian/TrentinoUrbanTransportation/tree/main/Datasets/Inception | 6 RDF files (agency, calendar, routes, stops, stops_simulated, trips) of the 2022–23 urban timetable; IRIs `http://knowdive.disi.unitn.it/etype#`, properties `has_…` (e.g. `has_route`, `has_start_date`, `has_wheelchair_accessibility`), etypes `Route`, `Calendar`, `Timetable`, `Transportation_agency` | reviewed 2026-12-09: confirms our naming (D-16); data outdated (2022–23), not reused |
| KGE Catalog | https://datascientiafoundation.github.io/LiveData-KGE/datasets/ | 32 previous KGs, 6 in category Transportation | reviewed 2026-12-09 |
| KGE 2024 "Trentino Territory and Transportation" (Mores, Roccon) | https://github.com/NikoMrs/KGE-Trentino-Territory-Transportation | **Closest previous project.** Same GTFS source (2024–25). Etypes `Stop`, `Stop_event`, `Transit_line`, `Transportation_trip`, `Transportation_schedule`, `Transportation_special_schedule` (= `calendar_dates`), `Transportation_system`; also sharing, taxi, parking. Has Karma models, TTL, SPARQL queries | reviewed 2026-12-09: reference for Phases 3–4 and Evaluation |
| KGE 2023 "Trentino Territory & Transportation", 2022 "Trentino Urban Transportation", 2022 "Trentino Healthcare Connectivity", 2023 "Sports Facilities & Transportation" | https://datascientiafoundation.github.io/LiveData-KGE/datasets/?category=transportation | other transport KGs | listed, not opened |
| Example reports of L13 (KG 2025) | Oncovirus KG: https://drive.google.com/file/d/15z5LVcwdg0YWyPoXBT5O4M-kL_cW1WTO/view · Territory and Health: https://drive.google.com/file/d/13X1FMFZlVhBkpYEMgMP_mqk7GfKlpChF/view | Model of a complete report (38 pages: phases, evaluation, metadata, open issues) | Territory and Health opened (index read); full text not read |

## B. External sources (informal)

### Data layer
| Resource | Link | Use | Status |
|---|---|---|---|
| Open Data Trentino catalogue (CKAN API) | https://dati.trentino.it/ | Search of D1 and alternatives | used |
