# Competency Questions

Format follows the Lecture 15 example table. All Territory (`T1`–`T5`) and Transportation (`D1`) CQs have been profiled against the raw datasets (`Information Gathering/profiling/{territory,transportation}/profiling_output.txt`). Because data cleaning for **both** domains is performed in **Phase 2**, raw Phase 1 profiling figures are explicitly distinguished from Phase 2 post-cleaning checks (e.g., ISTAT code remapping, swapped-coordinate fixes, and GDPR email redaction) wherever results differ.

Reunited from the split Territory and Transportation repositories (reversing the D-21 split of 2026-12-09). Scenario IDs (`S1`–`S7`) follow the merged `03_Scenarios.md`; CQ IDs use non-colliding domain prefixes: **`TCQ1–TCQ18`** (Territory), **`MCQ1–MCQ14`** (Transportation / Mobility), and **`ICQ1–ICQ11`** (post-merge Integration).

## Active Datasets
- **T1**: ISTAT administrative boundaries & municipality codes (`Limiti01012026_g.zip`, `COD_PROV=022`, `166` Trentino municipalities, `2026-01-01`; cross-checked 1:1 against OSM `osm_comuni_trentino.json`, `admin_level=8`).
- **T2**: ISTAT Demo `POSAS` resident population by municipality (`POSAS_2025_it_Comuni.zip`, `2025-01-01`, `166` municipalities, `546,573` residents).
- **T3**: APSS / Asuit — Hospitals (`apss_ospedali.csv` / `OSPEDALI001.csv`, `13` rows, HTTP `Last-Modified` `2018-09-07`, HSP11 metadata PDF).
- **T4**: APSS / Asuit — Pharmacies (`apss_farmacie.csv` / `FARM001.csv`, `181` rows, `2021-12-30`) & Parapharmacies (`apss_parafarmacie.csv` / `PARAFARM001.csv`, `33` rows, `2018-05-09`).
- **T5**: APSS / Asuit — Care Structures (`apss_strutture_sanitarie.csv` / `SANSTRUT001.csv`, `258` service rows → `224` unique structures, `2021-04-12`, STS.11 metadata PDF), Rehabilitation Structures (`RIASTRUT001.csv`, `1` row, `2018-05-03`), Residential Capacity (`ASSRESIDENZIALE001.csv`, `90` rows, `ANNO=2017`), and Semi-residential Capacity (`ASSSEMIRESIDENZIALE001.csv`, `34` rows, `ANNO=2017`).
- **D1**: Trentino Trasporti GTFS — urbano (`gtfs_urbano.zip`, `feed_version 20261111`, valid `2026-09-10 → 2027-06-08`) + extraurbano (`gtfs_extraurbano.zip`, `feed_version 20261019`, valid `2026-09-10 → 2027-06-25`): `3,973` stops, `165` routes, `6,896` trips, `163,251` stop times, `128` service calendars.

*(Optional APSS feeds `CONTASS001` and `PUNTIPREL001` remain deferred; `STATOPS001`, aggregate DRG/specialist-service files, `ACCESSIPS001`, Comune di Trento hospital subset, and GTFS `calendar_dates` exceptions are excluded.)*

---

## Territory CQs (`TCQ1–TCQ18`)

CQs marked *(from split)* were handed off from the shared draft during the D-21 split (2026-12-09). Scenario IDs are remapped to the merged `03_Scenarios.md` (Territory `S1→S1`, `S2→S3`, `S3→S4`, `S4→S5`, `S5→S6`, `S6→S7`).

