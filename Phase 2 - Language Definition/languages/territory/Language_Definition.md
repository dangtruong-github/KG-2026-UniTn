# Phase 2 — Language Definition (Territory part)

Material for report Section 4 (Data Layer generated `2026-12-24T06:55:12+00:00` UTC; Language Layer rebuilt `2026-12-30` with live UKC API alignment, Open English WordNet `oewn:2025+` alignment, and `LTLO-KG.owl` parent links; LTLO audit verified with `scripts/verify_ltlo.py` on `2027-01-02`). Mirrors the structure of `languages/transportation/Language_Definition.md`.

## 1. Choices
| Topic | Choice | Decided by |
|---|---|---|
| Language teleontology | Dual lexical alignment to the live **UKC** (English lexicon, `ukc.datascientia.eu`, fetched `2026-12-30T14:41:42.623590+00:00`) and **Open English WordNet** (`oewn:2025+`, `en-word.net`), anchored to course `LTLO-KG.owl` stub classes/data properties (`LTLO_PARENTS`, `LTLO_DP_PARENTS`, `LTLO_SUBCLASS_OF`). Full `LTLO-KG.owl` is **not** imported via `owl:imports` (see Section 6). | [TODO: confirm Team / LLM] |
| Etype names | PascalCase: `Municipality`, `HealthFacility`, `Hospital`, `Dispensary`, `CareStructure`, `RehabilitationStructure`, `ContactInformation`, `CareService`, `CapacityStatistics`, `PopulationStatistics`. | [TODO: confirm Team] |
| Property names | `has_` + `snake_case` in OWL/table (`has_municipality`, `has_postal_code`, `has_num_beds`); cleaned CSV columns currently remain `camelCase` (`istatCode`, `cap`, `numBeds`) — see harmonization item in Section 7. | [TODO: confirm D-xx] |
| Object property concept | Each OP has its own unique `TTKG26-nn` ID (`TTKG26-32`–`TTKG26-36`) to prevent duplicate `ConceptID`s, while sharing the UKC and OEWN parent concept of its range noun (e.g., `has_municipality` → `TTKG26-32`, parent `UKC-45537` / `oewn-08643858-n`, matching `Municipality` `TTKG26-02`). | [TODO: confirm Team / LLM] |
| Identifiers | One shared `has_identifier` (`UKC-38423`, `oewn-07285306-n`, `rdfs:subPropertyOf ltlo:code` — retained with OSM feature-class caveat, see Section 6) for `facilityId` and `istatCode` (reused from Transportation). Source-specific IDs remain in CSVs (`sourceCode`, `sourceRecordId`, `contactId`). | [TODO: confirm D-xx] |
| Facility hierarchy | `Hospital`, `Dispensary`, `CareStructure`, and `RehabilitationStructure` are modeled as `rdfs:subClassOf :HealthFacility`; pharmacies and parapharmacies are merged under `Dispensary` (`dispensaryCategory`), and residential/semi-residential/outpatient structures under `CareStructure` (`careType`). `Dispensary` and `RehabilitationStructure` inherit `ltlo:health` via `:HealthFacility`; `Hospital` links directly to `ltlo:hospital` (`rdfs:subClassOf ltlo:health`); `CareStructure` links directly to `ltlo:nursing_home` (under `ltlo:public`, non-disjoint from `ltlo:health` — kept with caveat, see Section 6). | [TODO: confirm D-xx] |
| Reified auxiliary etypes | `ContactInformation`, `CareService`, `CapacityStatistics`, and `PopulationStatistics` are modeled as separate etypes linked via object properties (`has_contact_information`, `has_care_service`, `has_capacity_statistics`, `has_population_statistics`). | [TODO: confirm vs. Phase 1 ER] |
| Custom concept IDs | `TTKG26-nn` reusing the 7 IDs reserved by Transportation (`02, 07, 08, 09, 10, 15, 18`), plus 12 IDs for auxiliary etypes and custom data properties (`TTKG26-20`–`TTKG26-31`), plus 5 IDs for object properties (`TTKG26-32`–`TTKG26-36`), giving **24 distinct custom IDs across 24 custom terms** (no collisions within Territory; 12 gaps in `01–36`: `01, 03–06, 11–14, 16–17, 19`). | [TODO: confirm Team / LLM] |
| UKC ID scheme | `UKC-<n>` stores the UKC `conceptId` (not synset `id`), verified via the 4 reused Transportation IDs (`name`: `conceptId=2` / synset `33506`; `identifier`: `38423` / `38414`; `latitude`: `45423` / `45415`; `longitude`: `45429` / `45421`). 26/27 unique `UKC_MAP` entries use core WordNet (`provenance_id=1`); `medical facility` (`UKC-110428`, synset `337028`) uses `provenance_id=25`. | Verified (`ukc_candidates.json`) |
| IRI & annotations | Domain namespace `http://knowdive.disi.unitn.it/etype#<Term>`; `ltlo:` namespace `http://www.semanticweb.org/lixiaoyue/ontologies/2023/2/untitled-ontology-26#` (declared locally as a prefix; `LTLO-KG.owl` defines it as the default `#` namespace without an `ltlo:` prefix). `rdfs:comment` = gloss + `(<UKC-id> [<ukc lemma>]; OEWN <oewn-id> [<oewn lemma>][; LTLO parent <ltlo>])`, or `(<TTKG26-nn>; UKC parent <UKC-id> [...]; OEWN parent <oewn-id> [...][; LTLO parent <ltlo>])` for custom terms. | Lecture L17 |

