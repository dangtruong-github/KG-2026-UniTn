# ER Model

Colour convention from Lecture 15: **Common = blue, Core = green, Contextual = red**.
Mermaid `erDiagram` does not reliably render per-entity fill colours across viewers; redraw this model with the colours below (e.g., in draw.io) and export it as `ER_Model.png` for the report.

Reunited from the split Territory and Transportation ER models (reversing the D-21 split of 2026-12-09). Scope covers all **17 entity types** (`1` Common + `7` Core + `9` Contextual), **`43` CQs** (`TCQ1–TCQ18`, `MCQ1–MCQ14`, `ICQ1–ICQ11`), and datasets `T1`–`T5` + `D1`.

## Entity Focus & Colour Key

| Focus | Diagram Colour | Count | Entities |
|---|---|---|---|
| **Common** | Blue | 1 | `Municipality` |
| **Core** | Green | 7 | `Health Facility`, `Hospital`, `Dispensary`, `Care Structure`, `Rehabilitation Structure`, `Stop`, `Route` |
| **Contextual** | Red | 9 | `Contact Information`, `Care Service`, `Management Type`, `Population Statistics`, `Capacity Statistics`, `Transport Mode`, `Trip`, `Stop Time`, `Service Calendar` |

## Merged ER Diagram (Mermaid)

```mermaid
erDiagram
    %% ===== COMMON (Blue) =====
    MUNICIPALITY {
        string istatCode PK
        string name
        string altName
        string province
        float areaKm2
        string geometry
        float centroidLat
        float centroidLon
        string wikidataId
        date referenceDate
    }

    %% ===== CORE — TERRITORY (Green) =====
    HEALTH_FACILITY {
        string facilityId PK
        string name
        string address
        string cap
        float latitude
        float longitude
        boolean hasCoordinates
        boolean isHospitalOverlapCandidate
    }
    HOSPITAL {
        string facilityId PK, FK
        string aslCode
        string hospitalTypeCode
        string vatId
    }
    DISPENSARY {
        string facilityId PK, FK
        string dispensaryCategory
        string dispensaryType
        string vatId
        date startDate
        string hamlet
    }
    CARE_STRUCTURE {
        string facilityId PK, FK
        string careType
        string managementTypeCode FK
        string vatId
    }
    REHABILITATION_STRUCTURE {
        string facilityId PK, FK
        string aslCode
    }

    %% ===== CONTEXTUAL — TERRITORY (Red) =====
    CONTACT_INFORMATION {
        string contactId PK
        string facilityId FK
        string phone
        string fax
        string email
        string website
        boolean emailRedacted
    }
    CARE_SERVICE {
        string serviceCode PK
        string serviceName
    }
    MANAGEMENT_TYPE {
        string managementTypeCode PK
        string label
    }
    POPULATION_STATISTICS {
        string istatCode PK, FK
        int referenceYear PK
        int residentPopulation
        int malePopulation
        int femalePopulation
    }
    CAPACITY_STATISTICS {
        string facilityId PK, FK
        string serviceCode PK, FK
        string careSetting PK
        int referenceYear PK
        int numBeds
        int numUsers
        int numAssistanceDays
        int numAdmissions
        int numDischarges
    }

    %% ===== CORE — TRANSPORTATION (Green) =====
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

    %% ===== CONTEXTUAL — TRANSPORTATION (Red) =====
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
        string tripId PK, FK
        int stopSequence PK
        string stopId FK
        string arrivalTime
        string departureTime
    }
    SERVICE_CALENDAR {
        string serviceId PK
        boolean monday
        boolean tuesday
        boolean wednesday
        boolean thursday
        boolean friday
        boolean saturday
        boolean sunday
        date startDate
        date endDate
    }

    %% ===== TERRITORY SUBTYPE HIERARCHY (IS-A, total & disjoint by source) =====
    HOSPITAL                 |o--|| HEALTH_FACILITY : is_a
    DISPENSARY               |o--|| HEALTH_FACILITY : is_a
    CARE_STRUCTURE           |o--|| HEALTH_FACILITY : is_a
    REHABILITATION_STRUCTURE |o--|| HEALTH_FACILITY : is_a

    %% ===== TERRITORY RELATIONSHIPS =====
    HEALTH_FACILITY       }o--|| MUNICIPALITY        : has_municipality
    HEALTH_FACILITY       ||--o| CONTACT_INFORMATION : has_contact_information
    HOSPITAL              }o--|| MANAGEMENT_TYPE     : has_management_type
    CARE_STRUCTURE        }o--|| MANAGEMENT_TYPE     : has_management_type
    CARE_STRUCTURE        }o--|{ CARE_SERVICE        : has_care_service
    POPULATION_STATISTICS }o--|| MUNICIPALITY        : has_municipality
    CAPACITY_STATISTICS   }o--|| CARE_STRUCTURE      : has_care_structure
    CAPACITY_STATISTICS   }o--|| CARE_SERVICE        : has_care_service
    CARE_STRUCTURE        |o--o| HOSPITAL            : hosted_by_hospital

    %% ===== TRANSPORTATION RELATIONSHIPS =====
    ROUTE     }o--|| TRANSPORT_MODE   : has_transport_mode
    TRIP      }o--|| ROUTE            : has_route
    TRIP      }o--|| SERVICE_CALENDAR : has_service_calendar
    STOP_TIME }o--|| TRIP             : has_trip
    STOP_TIME }o--|| STOP             : has_stop

    %% ===== CROSS-DOMAIN INTEGRATION RELATIONSHIPS =====
    STOP            }o--o| MUNICIPALITY : has_municipality
    HEALTH_FACILITY }o--o| STOP         : has_nearest_stop
```
