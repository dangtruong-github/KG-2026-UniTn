# Phase 2 — Language Definition (Merged: Territory + Transportation)

Material for report Section 4. Produced by `scripts/merge_languages.py` from `languages/territory/` and `languages/transportation/` without modifying either source module (LTLO audit verified with `scripts/verify_ltlo.py` on `2027-01-02`; Territory UKC/OEWN alignment fetched `2026-12-30`; Transportation UKC/OEWN alignment noted in `build_language_transportation.py` as looked up `2026-12-08` and re-verified `2026-12-30`). Mirrors the structure of `languages/territory/Language_Definition.md`.

## 1. Choices

| Topic | Choice | Decided by |
|---|---|---|
| Merge command & flags | `python3 scripts/merge_languages.py --strict-ids --ltlo-code-policy drop-all` (`prefer_shared="transportation"`, `fail_on_warning=false`, `comment_style="detailed"`, `csv_oewn=true`, `module_col=false`, `check_only=false`). | `merge_report.json` |
| Merge validation status | `status: "ok"` — **0 errors**, **0 warnings**, **6 notes**; strict intra-module `ConceptID` checks passed (`strict_ids=true`, including zero `(E, O)` `ConceptID` sharing). | `merge_report.json` |
| Language teleontology | Single merged `owl:Ontology` (`<http://knowdive.disi.unitn.it/etype>`) with dual lexical alignment to **UKC** (English lexicon, `ukc.datascientia.eu`) and **Open English WordNet** (`oewn:2025+`, `en-word.net`), anchored to lightweight course `LTLO-KG.owl` stubs (`5` classes, `3` data properties). Full `LTLO-KG.owl` is **not** imported via `owl:imports` (see Section 6). | Team / `merge_languages.py` |
| Shared constants parity | Identical across `build_language_territory.py` and `build_language_transportation.py`: `BASE`, `UKC_SEARCH`, `LTLO_NS`, `OWL_KIND`, and config filenames (`terms_mappings.json`, `ukc_mappings.json`, `oewn_mappings.json`). | Verified by `merge_languages.py` |
| Shared terms (4) | `has_identifier`, `has_latitude`, `has_longitude`, and `has_name` (all `owl:DatatypeProperty`, existing UKC concepts) are deduplicated onto one shared IRI each. When a shared term's gloss or primary lemma differs, `--prefer-shared transportation` selects Transportation as canonical (0 drift warnings in this run). | `merge_report.json` |
| `ltlo:code` conflict policy | **`drop-all`:** drops `rdfs:subPropertyOf ltlo:code` on `has_identifier` (shared; resolves conflict with Transportation D-26), `has_vat_id`, and `has_asl_code`. Removes the `ltlo:code` stub from `languages/merged/TT_Language.ttl` completely (diverges from standalone `languages/territory/TT_Language.ttl` — see Section 6). | `merge_report.json` / D-26 |
| `ltlo:type` & `ltlo:nursing_home` | Retained in the merged TTL with explicit semantic caveats (see Section 6): `has_care_type`, `has_management_type`, `has_dispensary_type` → `ltlo:type`; `CareStructure` → `ltlo:nursing_home` (in addition to `rdfs:subClassOf :HealthFacility` → `ltlo:health`). | Territory Section 6 |
| `Stop` LTLO anchor | `Stop` → `ltlo:transport` (Transportation D-24). | `build_language_transportation.py` |
| Custom concept IDs (`TTKG26-nn`) | **41 contiguous IDs (`TTKG26-01`–`TTKG26-41`), 0 collisions, 0 gaps:** Territory holds **24** (`02, 07, 08, 09, 10, 15, 18, 20–36`); Transportation holds **17** (`01, 03–06, 11–14, 16–17, 19, 37–41`). | `merge_report.json` |
| IRI & annotation style | Domain namespace `http://knowdive.disi.unitn.it/etype#<Term>`; `ltlo:` namespace `http://www.semanticweb.org/lixiaoyue/ontologies/2023/2/untitled-ontology-26#`. `comment_style="detailed"`: `rdfs:comment` = gloss + `(<UKC-id> [<ukc lemma>]; OEWN <oewn-id> [<oewn lemma>][; LTLO parent <ltlo>])`, or `(<TTKG26-nn>; UKC parent <UKC-id> [...]; OEWN parent <oewn-id> [...][; LTLO parent <ltlo>])` for custom terms. | `merge_languages.py` / Lecture L17 |
| Etype / property naming | Etypes in `PascalCase`; object and data properties in `has_` + `snake_case` in OWL/CSV (`module_col=false` omits the optional `Module` column in the merged CSV). | `merge_report.json` |
| `UKC-TODO` backfill | Note recorded in `merge_report.json`: `[territory] Resolved 32 preserved UKC-TODO placeholder(s) from ukc_mappings.json` (source JSON placeholders remain intact for auditability; merged outputs contain 0 TODOs). | `merge_report.json` |