## 2. Outputs
| File | Content |
|---|---|
| `languages/territory/Language_Resource_Table.csv` | 38 rows × 13 columns: `Term`, `Kind (etype / object property / data property)`, `Phase 1 name`, `Gloss`, `Parent concept in LTLO / UKC`, `ConceptID`, `Source link`, `OEWN SynsetID`, `OEWN ILI`, `OEWN Source link`, `Custom (new) term?`, `Dataset columns`, `Verified by` (0 `UKC-TODO`, 0 `OEWN-TODO`, 0 duplicate `ConceptID`s). *(Verify on disk: an earlier 10-column copy without the 3 OEWN columns also circulated during audit.)* |
| `languages/territory/TT_Language.ttl` | OWL (Turtle), `11,904` bytes, `209` lines, **158 triples** by structural Turtle parsing (confirm with `rdflib`/Protégé): 1 `owl:Ontology` + 38 domain terms (`10` `owl:Class`, `5` `owl:ObjectProperty`, `23` `owl:DatatypeProperty`) + 8 `ltlo:` stubs (`4` `owl:Class`, `4` `owl:DatatypeProperty`). Breakdown: `47` `rdf:type`, `47` `rdfs:label`, `47` `rdfs:comment`, `9` `rdfs:subClassOf` (`4` domain→`:HealthFacility`, `4` domain→`ltlo:`, `1` `ltlo:hospital`→`ltlo:health`), `8` `rdfs:subPropertyOf` (domain→`ltlo:`). |
| `scripts/build_language_territory.py` | Single source of truth (`UKC_MAP`, `OEWN_MAP`, `LTLO_PARENTS`, `LTLO_DP_PARENTS`, `LTLO_SUBCLASS_OF`, `SUBCLASS_OF`, `TERMS`) generating `Language_Resource_Table.csv` and `TT_Language.ttl`, with assertions for zero TODOs, zero duplicate `ConceptID`s, and `UKC_MAP`/`OEWN_MAP` key parity. |
| `scripts/query_ukc_territory.py` & `languages/territory/ukc_candidates.json` | Live UKC API resolver (stdlib only; confirm filename vs. earlier `resolve_ukc.py` reference) and fetched snapshot (`2026-12-30T14:41:42.623590+00:00`, `36/36` HTTP `200` queries across 27 exact lemmas + 9 alternates). |
| `scripts/resolve_oewn.py` & `languages/territory/oewn_candidates.json` | Local `wn` resolver and candidate snapshot (`oewn:2025+`, 33 queried keys). |
| `scripts/verify_ltlo.py` | Read-only verifier auditing `LTLO-KG.owl` (`4,739` triples) for term presence (`chemist`, `community_centre`), property domains/ranges (`code`, `type`), LTLO `DatatypeProperty` keyword-filter omissions, and exact vs. local-name references across `languages/*/TT_Language.ttl`. |
| `scripts/include_ltlo_territory.py` | Exploratory keyword-filter scan over `LTLO-KG.owl` (note: line 6 currently points to `KTLO-KG.owl` instead of `LTLO-KG.owl` — see Section 7). |
| `cleaned/territory/*.csv` & `t1_municipalities.geojson` | 11 CSV files + 1 GeoJSON (entity tables, unified `health_facilities_all.csv` and `contact_information.csv`, bridge `t5_facility_care_services.csv`, and 2 lookup tables: `lookup_care_services.csv`, `lookup_management_types.csv`). |
| `cleaned/territory/REPORT.txt` | Counts printed by `align_territory.py`. |
| `cleaned/territory/SUMMARY.json` | Timestamped row counts and post-alignment CQ checks (`cq11`, `cq13`, `cq14`, `cq17`). |
| `scripts/align_territory.py` | Generates `cleaned/territory/` from Phase 1 Territory cleaned files (note: currently uses a hardcoded `in_dir` path — see Section 7). |