| CQ | Scenario | Persona | Competency Question | Common entities | Core entities | Contextual entities | Datasets | Data check (Phase 1 raw profiling + Phase 2 cleaning notes) |
|---|---|---|---|---|---|---|---|---|
| **TCQ1** | S1 | P1 | Which health facilities are located in a given municipality (e.g., Trento)? *(from split)* | Municipality | Health Facility | | T1, T3, T4, T5 | ⚠ `452` facility records (`13` T3 + `214` T4 + `224` `T5_sanstrut` + `1` `T5_riab`; `T5_sanstrut` covers `81` outpatient/lab + `40` other territorial rows alongside residential/semi-residential). `8` 1:1 `T3`↔`T5` hospital overlaps (D-08 → `444` distinct campuses). `25` raw rows (`19` `T4_farm`, `1` `T4_para`, `5` `T5_sanstrut`) have obsolete pre-merger ISTAT codes — resolved in Phase 2 (`0` unmapped). |
| **TCQ2** | S1 | P1 | What are the address, phone number, email, and website of a given health facility? | | Health Facility | Contact Information | T3, T4, T5 | ⚠ Partial schema coverage: `T3` has all contact fields (`13/13` non-null); `T5_sanstrut` has all fields (`258/258` raw non-null, with blank `' '` strings in `SITO_WEB` trimmed in Phase 2); `T5_riab` has `TELEFONO` only (no address/CAP/email/fax/website); `T4` has `INDIRIZZO`/`CAP` only (no phone/fax/email/website). Phase 2 GDPR rule redacts personal-looking emails (`43/238` dedup rows: `7` T3 + `36` `T5_sanstrut`; `47` raw `T5` service rows). |
| **TCQ3** | S1, S5 | P1, P4 | Which pharmacies or parapharmacies are located within a given radius (e.g., 5 km) of a specific health facility? | | Health Facility, Dispensary | | T3, T4 | ⚠ `T3` `13/13`, `T4_parafarmacie` `33/33`, `T4_farmacie` `172/181` geocoded (`9` pharmacies missing coords retained without coords, excluded from radius queries → `205/214` dispensaries, `95.8%`). `T5_sanstrut` has `12` raw swapped lat/lon rows (fixed in Phase 2 → `443/452` facilities geocoded, `98.0%`). |
| **TCQ4** | S3 | P2 | Which health facilities in a given municipality offer a given type of care (e.g., Elderly Assistance, Rehabilitation)? *(from split)* | Municipality | Health Facility, Care Structure, Rehabilitation Structure | Care Service | T1, T5 | ⚠ `T5_sanstrut` covers `12` `COD_TIPO_ASSISTENZA` codes (`S01`–`S12`, `100%` non-null) across `224` structures; `T5_riab` contains only **`1`** facility (`RIA042101042027` / `R_042027`, Pergine Valsugana) with no `ASSISTENZA` column. `5` obsolete-ISTAT rows in `T5_sanstrut` resolved in Phase 2. |
| **TCQ5** | S3 | P2 | Which residential or semi-residential care structures are in a given municipality (e.g., Cles), and if none exist, which is the closest one in a nearby municipality? | Municipality | Care Structure | | T1, T5 | ⚠ `T5_sanstrut` `TIPO_STRUTTURA` has `98` residential + `39` semi-residential service rows (plus `81` outpatient/lab + `40` other territorial). `12` raw swapped lat/lon rows and `5` obsolete-ISTAT rows require Phase 2 cleaning before geodesic fallback queries. |
| **TCQ6** | S4 | P3 | Does a given municipality have a pharmacy or a local health facility, and if so, which ones? | Municipality | Health Facility, Dispensary | | T1, T3, T4, T5 | ⚠ Raw pre-remap T1 matches: `T3` `7`, `T4_farmacie` `89` (+`19` obsolete), `T4_parafarmacie` `14` (+`1` obsolete), `T5_sanstrut` `55` (+`4` obsolete), `T5_riab` `1` → `99` covered / `67` empty. **Phase 2 post-remap:** **`109` covered / `57` empty** (`0` unmapped). |
| **TCQ7** | S4 | P3 | Which is the nearest hospital to a given municipality, and at what geodesic distance? *(from split)* | Municipality | Hospital | | T1, T3 | ✔ `T1` (`166` polygons; raw `EPSG:32632`, reprojected to `EPSG:4326` in Phase 2 with centroids computed in `EPSG:32632`) + `T3` (`13/13` valid coords across `7` municipalities). Geodesic distance only. |
| **TCQ8** | S4 | P3 | Which health facilities in or near a given municipality are directly managed by the public health service? | Municipality | Health Facility, Hospital, Care Structure | Management Type | T1, T3, T5 | ⚠ `T3` `COD_TIPO_OSP`: `'01'` direct public = `7`, `'04'` classified = `1`, `'05'` private clinic = `5`; `T5_sanstrut` `COD_TIPO_RAPPORTO`: `'1'` direct = `107`, `'2'` non-direct = `151` service rows. `T4` (`214`) and `T5_riab` (`1`) have no management-type column (`215/452` = `47.6%` null). Lookup normalization applied in Phase 2. |
| **TCQ9** | S5 | P4 | Which hospital is nearest to a given pair of GPS coordinates, regardless of municipality? | | Hospital | | T3 | ✔ `T3` `13/13` valid WGS84 coordinates in Trentino (`0` swapped, `0` out-of-range, `0` missing). Geodesic distance only. |
| **TCQ10** | S5 | P4 | Which pharmacies or parapharmacies are closest to a given pair of GPS coordinates, and of what dispensary type are they? | | Dispensary | | T4 | ⚠ `T4_farmacie`: `172/181` geocoded (`9` missing coords excluded from distance queries; `TIPOLOGIA`: `156` `ORDINARIA`, `19` `DISPENSARIO`, `4` `SUCCURSALE`, `2` `DISPENSARIO STAGIONALE`). `T4_parafarmacie`: `33/33` geocoded (no `TIPOLOGIA` column; tagged by category). `205/214` usable (`95.8%`). |
| **TCQ11** | S6 | P5 | Which municipalities have no health facility of any kind? | Municipality | Health Facility | | T1, T3, T4, T5 | ✔ `T1` complete (`166` munis, 1:1 vs OSM). **Raw pre-remap:** `67` empty. **Phase 2 post-remap:** **`57`** empty / `109` covered (`10`-municipality shift from the `25` obsolete pre-merger ISTAT rows). |
| **TCQ12** | S6 | P5 | Which municipalities do not have any health facility offering a specific specialized service (e.g., Psychiatric Assistance)? | Municipality | Health Facility, Care Structure | Care Service | T1, T5 | ✔ `T5_sanstrut` has `12` distinct `COD_TIPO_ASSISTENZA` values (`S01`–`S12`, e.g., `S09` elderly = `87`, `S01` clinical = `57`, `S05` psychiatric = `33`, `S07` AIDS = `1`), `100%` non-null; `5` obsolete-ISTAT rows resolved in Phase 2. |
| **TCQ13** | S6 | P5 | How many residents live in municipalities without any health facility? *(from split)* | Municipality | Health Facility | Population Statistics | T1, T2, T3, T4, T5 | ✔ `T2` (`POSAS 2025`, `166/166` exact join vs `T1`, total `546,573`, min `134`, max `118,640`, `0` reconciliation errors). **Raw pre-remap:** `69,031` (`12.63%`) in `67` empty munis. **Phase 2 post-remap:** **`39,186` (`7.17%`)** in `57` empty munis (`29,845`-resident swing). |
| **TCQ14** | S6 | P5 | Which municipalities have more than a given number of pharmacies (e.g., > 5), and how many pharmacies per 1,000 residents does each municipality have? | Municipality | Dispensary | Population Statistics | T1, T2, T4 | ✔ `T2` has `0` zero-pop municipalities (min `134`). `T4` `19`+`1` obsolete-ISTAT rows resolved in Phase 2. Province-wide benchmark (Phase 2): `156` ordinary pharmacies = `0.285/1,000`, `181` all pharmacies = `0.331/1,000`, `214` all dispensaries = `0.392/1,000`. |
| **TCQ15** | S6 | P5 | What types of health facilities (hospitals, pharmacies, care structures, rehab structures) and hospital management types are present in each municipality? | Municipality | Health Facility, Hospital, Dispensary, Care Structure, Rehabilitation Structure | Management Type | T1, T3, T4, T5 | ✔ All `4` facility types (`13` H, `214` D, `224` C, `1` R = `452`) and `3` `T3` hospital types (`01`/`04`/`05`) present; note `8` 1:1 `T3`↔`T5` hospital overlaps (D-08) and `25` obsolete-ISTAT rows resolved in Phase 2. |
| **TCQ16** | S7 | P5 | What is the total number of beds (and users/admissions, if available) in residential care structures for a given care type (e.g., Elderly Assistance) in each municipality? | Municipality | Care Structure | Capacity Statistics, Care Service | T1, T5 | ⚠ `T5_residenziale` (`ANNO=2017`, `90` rows, `87` unique structures, `0` unmatched FK vs `T5_sanstrut`, covers `5` codes: `S09`/`S05`/`S11`/`S12`/`S10`): `NUM_POSTI=5,012`, `NUM_UTENTI=8,155`, `NUM_GG_ASSISTENZA=1,791,088`, `NUM_AMMISSIONI=4,120`, `NUM_DIMISSIONI=4,074` (`0` nulls). Temporal gap: `2017` vs `2025` population. |
| **TCQ17** | S7 | P5 | What is the total capacity (beds) of all semi-residential and residential care structures across the Province of Trento? | Municipality | Care Structure | Capacity Statistics | T1, T5 | ⚠ `T5_residenziale` (`90` rows, `5,012` residential beds) + `T5_semiresidenziale` (`34` rows, `434` semi-residential places, `S09`/`S05` only, `904` users, `80,082` days; no admissions/discharges cols) = **`5,446`** total (2017). **Additive**: `5` multi-service rows (`C_040104`, `C_040502`) are distinct wings/beds (naive `max()` = `5,003`/`5,437` disproved by `C_040104` bed-days `12,890 > 32×365 = 11,680`). |
| **TCQ18** | S7 | P5 | How many health facilities are directly managed by the public health service in each municipality? | Municipality | Health Facility, Hospital, Care Structure | Management Type | T1, T3, T5 | ⚠ Same management-type sparsity as `TCQ8` (`215/452` = `47.6%` null; `T3` + `T5_sanstrut` only). Account for `8` 1:1 `T3`↔`T5` hospital overlaps (D-08) to avoid double-counting directly managed hospital campuses; `5` obsolete-ISTAT rows resolved in Phase 2. |

