In this directory you have store all the material considered and created for the language definition phase

## Contents
| File | Activity |
|---|---|
| `Language_Definition.md` | Summary: choices, qualitative evaluation tables, raw → cleaned column mapping, results |
| `Language_Resource_Table.csv` | Final language terms (etypes, object properties, data properties) and their alignment to the Language Teleontology / UKC |
| `TT_Language.ttl` | Domain language as OWL (open in Protégé) |
| `Cleaned Data/` | Cleaned GTFS, one CSV per etype + `cleaning_report.txt` |
| `scripts/` | `build_language.py` (table + TTL), `clean_datasets.py` (Cleaned Data) |

## Checklist (from report Section 4 — Language Definition)
- [x] Fix language terms for etypes, object properties, data properties (from Phase 1)
- [x] Align each term to a parent lexical-semantic concept in the Language Teleontology (UKC)
- [x] Enrich the Language Teleontology where no parent concept exists (document each addition)
- [x] Data layer: dataset filtering / cleaning / formatting; dataset feature labels aligned to LTLO terms
- [x] Naming consistency (camelCase, `has` prefix for object properties, singular names)
- [x] Qualitative evaluation: terms initially / finally considered / aligned, per etype, object property, data property (tables)
- [x] Changes back-propagated to Purpose Definition, if any
- [ ] LLM remarks + Appendix A questionnaire
- [ ] Every ConceptID / link opened and verified by a team member (never taken from an LLM)

## From lecture L17 (added 2026-12-08)
- [~] Choose the LTLO: UKC used directly; re-check against the course Drive LTLO when downloaded
- [~] Language OWL in Protégé (TT_Language.ttl generated; open in Protégé + screenshots): IRI `http://knowdive.disi.unitn.it/etype#<Term>`, `rdfs:label`, `rdfs:comment` = gloss + `(UKC-<id>)` or custom id
- [x] Rename GTFS columns to the language terms (e.g. `route_short_name` → `short_name`, `trip_headsign` → `headsign`)
- [x] Apply cleaning decisions D-04, D-05, D-09, D-11 (remap obsolete ISTAT codes, swap lat/lon back, prefix GTFS ids)
- [x] Rename ER relations to the `has_` style (`belongsTo` → `has_route`, ...)
