# Sources Catalogue — Territory KG

Phase 1B (Information Gathering) catalogue for the **Territory** part of *Territory and Transportation* (D-21).

- **Raw download timestamp (UTC):** `2026-12-23T05:30:12Z` (`raw/download_manifest.json`, 21 files: 12 active/reference/docs, 2 optional, 7 excluded files spanning 6 datasets)
- **Cleaned snapshot timestamp (UTC):** `2026-12-23T06:39:14Z` (`cleaned/cleaning_report.txt`, `cleaned/cleaning_summary.json`)
- **Publisher note (APSS → Asuit):** On `dati.trentino.it`, the APSS open-data packages are listed under *Azienda sanitaria universitaria integrata del Trentino - Asuit*. CKAN `metadata_modified` dates (`2026-03-31` / `2026-12-17`) reflect catalogue metadata updates; actual file currency is tracked by HTTP `Last-Modified` headers and in-file reference years below.

---

## 1. Data Layer — Active Sources (T1–T5 + Cross-check)

| Slot | Local Raw File (`raw/`) | Provider & Portal | Direct URL / Dataset Page | License | File `Last-Modified` (HTTP) | Ref. Date / Year | Size & SHA-256 (12c) | Raw → Cleaned Rows | ETypes Covered |
|---|---|---|---|---|---|---|---|---|---|
| **T1** | `istat_limiti_2026_g.zip` | ISTAT (administrative boundaries) | [ZIP](https://www.istat.it/storage/cartografia/confini_amministrativi/generalizzati/2026/Limiti01012026_g.zip) · [Page](https://www.istat.it/notizia/confini-delle-unita-amministrative-a-fini-statistici-al-1-gennaio-2018-2/) | CC BY 4.0 | `2026-03-06` | `2026-01-01` | 10,450,609 B · `b011a590656c` | `7,896` → `166` munis (`COD_PROV=022`) | `Municipality` |
| **T1-OSM** | `osm_comuni_trentino.json` | OpenStreetMap (Overpass API) | `https://overpass-api.de/api/interpreter` · [OSM](https://www.openstreetmap.org) | ODbL (© OSM contributors) | n/a (query snapshot) | `2026-12-23` | 5,021,093 B · `e48f9a520597` | `166` elements (`admin_level=8`, `IT-TN`) | `Municipality` (cross-check + `wikidataId`) |
| **T2** | `demo_istat_posas_2025_comuni.zip` | ISTAT Demo (`POSAS`) | [ZIP](https://demo.istat.it/data/posas/POSAS_2025_it_Comuni.zip) · [Portal](https://demo.istat.it/app/?i=POS) | CC BY 4.0 *(verify on portal)* | `2026-01-30` | `2025-01-01` | 8,522,158 B · `5f549156a305` | `805,392` → `16,932` TN → `166` totals (`546,573` res.) | `PopulationStatistics` |
| **T3** | `apss_ospedali.csv` | APSS / Asuit (`dati.trentino.it`) | [CSV](https://servizi.apss.tn.it/opendata/OSPEDALI001.csv) · [Page](https://dati.trentino.it/dataset/strutture-di-ricovero-e-cura) | CC BY 4.0 | `2018-09-07` *(CKAN mod `2026-12-17`)* | Static snapshot | 3,921 B · `a15601a80abf` | `13` → `13` (`20` cols) | `Hospital`, `HealthFacility`, `ContactInformation`, `ManagementType` |
| **T3-doc** | `apss_ospedali_doc.pdf` | APSS / Asuit | [PDF](https://servizi.apss.tn.it/opendata/OSPEDALI001_documentazione.pdf) | CC BY 4.0 | `2015-03-18` | HSP11 metadata | 8,172 B · `040786024389` | Documentation | Field definitions for `T3` |
| **T4** | `apss_farmacie.csv` | APSS / Asuit (`dati.trentino.it`) | [CSV](https://servizi.apss.tn.it/opendata/FARM001.csv) · [Page](https://dati.trentino.it/dataset/farmacie-pat) | CC BY 4.0 | `2021-12-30` *(CKAN mod `2026-12-17`)* | Static snapshot | 46,877 B · `9d7b99d1ce49` | `181` → `181` (`19` cols) | `Dispensary`, `HealthFacility` |
| **T4** | `apss_parafarmacie.csv` | APSS / Asuit (`dati.trentino.it`) | [CSV](https://servizi.apss.tn.it/opendata/PARAFARM001.csv) · [Page](https://dati.trentino.it/dataset/parafarmacie-pat) | CC BY 4.0 | `2018-05-09` *(CKAN mod `2026-12-17`)* | Static snapshot | 8,206 B · `51edd4b24a71` | `33` → `33` (`18` cols) | `Dispensary`, `HealthFacility` |
| **T5** | `apss_strutture_sanitarie.csv` | APSS / Asuit (`dati.trentino.it`) | [CSV](https://servizi.apss.tn.it/opendata/SANSTRUT001.csv) · [Page](https://dati.trentino.it/dataset/strutture-sanitarie-dell-azienda-sanitaria-e-convenzionate) | CC BY 4.0 | `2021-04-12` *(CKAN mod `2026-03-31`)* | Static snapshot | 93,954 B · `619a6b16b6d7` | `258` service rows → `224` unique structures (`23` cols) | `CareStructure`, `HealthFacility`, `CareService`, `ManagementType`, `ContactInformation` |
| **T5-doc** | `apss_strutture_sanitarie_doc.pdf` | APSS / Asuit | [PDF](http://servizi.apss.tn.it/opendata/SANSTRUT001_documentazione.pdf) | CC BY 4.0 | `2016-01-19` | STS.11 metadata | 9,766 B · `48f2a7420855` | Documentation | Field definitions for `T5_sanstrut` |
| **T5** | `strutture-di-riabilitazione_RIASTRUT001.csv` | APSS / Asuit (`dati.trentino.it`) | [CSV](https://servizi.apss.tn.it/opendata/RIASTRUT001.csv) · [Page](https://dati.trentino.it/dataset/strutture-di-riabilitazione) | CC BY 4.0 | `2018-05-03` *(CKAN mod `2026-12-17`)* | Static snapshot | 322 B · `7c133e0903f7` | `1` → `1` (`12` cols) | `RehabilitationStructure`, `HealthFacility`, `ContactInformation` |
| **T5** | `apss_assistenza_residenziale.csv` | APSS / Asuit (`dati.trentino.it`) | [CSV](https://servizi.apss.tn.it/opendata/ASSRESIDENZIALE001.csv) · [Page](https://dati.trentino.it/dataset/assistenza-residenziale) | CC BY 4.0 | `2018-05-07` *(CKAN mod `2026-12-17`)* | `2017` (`ANNO`) | 19,281 B · `875e8d8ffd62` | `90` → `90` (`14` cols) | `CapacityStatistics` (residential) |
| **T5** | `assistenza-semiresidenziale_ASSSEMIRESIDENZIALE001.csv` | APSS / Asuit (`dati.trentino.it`) | [CSV](https://servizi.apss.tn.it/opendata/ASSSEMIRESIDENZIALE001.csv) · [Page](https://dati.trentino.it/dataset/assistenza-semiresidenziale) | CC BY 4.0 | `2018-05-07` *(CKAN mod `2026-12-17`)* | `2017` (`ANNO`) | 6,806 B · `1875062a5852` | `34` → `34` (`12` cols) | `CapacityStatistics` (semi-residential) |

*Source type for all rows above: External (official open data).*  
*Note on T1 URL slug:* ISTAT's official landing-page URL still contains `2018-2` in its slug even though it indexes the 2026 boundaries file (`Limiti01012026_g.zip`).  
*Note on `download_manifest.json` `T5` note:* The manifest's manual note referenced `2026-03-31` for `SANSTRUT001.csv`; that is the CKAN `metadata_modified` date, whereas the HTTP `Last-Modified` header of the CSV itself is `2021-04-12`.

---

## 2. Data Layer — Optional & Excluded CKAN Datasets

All files below were discovered via `ckan_apss_catalog.json` and downloaded to `raw/ckan_discovered/` for auditability, but are **not** loaded into `cleaned/` (`include_extras: false`).

| Status | File (`raw/ckan_discovered/`) | Publisher & License | HTTP `Last-Modified` | Shape & Size | Reason for Deferral / Exclusion |
|---|---|---|---|---|---|
| **Optional** *(deferred)* | `continuita-assitenziale-ex-gm_CONTASS001.csv` | Asuit · CC BY 4.0 | `2021-11-10` | `24 × 12` · 3,016 B | On-call medical continuity stations (*ex Guardie Mediche*); outside core CQ1–CQ18 (`include_extras=false`). |
| **Optional** *(deferred)* | `punti-prelievo_PUNTIPREL001.csv` | Asuit · CC BY 4.0 | `2018-05-09` | `61 × 13` · 23,781 B | Blood-draw collection points; outside core CQ1–CQ18 (`1` obsolete ISTAT code `022088` detected). |
| **Excluded** | `visualizzazione-presenze-nei-pronto-soccorso_STATOPS001.json` | Asuit · CC BY 4.0 | `2026-12-23` (live) | 15,696 B (JSON) | Real-time ER presence feed; excluded by static temporal scope boundary. |
| **Excluded** | `drg-dei-ricoveri-ospedalieri-e-delle-case-di-cura_DRG001.csv` | Asuit · CC BY 4.0 | `2018-05-04` | `804 × 6` · 84,228 B | Province-wide 2017 DRG aggregates; no facility or municipality key. |
| **Excluded** | `prestazioni-specialistiche_PRESTAZIONI001.csv` | Asuit · CC BY 4.0 | `2018-05-03` | `1,370 × 6` · 161,622 B | Province-wide 2017 public specialist service counts; no facility key. |
| **Excluded** | `prestazioni-specialistiche-delle-strutture-private_PRESTAZIONIACC001.csv` | Asuit · CC BY 4.0 | `2018-05-07` | `493 × 6` · 52,715 B | Province-wide 2017 private accredited specialist counts; no facility key. |
| **Excluded** | `accessi-pronto-soccorso-apss_ACCESSIPS001.csv` | Asuit · CC BY 4.0 | `2018-05-09` | `7 × 15` · 1,003 B | 2017 ER visit totals for 7 hospitals; optional extension outside CQ1–CQ18. |
| **Excluded** | `ospedali-open-data_dbexport.csv` / `.geojson` | Comune di Trento · CC0 1.0 | n/a *(CKAN mod `2023-10-18`)* | `6 × 5` · 550 B / 761 B (ZIP) | Municipality of Trento subset (6 rows incl. Ser.D.) inside ZIP-wrapped downloads; superseded by `T3`/`T5`. |

---

## 3. Identifying vs. Descriptive Attributes (Informal Schema Audit)

| Dataset | Primary Key (raw → cleaned) | Foreign Keys | Key Descriptive Attributes |
|---|---|---|---|
| `T1` (`t1_municipalities`) | `PRO_COM_T` → `istatCode` (6-digit string, `166/166` unique) | — | `name`, `altName` (`Sèn Jan` for `022250`), `province`, `areaKm2`, `geometry` (`EPSG:4326`), `centroidLat`/`Lon`, `wikidataId`, `referenceDate` |
| `T2` (`t2_population_statistics`) | `Codice comune` + `Età=999` → `(istatCode, referenceYear)` | `istatCode → T1` | `residentPopulation`, `malePopulation`, `femalePopulation` |
| `T3` (`t3_hospitals`) | `COD_OSP` → `H_<COD_OSP>` (alt: `COD_OSP_OD`) | `COD_COMUNE → T1` | `name`, `aslCode` (`101`), `hospitalTypeCode` (`01`/`04`/`05`), `vatId`, `address`, `cap`, `latitude`/`longitude`, `phone`, `fax`, `email`, `website` |
| `T4_farmacie` / `T4_parafarmacie` (`t4_dispensaries`) | `COD_FARMACIA` → `D_F_<id>`; `COD_PARAFARMACIA` → `D_P_<id>` | `COD_COMUNE → T1` | `name`, `dispensaryCategory`, `dispensaryType` (`TIPOLOGIA`), `vatId` (`IVA`, 100% non-null), `startDate` (`DATA_INIZIO`, 100% non-null), `hamlet` (`FRAZIONE`), `address`, `cap`, `latitude`/`longitude` |
| `T5_sanstrut` (`t5_care_structures` + bridge) | `COD_STRUTTURA` → `C_<id>` (`224` unique); raw row key `COD_STRUTTURA_OD` (`258` unique) | `COD_COMUNE → T1`; bridge to `CARE_SERVICE` (`S01`–`S12`) | `name`, `careType`, `managementTypeCode` (`1`/`2`), `vatId` (`1.9%` null), `address`, `cap`, `latitude`/`longitude`, `phone`, `fax`, `email`, `website`, `isHospitalOverlapCandidate` |
| `T5_riabilitazione` (`t5_rehabilitation_structures`) | `COD_RIA` → `R_<COD_RIA>` (alt: `COD_RIA_OD`) | `COD_COMUNE → T1` | `name`, `aslCode` (`101`), `phone`, `latitude`/`longitude` *(no address/CAP/email/web/managementType)* |
| `T5_residenziale` + `T5_semiresidenziale` (`t5_capacity_statistics`) | `COD_STRUTTURA_OD` + `ANNO` → `(facilityId, serviceCode, careSetting, referenceYear)` | `facilityId → T5_sanstrut` (`0` unmatched); `serviceCode → CARE_SERVICE` | `numBeds`, `numUsers`, `numAssistanceDays`; `numAdmissions` & `numDischarges` *(residential only; null for semi-residential)* |

---

## 4. Known Data Issues & Cleaning Transformations (`scripts/clean_standardise.py`)

| Issue | Affected Source(s) | Count / Impact | Rule Applied into `cleaned/` |
|---|---|---|---|
| **CRS mismatch** | `T1` | `EPSG:32632` → `EPSG:4326` | Reprojected polygons to WGS84; centroids computed in projected CRS (`EPSG:32632`) before reprojecting to `EPSG:4326`. |
| **Obsolete pre-merger ISTAT codes** | `T4_farmacie`, `T4_parafarmacie`, `T5_sanstrut` | **25 rows** (`19` + `1` + `5`), `0` unmapped | Remapped to `T1` 2026 codes via `spatial_pip` (point-in-polygon) and `known_name_lookup` for missing-coord/name cases (`022041`, `022088`, `022145`, `022217` → `022254`, `022252`, `022250`); full audit in `cleaned/istat_remap_audit.csv`. |
| **Swapped lat/lon coordinates** | `T5_sanstrut` | **12 rows** (`246` OK, `12` swapped) | Detected values outside Trentino bbox with swapped pair inside Trentino bbox; swapped back and logged in `cleaning_summary.json`. |
| **Missing coordinates** | `T4_farmacie` | **9 / 181** pharmacies (`205/214` dispensaries geocoded) | Retained with `hasCoordinates=False` (excluded from CQ3/CQ10 radius queries, kept for CQ6/CQ11/CQ14 counts). |
| **Personal emails (GDPR)** | `T3`, `T5_sanstrut` | **43 / 238** dedup rows (`T3=7`, `T5_sanstrut=36`; `47` raw `T5` service rows) | Redacted personal-looking local-part email addresses (`emailRedacted=True`) in `contact_information.csv` (`T4` has no email column; `T5_riabilitazione=0`). |
| **Multi-service structure rows & bed aggregation** | `T5_sanstrut`, `T5_residenziale` | `258 → 224` structures; `5` multi-service capacity rows (`C_040104`, `C_040502`) | Split facility metadata from `t5_facility_care_services.csv` (`258` rows). **CQ17 beds are additive**: `5,012` residential beds + `434` semi-residential places = **`5,446`** (naive `max()` = `5,003` / `5,437` disproved by `C_040104` logging `12,890` bed-days > `32 × 365 = 11,680`). |
| **Hospital-named outpatient overlaps (D-08)** | `T5_sanstrut` vs `T3` | **12 `T5` rows** (`29` service rows), **8** pair `1:1` with `T3` | Retained all 12 rows flagged `isHospitalOverlapCandidate=True`. Link the 8 matched pairs (`7` public type `01` + `1` classified type `04`) via `hostedByHospital` in Phase 2 (`444` distinct campuses vs `452` facility records). |
| **Character encoding & whitespace** | `T1`, `T5_sanstrut` | `9` non-ASCII Trentino names (incl. `San Giovanni di Fassa-Sèn Jan`); blank `' '` in `SITO_WEB` | Enforced strict `UTF-8` reading/writing (0 mojibake entries across 166 municipalities) and trimmed whitespace-only strings to `NULL`. |
| **Multi-row header & reconciliation** | `T2` | `1` banner line skipped; `0` mismatches | Filtered `Età=999`; verified `male + female == total` (0 errors), `sum(ages) == total` (0 errors), and exact `166/166` match vs `T1`. |

---

## 5. Knowledge & Language Layers *(to finalise in Phase 2–3)*

- **Knowledge Layer (External vocabularies / ontologies):** Candidate reuse targets — **Schema.org** (`MedicalOrganization`, `Hospital`, `Pharmacy`, `AdministrativeArea`, `Place`, `GeoCoordinates`, `ContactPoint`, `vatID`, `telephone`), plus any KnowDive / course Drive reference ontologies assigned in Phase 2–3.
- **Language Layer (Italian → English alignment):** Course Drive / UKC resources *(pending check)* plus project lookup tables generated during cleaning: `cleaned/lookup_care_services.csv` (`12` `ASSISTENZA` labels, `S01`–`S12`) and `cleaned/lookup_management_types.csv` (`4` normalized governance codes).