---

## Transportation CQs (`MCQ1–MCQ14`)

Scenario IDs are remapped to the merged `03_Scenarios.md` (Transportation `S1→S1`, `S2→S2`, `S3→S4`, `S4→S5`, `S5→S6`). Common entity (`Municipality`) is empty here because municipality-level transit queries are grouped under **Integration CQs (`ICQ1–ICQ6`, `ICQ10–ICQ11`)**.

| CQ | Scenario | Persona | Competency Question | Common entities | Core entities | Contextual entities | Datasets | Data check (Phase 1 raw profiling) |
|---|---|---|---|---|---|---|---|---|
| **MCQ1** | S1 | P1 | What types of public transport are available in Trentino? | | Route | Transport Mode | D1 | ✔ bus (`163` routes), train (`1`), cable car (`1`) = `165` routes. |
| **MCQ2** | S1, S4 | P1, P3 | Which routes serve a given stop (e.g., Trento. Autostaz. Dante)? | | Stop, Route | Trip, Stop Time | D1 | ✔ `26` routes (`0` stops never visited by a trip across `3,973` stops). |
| **MCQ3** | S1, S4 | P1, P3 | Which stops of a given route are wheelchair accessible? | | Stop, Route | Trip, Stop Time | D1 | ⚠ Urbano feed only: `379` accessible (`34.0%` of `1,116` urbano stops), `520` not accessible (`46.6%`), `217` empty urbano (`19.4%`), `2,857` missing extraurbano (`3,074` unknown overall = `77.4%`); `39` routes with `>=1` accessible stop. |
| **MCQ4** | S1 | P1 | Which stops does a given route serve, and in which order? | | Stop, Route | Trip, Stop Time | D1 | ✔ e.g., railway: `38` stops, `Trento Ftm` … `Mezzana. Ftm` (longest trip). |
| **MCQ5** | S2 | P2 | Which stops are served by train? | | Stop, Route | Transport Mode, Trip, Stop Time | D1 | ✔ `38` stops (Trento–Malè–Mezzana railway only; Trenitalia excluded, D-07). |
| **MCQ6** | S2, S5 | P2, P4 | Which routes go directly (without transfer) from a given stop to another (e.g., Cles Ferrovia → Trento Ftm)? | | Stop, Route | Trip, Stop Time | D1 | ✔ `R35`, `25` trips (direct trips only; transfers not modelled). |
| **MCQ7** | S2 | P2 | What are the first and last departure times from a given stop on weekdays? | | Stop | Trip, Stop Time, Service Calendar | D1 | ✔ `Trento. Autostaz. Dante`: `05:53:00` / `21:07:00` (`98` post-midnight times & `33` stop times without time kept per D-14). |
| **MCQ8** | S2 | P2 | How long does a trip take between two given stops? | | Stop | Trip, Stop Time | D1 | ✔ `Cles → Trento` by train: `60–77 min` (direct trips only). |
| **MCQ9** | S4, S5 | P3, P4 | Which routes serve a given stop on Sundays? | | Stop, Route | Trip, Stop Time, Service Calendar | D1 | ✔ `19` routes at `Trento. Autostaz. Dante`; `1,078` Sunday trips across `69/165` routes (`41.8%`; weekly pattern only, D-15). |
| **MCQ10** | S5 | P4 | Which trips depart from a given stop after a given time on Sundays? | | Stop, Route | Trip, Stop Time, Service Calendar | D1 | ✔ `86` departures after `10:00` at `Trento. Autostaz. Dante` (first `10:05:00`). |
| **MCQ11** | S5 | P4 | In which period is the timetable of a given route valid? | | Route | Trip, Service Calendar | D1 | ✔ `29` distinct periods, `2026-09-10 → 2027-06-25` (`2027-06-08` urbano / `2027-06-25` extraurbano). |
| **MCQ12** | S6 | P5 | How many trips does each route run on a weekday? | | Route | Trip, Service Calendar | D1 | ✔ `162/165` routes (`98.2%`, Monday pattern); median `20`, max `191` (line 8 in Trento); `3` routes not active on Mondays. |
| **MCQ13** | S6 | P5 | Which stops are served by only one route? | | Stop, Route | Trip, Stop Time | D1 | ✔ `1,942` of `3,973` stops (`48.9%`). |
| **MCQ14** | S6 | P5 | Which stops have no service on Sundays? | | Stop | Trip, Stop Time, Service Calendar | D1 | ✔ `1,531` of `3,973` stops (`38.5%`; weekly pattern only — `4,925` `calendar_dates` rows excluded, D-15). |