## 3. Qualitative evaluation (lecture table: initially / finally / aligned)
| Kind | Initially (Phase 1) | Finally | Existing UKC target (reused / newly resolved) | New concepts (`TTKG26`) |
|---|---|---|---|---|
| Etypes | [TODO] | 10 | 1 (0 / 1: `Hospital`) | 9 |
| Object properties | [TODO] | 5 | 0 (0 / 0) | 5 |
| Data properties | [TODO] | 23 | 13 (4 / 9) | 10 |
| **Total** | **[TODO]** | **38** | **14 (4 / 10)** | **24** |

- **Alignment status:** **38 / 38** terms aligned to both live UKC (`2026-12-30`) and OEWN (`oewn:2025+`); **0 pending UKC**, **0 pending OEWN**, **0 duplicate `ConceptID`s**.
- **Reused Transportation UKC IDs (4/38, confirmed live `2026-12-30`):** `has_identifier` (`UKC-38423`, synset `38414`), `has_name` (`UKC-2`, synset `33506`), `has_latitude` (`UKC-45423`, synset `45415`), `has_longitude` (`UKC-45429`, synset `45421`). `UKC-38423` is also reused as parent of `has_vat_id` (`TTKG26-15`) and `has_asl_code` (`TTKG26-25`).
- **Newly resolved existing-concept UKC IDs (10/38, live `2026-12-30`, all `provenance_id=1`):** `Hospital` (`UKC-18969`), `has_address` (`UKC-35724`), `has_postal_code` (`UKC-33635`), `has_phone` (`UKC-34007`, via `phone number`), `has_fax` (`UKC-17623`), `has_email` (`UKC-33270`), `has_website` (`UKC-33650`), `has_area_km2` (`UKC-27784`), `has_resident_population` (`UKC-65570`), `has_reference_year` (`UKC-73248`).
- **Distinct custom IDs (24):** `TTKG26-02`, `07`, `08`, `09`, `10`, `15`, `18`, `20`–`31`, and `32`–`36` (separate IDs for the 5 object properties).
- **Lexical-resource coverage (27 unique lemmas):**
  - `UKC_MAP`: 27 lemmas → 27 distinct UKC `conceptId`s (`26` WordNet `provenance_id=1`; `1` `provenance_id=25`: `medical facility` → `UKC-110428`, synset `337028`).
  - `OEWN_MAP`: 27 lemmas → 26 distinct OEWN synsets (`oewn-03745009-n` `health facility` is shared by `medical facility` and `care facility`; `oewn-83993005-n` for `email` is OEWN-native with no legacy ILI).
- **Alternate-query / nearest-sense notes:**
  - `CareStructure` (`care facility`, `TTKG26-09`): `0` UKC hits for `care facility` → resolved via `nursing home` (`UKC-18896`, synset `18879`); OEWN resolved via `health facility` (`oewn-03745009-n`, `i56117`).
  - `HealthFacility` (`medical facility`, `TTKG26-07`): literal UKC hit `UKC-110428` (`Medical facility`, synset `337028`, `provenance_id=25`); OEWN resolved via `health facility` (`oewn-03745009-n`, `i56117`).
  - `has_phone` (`telephone`): resolved via `phone number` in both UKC (`UKC-34007`, synset `33997`) and OEWN (`oewn-06437781-n`, `i70266`).
  - `has_email` (`email`): `0` UKC hits for `email address` → nearest WordNet sense `UKC-33270` (electronic mail system); OEWN uses native `oewn-83993005-n` (`email address`).
  - `has_fax` (`fax`): `0` UKC hits for `fax number` → nearest WordNet sense `UKC-17623` (facsimile machine); OEWN uses `oewn-03321050-n` (`i53562`).
  - `has_website` (`website`): aligned to `UKC-33650` (synset `33640`, matching OEWN `oewn-06370600-n`, `i69898`) rather than `url` (`UKC-33647`).
- **Consolidations recorded in `Language_Resource_Table.csv`:** `facilityId` and `istatCode` map to the single shared property `has_identifier`. [TODO: confirm any additional Phase 1 merges/drops, e.g., from Phase 1 ER diagram.]

Phase 1 object property names renamed:
| Phase 1 | Phase 2 | `ConceptID` |
|---|---|---|
| `locatedIn` | `has_municipality` | `TTKG26-32` |
| `hasContact` | `has_contact_information` | `TTKG26-33` |
| `hasService` | `has_care_service` | `TTKG26-34` |
| `hasCapacity` | `has_capacity_statistics` | `TTKG26-35` |
| `hasPopulation` | `has_population_statistics` | `TTKG26-36` |

