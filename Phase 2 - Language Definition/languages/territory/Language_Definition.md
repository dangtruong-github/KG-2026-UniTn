# Phase 2 — Language Definition (Territory part)

Material for report Section 4 (Data Layer generated `2026-12-24T06:55:12+00:00` UTC). Mirrors the structure of `languages/transportation/Language_Definition.md`.

## 1. Choices
| Topic | Choice | Decided by |
|---|---|---|
| Language teleontology | Terms aligned directly to the **UKC** (English lexicon). Course `LTLO-KG.owl` classes have not been populated in `LTLO_PARENTS` yet (re-check pending in Section 6). | [TODO: confirm Team / LLM] |
| Etype names | PascalCase: `HealthFacility`, `CareStructure`, `RehabilitationStructure`, `ContactInformation`, `CareService`, `CapacityStatistics`, `PopulationStatistics` | [TODO: confirm Team] |
| Property names | `has_` + `snake_case` in OWL/table (`has_municipality`, `has_postal_code`, `has_num_beds`); cleaned CSV columns currently remain `camelCase` (`istatCode`, `cap`, `numBeds`) — see harmonization item in Section 7. | [TODO: confirm D-xx] |
| Object property concept | Each OP shares the `TTKG26-nn` ID and target parent of its range noun (e.g., `has_municipality` → `TTKG26-02` `Municipality`), matching Transportation’s range-noun convention. | [TODO: confirm Team / LLM] |
| Identifiers | One shared `has_identifier` (`UKC-38423`) for `facilityId` and `istatCode` (reused from Transportation). Source-specific IDs remain in CSVs (`sourceCode`, `sourceRecordId`, `contactId`). | [TODO: confirm D-xx] |
| Facility hierarchy | `Hospital`, `Dispensary`, `CareStructure`, and `RehabilitationStructure` are modeled as `rdfs:subClassOf :HealthFacility`; pharmacies and parapharmacies are merged under `Dispensary` (`dispensaryCategory`), and residential/semi-residential/outpatient structures under `CareStructure` (`careType`). | [TODO: confirm D-xx] |
| Reified auxiliary etypes | `ContactInformation`, `CareService`, `CapacityStatistics`, and `PopulationStatistics` are modeled as separate etypes linked via object properties (`has_contact_information`, `has_care_service`, `has_capacity_statistics`, `has_population_statistics`). | [TODO: confirm vs. Phase 1 ER] |
| Custom concept IDs | `TTKG26-nn` reusing the 7 IDs reserved by Transportation (`02, 07, 08, 09, 10, 15, 18`) plus 12 new IDs (`TTKG26-20` to `TTKG26-31`), giving 19 distinct custom IDs across 24 custom terms. | [TODO: confirm Team / LLM] |
| IRI | `http://knowdive.disi.unitn.it/etype#<Term>`; `rdfs:comment` = gloss + `(UKC-<id>)` or `(TTKG26-nn; parent UKC-TODO)`. | Lecture L17 |

## 2. Outputs
| File | Content |
|---|---|
| `languages/territory/Language_Resource_Table.csv` | 38 terms: kind, Phase 1 name, gloss, parent concept, ConceptID, UKC API search link, custom flag, dataset columns, verification status |
| `languages/territory/TT_Language.ttl` | Same 38 terms as OWL (Turtle, 121 triples by structural count — confirm with `rdflib`/Protégé; 4 `rdfs:subClassOf` links to `:HealthFacility`, 0 `ltlo:` links populated yet). Open in Protégé to inspect and take screenshots. |
| `cleaned/territory/*.csv` & `t1_municipalities.geojson` | 11 CSV files + 1 GeoJSON (entity tables, unified `health_facilities_all.csv` and `contact_information.csv`, bridge `t5_facility_care_services.csv`, and 2 lookup tables: `lookup_care_services.csv`, `lookup_management_types.csv`) |
| `cleaned/territory/REPORT.txt` | Counts printed by `align_territory.py` |
| `cleaned/territory/SUMMARY.json` | Timestamped row counts and post-alignment CQ checks (`cq11`, `cq13`, `cq14`, `cq17`) |
| `scripts/build_language_territory.py` | Single source of truth generating `Language_Resource_Table.csv` and `TT_Language.ttl` |
| `scripts/align_territory.py` | Generates `cleaned/territory/` from Phase 1 Territory cleaned files (note: currently uses a hardcoded `in_dir` path — see Section 7) |