## 2. Outputs

| File | Content |
|---|---|
| `languages/merged/Language_Resource_Table.csv` | **66 rows × 13 columns** (`csv_oewn=true`, `module_col=false`): `Term`, `Kind (etype / object property / data property)`, `Phase 1 name`, `Gloss`, `Parent concept in LTLO / UKC`, `ConceptID`, `Source link`, `OEWN SynsetID`, `OEWN ILI`, `OEWN Source link`, `Custom (new) term?`, `Dataset columns`, `Verified by`. Zero `UKC-TODO`, zero `OEWN-TODO`, zero duplicate `ConceptID`s. |
| `languages/merged/TT_Language.ttl` | Single `owl:Ontology` in Turtle (LF line endings), **240 triples** (`estimated_triples: 240` in `merge_report.json`; parsed cleanly by `rdflib` via `scripts/verify_ltlo.py`). **75 subjects** (`1` `owl:Ontology` + `66` domain terms [`16` `owl:Class`, `10` `owl:ObjectProperty`, `40` `owl:DatatypeProperty`] + `8` `ltlo:` stubs [`5` `owl:Class`, `3` `owl:DatatypeProperty`]). Exact breakdown: `75 × 3 = 225` (`rdf:type`, `rdfs:label`, `rdfs:comment`) + `10` `rdfs:subClassOf` (`4` domain→`:HealthFacility`, `5` domain→`ltlo:`, `1` `ltlo:hospital`→`ltlo:health`) + `5` `rdfs:subPropertyOf` (domain→`ltlo:`). |
| `languages/merged/merge_report.json` | Structured audit output: module/merged counts, `TTKG26` allocation (`01–41`, `gaps: []`), `ltlo_code_policy: "drop-all"`, dropped terms, stub lists, `status: "ok"`, `errors: []`, `warnings: []`, `notes` (6 entries), and `outputs` metadata. |
| `scripts/merge_languages.py` | Validator and merger reading both build scripts and both JSON config directories; runs all intra- and cross-module invariants before writing outputs. |
| `scripts/verify_ltlo.py` | Read-only verifier auditing `LTLO-KG.owl` (`4,739` triples) and exact vs. local-name references across `languages/territory/TT_Language.ttl`, `languages/transportation/TT_Language.ttl`, and `languages/merged/TT_Language.ttl`. |

## 3. Qualitative evaluation (merged counts & alignment)

### Module-to-merged reconciliation

| Scope | Total terms | Etypes (`E`) | Object props (`O`) | Data props (`D`) | Existing UKC target | New concepts (`TTKG26`) |
|---|---:|---:|---:|---:|---:|---:|
| Territory (`languages/territory/`) | 38 | 10 | 5 | 23 | 14 (1 E, 0 O, 13 D) | 24 (9 E, 5 O, 10 D) |
| Transportation (`languages/transportation/`)\* | 32 | 6 | 5 | 21 | 15 (1 E, 0 O, 14 D) | 17 (5 E, 5 O, 7 D) |
| Shared overlap (deduplicated) | 4 | 0 | 0 | 4 | 4 (0 E, 0 O, 4 D) | 0 |
| **Merged (`languages/merged/`)** | **66** | **16** | **10** | **40** | **25 (2 E, 0 O, 23 D)** | **41 (14 E, 10 O, 17 D)** |

*\*Per-kind Transportation counts are derived directly from `merged − territory + shared` in `merge_report.json` (confirm against `languages/transportation/Language_Definition.md`).*