---

## Integration CQs (`ICQ1–ICQ11`, post-merge)

These cross-domain CQs require joining `T1`–`T5` with `D1` after Phase 2 cleaning. All object-property names follow `has_` + `snake_case` (D-16).

| ICQ | Scenario | Combined Personas | Competency Question | Common entities | Core entities | Contextual entities | Datasets | Required join / key | Data check (prerequisites) |
|---|---|---|---|---|---|---|---|---|---|
| **ICQ1** | S1, S6 | P1, P5 | Which public transport stops are located in a given municipality? *(from split)* | Municipality | Stop | | T1, D1 | `Stop has_municipality Municipality` (point-in-polygon, 6-digit ISTAT code) | ⏳ post-merge — `166` T1 polygons (`EPSG:4326` after Phase 2) + `3,973` D1 stops (`102` out-of-province remain null, D-06). |
| **ICQ2** | S6 | P5 | Which municipalities have no public transport stop? *(from split)* | Municipality | Stop | | T1, D1 | `Stop has_municipality Municipality` | ⏳ post-merge — `166` T1 munis vs `3,871` in-province stops (`3,973 - 102`). |
| **ICQ3** | S2, S6 | P2, P5 | Which municipalities have no train stop? *(from split)* | Municipality | Stop, Route | Transport Mode, Trip, Stop Time | T1, D1 | `Stop has_municipality Municipality` + `Transport Mode` | ⏳ post-merge — `38` rail stops (Trento–Malè–Mezzana only, D-07). |
| **ICQ4** | S2, S5 | P2, P4 | Which municipalities are connected by train? | Municipality | Stop, Route | Transport Mode, Trip, Stop Time | T1, D1 | `Stop has_municipality Municipality` + `Route` / `Transport Mode` | ⏳ post-merge — `38` rail stops (D-07). |
| **ICQ5** | S1, S4 | P1, P3 | Which stops in a given municipality are wheelchair accessible? | Municipality | Stop | | T1, D1 | `Stop has_municipality Municipality` + `Stop.wheelchairBoarding` | ⏳ post-merge — ⚠ urbano feed only (`379` accessible, `3,074` unknown overall). |
| **ICQ6** | S4, S5 | P3, P4 | Which routes serve a given municipality on Sundays? | Municipality | Stop, Route | Trip, Stop Time, Service Calendar | T1, D1 | `Stop has_municipality Municipality` + `Trip` / `Service Calendar` | ⏳ post-merge — `69` Sunday routes, `1,078` Sunday trips (weekly pattern only, D-15). |
| **ICQ7** | S1, S4 | P1, P3 | What is the nearest public transport stop to a given health facility, and how far is it? *(from split)* | | Health Facility, Stop | | T3, T4, T5, D1 | `HealthFacility has_nearest_stop Stop` (WGS84 coords, `U_`/`E_` stop keys) | ⏳ post-merge — ⚠ `443/452` geocoded facilities after Phase 2 (`9` pharmacies missing coords; `12` `T5_sanstrut` swapped coords fixed). |
| **ICQ8** | S1, S4, S5 | P1, P3, P4 | Which routes stop within 500 m of a given hospital? *(from split)* | | Hospital, Stop, Route | Trip, Stop Time | T3, D1 | WGS84 proximity (`HealthFacility` ↔ `Stop`) + `Stop Time` / `Trip` / `Route` | ⏳ post-merge — `13/13` T3 hospitals geocoded + `3,973` D1 stops (geodesic 500 m). |
| **ICQ9** | S6 | P5 | Which health facilities (e.g., hospitals, pharmacies) have no public transport stop within N metres (e.g., 500 m)? | | Health Facility, Stop | | T3, T4, T5, D1 | WGS84 proximity (`HealthFacility` ↔ `Stop`) | ⏳ post-merge — ⚠ `443/452` geocoded facilities (`9` pharmacies without coords excluded). |
| **ICQ10** | S6 | P5 | How many stops and health facilities does each municipality have? *(from split)* | Municipality | Stop, Health Facility | | T1, T3, T4, T5, D1 | `Stop has_municipality Municipality` + `HealthFacility has_municipality Municipality` | ⏳ post-merge — requires `25` ISTAT remaps (Phase 2) + point-in-polygon stop join. |
| **ICQ11** | S6 | P3, P5 | How many residents live in municipalities that have neither a health facility nor a Sunday-served stop? | Municipality | Health Facility, Stop | Population Statistics, Trip, Stop Time, Service Calendar | T1, T2, T3, T4, T5, D1 | `Municipality` (population) + `HealthFacility` + `Stop` + `Service Calendar` | ⏳ post-merge — `T2` `546,573` residents (`2025`), `57` post-remap facility-empty munis, `1,531` no-Sunday stops (D-15). |

