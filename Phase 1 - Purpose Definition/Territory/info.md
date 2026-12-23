# Information Gathering — Territory

This directory holds all sources, scripts, cleaned datasets, and profiling outputs collected for the **Territory** part of *Territory and Transportation* (D-21), following the iTelos **Phase 1B (Information Gathering)** workflow (Lecture 15).

All source selections, exclusions, transformations, and schema changes are logged in `../../PROCESS_LOG.md` (with `D-xx` IDs).

## Planned Directory Contents
| Path | Purpose |
|---|---|
| `info.md` | This guide, action plan, and checklist |
| `Sources.md` | Catalogue of selected sources (Language, Knowledge, Data), URLs, licences, reference dates, informal identifying vs. descriptive attributes, known data issues, and transformation rules |
| `raw/` | Unmodified downloaded files (record download date and source URL in `Sources.md`) |
| `cleaned/` | Cleaned, deduplicated, standardised open-format datasets (e.g., UTF-8 `.csv`, `.geojson`) ready for Phase 2–4 |
| `scripts/profile_datasets.py` | Profiling script checking schemas, nulls, duplicates, key joins, CRS, and CQ1–CQ18 feasibility |
| `scripts/clean_standardise.py` | Reproducible cleaning, deduplication, ID-prefixing, CRS reprojection, and format-conversion script *(add as needed)* |
| `profiling/` | Saved profiling outputs (e.g., `profiling_output.txt`) referenced by `../04_Competency_Questions.md` |

---

## Step-by-Step Workflow

### 1. Gather Resources Across All Three Layers
Collect and document both **KG/KnowDive sources** (reused iTelos/course outputs) and **External sources** (open data portals, APIs, on-demand requests, or scraping where needed) in `Sources.md`:

