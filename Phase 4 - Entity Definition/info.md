In this directory you have store all the material considered and created for the entity definition phase

## Contents
| Folder | Activity |
|---|---|
| `Karma Models/` | Karma models / R2RML mappings, one per dataset |
| `RDF Output/` | Generated RDF (Turtle) per dataset and the merged KG |

## Checklist (from report Section 6 — Entity Definition)
- [ ] Per dataset: entity identification (unique identifiers, e.g., `stop_id`, ISTAT code) + data mapping in Karma
- [ ] Across datasets: entity matching between the two GTFS feeds (urbano / extraurbano) + mapping to the single teleontology
- [ ] Merge with the Territory KG of the teammate: Stop → Municipality (ISTAT code), HealthFacility → nearest Stop (stop id) (D-21)
- [ ] Load into GraphDB and visualise the graph
- [ ] Log every mapping problem and how it was solved
- [ ] Qualitative evaluation: entities initially / finally considered / modelled; KG changes across Karma iterations (table)
- [ ] Changes back-propagated to earlier phases, if any
- [ ] LLM remarks + Appendix A questionnaire

## From lecture L21 (added 2026-12-08)
- [ ] Identifier table Etype | Primary | Secondary (draft in PROCESS_LOG, 2026-12-08)
- [ ] In Karma, set the identifier column as **uri of Class** (radio selected) — otherwise blank nodes
- [ ] Export both the R2RML model (.ttl) and the RDF (.ttl) per dataset
- [ ] Karma tricks: resave in Protégé to fix prefixes; drop `rdf:type` / annotation properties before import
- [ ] GraphDB checks: Class relationships, Class hierarchy, Visual graph (screenshots for the report)