### Complete 38-term dual alignment summary
*(Semantic caveats for `ltlo:code`, `ltlo:type`, and `ltlo:nursing_home` are documented in Section 6.)*

| Term | Kind | Phase 1 name | `ConceptID` | Custom | LTLO / UKC parent | OEWN synset (`ILI`) |
|---|---|---|---|---|---|---|
| `Municipality` | etype | `Municipality` | `TTKG26-02` | yes | `ltlo:places`; `UKC-45537` | `oewn-08643858-n` (`i82317`) |
| `HealthFacility` | etype | `Health Facility` | `TTKG26-07` | yes | `ltlo:health`; `UKC-110428` (`prov=25`) | `oewn-03745009-n` (`i56117`) |
| `Hospital` | etype | `Hospital` | `UKC-18969` | no | `ltlo:hospital`; `UKC-18969` | `oewn-03545775-n` (`i54936`) |
| `Dispensary` | etype | `Dispensary` | `TTKG26-08` | yes | `ltlo:health` (via `HealthFacility`); `UKC-17277` | `oewn-03254045-n` (`i53208`) |
| `CareStructure` | etype | `Care Structure` | `TTKG26-09` | yes | `ltlo:nursing_home`*; `UKC-18896` (via `nursing home`) | `oewn-03745009-n` (`i56117`) |
| `RehabilitationStructure` | etype | `Rehabilitation Structure` | `TTKG26-10` | yes | `ltlo:health` (via `HealthFacility`); `UKC-3542` | `oewn-00701513-n` (`i39118`) |
| `ContactInformation` | etype | `Contact Information` | `TTKG26-20` | yes | `UKC-33176` | `oewn-06271913-n` (`i69410`) |
| `CareService` | etype | `Care Service` | `TTKG26-21` | yes | `UKC-6123` | `oewn-01212066-n` (`i41723`) |
| `CapacityStatistics` | etype | `Capacity Statistics` | `TTKG26-22` | yes | `UKC-32199` | `oewn-06030848-n` (`i68423`) |
| `PopulationStatistics` | etype | `Population Statistics` | `TTKG26-23` | yes | `UKC-65570` | `oewn-13802016-n` (`i109324`) |
| `has_municipality` | OP | `locatedIn` | `TTKG26-32` | yes | `UKC-45537` | `oewn-08643858-n` (`i82317`) |
| `has_contact_information` | OP | `hasContact` | `TTKG26-33` | yes | `UKC-33176` | `oewn-06271913-n` (`i69410`) |
| `has_care_service` | OP | `hasService` | `TTKG26-34` | yes | `UKC-6123` | `oewn-01212066-n` (`i41723`) |
| `has_capacity_statistics` | OP | `hasCapacity` | `TTKG26-35` | yes | `UKC-32199` | `oewn-06030848-n` (`i68423`) |
| `has_population_statistics` | OP | `hasPopulation` | `TTKG26-36` | yes | `UKC-65570` | `oewn-13802016-n` (`i109324`) |
| `has_identifier` | DP | `facilityId / istatCode` | `UKC-38423` | no | `ltlo:code`*; `UKC-38423` (reused) | `oewn-07285306-n` (`i74891`) |
| `has_name` | DP | `name` | `UKC-2` | no | `ltlo:name`; `UKC-2` (reused) | `oewn-06344646-n` (`i69761`) |
| `has_latitude` | DP | `latitude` | `UKC-45423` | no | `UKC-45423` (reused) | `oewn-08613087-n` (`i82148`) |
| `has_longitude` | DP | `longitude` | `UKC-45429` | no | `UKC-45429` (reused) | `oewn-08614224-n` (`i82155`) |
| `has_address` | DP | `address` | `UKC-35724` | no | `UKC-35724` | `oewn-06800007-n` (`i72154`) |
| `has_postal_code` | DP | `cap` | `UKC-33635` | no | `UKC-33635` | `oewn-06367112-n` (`i69881`) |
| `has_phone` | DP | `phone` | `UKC-34007` | no | `UKC-34007` (via `phone number`) | `oewn-06437781-n` (`i70266`) |
| `has_fax` | DP | `fax` | `UKC-17623` | no | `UKC-17623` | `oewn-03321050-n` (`i53562`) |
| `has_email` | DP | `email` | `UKC-33270` | no | `UKC-33270` | `oewn-83993005-n` (OEWN-native) |
| `has_website` | DP | `website` | `UKC-33650` | no | `UKC-33650` | `oewn-06370600-n` (`i69898`) |
| `has_vat_id` | DP | `vatId` | `TTKG26-15` | yes | `ltlo:code`*; `UKC-38423` (reused parent) | `oewn-07285306-n` (`i74891`) |
| `has_care_type` | DP | `careType` | `TTKG26-18` | yes | `ltlo:type`*; `UKC-31362` | `oewn-05848697-n` (`i67565`) |
| `has_management_type` | DP | `managementTypeCode` | `TTKG26-24` | yes | `ltlo:type`*; `UKC-5743` | `oewn-01135602-n` (`i41343`) |
| `has_asl_code` | DP | `aslCode` | `TTKG26-25` | yes | `ltlo:code`*; `UKC-38423` (reused parent) | `oewn-07285306-n` (`i74891`) |
| `has_dispensary_type` | DP | `dispensaryType` | `TTKG26-26` | yes | `ltlo:type`*; `UKC-31362` | `oewn-05848697-n` (`i67565`) |
| `has_area_km2` | DP | `areaKm2` | `UKC-27784` | no | `UKC-27784` | `oewn-05135784-n` (`i63937`) |
| `has_resident_population` | DP | `residentPopulation` | `UKC-65570` | no | `ltlo:population`; `UKC-65570` | `oewn-13802016-n` (`i109324`) |
| `has_num_beds` | DP | `numBeds` | `TTKG26-27` | yes | `UKC-65568` | `oewn-13801586-n` (`i109322`) |
| `has_num_users` | DP | `numUsers` | `TTKG26-28` | yes | `UKC-64394` | `oewn-13612964-n` (`i108120`) |
| `has_num_assistance_days` | DP | `numAssistanceDays` | `TTKG26-29` | yes | `UKC-72859` | `oewn-15158573-n` (`i116723`) |
| `has_num_admissions` | DP | `numAdmissions` | `TTKG26-30` | yes | `UKC-64394` | `oewn-13612964-n` (`i108120`) |
| `has_num_discharges` | DP | `numDischarges` | `TTKG26-31` | yes | `UKC-64394` | `oewn-13612964-n` (`i108120`) |
| `has_reference_year` | DP | `referenceYear` | `UKC-73248` | no | `UKC-73248` | `oewn-15228587-n` (`i117116`) |

