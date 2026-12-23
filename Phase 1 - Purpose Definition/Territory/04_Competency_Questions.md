# Competency Questions

Format follows the Lecture 15 example table. Once the Territory datasets are gathered, every CQ must be checked
with `Information Gathering/scripts/profile_datasets.py` (output saved in `Information Gathering/profiling/`),
updating the **Datasets** and **Data check** columns with actual counts and ✔ / ⚠ / ✖ statuses.

## Provisional Datasets (to confirm during Information Gathering)
- **T1**: ISTAT administrative boundaries & municipality codes (6-digit ISTAT codes, Autonomous Province of Trento).
- **T2**: ISTAT resident population / demographic figures by municipality.
- **T3**: Open Data Trentino — Hospital Resource (`COD_OSP`, `OSPEDALE`, `INDIRIZZO`, `COMUNE`, `TIPO_OSP`, `TELEFONO`, `LATITUDINE_P`, `LONGITUDINE_P`).
- **T4**: Open Data Trentino — Pharmacy & Para-pharmacy Resources (`COD_FARMACIA`, `FARMACIA`, `TIPOLOGIA`, `DATA_INIZIO`, `INDIRIZZO`, coordinates).
- **T5**: Open Data Trentino — Residential / Semi-residential Care & Rehabilitation Structures (care type, `ASSISTENZA`, `NUM_POSTI`, management type, coordinates).

## Final CQs (Territory part)

CQs marked *(from split)* were handed off from the shared draft during the project split (D-21, 2026-12-09).

| CQ | Scenario | Persona | Competency Question | Common entities | Core entities | Contextual entities | Datasets | Data check |
|---|---|---|---|---|---|---|---|---|
| CQ1 | S1 | P1 | Which health facilities are located in a given municipality (e.g., Trento)? *(from split)* | Municipality | Health Facility | | T1, T3, T4, T5 | ⏳ pending profiling (verify `COMUNE` → ISTAT join and whether outpatient clinics are covered) |
| CQ2 | S1 | P1 | What are the address, phone number, email, and website of a given health facility? | | Health Facility | Contact Information | T3, T4, T5 | ⏳ pending profiling (check null rates for phone/email/website across feeds) |
| CQ3 | S1, S4 | P1, P4 | Which pharmacies or parapharmacies are located within a given radius (e.g., 5 km) of a specific health facility? | | Health Facility, Dispensary | | T3, T4 | ⏳ pending profiling (verify WGS84 `latitude`/`longitude` completeness) |
| CQ4 | S2 | P2 | Which health facilities in a given municipality offer a given type of care (e.g., Elderly Assistance, Rehabilitation)? *(from split)* | Municipality | Health Facility, Care Structure, Rehabilitation Structure | Care Service | T1, T5 | ⏳ pending profiling (verify standardized care-service labels) |
| CQ5 | S2 | P2 | Which residential or semi-residential care structures are in a given municipality (e.g., Cles), and if none exist, which is the closest one in a nearby municipality? | Municipality | Care Structure | | T1, T5 | ⏳ pending profiling (check residential/semi-residential flags and coordinates) |
| CQ6 | S3 | P3 | Does a given municipality have a pharmacy or a local health facility, and if so, which ones? | Municipality | Health Facility, Dispensary | | T1, T3, T4, T5 | ⏳ pending profiling (check coverage for small valley municipalities) |
| CQ7 | S3 | P3 | Which is the nearest hospital to a given municipality, and at what geodesic distance? *(from split)* | Municipality | Hospital | | T1, T3 | ⏳ pending profiling (requires municipality centroid/boundary + hospital coordinates) |
| CQ8 | S3 | P3 | Which health facilities in or near a given municipality are directly managed by the public health service? | Municipality | Health Facility, Hospital, Care Structure | Management Type | T1, T3, T5 | ⏳ pending profiling (check `TIPO_OSP` / management-type normalization) |
| CQ9 | S4 | P4 | Which hospital is nearest to a given pair of GPS coordinates, regardless of municipality? | | Hospital | | T3 | ⏳ pending profiling (confirm valid WGS84 coordinates for all hospitals) |
| CQ10 | S4 | P4 | Which pharmacies or parapharmacies are closest to a given pair of GPS coordinates, and of what dispensary type are they? | | Dispensary | | T4 | ⏳ pending profiling (verify `TIPOLOGIA`, pharmacy vs. parapharmacy schema, and coordinates) |
| CQ11 | S5 | P5 | Which municipalities have no health facility of any kind? | Municipality | Health Facility | | T1, T3, T4, T5 | ⏳ pending profiling (verify complete list of Trentino municipalities in T1) |
| CQ12 | S5 | P5 | Which municipalities do not have any health facility offering a specific specialized service (e.g., Psychiatric Assistance)? | Municipality | Health Facility, Care Structure | Care Service | T1, T5 | ⏳ pending profiling (confirm exact service values present in dataset) |
| CQ13 | S5 | P5 | How many residents live in municipalities without any health facility? *(from split)* | Municipality | Health Facility | Population Statistics | T1, T2, T3, T4, T5 | ⏳ pending profiling (verify ISTAT population join on 6-digit code) |
| CQ14 | S5 | P5 | Which municipalities have more than a given number of pharmacies (e.g., > 5), and how many pharmacies per 1,000 residents does each municipality have? | Municipality | Dispensary | Population Statistics | T1, T2, T4 | ⏳ pending profiling (check zero-population or merged-municipality mismatches) |
| CQ15 | S5 | P5 | What types of health facilities (hospitals, pharmacies, care structures, rehab structures) and hospital management types are present in each municipality? | Municipality | Health Facility, Hospital, Dispensary, Care Structure, Rehabilitation Structure | Management Type | T1, T3, T4, T5 | ⏳ pending profiling (compare distributions across municipalities) |
| CQ16 | S6 | P5 | What is the total number of beds (and users/admissions, if available) in residential care structures for a given care type (e.g., Elderly Assistance) in each municipality? | Municipality | Care Structure | Capacity Statistics, Care Service | T1, T5 | ⏳ pending profiling (check `NUM_POSTI`, users/admissions availability, and nulls) |
| CQ17 | S6 | P5 | What is the total capacity (beds) of all semi-residential and residential care structures across the Province of Trento? | Municipality | Care Structure | Capacity Statistics | T1, T5 | ⏳ pending profiling (check for duplicate structures across care-type records before summing) |
| CQ18 | S6 | P5 | How many health facilities are directly managed by the public health service in each municipality? | Municipality | Health Facility, Hospital, Care Structure | Management Type | T1, T3, T5 | ⏳ pending profiling (confirm consistent management labels across T3 and T5) |