## 3. Qualitative evaluation (lecture table: initially / finally / aligned)
| Kind | Initially (Phase 1) | Finally | Existing UKC target (resolved / `UKC-TODO`) | New concepts (`TTKG26`) |
|---|---|---|---|---|
| Etypes | [TODO] | 10 | 1 (0 / 1: `Hospital`) | 9 |
| Object properties | [TODO] | 5 | 0 (0 / 0) | 5 |
| Data properties | [TODO] | 23 | 13 (4 / 9) | 10 |
| **Total** | **[TODO]** | **38** | **14 (4 / 10)** | **24** |

- **Resolved & reused UKC IDs (4/38, from Transportation UKC API 2026-12-08):** `has_identifier` (`UKC-38423`), `has_name` (`UKC-2`), `has_latitude` (`UKC-45423`), `has_longitude` (`UKC-45429`).
- **Pending UKC API verification (34/38):** 10 existing-concept terms (`Hospital`, `has_address`, `has_postal_code`, `has_phone`, `has_fax`, `has_email`, `has_website`, `has_area_km2`, `has_resident_population`, `has_reference_year`) plus 24 custom-term parents marked `UKC-TODO`.
- **Distinct custom IDs (19):** `TTKG26-02`, `07`, `08`, `09`, `10`, `15`, `18`, `20`–`31` (five IDs — `02, 20, 21, 22, 23` — are shared by an etype and its corresponding object property).
- **Consolidations recorded in `Language_Resource_Table.csv`:** `facilityId` and `istatCode` map to the single shared property `has_identifier`. [TODO: confirm any additional Phase 1 merges/drops, e.g., from Phase 1 ER diagram.]

Phase 1 object property names renamed:
| Phase 1 | Phase 2 |
|---|---|
| `locatedIn` | `has_municipality` |
| `hasContact` | `has_contact_information` |
| `hasService` | `has_care_service` |
| `hasCapacity` | `has_capacity_statistics` |
| `hasPopulation` | `has_population_statistics` |