*\*Kept as broad lexical/structural anchor with explicit semantic caveats (see Section 6).*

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

Full XML inspection and verification with `scripts/verify_ltlo.py` confirmed that `LTLO-KG.owl` contains **4,739 triples** across **829 `owl:Class`** definitions (`789` under `http://www.semanticweb.org/lixiaoyue/ontologies/2023/2/untitled-ontology-26#` and `40` under `http://www.co-ode.org/ontologies/ont.owl#`), **1 `owl:ObjectProperty`** (`http://schema.org/geo`), **16 `owl:DatatypeProperty`** definitions (`15` default-namespace plus `co-ode:GO_6000006`), **0 `owl:AnnotationProperty`**, **0 OWL class restrictions / complex `rdfs:subClassOf` expressions**, **20 `owl:AllDisjointClasses` blocks**, **1 `owl:disjointWith` axiom** (`point_city` vs. `polygon_city`), and **1 standalone `rdf:Description`** (`owl:topDataProperty rdfs:range xsd:string`). No `ltlo:` prefix is declared inside `LTLO-KG.owl` (so `verify_ltlo.py` reports `Detected LTLO namespace: NOT FOUND` and falls back to local names). `KTLO-KG.owl` belongs to Phase 3 (Knowledge Definition) and is evaluated there.

The selected `LTLO-KG.owl` stub classes (`ltlo:places`, `ltlo:health`, `ltlo:hospital`, `ltlo:nursing_home`) and data properties (`ltlo:name`, `ltlo:population`, `ltlo:type`) are populated in `build_language_territory.py` and emitted in `TT_Language.ttl` (`4` direct `rdfs:subClassOf`, `1` `ltlo:hospital` → `ltlo:health` stub axiom, and `5` direct `rdfs:subPropertyOf`; `ltlo:code` is omitted under the confirmed team `drop-all` decision). **Keep lightweight `ltlo:` stubs rather than using `owl:imports` on the full `LTLO-KG.owl`**, because its global `owl:topDataProperty rdfs:range xsd:string` axiom can clash with numeric data properties (coordinates, counts, years) under OWL reasoners.

### Scan coverage and match summary
Running the unanchored regex in `scripts/include_ltlo_territory.py` over `local_name + labels + comments` matched **625 / 829 classes** (including `22 / 40` `co-ode:` classes; `204` omitted), **1 / 1 object property**, and **9 / 16 data properties** (`7` omitted). The high class hit count is driven by missing word boundaries: `place` matches `526` classes (comments beginning with *"A place..."*) and `poi` matches `262` classes (`228` from the `point_` prefix alone).

