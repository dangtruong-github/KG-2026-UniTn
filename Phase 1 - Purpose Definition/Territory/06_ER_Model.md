# ER Model

Colour convention from Lecture 15: **Common = blue, Core = green, Contextual = red**.
Redraw this model with the colours (e.g., draw.io) and export it as `ER_Model.png` for the report.

Scope: Territory part only (D-21).

| Focus | Entities |
|---|---|
| Common | Municipality |
| Core | Health Facility, Hospital, Dispensary, Care Structure, Rehabilitation Structure |
| Contextual | Contact Information, Care Service, Management Type, Population Statistics, Capacity Statistics |

```mermaid
erDiagram
    MUNICIPALITY {
        string istatCode PK
        string name
        string province
        string geometry
        float centroidLat
        float centroidLon
    }
    HEALTH_FACILITY {
        string facilityId PK
        string name
        string address
        string cap
        float latitude
        float longitude
    }
    HOSPITAL {
        string facilityId PK "FK to Health Facility"
        string aslCode
        string hospitalType
    }
    DISPENSARY {
        string facilityId PK "FK to Health Facility"
        string dispensaryType
        string vatId
        date startDate
    }
    CARE_STRUCTURE {
        string facilityId PK "FK to Health Facility"
        string careType
    }
    REHABILITATION_STRUCTURE {
        string facilityId PK "FK to Health Facility"
        string aslCode
    }
    CONTACT_INFORMATION {
        string contactId
        string facilityId FK
        string phone
        string email
        string website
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
        string istatCode FK
        int referenceYear
        int residentPopulation
    }
    CAPACITY_STATISTICS {
        string facilityId FK
        string serviceCode FK
        int referenceYear
        int numBeds
        int numUsers
        int numAdmissions
        int numDischarges
        int numAssistanceDays
    }

    HEALTH_FACILITY          }o--|| MUNICIPALITY             : has_municipality
    HOSPITAL                 |o--|| HEALTH_FACILITY          : subClassOf
    DISPENSARY               |o--|| HEALTH_FACILITY          : subClassOf
    CARE_STRUCTURE           |o--|| HEALTH_FACILITY          : subClassOf
    REHABILITATION_STRUCTURE |o--|| HEALTH_FACILITY          : subClassOf
    HEALTH_FACILITY          ||--o| CONTACT_INFORMATION      : has_contact_information
    HEALTH_FACILITY          }o--o{ CARE_SERVICE             : has_care_service
    HEALTH_FACILITY          }o--|| MANAGEMENT_TYPE          : has_management_type
    MUNICIPALITY             ||--o{ POPULATION_STATISTICS    : has_population_statistics
    CARE_STRUCTURE           ||--o{ CAPACITY_STATISTICS      : has_capacity_statistics
    CAPACITY_STATISTICS      }o--o| CARE_SERVICE             : has_care_service