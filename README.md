# KG-2026 — Territory and Transportation KG

Knowledge Graph project for the *Knowledge Graphs* course (UniTn, 2026), built following the **iTelos** methodology.
This repository follows the structure of the official template
[`KG-2026-UniTn-ProjectGitRepoTemplate`](https://github.com/mayukh-bagchi-research/KG-2026-UniTn-ProjectGitRepoTemplate).

## Project Name
Territory and Transportation (KG-26 Project Proposal no. 1) — **Transportation part**

> The group project is split in two (D-21, 2026-12-09):
> - **Transportation** (public transport network of Trentino, GTFS): this repository.
> - **Territory** (municipalities, health facilities): done by a teammate in a separate repository.
>
> The two KGs are merged at the end via the stop ids (`U_`/`E_` + `stop_id`) and the municipality ISTAT codes.

## Purpose (informal, as given in the project proposal)
Engineer a Knowledge Graph which models different geographical features, civic facilities and
modes and facilities to commute within a territory (Trentino), based on a precise set of
Competency Questions (CQs) that the Knowledge Graph can answer.

## Team
| Name | Matricola | Role |
|---|---|---|
| TODO | TODO | TODO |

## Repository structure
| Folder | Content |
|---|---|
| `Phase 1 - Purpose Definition` | Purpose formalization (domain, personas, scenarios, CQs, concept identification, ER model) and Information Gathering |
| `Phase 2 - Language Definition` | Language terms, alignment to the Language Teleontology (LTLO / UKC) |
| `Phase 3 - Knowledge Definition` | Teleology (TLO) built from reference fragments, alignment to the Knowledge Teleontology (KTLO), Protégé files |
| `Phase 4 - Entity Definition` | Entity identification, Karma mappings, RDF output |
| `Evaluation` | KG statistics, metrics, CQ → SPARQL queries and results |
| `Metadata` | Metadata for language, knowledge, data and KG resources |
| `Documentation` | Project report (LaTeX, KG-2026 template) and final presentation |

## Inputs / Outputs (from the project proposal)
- **Input (whole group project):** 3 datasets + Knowledge Teleontology (KTLO) + Reference Fragments + Language Teleontology (LTLO) + any other necessary data.
- **Output:** KG + Teleology (TLO) + Enriched Language and Knowledge Teleontology + Project Report.

## Tools
Protégé · Karma · GraphDB · Python (`.venv`, `requirements.txt`) · Overleaf (report)

## Process log
All steps, findings and decisions: `PROCESS_LOG.md`.

## LLM usage
LLM use must be documented and acknowledged (see `LLM_USAGE_LOG.md` and Appendix A of the report).

## Status
- [ ] Register the team and topic in the course Google Sheet
- [~] Phase 1 — Purpose Definition (GTFS gathered and profiled, 14 CQs, ER model)
- [~] Phase 2 — Language Definition (32 terms aligned to UKC, GTFS cleaned; Protégé check and report section pending)
- [ ] Phase 3 — Knowledge Definition
- [ ] Phase 4 — Entity Definition
- [ ] Merge with the Territory KG of the teammate
- [ ] Evaluation
- [ ] Metadata
- [ ] Report + presentation
