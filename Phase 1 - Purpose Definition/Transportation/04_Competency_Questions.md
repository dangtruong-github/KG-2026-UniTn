# Competency Questions

Format follows the Lecture 15 example table. Every CQ was checked against the gathered data with
`Information Gathering/scripts/profile_datasets.py` (output in `Information Gathering/profiling/profiling_output.txt`).

Dataset: **D1** GTFS Trentino Trasporti (urbano + extraurbano).
Common entities (Municipality) belong to the Territory part of the group project (D-21). That is why the column is empty here.

## Final CQs

| CQ | Scenario | Persona | Competency Question | Common entities | Core entities | Contextual entities | Datasets | Data check |
|---|---|---|---|---|---|---|---|---|
| CQ1 | S1 | P1 | What types of public transport are available in Trentino? | | Route | Transport Mode | D1 | ✔ bus (163 routes), train (1), cable car (1) |
| CQ2 | S1, S3 | P1, P3 | Which routes serve a given stop (e.g., Trento. Autostaz. Dante)? | | Stop, Route | Trip, Stop Time | D1 | ✔ 26 routes |
| CQ3 | S1, S3 | P1, P3 | Which stops of a given route are wheelchair accessible? | | Stop, Route | Trip, Stop Time | D1 | ⚠ only urbano feed: 379 accessible stops, 39 routes |
| CQ4 | S1 | P1 | Which stops does a given route serve, and in which order? | | Stop, Route | Trip, Stop Time | D1 | ✔ e.g., railway: 38 stops Trento Ftm … Mezzana |
| CQ5 | S2 | P2 | Which stops are served by train? | | Stop, Route | Transport Mode, Trip, Stop Time | D1 | ✔ 38 stops (Trento–Malè–Mezzana only, D-07) |
| CQ6 | S2, S4 | P2, P4 | Which routes go directly (without transfer) from a given stop to another (e.g., Cles Ferrovia → Trento Ftm)? | | Stop, Route | Trip, Stop Time | D1 | ✔ R35, 25 trips |
| CQ7 | S2 | P2 | What are the first and last departure times from a given stop on weekdays? | | Stop | Trip, Stop Time, Service Calendar | D1 | ✔ Trento. Autostaz. Dante 05:53 / 21:07 |
| CQ8 | S2 | P2 | How long does a trip take between two given stops? | | Stop | Trip, Stop Time | D1 | ✔ Cles → Trento by train 60–77 min |
| CQ9 | S3, S4 | P3, P4 | Which routes serve a given stop on Sundays? | | Stop, Route | Trip, Stop Time, Service Calendar | D1 | ✔ 19 routes at Trento. Autostaz. Dante; 1,078 Sunday trips |
| CQ10 | S4 | P4 | Which trips depart from a given stop after a given time on Sundays? | | Stop, Route | Trip, Stop Time, Service Calendar | D1 | ✔ 86 departures after 10:00 at Trento. Autostaz. Dante |
| CQ11 | S4 | P4 | In which period is the timetable of a given route valid? | | Route | Trip, Service Calendar | D1 | ✔ 29 distinct periods, 2026-09-10 → 2027-06-25 |
| CQ12 | S5 | P5 | How many trips does each route run on a weekday? | | Route | Trip, Service Calendar | D1 | ✔ 152 routes; median 20, max 240 |
| CQ13 | S5 | P5 | Which stops are served by only one route? | | Stop, Route | Trip, Stop Time | D1 | ✔ 1,942 of 3,973 |
| CQ14 | S5 | P5 | Which stops have no service on Sundays? | | Stop | Trip, Stop Time, Service Calendar | D1 | ✔ 1,531 (weekly pattern only, D-15) |

## CQs initially considered and dropped or rewritten (for the qualitative evaluation)

The changes below come from two steps:
- **(1)** the first draft, 2026-11-11, which had 22 CQs;
- **(2)** the split of the project into Territory and Transportation, 2026-12-09 (D-21).

| Initial CQ | Outcome and reason |
|---|---|
| What natural places (like lakes or mountains) are near a town? *(proposal)* | (1) Dropped — no natural-feature dataset (D-02, D-03) |
| Which facilities (like schools or hospitals) are in a specific town? *(proposal)* | (1) Rewritten for health facilities → (2) moved to the Territory part |
| How can I travel from Trento to another town using public transport? *(proposal)* | (1) Rewritten as direct routes between municipalities → (2) rewritten at stop level as CQ6 |
| What is the closest stop to a given school? | (1) Rewritten for health facilities → (2) moved to the Territory part |
| Which agency operates a given route? | (1) Dropped — only one agency in the data (Trentino Trasporti) |
| Which lakes can be reached from Trento without changing line? | (1) Dropped — no natural-feature dataset |
| What is the elevation of a mountain near a given town? | (1) Dropped — no natural-feature dataset |
| Which schools or hospitals have no stop within N metres? | (1) Rewritten for health facilities → (2) moved to the Territory part |
| Which health facilities are located in a given municipality? | (2) Moved to the Territory part |
| Which is the nearest hospital to a given municipality? | (2) Moved to the Territory part |
| Which routes stop within 500 m of a given hospital? | (2) Moved — integration CQ, answerable after the merge |
| What is the nearest stop to a given health facility and how far is it? | (2) Moved — integration CQ, answerable after the merge |
| Which health facilities in a municipality offer a given type of care? | (2) Moved to the Territory part |
| How many stops and health facilities does each municipality have? | (2) Moved — integration CQ |
| How many residents live in municipalities without any health facility? | (2) Moved to the Territory part |
| Which municipalities are connected by train? | (2) Rewritten at stop level as CQ5 |
| Which stops are located in a given municipality? | (2) Dropped — needs municipalities (integration CQ after the merge) |
| Which stops in a given municipality are wheelchair accessible? | (2) Rewritten at route level as CQ3 |
| Which routes serve a given municipality on Sundays? | (2) Rewritten at stop level as CQ9 |
| Which municipalities have no public transport stop? | (2) Dropped — needs municipalities (integration CQ after the merge) |
| Which municipalities have no train stop? | (2) Dropped — needs municipalities (integration CQ after the merge) |

New CQs added in step (2):
- CQ4: ordered stops of a route;
- CQ8: travel time between two stops;
- CQ10: next departures after a given time;
- CQ11: validity period of the timetable;
- CQ12: trips per route;
- CQ13: stops served by only one route;
- CQ14: stops without Sunday service.

Unchanged: CQ1, CQ2 (formerly CQ6) and CQ7 (formerly CQ8).

## Notes
- CQ6 and CQ8 only cover direct trips. Transfers are not modelled.
- CQ12 uses the Monday pattern of `calendar.txt` as "a weekday".
- Integration CQs to answer together with the Territory KG after the merge:
  - stops in a municipality;
  - municipalities without stops or without a train stop;
  - nearest stop to a health facility;
  - routes near a hospital.