## 4. Data layer: Phase 1 cleaned column → Phase 2 cleaned column
| Input (`Phase 1 - Purpose Definition/cleaned/territory/`) | Output (`cleaned/territory/`) | Phase 1 → Phase 2 column mapping / additions | Dropped / conditional |
|---|---|---|---|
| `p1_t1_comuni.geojson` | `t1_municipalities.geojson` & `.csv` | `PRO_COM_T` → `istatCode`, `COMUNE` → `name`, `COMUNE_A` → `altName`, `COD_PROV` → `provinceCode`, `COD_REG` → `regionCode`, `AREA_KM2` → `areaKm2`, `CENTROID_LAT` → `centroidLat`, `CENTROID_LON` → `centroidLon`, `WIKIDATA_ID` → `wikidataId`, `REFERENCE_DATE` → `referenceDate`; added `province="Trento"` | `geometry` dropped from CSV only (retained in GeoJSON) |
| `p1_t2_popolazione.csv` | `t2_population_statistics.csv` | `PRO_COM_T` → `istatCode`, `COMUNE` → `municipalityName`, `ANNO_RIF` → `referenceYear`, `DATA_RIF` → `referenceDate`, `POP_TOTALE` → `residentPopulation`, `POP_MASCHI` → `malePopulation`, `POP_FEMMINE` → `femalePopulation` | `t2_population_by_age.csv` generated only if `p1_t2_popolazione_eta.csv` exists (absent in this run) |
| `p1_t3_ospedali.csv` | `t3_hospitals.csv` (+ contacts) | `COD_OSP` → `facilityId` (`H_` prefix) & `sourceCode`, `COD_OSP_OD` → `sourceRecordId`, `OSPEDALE` → `name`, `COD_ASL` → `aslCode`, `COD_REGIONE` → `regionCode`, `COD_TIPO_OSP` → `hospitalTypeCode` & `managementTypeCode` (`01`/`04`/`05`), `TIPO_OSP` → `hospitalType`, `PARTITA_IVA` → `vatId`, `COD_COMUNE_RESOLVED` → `istatCode`, `RAW_COD_COMUNE` → `rawIstatCode`, `RAW_COMUNE` → `rawMunicipalityName`, `ISTAT_REMAP_METHOD` → `istatRemapMethod`, `INDIRIZZO` → `address`, `CAP` → `cap`, `LAT_CLEAN`/`LON_CLEAN` → `latitude`/`longitude`, `COORD_SWAPPED` → `coordSwapped`, `HAS_COORDS` → `hasCoordinates`, `IN_TRENTINO_BBOX` → `inTrentinoBbox`; added `sourceDataset="T3_ospedali"`. Contacts: `TELEFONO` → `phone`, `FAX` → `fax`, `E_MAIL` → `email`, `SITO_WEB` → `website`, `EMAIL_REDACTED` → `emailRedacted` | Unselected Phase 1 columns [TODO: list if any] |
| `p1_t4_farmacie.csv` + `p1_t4_parafarmacie.csv` | `t4_dispensaries.csv` | `COD_FARMACIA`/`COD_PARAFARMACIA` → `facilityId` (`D_F_`/`D_P_` prefix) & `sourceCode`, `*_OD` → `sourceRecordId`, `FARMACIA`/`PARAFARMACIA` → `name`, `TIPOLOGIA` → `dispensaryType` & `dispensaryTypeEn` (fixed `"PARAFARMACIA"`/`"Parapharmacy"` for parapharmacies), added `dispensaryCategory`, `IVA` → `vatId`, `DATA_INIZIO` → `startDate`, `COD_COMUNE_RESOLVED` → `istatCode`, `RAW_COD_COMUNE` → `rawIstatCode`, `RAW_COMUNE` → `rawMunicipalityName`, `ISTAT_REMAP_METHOD` → `istatRemapMethod`, `FRAZIONE` → `hamlet`, `INDIRIZZO` → `address`, `CAP` → `cap`, `LAT_CLEAN`/`LON_CLEAN` → `latitude`/`longitude`, `COORD_SWAPPED` → `coordSwapped`, `HAS_COORDS` → `hasCoordinates`, `IN_TRENTINO_BBOX` → `inTrentinoBbox`, `managementTypeCode=None`, `sourceDataset` | `--drop-missing-coords` optional filter |
| `p1_t5_sanstrut.csv` | `t5_care_structures.csv`, `t5_facility_care_services.csv`, `lookup_care_services.csv` (+ contacts) | Deduplicated by `facilityId` (`C_` + `COD_STRUTTURA`). `STRUTTURA` → `name`, `COD_ASL` → `aslCode`, `COD_REGIONE` → `regionCode`, `PARTITA_IVA` → `vatId`, `COD_COMUNE_RESOLVED` → `istatCode`, `RAW_*`/`ISTAT_REMAP_METHOD` retained, `INDIRIZZO` → `address`, `CAP` → `cap`, `COD_TIPO_ASSISTENZA` → `serviceCode`, `ASSISTENZA` → `serviceNameIt`/`serviceNameEn` (12 Italian→English mappings), `COD_TIPO_RAPPORTO` → `managementTypeCode` (`1`/`2`), `TIPO_STRUTTURA` → `careType` (`residential`, `semi-residential`, `outpatient-ambulatory`, `other-territorial`), `LAT_CLEAN`/`LON_CLEAN` → `latitude`/`longitude`, flags/aggregates: `careTypesAll`, `serviceCodesAll`, `serviceRowCount`, `isHospitalOverlapCandidate`, `coordSwapped`, `hasCoordinates`, `inTrentinoBbox`. Contacts extracted (`phone`, `fax`, `email`, `website`, `emailRedacted`). | `--drop-sanstrut-hospitals` optional filter |
| `p1_t5_riabilitazione.csv` | `t5_rehabilitation_structures.csv` (+ contacts) | `COD_RIA` → `facilityId` (`R_` prefix) & `sourceCode`, `COD_RIA_OD` → `sourceRecordId`, `STRUTTURA` → `name`, `COD_ASL` → `aslCode`, `COD_REGIONE` → `regionCode`, `COD_COMUNE_RESOLVED` → `istatCode`, `RAW_*`/`ISTAT_REMAP_METHOD` retained, `address`/`cap`/`managementTypeCode` = `None`, `LAT_CLEAN`/`LON_CLEAN` → `latitude`/`longitude`, `coordSwapped`/`hasCoordinates`/`inTrentinoBbox`. Contacts: `TELEFONO` → `phone` (`fax`/`email`/`website` = `None`, `emailRedacted=False`). | — |
| `p1_t5_residenziale.csv` + `p1_t5_semiresidenziale.csv` | `t5_capacity_statistics.csv` | `COD_STRUTTURA` → `facilityId` (`C_` prefix), `COD_STRUTTURA_OD` → `sourceRecordId`, `STRUTTURA` → `structureName`, added `careSetting` (`residential`/`semi-residential`), `COD_TIPO_ASSISTENZA` → `serviceCode`, `ANNO` → `referenceYear`, `NUM_POSTI` → `numBeds`, `NUM_UTENTI` → `numUsers`, `NUM_GG_ASSISTENZA` (res) / `NUM_GIORNATE` (semi) → `numAssistanceDays`, `NUM_AMMISSIONI` → `numAdmissions`, `NUM_DIMISSIONI` → `numDischarges`, added `isMultiServiceStructure` | `numAdmissions` & `numDischarges` set to `NA` for semi-residential rows |
| Derived lookups & unified tables | `lookup_management_types.csv`, `health_facilities_all.csv`, `contact_information.csv` | 4 management-type codes (`MGMT_DIRECT`, `MGMT_CLASSIFIED`, `MGMT_PRIVATE`, `MGMT_NON_DIRECT`); unified union of T3/T4/T5 facilities (asserted unique `facilityId`) with `facilityClass`; unified contacts filtered to rows with at least one non-null among `phone`, `fax`, `email`, `website` | Empty contact records dropped |