---

## CQs Initially Considered and Dropped or Rewritten (for the Qualitative Evaluation)

Unified history across four steps (single shared 2026-11-11 baseline, not double-counted):
- **(1)** First shared project draft (`2026-11-11`, `22` CQs);
- **(2)** Temporary split into Territory and Transportation (`2026-12-09`, D-21);
- **(3)** Domain scoping & data-realism review (Territory APSS feasibility review; Transportation additions during step (2));
- **(4)** Reunification into this merged Phase 1 specification (`18` `TCQ` + `14` `MCQ` + `11` `ICQ` = **`43`** CQs).

| Initial CQ | Outcome and reason |
|---|---|
| What natural places (like lakes or mountains) are near a town? *(proposal)* | (1) Dropped — no natural-feature dataset (D-02, D-03) |
| Which lakes can be reached from Trento without changing line? | (1) Dropped — no natural-feature dataset (D-02, D-03) |
| What is the elevation of a mountain near a given town? | (1) Dropped — no natural-feature dataset (D-02, D-03) |
| Which agency operates a given route? | (1) Dropped — only one agency in D1 (Trentino Trasporti) |
| Which facilities (like schools or hospitals) are in a specific town? *(proposal)* | (1) Rewritten for health facilities only (schools excluded) → (2) Territory → (4) **`TCQ1`** |
| How can I travel from Trento to another town using public transport? *(proposal)* | (1) Rewritten as direct routes between municipalities → (2) rewritten at stop level → (4) **`MCQ6`** |
| What is the closest stop to a given school? | (1) Rewritten for health facilities → (2) Integration → (4) **`ICQ7`** |
| Which schools or hospitals have no stop within N metres? | (1) Rewritten for health facilities → (2) Integration → (4) **`ICQ9`** |
| Which municipalities are more than a 30-minute drive from the nearest Type 1 Emergency Room? | (3) Dropped/rewritten — static Open Data does not support road drive-time calculation; replaced by **`TCQ7`** (geodesic distance) and **`TCQ12`** (service deserts) |
| Which local clinics (*Poliambulatori*) within 10 km are currently accepting new primary care patients? | (3) Dropped — no real-time patient-acceptance status in static datasets; replaced by **`TCQ3`** (coordinate-based pharmacy radius) |
| What is the closest Trauma Center with calculated ETA via helicopter transport? | (3) Rewritten — helicopter ETA cannot be derived from static facility records; simplified to **`TCQ9`** (nearest hospital by geodesic GPS distance) |
| Which nearby hospitals currently have a functional helipad and an available surgical team right now? | (3) Dropped — real-time operational availability is out of scope; replaced by structural governance query **`TCQ18`** |
| Which dialysis centers offer short-term appointment slots for visiting patients? | (3) Dropped — booking/appointment slots are not published in Open Data; replaced by capacity query **`TCQ16`** |
| What are the current ER wait times at the nearest hospital? | (3) Dropped — real-time operational data excluded by temporal context boundary (`STATOPS001` excluded) |
| Which municipalities are connected by train? | (2) Split into stop-level **`MCQ5`** (Transportation) and municipality-level **`ICQ4`** (Integration) → (4) both kept |
| Which stops in a given municipality are wheelchair accessible? | (2) Split into route-level **`MCQ3`** (Transportation) and municipality-level **`ICQ5`** (Integration) → (4) both kept |
| Which routes serve a given municipality on Sundays? | (2) Split into stop-level **`MCQ9`** (Transportation) and municipality-level **`ICQ6`** (Integration) → (4) both kept |
| Which stops are located in a given municipality? | (2) Moved to Integration → (4) **`ICQ1`** |
| Which municipalities have no public transport stop? | (2) Moved to Integration → (4) **`ICQ2`** |
| Which municipalities have no train stop? | (2) Moved to Integration → (4) **`ICQ3`** |
| What is the nearest stop to a given health facility and how far is it? | (2) Moved to Integration → (4) **`ICQ7`** |
| Which routes stop within 500 m of a given hospital? | (2) Moved to Integration → (4) **`ICQ8`** |
| How many stops and health facilities does each municipality have? | (2) Moved to Integration → (4) **`ICQ10`** |