- **Reconciliation check:** `38 + 32 − 4 = 66` (`34` Territory-only + `28` Transportation-only + `4` shared).
- **Phase 1 baseline:** `[TODO: sum Initially (Phase 1) counts from Territory and Transportation reports.]`
- **`TTKG26` allocation (41 IDs, contiguous `TTKG26-01`–`TTKG26-41`, 0 gaps):**
  - **Territory (24):** `TTKG26-02`, `07`, `08`, `09`, `10`, `15`, `18`, `20`, `21`, `22`, `23`, `24`, `25`, `26`, `27`, `28`, `29`, `30`, `31`, `32`, `33`, `34`, `35`, `36`.
  - **Transportation (17):** `TTKG26-01`, `03`, `04`, `05`, `06`, `11`, `12`, `13`, `14`, `16`, `17`, `19`, `37`, `38`, `39`, `40`, `41`.

### Shared terms (4 data properties)

| Term | Kind | `ConceptID` | Custom | LTLO parent (merged, `drop-all`) | OEWN synset (`ILI`) | Notes |
|---|---|---|---|---|---|---|
| `has_identifier` | DP | `UKC-38423` | no | — (`ltlo:code` dropped) | `oewn-07285306-n` (`i74891`) | Reused across modules; UKC synset `38414`. Territory `ltlo:code` stripped to match Transportation D-26. |
| `has_name` | DP | `UKC-2` | no | `ltlo:name` | `oewn-06344646-n` (`i69761`) | Reused across modules; UKC synset `33506`. |
| `has_latitude` | DP | `UKC-45423` | no | — | `oewn-08613087-n` (`i82148`) | Reused across modules; UKC synset `45415`. |
| `has_longitude` | DP | `UKC-45429` | no | — | `oewn-08614224-n` (`i82155`) | Reused across modules; UKC synset `45421`. |

### Territory-only terms (34) — dual alignment summary

*(The 4 shared terms are listed above; full Territory lexical/alternate-query notes remain in `languages/territory/Language_Definition.md` Section 3.)*

| Term | Kind | Phase 1 name | `ConceptID` | Custom | LTLO / UKC parent (merged) | OEWN synset (`ILI`) |
|---|---|---|---|---|---|---|
| `Municipality` | etype | `Municipality` | `TTKG26-02` | yes | `ltlo:places`; `UKC-45537` | `oewn-08643858-n` (`i82317`) |
| `HealthFacility` | etype | `Health Facility` | `TTKG26-07` | yes | `ltlo:health`; `UKC-110428` (`prov=25`) | `oewn-03745009-n` (`i56117`) |
| `Hospital` | etype | `Hospital` | `UKC-18969` | no | `ltlo:hospital`; `UKC-18969` | `oewn-03545775-n` (`i54936`) |
| `Dispensary` | etype | `Dispensary` | `TTKG26-08` | yes | `ltlo:health` (via `HealthFacility`); `UKC-17277` | `oewn-03254045-n` (`i53208`) |
| `CareStructure` | etype | `Care Structure` | `TTKG26-09` | yes | `ltlo:nursing_home`\*; `UKC-18896` (via `nursing home`) | `oewn-03745009-n` (`i56117`) |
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
| `has_address` | DP | `address` | `UKC-35724` | no | `UKC-35724` | `oewn-06800007-n` (`i72154`) |
| `has_postal_code` | DP | `cap` | `UKC-33635` | no | `UKC-33635` | `oewn-06367112-n` (`i69881`) |
| `has_phone` | DP | `phone` | `UKC-34007` | no | `UKC-34007` (via `phone number`) | `oewn-06437781-n` (`i70266`) |
| `has_fax` | DP | `fax` | `UKC-17623` | no | `UKC-17623` | `oewn-03321050-n` (`i53562`) |
| `has_email` | DP | `email` | `UKC-33270` | no | `UKC-33270` | `oewn-83993005-n` (OEWN-native) |
| `has_website` | DP | `website` | `UKC-33650` | no | `UKC-33650` | `oewn-06370600-n` (`i69898`) |
| `has_vat_id` | DP | `vatId` | `TTKG26-15` | yes | `UKC-38423` (`ltlo:code` dropped) | `oewn-07285306-n` (`i74891`) |
| `has_care_type` | DP | `careType` | `TTKG26-18` | yes | `ltlo:type`\*; `UKC-31362` | `oewn-05848697-n` (`i67565`) |
| `has_management_type` | DP | `managementTypeCode` | `TTKG26-24` | yes | `ltlo:type`\*; `UKC-5743` | `oewn-01135602-n` (`i41343`) |
| `has_asl_code` | DP | `aslCode` | `TTKG26-25` | yes | `UKC-38423` (`ltlo:code` dropped) | `oewn-07285306-n` (`i74891`) |
| `has_dispensary_type` | DP | `dispensaryType` | `TTKG26-26` | yes | `ltlo:type`\*; `UKC-31362` | `oewn-05848697-n` (`i67565`) |
| `has_area_km2` | DP | `areaKm2` | `UKC-27784` | no | `UKC-27784` | `oewn-05135784-n` (`i63937`) |
| `has_resident_population` | DP | `residentPopulation` | `UKC-65570` | no | `ltlo:population`; `UKC-65570` | `oewn-13802016-n` (`i109324`) |
| `has_num_beds` | DP | `numBeds` | `TTKG26-27` | yes | `UKC-65568` | `oewn-13801586-n` (`i109322`) |
| `has_num_users` | DP | `numUsers` | `TTKG26-28` | yes | `UKC-64394` | `oewn-13612964-n` (`i108120`) |
| `has_num_assistance_days` | DP | `numAssistanceDays` | `TTKG26-29` | yes | `UKC-72859` | `oewn-15158573-n` (`i116723`) |
| `has_num_admissions` | DP | `numAdmissions` | `TTKG26-30` | yes | `UKC-64394` | `oewn-13612964-n` (`i108120`) |
| `has_num_discharges` | DP | `numDischarges` | `TTKG26-31` | yes | `UKC-64394` | `oewn-13612964-n` (`i108120`) |
| `has_reference_year` | DP | `referenceYear` | `UKC-73248` | no | `UKC-73248` | `oewn-15228587-n` (`i117116`) |

