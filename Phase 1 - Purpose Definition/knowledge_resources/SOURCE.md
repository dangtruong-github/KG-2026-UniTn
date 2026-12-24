# Course knowledge resources (downloaded 2026-12-09)

Source: course Google Drive folder "KG Composable Fragments" (Lecture 13, project 1, "Knowledge resources"):
https://drive.google.com/drive/folders/1P6mqXZVkrJTMq8YcwsG_p9DXrcBjyjpp

| File | Drive file id | Size (bytes) | Parsed (rdflib) | Content |
|---|---|---|---|---|
| `LTLO-KG.owl` | 1rzHcSql8FBAGsNiTTJoHwM8hJk2F0Dmb | 532,875 | 4,739 triples | Language teleontology: 829 classes of OSM places (top class `openstreetmap_place`), 1 OP, 16 DP, labels + glosses, no UKC ids |
| `KTLO-KG.owl` | 10Lu7s5y9bZ-lumUBpHMM4f6XQhpUe1Sd | 536,564 | 4,775 triples | Same classes as LTLO, plus domains / ranges, and it imports `https://schema.org/` |
| `GTFS.n3` | 1ylaUUB1lBxxNrY2cIfH5lJSU349o-Jty | 35,262 | 544 triples | GTFS vocabulary `http://vocab.gtfs.org/terms#` (the same file as the LOV version 2014-10-27) |
| `time.n3` | 13Rk9WgERSgiYB_Ou7gjQtd1DPGYhCuyN | 61,850 | 1,048 triples | W3C OWL-Time: 20 classes, 33 OP, 25 DP |
| `place-schema-org.owl` | 1cDvr5Q2MejNbxPTSiCMn45DLv0r29sS_ | 43,892 | 405 triples | schema.org Place fragment (71 classes) |
| `intangible-schema-org.owl` | 1Pot4hSG-pMAQJ8skY9zAljt-VVrX-3YM | 182,199 | 1,382 triples | schema.org Intangible fragment (265 classes: Trip, BusTrip, TrainTrip, Schedule, DayOfWeek, …) |

Download URL pattern: `https://drive.usercontent.google.com/download?id=<id>&export=download`.