- **Knowledge Layer**
  - Download the course Drive / KnowDive reference resources *(same pending item noted in Transportation's `info.md`)*.
  - Evaluate reference ontologies/vocabularies for Territory and Health (e.g., **Schema.org**: `MedicalOrganization`, `Hospital`, `Pharmacy`, `AdministrativeArea`, `Place`, `GeoCoordinates`, `address`, `vatID`, `telephone`; check whether any specialised healthcare or administrative vocabularies are needed).
- **Language Layer**
  - Note language-level resources (English/Italian terminology, UKC/KnowDive resources from course Drive, if applicable) to map Italian column names and labels (e.g., `COMUNE`, `TIPOLOGIA`, `ASSISTENZA`, `NUM_POSTI`) cleanly to Phase 1A English labels.
- **Data Layer (provisional dataset slots `T1`–`T5`)**
  - **T1 — Administrative boundaries & codes:** ISTAT official municipalities dataset for the Autonomous Province of Trento (6-digit string ISTAT code, municipality name, province, polygon geometry).
  - **T2 — Demographics:** ISTAT resident population by municipality (aligned to T1's municipality list/year).
  - **T3 — Hospitals:** Open Data Trentino hospital resource (expected fields such as `COD_OSP`, `OSPEDALE`, `INDIRIZZO`, `COMUNE`, `TIPO_OSP`, `TELEFONO`, `LATITUDINE_P`, `LONGITUDINE_P`).
  - **T4 — Pharmacies & Para-pharmacies:** Open Data Trentino pharmacy and para-pharmacy resources (expected fields such as `COD_FARMACIA`, `FARMACIA`, `TIPOLOGIA`, `DATA_INIZIO`, `INDIRIZZO`, coordinates; check for VAT/IVA).
  - **T5 — Care & Rehabilitation structures:** Open Data Trentino residential/semi-residential care and rehabilitation facility datasets (expected fields for care type, `ASSISTENZA`, `NUM_POSTI`, management type, coordinates).
  - **Additional check:** Search Open Data Trentino for **outpatient clinics (*poliambulatori*)** and confirm whether they exist inside T3–T5, in a separate dataset, or must be scoped out.

For every dataset recorded in `Sources.md`, capture: source type (KG/KnowDive vs. External), layer (Language/Knowledge/Data), provider, URL/access method, licence/distribution policy, download date, reference year, format, row count, and related EType(s).

---

### 2. Define Attributes & Run Data Profiling (`scripts/profile_datasets.py`)
Save full console output to `profiling/profiling_output.txt` and check:

- **Identifying vs. descriptive attributes**
  - Record informal **identifying attributes** observed in each dataset (primary and secondary keys) and verify uniqueness / null-free status.
  - Cross-check **descriptive attributes** derived from CQ1–CQ18 against the actual columns available.
- **Data quality metrics**
  - Row counts, column data types, encodings, null/empty rates (especially `phone`, `email`, `website`, `vatId`, `startDate`, `aslCode`, `latitude`, `longitude`).
  - Duplicate facility records (especially multi-service rows in T5 that could double-count beds in CQ17).
  - Distinct categorical values for `TIPOLOGIA`, `TIPO_OSP` / management type, `careType`, and `ASSISTENZA` care services.
- **CQ Coverage Gate (CQ1–CQ18)**
  - Test every CQ against the real datasets.
  - Update `../04_Competency_Questions.md` **Datasets** and **Data check** columns from `⏳ pending profiling` to `✔` (with concrete counts), `⚠` (partial coverage / caveats), or `✖` (unanswerable).
  - **If a CQ fails:** either search for an additional dataset (loop back to Step 1) or rewrite/drop the CQ and log the change in the qualitative evaluation section and `../../PROCESS_LOG.md`.

---

### 3. Resolve Phase 1A Verification Items
Use profiling findings to lock in the open modelling questions left across `01`–`06`:

1. **Temporal boundary (`01_Domain_and_Context.md`):** Replace `[TBD]` with exact dataset reference year(s) for T1–T5.
2. **Municipality join & merges (`T1` ↔ `T2`–`T5`):** Verify that every `COMUNE` string maps cleanly to a 6-digit ISTAT code; flag historical name variants or merged municipalities.
3. **Outpatient clinics (*poliambulatori*):** Confirm whether to add a fifth `Health Facility` subclass, fold them into an existing class, or drop them from CQ1/S1/P1.
4. **Facility ID prefixes (`05`, `06`):** Confirm collision-free prefixed IDs (`H_`, `D_`, `C_`, `R_` + source code, matching the teammate's `U_`/`E_` stop-key pattern).
5. **Dispensary attributes & management type:** Confirm whether `vatId` and `startDate` exist in both pharmacy and parapharmacy feeds, and whether `Dispensary` records have a management type (otherwise change `HEALTH_FACILITY → MANAGEMENT_TYPE` in `06_ER_Model.md` from `N : 1` to `N : 0..1`).
6. **`Capacity Statistics` grain & metrics (`T5`):** Confirm which metrics exist beyond `NUM_POSTI` (`numUsers`, `numAdmissions`, `numDischarges`, `numAssistanceDays`) and whether counts are reported per `(facilityId, serviceCode, referenceYear)` or per `(facilityId, referenceYear)`.
7. **Geometry & CRS:** Check coordinate reference systems and reproject to **WGS84 (`EPSG:4326`)** if needed so `latitude`/`longitude`, `Municipality.geometry`, and `centroidLat`/`centroidLon` support geodesic distance (CQ3, CQ5, CQ7, CQ9, CQ10) and merging.

---

### 4. Dataset Cleaning & Standardisation (`cleaned/`)
Keep `raw/` untouched and apply reproducible transformations into `cleaned/`:

- **Cleaning (noise removal)**
  - Drop irrelevant downloaded files, out-of-scope entities (e.g., facilities outside Trentino if any), unused columns, duplicate rows, and unrecoverable NULL records.
  - Record exact counts *before → removed (and why) → after* for every file (needed for the report).
  - Check for **personal/sensitive data** (e.g., private manager names or personal contacts) and anonymise or exclude where appropriate.
- **Standardisation (FAIR / 5-Star Open Data)**
  - Convert proprietary formats (e.g., `.xlsx`) to open, UTF-8 standards (`.csv`, `.tsv`, `.json`, or `.geojson` for T1 polygons).
  - Harmonise formatting: 6-digit zero-padded string ISTAT codes, ISO-8601 dates (`YYYY-MM-DD`), decimal dots for WGS84 floats, consistent phone/text casing, and normalised labels for `Care Service` and `Management Type`.
  - Document every dataset-level formatting rule and transformation in `Sources.md` (and note any script created under `scripts/`).

---

### 5. Optional LLM-Assisted Data Preparation Log
If you use an LLM for profiling, cleaning, deduplication, standardisation, outlier detection, imputation, wrangling, or dependency discovery:

- Save prompts/remarks for the report (**LLM remarks** + **Appendix A questionnaire**).
- Record: model used, task performed, prompting strategy (zero-shot / detailed zero-shot / few-shot), input sample size, and **manual verification** of every suggested transformation (never apply unverified LLM edits directly to `cleaned/`).

---

### 6. Merge-Contract Alignment Check (with Transportation)
Before closing Phase 1B, confirm compatibility with your teammate's `06_ER_Model.md`:

- `Municipality.istatCode` is stored as a **6-digit string** with no missing codes across Trentino.
- `Municipality.geometry` covers the full Autonomous Province of Trento in **WGS84** so `Stop has_municipality Municipality` (`0..1`) runs cleanly (agree on leaving out-of-province extra-urban stops per D-06 with null municipality).
- Every `Health Facility` record has clean WGS84 `latitude`/`longitude` (or explicitly logged missing coordinates) to compute `HealthFacility has_nearest_stop Stop` against `U_<stop_id>` / `E_<stop_id>`.
- Keep **ICQ1–ICQ11** in `../04_Competency_Questions.md` clearly separated from single-repo CQs.

---

## Checklist (Phase 1B & Report Section 3 Alignment)
- [ ] **KG/KnowDive sources** (knowledge + data layer): downloaded (incl. course Drive resources), described, classified in `Sources.md`
- [ ] **External sources** (knowledge + data layer): collected into `raw/`, described, classified in `Sources.md`
- [ ] **Informal identifying & descriptive attributes** documented per EType/dataset in `Sources.md`
- [ ] **Profiling & CQ feasibility** (`scripts/profile_datasets.py` → `profiling/profiling_output.txt`) complete; `04_Competency_Questions.md` updated with ✔ / ⚠ / ✖ and counts
- [ ] **Cleaning & noise removal** complete in `cleaned/` with before/after row counts logged (incl. anonymisation check)
- [ ] **Dataset-level formatting & transformations** standardised to open formats (FAIR / 5-Star Open Data) and documented
- [ ] **Phase 1A revisions** synced back to `01_Domain_and_Context.md`–`06_ER_Model.md` (reference year, ER tweaks, `ER_Model.png` coloured diagram)
- [ ] **Qualitative evaluation tables** written: initial vs. final counts and changes for **Scenarios**, **Personas**, and **CQs** (plus ER model adjustments and whether the informal purpose changed)
- [ ] **Merge-contract check** confirmed with Transportation teammate (ISTAT 6-digit string, WGS84 geometries/coords, D-06 handling)
- [ ] **LLM remarks + Appendix A questionnaire** completed