Across the 38 Territory terms:
- **Exact matches (3):** `Hospital` → `ltlo:hospital` (under `ltlo:health`; comment cites `https://schema.org/Hospital`), `has_name` → `ltlo:name`, `has_resident_population` → `ltlo:population`.
- **Broader / anchor matches (8):** `HealthFacility` → `ltlo:health`, `Dispensary` → `ltlo:health` (inherited via `:HealthFacility`; `ltlo:pharmacy` under `ltlo:health` covers pharmacies only, with no parapharmacy/dispensary class), `CareStructure` → `ltlo:nursing_home` (caveat below), `RehabilitationStructure` → `ltlo:health` (inherited via `:HealthFacility`), `Municipality` → `ltlo:places` (labeled `"place"`; subclasses are `city`, `town`, `village`, `suburb`, `hamlet`, `county`, `region`, `national_capital`, `locality` — no `municipality`, `comune`, or `admin` class); DPs `has_care_type`/`has_management_type`/`has_dispensary_type` → `ltlo:type` (caveat below).
- **Excluded semantic non-match — `ltlo:code` (3):** `has_identifier`, `has_vat_id`, and `has_asl_code` are excluded from `rdfs:subPropertyOf ltlo:code` under the confirmed `drop-all` policy (decision below).
- **Partial format mismatch (2):** `has_latitude` / `has_longitude` are scalar coordinates, whereas `ltlo:st_astext` (`coordinates`) and `co-ode:GO_6000006` (`shapeCoordinates`) hold serialized geometry/geoshape coordinates; excluded from `rdfs:subPropertyOf`.
- **No LTLO match (22):** 4 auxiliary etypes (`ContactInformation`, `CareService`, `CapacityStatistics`, `PopulationStatistics`), all 5 object properties, and 13 data properties (contact/address fields, area, year, and capacity metrics).
- **Totals in `TT_Language.ttl`:** `11` linked terms (`4` direct etypes + `2` inherited etypes + `5` direct DPs) and `27` unlinked terms (`4` etypes + `5` OPs + `18` DPs).

### Decisions and semantic caveats (`code` dropped; `type`, `nursing_home` retained)
`ltlo:code` is **dropped** (`drop-all`), while `ltlo:type` and `ltlo:nursing_home` are **retained** as broad structural anchors without OWL consistency errors (`LTLO-KG.owl` contains zero `owl:AllDisjointProperties`, `owl:FunctionalProperty`, `owl:propertyDisjointWith`, `owl:equivalentProperty`, or `owl:propertyChainAxiom` axioms), subject to the following documented decisions and caveats:
- **`ltlo:code` (`has_identifier`, `has_vat_id`, `has_asl_code`) — dropped (`drop-all`, confirmed):** Declares no explicit `rdfs:domain` or `rdfs:range`; inherits `rdfs:range xsd:string` from `owl:topDataProperty`. Its `rdfs:comment` defines it as *"4 digit code (between 1000 and 9999) defining the feature class. The first one or two digits define the layer, the last two or three digits the class inside a layer."* Thus, it represents an **OSM feature-class code** rather than a generic entity identifier (`facilityId`, `istatCode`, `vatId`, `aslCode`). All three `rdfs:subPropertyOf ltlo:code` mappings and the `ltlo:code` stub are removed to align with Transportation's exclusion and `languages/merged/TT_Language.ttl` (keeping the shared `has_identifier` IRI unlinked across both modules).
- **`ltlo:type` (`has_care_type`, `has_management_type`, `has_dispensary_type`) — retained with caveat:** Declares no explicit `rdfs:domain` or `rdfs:range`; inherits `rdfs:range xsd:string` from `owl:topDataProperty`. Its `rdfs:comment` reads *"The type of building, if specified in OSM; otherwise empty."* It specifically encodes OSM building type rather than healthcare/management categories and must remain typed as `xsd:string`.
- **`ltlo:nursing_home` (`CareStructure`) — retained with caveat:** Defined as `rdfs:subClassOf ltlo:public` (**not** `ltlo:health`) with comment *"A home for disabled or elderly persons who need permanent care."* Both `owl:AllDisjointClasses` blocks containing `nursing_home` (`27` and `55` members) list only `public` subclasses and have **zero overlap** with `health` or its subclasses (`hospital`, `clinic`, `pharmacy`, `doctors`, `dentist`, `veterinary`), so inheriting both `ltlo:health` (via `:HealthFacility`) and `ltlo:nursing_home` is OWL-consistent. Note that `ltlo:clinic` (under `ltlo:health`, *"A medical centre that does not admit inpatients."*) is also present and aligns more closely to the outpatient/ambulatory rows inside `CareStructure`.

