In this directory we store all material considered for the **Purpose Definition** phase (merged **Territory** & **Transportation** scope).

## Contents
| File / Directory | Activity |
|---|---|
| `01_Domain_and_Context.md` | Informal purpose, domain of interest, context (geographical / temporal / domain boundaries) |
| `02_Personas.md` | Personas |
| `03_Scenarios.md` | Scenarios (use cases) |
| `04_Competency_Questions.md` | CQs table (Scenario, Persona, CQ, Common / Core / Contextual entities) |
| `05_Concept_Identification.csv` | Purpose Formalization sheet (PFsheet): Entities, Properties, Focus |
| `06_ER_Model.md` | ER model (Common / Core / Contextual) |
| `ER_Model_transportation.png`, `.tex` | Coloured figure of the Transportation part of the ER model, and its source |
| `Sources_transportation.md` | Links, licences and known issues of the Transportation dataset and knowledge resources |
| `knowledge_resources/` | Course KG / KnowDive resources (`LTLO-KG.owl`, `KTLO-KG.owl`, `GTFS.n3`, `time.n3`, `place-schema-org.owl`, `intangible-schema-org.owl`), `SOURCE.md`, and `DOWNLOAD_DATE.txt` |
| `raw/territory/` | Unmodified Territory datasets (ISTAT, Demo ISTAT, APSS, OSM), `ckan_apss_catalog.json`, `ckan_discovered/`, `download_manifest.json`, and `DOWNLOAD_DATE.txt` |
| `raw/transportation/` | Unmodified Transportation GTFS archives (`gtfs_urbano.zip`, `gtfs_extraurbano.zip`) and `DOWNLOAD_DATE.txt` |
| `scripts/` | Reproducible download scripts (`download_kg_resources.py`, `download_territory.py`, `download_transportation.py`) and profiling scripts (`profile_territory.py`, `profile_transportation.py`) |
| `profiling/` | Profiling outputs (`profiling_territory.txt`, `profiling_transportation.txt`) |

All steps and decisions are logged in `../PROCESS_LOG.md`.

## Information Gathering Layout
```text
├── knowledge_resources/   # Course ontologies & schema fragments (SOURCE.md, DOWNLOAD_DATE.txt)
├── profiling/             # Profiling outputs for territory & transportation
├── raw/
│   ├── territory/         # ISTAT, APSS, OSM raw downloads + ckan_discovered/ + DOWNLOAD_DATE.txt
│   └── transportation/    # GTFS urbano & extraurbano ZIPs + DOWNLOAD_DATE.txt
└── scripts/               # Download & profiling Python scripts
```

## Checklist (from report Section 3 — Purpose Definition)
[x] Scenarios definition
[x] Personas
[x] Competency Questions (rich and heterogeneous)
[x] Informal labels for etypes, object properties, data properties, classified by focus (common / core / contextual)
[x] ER model (Mermaid; coloured image still to draw)
[x] Information Gathering — KG/KnowDive sources (knowledge layer + data layer): description, collection, classification (course Drive resources downloaded)
[x] Information Gathering — External sources (knowledge layer + data layer): description, collection/scraping, classification (Territory + Transportation)
[~] Qualitative evaluation: scenarios / users / CQs initially vs finally considered (tables) — CQ counts done, scenario/user tables to write
[ ] Dataset-level formatting and transformations
[ ] LLM remarks + Appendix A questionnaire