*\*Retained with explicit semantic caveats (see Section 6).*

### Transportation-only terms (28)

- Known LTLO-linked class: **`Stop`** → `ltlo:transport` (D-24).
- `[TODO: populate the 28 Transportation-only rows (6 etypes incl. Stop, 5 object properties, 17 non-shared data properties) directly from languages/merged/Language_Resource_Table.csv or languages/transportation/Language_Definition.md, confirming which terms hold TTKG26-01, 03–06, 11–14, 16–17, 19, and 37–41.]`

## 4. Data layer & cross-module linkage

This merge operates strictly at the **Language Layer** (TBox/lexical artefacts); data files remain under `cleaned/territory/` and `cleaned/transportation/`:

- **Territory (`cleaned/territory/`):** 11 CSV files + `t1_municipalities.geojson` (detailed Phase 1 → Phase 2 column mappings in `languages/territory/Language_Definition.md` Section 4).
- **Transportation (`cleaned/transportation/`):** `[TODO: summarize Transportation cleaned tables/columns from languages/transportation/Language_Definition.md.]`
- **Cross-module join / linkage checks (pending Phase 3 / Data Layer):**
  - Inspect `cleaned/transportation/stop.csv` headers to decide whether `Stop → has_municipality → Municipality` is wired directly from an existing key or deferred to a spatial join against `cleaned/territory/t1_municipalities.geojson` (using `has_latitude` / `has_longitude`).
  - Harmonize column naming (`camelCase` in `align_territory.py` vs. `snake_case` in Transportation CSVs vs. `has_` + `snake_case` in merged OWL/CSV).
  - Verify shared-property `rdfs:domain` / `rdfs:range` modeling when axioms are introduced in Phase 3: use `owl:unionOf` rather than multiple separate `rdfs:domain` triples (which OWL interprets as intersection) on `has_identifier`, `has_name`, `has_latitude`, and `has_longitude`.

## 5. Module cleaning summaries