---

## CQs initially considered and dropped or rewritten (for the qualitative evaluation)

Track changes across the three stages:
- **(1)** First project draft (2026-11-11, 22 shared CQs);
- **(2)** Split into Territory and Transportation (2026-12-09, D-21);
- **(3)** Territory scoping and data-realism review *(update counts once T1–T5 are profiled)*.

| Initial CQ | Outcome and reason |
|---|---|
| What natural places (like lakes or mountains) are near a town? *(proposal)* | (1) Dropped — no natural-feature dataset (D-02, D-03) |
| Which lakes can be reached from Trento without changing line? | (1) Dropped — no natural-feature dataset (D-02, D-03) |
| What is the elevation of a mountain near a given town? | (1) Dropped — no natural-feature dataset (D-02, D-03) |
| Which facilities (like schools or hospitals) are in a specific town? *(proposal)* | (1) Rewritten for health facilities only (schools excluded) → (2) kept as **CQ1** |
| What is the closest stop to a given school? | (1) Rewritten for health facilities → (2) moved to **Integration CQs (ICQ7)** |
| Which schools or hospitals have no stop within N metres? | (1) Rewritten for health facilities → (2) moved to **Integration CQs (ICQ9)** |
| Which municipalities are more than a 30-minute drive from the nearest Type 1 Emergency Room? | (3) Dropped/rewritten — static Open Data does not support road drive-time calculation; replaced by **CQ7** (geodesic distance) and **CQ12** (service deserts) |
| Which local clinics (*Poliambulatori*) within 10 km are currently accepting new primary care patients? | (3) Dropped — no real-time patient-acceptance status in static datasets; replaced by **CQ3** (coordinate-based pharmacy radius) |
| What is the closest Trauma Center with calculated ETA via helicopter transport? | (3) Rewritten — helicopter ETA cannot be derived from static facility records; simplified to **CQ9** (nearest hospital by geodesic GPS distance) |
| Which nearby hospitals currently have a functional helipad and an available surgical team right now? | (3) Dropped — real-time operational availability is out of scope; replaced by structural governance query **CQ18** |
| Which dialysis centers offer short-term appointment slots for visiting patients? | (3) Dropped — booking/appointment slots are not published in Open Data; replaced by capacity query **CQ16** |
| What are the current ER wait times at the nearest hospital? | (3) Dropped — real-time operational data excluded by temporal context boundary |
| Which agency operates a given route? / Which stops, routes, timetables, or Sunday trips exist? | (1)/(2) Dropped or assigned to the **Transportation** repository (D-21) |
| Which stops are located in a given municipality? | (2) Moved to **Integration CQs (ICQ1)** — needs Transportation stops |
| Which municipalities have no public transport stop? | (2) Moved to **Integration CQs (ICQ2)** — needs Transportation stops |
| Which municipalities have no train stop? | (2) Moved to **Integration CQs (ICQ3)** — needs Transportation stops and modes |
| Which municipalities are connected by train? | (2) Rewritten at stop level in Transportation (CQ5); kept at municipality level as **ICQ4** |
| Which stops in a given municipality are wheelchair accessible? | (2) Rewritten at route level in Transportation (CQ3); kept at municipality level as **ICQ5** |
| Which routes serve a given municipality on Sundays? | (2) Rewritten at stop level in Transportation (CQ9); kept at municipality level as **ICQ6** |
| Which routes stop within 500 m of a given hospital? | (2) Moved to **Integration CQs (ICQ8)** — answerable after merge |
| What is the nearest stop to a given health facility and how far is it? | (2) Moved to **Integration CQs (ICQ7)** — answerable after merge |
| How many stops and health facilities does each municipality have? | (2) Moved to **Integration CQs (ICQ10)** — answerable after merge |

