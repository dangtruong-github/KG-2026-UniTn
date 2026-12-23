# Domain and Context

Funnel approach (Lecture 15): **Domain → Context → Personas & Use Cases → Competency Questions**.

> **Scope of this repository (D-21, 2026-12-09).** The group project *Territory and Transportation* is split
> between two team members, each working in their own repository:
> - **Territory**: this repository (municipalities, demographics, and health facilities in Trentino).
> - **Transportation**: public transport network of Trentino, done by a teammate.
>
> The two KGs will be merged at the end. The planned joins are:
> - `Stop has_municipality Municipality` (0..1), computed by point-in-polygon from stop coordinates and the municipality's 6-digit ISTAT code;
> - `HealthFacility has_nearest_stop Stop`, computed from WGS84 coordinates using the teammate's stop keys (`U_<stop_id>` / `E_<stop_id>`).

## Informal purpose (from KG-26 project proposal no. 1)
> The purpose of this project is to engineer a Knowledge Graph which models different geographical
> features, civic facilities and modes and facilities to commute within a territory (e.g., Trentino)
> based on a precise set of user queries and requirements, namely, Competency Questions (CQs),
> which the Knowledge Graph can answer.

## Refined purpose of the Territory part (after Information Gathering)
A Knowledge Graph of the **administrative territory and healthcare infrastructure of Trentino**. It covers:
- municipalities, their administrative boundaries, ISTAT codes, and resident population;
- health facilities (hospitals, pharmacies/dispensaries, residential and semi-residential care structures, and rehabilitation centers), their locations, specializations, management types, and capacity.

It lets residents, caregivers, visitors, and public health planners find:
- which health facilities and specialized care services exist in a given municipality;
- which hospital or pharmacy is nearest to a given location or municipality;
- where service gaps exist (municipalities with no health facilities or specific care services, and how many residents are affected) and what the regional care capacity is.

## Domain of interest
Administrative territory and healthcare infrastructure in Trentino.

## Context
| Dimension | Boundary |
|---|---|
| Geographical | Municipalities of the Autonomous Province of Trento (Trentino), defined by official ISTAT administrative boundaries and WGS84 coordinates for point-based health facilities. |
| Temporal | Static snapshot based on the latest available Open Data Trentino healthcare datasets and ISTAT municipal/demographic records (`[TBD: insert exact reference year(s) after Information Gathering]`). Real-time availability (e.g., live ER wait times, appointment slots) is excluded. |
| Domain | Municipalities (boundaries and demographics) and healthcare facilities (hospitals, pharmacies/parapharmacies, residential/semi-residential care structures, rehabilitation facilities). Excluded: natural geographical features such as lakes and mountains (D-02, D-03); non-health civic facilities such as schools; public transport networks and timetables, which belong to the Transportation part (D-21). |

Decision ids (D-xx) refer to `../PROCESS_LOG.md`.
