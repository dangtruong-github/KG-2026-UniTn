In this directory you have store all the material considered and created for the knowledge definition phase

## Contents
| Folder / file | Activity |
|---|---|
| `Protege/` | Teleology (TLO) `.owl` files built in Protégé, screenshots |
| `Alignment_Table.csv` | Alignment of etypes and properties to the Knowledge Teleontology (KTLO) |

## Checklist (from report Section 5 — Knowledge Definition)
- [ ] Teleology definition: compose the provided ontology fragments (GTFS, Geospatial, Time, schema.org ...); enrich or create fragments where needed
- [ ] Align etypes, object properties, data properties to their parents in the KTLO; add free etypes / properties where needed
- [ ] Every object property has domain and range; every data property has a datatype
- [ ] IRIs follow `http://knowdive.disi.unitn.it/etype#`
- [ ] Data layer: datasets cleaned and formatted following the knowledge layer shape
  (what the dataset is about → etype; attributes → data properties; links between datasets → object properties; datatypes → data property datatypes)
- [ ] Qualitative evaluation: etypes / object properties / data properties initially, finally, from fragments, aligned to KTLO (tables)
- [ ] Changes back-propagated to Purpose / Language Definition, if any
- [ ] LLM remarks + Appendix A questionnaire

## From lecture L19 (added 2026-12-08)
- [ ] Etypes under `owl:Thing`; `rdfs:isDefinedBy` → the schema.org term used for the alignment
- [ ] Final teleology is flat (leaf etypes only, parent properties pushed down)
- [ ] Choose datatypes for GTFS times (string vs xsd:time, D-14) and booleans of the service calendar