## 5. Cleaning results (`cleaned/territory/REPORT.txt` & `SUMMARY.json`)
- **Municipalities (`t1_municipalities.csv`/`.geojson`):** 166 rows.
- **Population statistics (`t2_population_statistics.csv`):** 166 rows.
- **Hospitals (`t3_hospitals.csv`):** 13 rows.
- **Dispensaries (`t4_dispensaries.csv`):** 214 rows.
- **Care structures (`t5_care_structures.csv`):** 224 rows (service bridge `t5_facility_care_services.csv`: 258 rows).
- **Rehabilitation structures (`t5_rehabilitation_structures.csv`):** 1 row.
- **Capacity statistics (`t5_capacity_statistics.csv`):** 124 rows.
- **Unified tables:** `health_facilities_all.csv` = 452 rows (13 + 214 + 224 + 1; `facilityId` uniqueness asserted); `contact_information.csv` = 238 rows.
- **Lookups:** `lookup_management_types.csv` (4 static rows defined in script); `lookup_care_services.csv` (12 Italian→English mappings defined in script).
- **Post-alignment CQ checks (`SUMMARY.json`):**
  - `cq11`: 109 / 166 municipalities covered by at least one health facility (57 empty).
  - `cq13`: 7.17% of resident population lives in empty municipalities.
  - `cq14`: 0.285 ordinary pharmacies per 1,000 residents.
  - `cq17`: 5,446 combined residential beds and semi-residential places.