### Verified non-matches and false positives
- **`ltlo:chemist`** (`15` OWL triples, incl. `point_chemist`/`polygon_chemist` and disjointness): `rdfs:subClassOf ltlo:shopping` (*"A shop selling articles of personal hygiene, cosmetics, and household cleaning products."*). **Non-match** for `Dispensary` / parapharmacies; `Dispensary` rightly inherits `ltlo:health` via `:HealthFacility` (noting `ltlo:pharmacy` covers the pharmacy subset).
- **`ltlo:community_centre`** (`16` OWL triples, incl. `point_community_centre`/`polygon_community_centre` and appearing twice in `owl:AllDisjointClasses`): `rdfs:subClassOf ltlo:public` (*"A public facility which is mostly used by local associations for events and festivities."*). **False positive / non-match** for `CareStructure` and `HealthFacility`.
- **Other excluded classes:** `ltlo:veterinary` (under `ltlo:health`, animal doctor), `ltlo:optician` (`shopping`), `ltlo:telephone` (`public`, telephone booth), `ltlo:town_hall` (`public`), `ltlo:national_park` (`landuse`), and road/fuel service classes (`roads-service`, `traffic-service`).

### Complete audit of all 16 `LTLO-KG.owl` data properties
All 15 default-namespace data properties declare `rdfs:subPropertyOf owl:topDataProperty` with no direct domain/range (inheriting `xsd:string`); `co-ode:GO_6000006` declares no `rdfs:subPropertyOf`, domain, or range.

| Property | Label | Filter status (`include_ltlo_territory.py`) | Trigger keyword(s) | Scope / relevance |
|---|---|---|---|---|
| `co-ode:GO_6000006` | `shapeCoordinates` | Matched | `coord` | Coordinates of a geoshape (not scalar lat/lon) |
| `ltlo:code` | `code` | Matched | `code` | 4-digit OSM feature-class code (1000–9999); **excluded / dropped (`drop-all`)** |
| `ltlo:fclass` | `fclass` | Matched | `code`, `name` | Readable class name redundant with `code` |
| `ltlo:layer` | `layer` | Matched (FP) | `lat` (`Relative`) | Relative road layering (`-5` to `5`) |
| `ltlo:name` | `name` | Matched | `name`, `place` | Feature / street / place name (mapped: `has_name`) |
| `ltlo:osm_id` | `osm_id` | Matched (FP) | `lat`, `lon`, `type` | Non-unique OSM database ID (`node_id`/`way_id`/`relation_id`) |
| `ltlo:population` | `population` | Matched | `place`, `population` | People living in this place (mapped: `has_resident_population`) |
| `ltlo:st_astext` | `coordinates` | Matched | `coord` | Serialized geometry / coordinates (excluded: format mismatch) |
| `ltlo:type` | `type` | Matched | `building`, `type` | OSM building type, if specified; kept with caveat |
| `ltlo:bridge` | `bridge` | **Omitted** | — | Road on a bridge (`"T"` / `"F"`) |
| `ltlo:gid` | `gid` | **Omitted** | — | Feature ID unique within a layer (internal, not domain ID) |
| `ltlo:maxspeed` | `maxspeed` | **Omitted** | — | Max allowed speed in km/h |
| `ltlo:oneway` | `oneway` | **Omitted** | — | Oneway road flag (`"F"`, `"T"`, `"B"`) |
| `ltlo:ref` | `ref` | **Omitted** | — | Road reference number (`'A 5'`, `'L 605'`, ...) |
| `ltlo:tunnel` | `tunnel` | **Omitted** | — | Road in a tunnel (`"T"` / `"F"`) |
| `ltlo:width` | `width` | **Omitted** | — | Width of the waterway in metres |

*(If matched on local name alone, only `code`, `name`, `population`, and `type` hit.)*

