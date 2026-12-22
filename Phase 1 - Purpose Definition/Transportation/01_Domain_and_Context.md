# Domain and Context

Funnel approach (Lecture 15): **Domain → Context → Personas & Use Cases → Competency Questions**.

> **Scope of this repository (D-21, 2026-12-09).** The group project *Territory and Transportation* is split
> between two team members, each working in their own repository:
> - **Transportation**: this repository.
> - **Territory**: municipalities, health facilities, done by a teammate.
>
> The two KGs will be merged at the end. The planned join is
> Stop → Municipality, computed from the stop coordinates and the municipality's ISTAT code.

## Informal purpose (from KG-26 project proposal no. 1)
> The purpose of this project is to engineer a Knowledge Graph which models different geographical
> features, civic facilities and modes and facilities to commute within a territory (e.g., Trentino)
> based on a precise set of user queries and requirements, namely, Competency Questions (CQs),
> which the Knowledge Graph can answer.

## Refined purpose of the Transportation part (after Information Gathering)
A Knowledge Graph of the **public transport network of Trentino** operated by Trentino Trasporti. It covers:
- stops, routes and transport modes (bus, train, cable car);
- trips and their timetables, and the days on which they run.

It lets residents, students, visitors and planners find:
- which lines serve a stop and which stops a line serves;
- when and how long they can travel between two stops;
- which parts of the network are poorly served (few routes, no Sunday service).

## Domain of interest
Public mobility in Trentino.

## Context
| Dimension | Boundary |
|---|---|
| Geographical | Network of Trentino Trasporti (urban and extra-urban), including the stops of extra-urban lines just outside the province (D-06). |
| Temporal | GTFS timetable valid 2026-09-10 → 2027-06-08 (urbano) / 2027-06-25 (extraurbano). Only the weekly pattern is modelled (D-15). |
| Domain | Trentino Trasporti bus lines, the Trento–Malè–Mezzana railway and the Trento–Sardagna cable car. Excluded: Trenitalia trains (D-07); journey planning with transfers; municipalities and civic facilities, which belong to the Territory part (D-21). |

Decision ids (D-xx) refer to `../PROCESS_LOG.md`.