## 6. Comparison with the course LTLO (`LTLO-KG.owl`)

`LTLO-KG.owl` contains 4,739 triples across 829 classes, 1 object property (`http://schema.org/geo`), and 16 data properties (OpenStreetMap-based POI ontology). Most classes use `http://www.semanticweb.org/lixiaoyue/ontologies/2023/2/untitled-ontology-26#` (with 22 matched classes and 1 data property under `http://www.co-ode.org/ontologies/ont.owl#`). Note that `KTLO-KG.owl` belongs to Phase 3 (Knowledge Definition) and is evaluated there.

Across the 38 Territory terms (keyword-filtered scan covering 625/829 classes, 1/1 OP, and 9/16 DPs):
- **Exact matches (3):** `Hospital` → `ltlo:hospital`, `has_name` → `ltlo:name`, `has_resident_population` → `ltlo:population`.
- **Broader/close matches (11):** `HealthFacility` → `ltlo:health`, `Dispensary` → `ltlo:health` (`ltlo:pharmacy` covers pharmacies only; `chemist` pending direct check), `CareStructure` → `ltlo:nursing_home` (under `ltlo:public`, complementing `:HealthFacility`), `RehabilitationStructure` → `ltlo:health`, `Municipality` → `ltlo:places`; DPs `has_identifier`/`has_vat_id`/`has_asl_code` → `ltlo:code`, `has_care_type`/`has_management_type`/`has_dispensary_type` → `ltlo:type` (subject to domain/range verification).
- **Partial format mismatch (2):** `has_latitude` / `has_longitude` are scalar coordinates, whereas `ltlo:st_astext` (`coordinates`) holds serialized geometry/WKT; excluded from `rdfs:subPropertyOf`.
- **No LTLO match (22):** 4 auxiliary etypes (`ContactInformation`, `CareService`, `CapacityStatistics`, `PopulationStatistics`), all 5 object properties, and 13 data properties (contact/address fields, area, year, and capacity metrics). Physical POI `ltlo:telephone` and road/fuel classes (`roads-service`, `traffic-service`) were rejected as false positives.
- **Unmatched-item verification pending:** verify `chemist` and `community_centre` (referenced as parents of `point_*`/`polygon_*` subclasses) plus the 7 remaining data properties omitted by the keyword filter.

## 7. Still to do in this phase
- [ ] Resolve and manually verify all 34 `UKC-TODO` entries (10 existing-concept targets + 24 custom parents) and re-confirm the 4 reused UKC IDs (`UKC-2`, `UKC-38423`, `UKC-45423`, `UKC-45429`) via UKC API/web UI.
- [ ] Compare Territory terms against `LTLO-KG.owl` / `KTLO-KG.owl`, populate `LTLO_PARENTS` in `build_language_territory.py`, rebuild `TT_Language.ttl`, and fill Section 6.
- [ ] Parse `TT_Language.ttl` with `rdflib` (confirm 121 triples or updated count), open in Protégé, verify hierarchies and annotations, and take screenshots for report Section 4.
- [ ] Align naming style across CSVs and OWL properties (`camelCase` in `align_territory.py` vs. `has_` + `snake_case` in `TT_Language.ttl` and `snake_case` in Transportation CSVs).
- [ ] Confirm no `TTKG26-20`..`TTKG26-31` ID collisions with `scripts/build_language_transportation.py` and agree on shared join keys (`istatCode` / `has_identifier`).
- [ ] Fix hardcoded `in_dir` override in `scripts/align_territory.py` (line 542 ignores `--in-dir` and `--base-dir`).
- [ ] Document Phase 1 baseline counts, dropped columns/rows, and whether `--drop-missing-coords` / `--drop-sanstrut-hospitals` should be enabled; decide which unmapped CSV columns become OWL properties vs. pipeline metadata.
- [ ] Complete LLM remarks, Appendix A questionnaire, and report Section 4.
