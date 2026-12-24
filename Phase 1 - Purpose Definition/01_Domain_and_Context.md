# Domain and Context

Funnel approach (Lecture 15): **Domain → Context → Personas & Use Cases → Competency Questions**.

> **Scope — Merged Repository (reuniting the D-21 split of 2026-12-09).** This unified Phase 1 combines both parts of *Territory and Transportation*:
> - **Territory:** municipalities, demographics, and health facilities in Trentino.
> - **Transportation:** public transport network of Trentino operated by Trentino Trasporti.
>
> Cross-domain integration links:
> - `Stop has_municipality Municipality` (`0..1`), computed by point-in-polygon from WGS84 stop coordinates and the municipality's 6-digit ISTAT code (out-of-province extra-urban stops remain unlinked per D-06);
> - `HealthFacility has_nearest_stop Stop` (`0..1`), computed from WGS84 coordinates using feed-prefixed stop keys (`U_<stop_id>` / `E_<stop_id>`); `9` pharmacies lack coordinates, leaving `443/452` facilities geocoded.

## Informal purpose (from KG-26 project proposal no. 1)
> The purpose of this project is to engineer a Knowledge Graph which models different geographical
> features, civic facilities and modes and facilities to commute within a territory (e.g., Trentino)
> based on a precise set of user queries and requirements, namely, Competency Questions (CQs),
> which the Knowledge Graph can answer.

## Refined purpose (after Information Gathering)
A Knowledge Graph of the **administrative territory, healthcare infrastructure, and public transport network of Trentino**. It covers:
- municipalities, their administrative boundaries, ISTAT codes, and resident population;
- health facilities (hospitals, pharmacies/parapharmacies, residential and semi-residential care structures, outpatient/laboratory and other territorial structures, and rehabilitation centers), their locations, specializations, management types, and capacity;
- Trentino Trasporti stops, routes, and transport modes (bus, train, cable car), together with trips, timetables, and the weekly days on which they run.

It lets residents, students, caregivers, visitors, and public health/mobility planners find:
- which health facilities and specialized care services exist in a given municipality, and which hospital or pharmacy is nearest to a given location or municipality;
- which lines serve a stop, which stops a line serves, when and how long they can travel directly between two stops, and which parts of the network are poorly served (few routes, no Sunday service);
- where territory-wide service gaps exist (municipalities with no health facilities, specific care services, public transport stops, or train stops, and how many residents are affected), how health facilities connect to nearby stops and routes, and what the regional care capacity is.

## Domain of interest
Administrative territory, healthcare infrastructure, and public mobility in Trentino.

## Context
| Dimension | Boundary |
|---|---|
| Geographical | Municipalities of the Autonomous Province of Trento (`166` official ISTAT polygons in WGS84 / `EPSG:4326`), point-based health facilities with WGS84 coordinates (`443/452` geocoded; `9` pharmacies retained without coordinates), and the urban and extra-urban Trentino Trasporti network (`3,973` stops, including `102` extra-urban stops just outside the province per D-06). |
| Temporal | Multi-snapshot static baseline: ISTAT municipal boundaries `2026-01-01` (T1, `166` municipalities); ISTAT resident population `2025-01-01` (T2, `546,573` residents); APSS residential/semi-residential capacity statistics `2017` (T5, `5,012` residential beds + `434` semi-residential places = `5,446`); APSS facility registries (`T3`, `T4`, `T5_sanstrut`, `T5_riabilitazione`) as static open-data snapshots downloaded `2026-12-23` (HTTP `Last-Modified` `2018-05` to `2021-12`; see `Information Gathering/Sources.md` and `raw/download_manifest.json`); and Trentino Trasporti GTFS timetables (D1, `feed_version 20261111` urbano / `20261019` extraurbano) valid `2026-09-10` → `2027-06-08` (urbano) / `2027-06-25` (extraurbano), weekly pattern only (D-15). Real-time availability (e.g., live ER presence feed `STATOPS001`, live ER wait times, appointment slots) and `calendar_dates` exceptions are excluded. |
| Domain | Municipalities (boundaries and demographics), healthcare facilities (hospitals, pharmacies/parapharmacies, residential and semi-residential care structures, outpatient/laboratory and other territorial structures covered by `T5_sanstrut`, and rehabilitation center), and the Trentino Trasporti public transport network (bus lines, the Trento–Malè–Mezzana railway, the Trento–Sardagna cable car, stops, trips, timetables, and weekly service calendars). Excluded: natural geographical features such as lakes and mountains (D-02, D-03); non-health civic facilities such as schools; Trenitalia trains (D-07); journey planning with transfers; `calendar_dates` exceptions (D-15); real-time availability and appointment slots; deferred optional APSS feeds (`CONTASS001`, `PUNTIPREL001`). |

Decision ids (D-xx) refer to `../PROCESS_LOG.md`.