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
    %% Key attribute additions/updates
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
    HEALTH_FACILITY {
        string facilityId PK
        string name
        string address
        string cap
        float latitude
        float longitude
        boolean isHospitalOverlapCandidate
    }
    DISPENSARY {
        string facilityId PK "FK to Health Facility"
        string dispensaryCategory
        string dispensaryType
        string vatId
        date startDate
        string hamlet
    }
    CONTACT_INFORMATION {
        string contactId PK
        string facilityId FK
        string phone
        string fax
        string email
        string website
        boolean emailRedacted
    }
    CAPACITY_STATISTICS {
        string facilityId FK
        string serviceCode FK
        string careSetting
        int referenceYear
        int numBeds
        int numUsers
        int numAdmissions "nullable (residential only)"
        int numDischarges "nullable (residential only)"
        int numAssistanceDays
    }

    %% Changed cardinality (T4 & T5_riabilitazione have no management type)
    HEALTH_FACILITY }o--o| MANAGEMENT_TYPE : has_management_type
```