*(Note: during Information Gathering, record any additional CQs rewritten or dropped after profiling T1–T5—e.g., if `DATA_INIZIO`, outpatient clinics, or specific `ASSISTENZA` categories are missing.)*

---

## Integration CQs (to answer after merging with the Transportation KG)

| ICQ | Combined Personas | Competency Question | Required join / key |
|---|---|---|---|
| ICQ1 | P1, P5 | Which public transport stops are located in a given municipality? *(from split)* | `Stop has_municipality Municipality` (point-in-polygon, 6-digit ISTAT code) |
| ICQ2 | P5 | Which municipalities have no public transport stop? *(from split)* | `Stop has_municipality Municipality` |
| ICQ3 | P2, P5 | Which municipalities have no train stop? *(from split)* | `Stop has_municipality Municipality` + `Transport Mode` |
| ICQ4 | P2, P4 | Which municipalities are connected by train? | `Stop has_municipality Municipality` + `Route` / `Transport Mode` |
| ICQ5 | P1, P3 | Which stops in a given municipality are wheelchair accessible? | `Stop has_municipality Municipality` + `Stop.wheelchairBoarding` *(urbano feed only)* |
| ICQ6 | P3, P4 | Which routes serve a given municipality on Sundays? | `Stop has_municipality Municipality` + `Trip` / `Service Calendar` |
| ICQ7 | P1, P3 | What is the nearest public transport stop to a given health facility, and how far is it? *(from split)* | `HealthFacility has_nearest_stop Stop` (WGS84 coords, `U_`/`E_` stop keys) |
| ICQ8 | P1, P3, P4 | Which routes stop within 500 m of a given hospital? *(from split)* | WGS84 proximity (`HealthFacility` ↔ `Stop`) + `Stop Time` / `Trip` / `Route` |
| ICQ9 | P5 | Which health facilities (e.g., hospitals, pharmacies) have no public transport stop within N metres (e.g., 500 m)? | WGS84 proximity (`HealthFacility` ↔ `Stop`) |
| ICQ10 | P5 | How many stops and health facilities does each municipality have? *(from split)* | `Stop has_municipality Municipality` + `HealthFacility located_in Municipality` |
| ICQ11 | P3, P5 | How many residents live in municipalities that have neither a health facility nor a Sunday-served stop? | `Municipality` (population) + `HealthFacility` + `Stop` + `Service Calendar` |

## Notes
- **Proximity metric:** CQ3, CQ5, CQ7, CQ9, CQ10, and ICQ7–ICQ9 compute **geodesic distance** from WGS84 coordinates (not road-network or travel-time distance).
- **Boundary handling at merge:** Stops of extra-urban lines outside Trentino (D-06) will have no `Municipality` match (`0..1` cardinality) when joined to T1.
- **Hand-off traceability:** All four Territory CQs transferred in step (2) are preserved here as **CQ1, CQ4, CQ7, and CQ13**, and all cross-domain CQs are grouped as **ICQ1–ICQ11**.
- **Qualitative summary (update after profiling):** Currently 18 Territory CQs (CQ1–CQ18) covering lookup, metadata, proximity, fallback, filtering, gap/desert, ratio, comparison, and aggregation queries across S1–S6 and P1–P5, plus 11 post-merge Integration CQs (ICQ1–ICQ11).
