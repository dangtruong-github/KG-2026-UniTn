# ER Model

Colour convention from Lecture 15: **Common = blue, Core = green, Contextual = red**.
Redraw this model with the colours (e.g., draw.io) and export it as `ER_Model.png` for the report.

Scope: Transportation part only (D-21).

| Focus | Entities |
|---|---|
| Common | — (Municipality is in the Territory part; see "Integration point" below) |
| Core | Stop, Route |
| Contextual | Transport Mode, Trip, Stop Time, Service Calendar |

```mermaid
erDiagram
    STOP {
        string stopId PK
        string name
        float latitude
        float longitude
        boolean wheelchairBoarding
    }
    ROUTE {
        string routeId PK
        string shortName
        string longName
    }
    TRANSPORT_MODE {
        string routeTypeCode PK
        string name
    }
    TRIP {
        string tripId PK
        string headsign
        int directionId
    }
    STOP_TIME {
        string arrivalTime
        string departureTime
        int stopSequence
    }
    SERVICE_CALENDAR {
        string serviceId PK
        boolean monday
        boolean saturday
        boolean sunday
        date startDate
        date endDate
    }

    ROUTE           }o--|| TRANSPORT_MODE : has_transport_mode
    TRIP            }o--|| ROUTE : has_route
    TRIP            }o--|| SERVICE_CALENDAR : has_service_calendar
    STOP_TIME       }o--|| TRIP : has_trip
    STOP_TIME       }o--|| STOP : has_stop
```
(Service Calendar has all seven weekday flags; only three are drawn to keep the diagram small.)

## Modelling notes
- Relation names already follow the Phase 2 naming (`has_` + snake_case, D-16).
- Stop Time has no identifier of its own. It is identified by the set (trip, stop sequence).
- Transport Agency is not modelled: there is only one agency in the data.
- Stop Time times are strings `HH:MM:SS` because GTFS allows times after midnight such as `24:35:00` (D-14).

## Integration point with the Territory KG (after the merge)
- `Stop has_municipality Municipality` (0..1). It is computed by point-in-polygon from the stop coordinates and
  the municipality boundaries, using the ISTAT code as the key. Stops outside Trentino have none (D-06).
- `HealthFacility has_nearest_stop Stop`. It is computed from coordinates; the stop id is the key.
- Shared keys to agree on with the teammate:
  - stop ids `U_<stop_id>` / `E_<stop_id>`;
  - municipality ISTAT codes as 6-digit strings.