### Cross-module `verify_ltlo.py` TTL reference check
- `languages/territory/TT_Language.ttl` *(re-run `verify_ltlo.py` after rebuilding `build_language_territory.py`)*: `code` → **`0`** `exact_uri_triples` (previously `6`); `type` → `exact_uri_triples: 6` (expected `same_local_name_triples: 51`, down from `52` once `ltlo:code`'s `rdf:type` triple is removed).
- `languages/transportation/TT_Language.ttl`: `code` → absent (`0` triples); `type` → `exact_uri_triples: 0` (`same_local_name_triples: 35`, from `rdf:type`). Transportation links to neither property directly.
- `languages/merged/TT_Language.ttl`: `code` → **`0`** `exact_uri_triples`; `type` → `exact_uri_triples: 6` (`same_local_name_triples: 80`, from `75` `rdf:type` + `6` `ltlo:type` − `1` overlap).

## 7. Status and remaining Phase 2 items
- [x] Resolve all 34 previously pending UKC entries (10 existing-concept targets + 24 custom parents) and re-confirm the 4 reused Transportation IDs (`UKC-2`, `UKC-38423`, `UKC-45423`, `UKC-45429`) against live UKC API (`ukc_candidates.json`, `2026-12-30`).
- [x] Add dual Open English WordNet (`oewn:2025+`, `en-word.net`) alignment for all 38 terms (`resolve_oewn.py` / `oewn_candidates.json`).
- [x] Populate `LTLO_PARENTS`, `LTLO_DP_PARENTS`, and `LTLO_SUBCLASS_OF` in `scripts/build_language_territory.py`, rebuild `Language_Resource_Table.csv` and `TT_Language.ttl` (`158` triples, structural parse OK).
- [x] Separate the 5 object property IDs (`TTKG26-32`–`TTKG26-36`) so all 24 custom terms carry unique `ConceptID`s.
- [x] Spot-check edge-case lexical alignments in browser/UI: `UKC-110428` (`HealthFacility`, `provenance_id=25`), `oewn-83993005-n` (`has_email`, OEWN-native with no legacy ILI), and nearest-sense choices for `has_email` (`UKC-33270`), `has_fax` (`UKC-17623`), `CareStructure` (`UKC-18896`), and `has_website` (`UKC-33650`).
- [x] Verify `LTLO-KG.owl` (`4,739` triples) via `scripts/verify_ltlo.py`: confirmed `chemist` (`shopping`, 15 triples), `community_centre` (`public`, 16 triples), `ltlo:code`/`ltlo:type` (no domain; `xsd:string` via `owl:topDataProperty`), `ltlo:nursing_home` (`public`, non-disjoint from `health`), all 16 data properties (7 omitted, 0 CSV hints), and 0 exact Transportation links to `code`/`type`; documented decision to keep `code`/`type`/`nursing_home` with caveats in Section 6.
- [ ] **Merge Territory + Transportation** into `languages/merged/` via a new `scripts/merge_languages.py` (keep module folders intact):
  - Combine into one `owl:Ontology` header using `ltlo:` stubs (do **not** `owl:imports` `LTLO-KG.owl`).
  - Confirm zero `TTKG26-*` ID collisions (verify Transportation cleanly accounts for Territory's 12 gaps in `01–36`: `01, 03–06, 11–14, 16–17, 19`).
  - Audit shared properties (`has_identifier`, `has_name`, `has_latitude`, `has_longitude`) for matching IRIs, `rdfs:range` datatypes, and `rdfs:domain` intersections (use `owl:unionOf` instead of two separate `rdfs:domain` triples); record that `has_identifier` inherits `ltlo:code` across both modules if kept.
  - Check `cleaned/transportation/stop.csv` headers to decide whether `Stop → has_municipality → Municipality` is wired now or deferred to spatial join against `t1_municipalities.geojson`.
  - Generate `languages/merged/Language_Definition.md`, `Language_Resource_Table.csv`, and `TT_Language.ttl`, then re-run `scripts/verify_ltlo.py` (automatically picks up `languages/*/TT_Language.ttl`).
- [ ] Parse `TT_Language.ttl` (and merged `TT_Language.ttl`) with `rdflib` (confirm 158 triples for Territory), inspect hierarchies/annotations in Protégé (HermiT/Pellet reasoner check), and verify/attach screenshots for report Section 4.
- [ ] Reconcile minor repo discrepancies: fix hardcoded `KTLO-KG.owl` → `LTLO-KG.owl` on line 6 of `scripts/include_ltlo_territory.py`; confirm `scripts/query_ukc_territory.py` vs. `resolve_ukc.py` naming; confirm `languages/territory/Language_Resource_Table.csv` on disk has the full 13 columns (with OEWN fields) rather than the 10-column copy.
- [ ] Fill remaining `[TODO]` placeholders in Sections 1, 3, and 4 (Team/LLM attribution, decision IDs `D-xx`, Phase 1 baseline counts, any extra Phase 1 merges/drops, unselected `p1_t3_ospedali.csv` columns).
- [ ] Align naming style across CSVs and OWL properties (`camelCase` in `align_territory.py` vs. `has_` + `snake_case` in `TT_Language.ttl` and `snake_case` in Transportation CSVs).
- [ ] Fix hardcoded `in_dir` override in `scripts/align_territory.py` (line 542 ignores `--in-dir` and `--base-dir`).
- [ ] Document whether `--drop-missing-coords` / `--drop-sanstrut-hospitals` should be enabled, and decide which unmapped CSV columns become OWL properties vs. pipeline metadata.
- [ ] Complete LLM remarks, Appendix A questionnaire, and report Section 4.