- **Territory (`cleaned/territory/REPORT.txt` & `SUMMARY.json`):** `166` municipalities, `166` population rows, `13` hospitals, `214` dispensaries, `224` care structures (`258` service bridge rows), `1` rehabilitation structure, `124` capacity statistics rows; unified `health_facilities_all.csv` (`452` rows) and `contact_information.csv` (`238` rows); lookups (`4` management types, `12` care services). CQ checks: `cq11` (`109/166` municipalities covered, `57` empty), `cq13` (`7.17%` population in empty municipalities), `cq14` (`0.285` ordinary pharmacies / 1,000 residents), `cq17` (`5,446` beds/places).
- **Transportation (`cleaned/transportation/`):** `[TODO: add Transportation row counts and CQ checks from languages/transportation/Language_Definition.md.]`

## 6. Comparison with the course LTLO (`LTLO-KG.owl`)

Verified on `2027-01-02` with `scripts/verify_ltlo.py` against `LTLO-KG.owl` (`4,739` triples: `829` `owl:Class`, `1` `owl:ObjectProperty`, `16` `owl:DatatypeProperty`, `0` `owl:AnnotationProperty`, `20` `owl:AllDisjointClasses` blocks, `1` `owl:disjointWith`, and `owl:topDataProperty rdfs:range xsd:string`). No `ltlo:` prefix is declared in `LTLO-KG.owl`, so `verify_ltlo.py` reports `Detected LTLO namespace: NOT FOUND (fell back to local names)` and lists `code` / `type` under `other-ns matches` (expected; `exact_uri_triples` still matches the full URI `http://www.semanticweb.org/lixiaoyue/ontologies/2023/2/untitled-ontology-26#`).

Lightweight `ltlo:` stubs are emitted instead of `owl:imports`, preventing `owl:topDataProperty rdfs:range xsd:string` from clashing with numeric data properties under OWL reasoners.

### Stubs emitted in `languages/merged/TT_Language.ttl`

- **Class stubs (5):** `ltlo:health`, `ltlo:hospital` (`rdfs:subClassOf ltlo:health`), `ltlo:nursing_home`, `ltlo:places`, `ltlo:transport`.
- **DatatypeProperty stubs (3):** `ltlo:name`, `ltlo:population`, `ltlo:type`. *(Notice **`ltlo:code` is absent** under `--ltlo-code-policy drop-all`.)*
- **Merged LTLO link coverage (66 terms):**
  - **Direct class links (5):** `Municipality` → `ltlo:places`, `HealthFacility` → `ltlo:health`, `Hospital` → `ltlo:hospital`, `CareStructure` → `ltlo:nursing_home`, `Stop` → `ltlo:transport`.
  - **Inherited class links (2):** `Dispensary` and `RehabilitationStructure` → `ltlo:health` (via `:HealthFacility`).
  - **Direct data property links (5):** `has_name` → `ltlo:name`, `has_resident_population` → `ltlo:population`, `has_care_type` / `has_management_type` / `has_dispensary_type` → `ltlo:type`.
  - **Unlinked terms (54):** `9` etypes + `10` object properties + `35` data properties (`12 + 54 = 66`).

### `ltlo:code` resolution and divergence from Territory

- **`drop-all` applied to 3 properties:** `has_identifier` (shared; resolves conflict with Transportation D-26), `has_vat_id`, and `has_asl_code`. In `LTLO-KG.owl`, `ltlo:code` defines a *"4 digit code (between 1000 and 9999) defining the feature class"* (OSM feature-class code, not an entity identifier).
- **Doc divergence:** Standalone `languages/territory/TT_Language.ttl` and `languages/territory/Language_Definition.md` Section 6 currently still retain `ltlo:code` with caveats, whereas `languages/merged/TT_Language.ttl` drops it everywhere. Update Territory's script/doc if `drop-all` is now the final team decision.

### Retained caveats (`ltlo:type`, `ltlo:nursing_home`) and confirmed non-matches