**CQs added or retained unchanged in step (2) (now in step (4)):**
- **Transportation added in step (2):** `MCQ4` (ordered stops of a route), `MCQ8` (travel time between two stops), `MCQ10` (next Sunday departures after a given time), `MCQ11` (timetable validity period), `MCQ12` (trips per route on a weekday), `MCQ13` (stops served by only one route), `MCQ14` (stops without Sunday service).
- **Transportation unchanged from step (1):** `MCQ1`, `MCQ2` (formerly draft CQ6), `MCQ7` (formerly draft CQ8).
- **Territory hand-offs preserved from step (1)/(2):** `TCQ1`, `TCQ4`, `TCQ7`, `TCQ13`.

---

## Notes
- **Proximity metric:** `TCQ3`, `TCQ5`, `TCQ7`, `TCQ9`, `TCQ10`, and `ICQ7–ICQ9` compute **geodesic distance** from WGS84 (`EPSG:4326`) coordinates (not road-network or travel-time distance).
- **Direct trips & weekly schedule only:** `MCQ6` and `MCQ8` cover direct trips without transfers. `MCQ12` uses the Monday pattern of `calendar.txt` as "a weekday". GTFS `calendar_dates` exceptions (`4,925` rows: `1,962` urbano + `2,963` extraurbano) are excluded (D-15).
- **Feed & attribute sparsity:** `MCQ3` / `ICQ5` wheelchair accessibility applies to the **urbano** feed only (`3,074/3,973` = `77.4%` unknown overall). `TCQ4` rehabilitation covers **`1`** facility (`R_042027`). `TCQ8` / `TCQ18` management type is absent for `T4` (`214`) and `T5_riabilitazione` (`1`), i.e., `215/452` (`47.6%`) null. `TCQ3` / `TCQ10` / `ICQ7` / `ICQ9` exclude `9` pharmacies missing coordinates (`443/452` facilities geocoded).
- **Phase 1 vs. Phase 2 cleaning boundary:** Cleaning for both domains runs in Phase 2. For `TCQ6`, `TCQ11`, and `TCQ13`, raw pre-remap profiling (`67` empty municipalities / `69,031` residents, `12.63%`) differs markedly from Phase 2 post-remap results (`57` empty / `39,186` residents, `7.17%` — a `10`-municipality, `29,845`-resident swing across the `25` obsolete pre-merger ISTAT rows).
- **Hospital overlaps (D-08) & additive capacity (`TCQ17`):** `8` `T3`↔`T5` 1:1 hospital overlap pairs yield `444` distinct campuses vs. `452` facility records. `TCQ17` beds are **additive** (`5,012` residential beds + `434` semi-residential places = **`5,446`**; naive `max()` = `5,003` / `5,437` is disproved by `C_040104` logging `12,890` bed-days > `32 × 365 = 11,680`).
- **Multi-snapshot temporal gap & boundary handling:** `T5` capacity statistics reflect **`2017`** vs. `T2` population (**`2025`**) vs. `T1` boundaries (**`2026-01-01`**) vs. `D1` GTFS (**`2026-09-10 → 2027-06`**). Out-of-province GTFS stops (`102/3,973` = `2.6%`) remain unlinked (`0..1`) to `Municipality` (D-06).
- **Qualitative summary:** **`43` active CQs** (`18` Territory `TCQ1–TCQ18` + `14` Transportation `MCQ1–MCQ14` + `11` Integration `ICQ1–ICQ11`) spanning `S1–S7` and `P1–P5`.