- **`ltlo:type` (`has_care_type`, `has_management_type`, `has_dispensary_type`):** No explicit `rdfs:domain`/`rdfs:range`; inherits `xsd:string` from `owl:topDataProperty`. Defined as OSM building type, retained as a broad structural anchor (must stay `xsd:string`).
- **`ltlo:nursing_home` (`CareStructure`):** `rdfs:subClassOf ltlo:public` (not `ltlo:health`), non-disjoint from `ltlo:health` and its subclasses in `LTLO-KG.owl`'s `owl:AllDisjointClasses` blocks; `CareStructure` remains consistent when inheriting both `ltlo:health` (via `:HealthFacility`) and `ltlo:nursing_home`. `ltlo:clinic` aligns more closely to the outpatient/ambulatory subset.
- **Confirmed non-matches (unchanged):** `ltlo:chemist` (`15` OWL triples, `rdfs:subClassOf ltlo:shopping`, `0` CSV hits) and `ltlo:community_centre` (`16` OWL triples, `rdfs:subClassOf ltlo:public`, `0` CSV hits). All `16` LTLO `owl:DatatypeProperty` items remain documented in Territory's Section 6 audit table (`verify_ltlo.py` reports `0` unreferenced when run without `--keywords`).

### `verify_ltlo.py` TTL reference matrix (`2027-01-02`)

| Property | `territory/TT_Language.ttl` | `transportation/TT_Language.ttl` | `merged/TT_Language.ttl` | Interpretation |
|---|---:|---:|---:|---|
| `ltlo:code` (`exact_uri_triples`) | 6 | 0 | **0** | Dropped across all 3 Territory properties (`drop-all`). |
| `ltlo:type` (`exact_uri_triples`) | 6 | 0 | **6** | Preserved (`3` stub triples + `3` `rdfs:subPropertyOf ltlo:type`). |
| `type` (`same_local_name_triples`) | 52 | 35 | **80** | Inflated by `rdf:type`: `75` `rdf:type` + `6` `ltlo:type` − `1` overlap (`ltlo:type rdf:type owl:DatatypeProperty`) = `80`. |

## 7. Status and remaining Phase 2 items

- [x] Merge Territory (38) and Transportation (32) into `languages/merged/` (`66` unique terms, `4` shared deduplicated, `240` triples) via `scripts/merge_languages.py --strict-ids --ltlo-code-policy drop-all`.
- [x] Confirm **0 errors**, **0 warnings**, **0 `TTKG26` collisions**, and **contiguous `TTKG26-01`–`TTKG26-41` (`gaps: []`)** in `languages/merged/merge_report.json`.
- [x] Verify `languages/merged/TT_Language.ttl` with `scripts/verify_ltlo.py`: zero Turtle parse errors, `ltlo:code` completely removed (`0` exact triples), `ltlo:type` preserved (`6` exact / `80` local-name triples), `chemist` and `community_centre` unchanged.
- [ ] **Open `languages/merged/TT_Language.ttl` in Protégé**, run **HermiT** or **Pellet** to confirm OWL consistency (especially `CareStructure` under both `ltlo:health` and `ltlo:nursing_home`), and capture screenshots for report Section 4.
- [ ] **Fill Transportation-only `[TODO]` items** in Sections 3–5 (28 Transportation-only terms, `TTKG26` term↔ID assignments, Phase 1 baseline counts, Transportation CSV mappings/counts/CQ checks).
- [ ] **Align `ltlo:code` policy across docs:** confirm with the team whether `drop-all` is final; if so, update `languages/territory/Language_Definition.md` Section 6 (and `build_language_territory.py` if standalone parity is desired).
- [ ] **Check stray path:** `verify_ltlo.py` reported `languages/oewn_candidates.json` directly under `languages/` rather than `languages/territory/` (unlike `languages/territory/ukc_candidates.json`); relocate or document if intentionally shared.
- [ ] **Reconcile data-layer / script follow-ups:** check `cleaned/transportation/stop.csv` headers for `Stop → has_municipality → Municipality`; harmonize CSV naming (`camelCase` vs. `snake_case` vs. `has_` + `snake_case`); fix hardcoded `KTLO-KG.owl` line in `scripts/include_ltlo_territory.py` and hardcoded `in_dir` override in `scripts/align_territory.py`.
- [ ] **Confirm CSV schema on disk:** verify `languages/territory/Language_Resource_Table.csv` (not just `merged/`) has all 13 columns with OEWN fields rather than an older 10-column copy.
- [ ] Complete LLM remarks, Appendix A questionnaire, and report Section 4.
