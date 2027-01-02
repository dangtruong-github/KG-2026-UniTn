from pathlib import Path
import re
from rdflib import Graph, OWL, RDF, RDFS, URIRef

OWL_PATH = Path(
    "Phase 1 - Purpose Definition/knowledge_resources/KTLO-KG.owl"
)

g = Graph()
g.parse(OWL_PATH, format="xml")  # change to "turtle" if the file starts with @prefix

print(f"Total triples: {len(g)}")
print("Ontology IRI(s):", [str(o) for o in g.subjects(RDF.type, OWL.Ontology)])
print("Namespaces:")
for prefix, ns in sorted(g.namespaces()):
    if prefix:
        print(f"  {prefix}: {ns}")

# Includes Territory terms plus likely OpenStreetMap-style synonyms
KEYWORDS = [
    "municip", "comune", "admin", "city", "town", "village", "place", "boundary",
    "health", "medical", "hospital", "clinic", "doctor", "dispens", "pharmac",
    "care", "nursing", "rehab", "sanator", "service", "contact", "stat",
    "population", "capacity", "building", "point_of_interest", "poi",
    "name", "code", "ident", "lat", "lon", "coord", "address", "postal", "zip",
    "phone", "tel", "fax", "email", "mail", "web", "url", "vat", "area",
    "bed", "user", "patient", "admiss", "discharg", "year", "type", "manage",
]
pat = re.compile("|".join(KEYWORDS), re.IGNORECASE)

def short(uri):
    s = str(uri)
    return s.split("#")[-1] if "#" in s else s.rstrip("/").split("/")[-1]

def search(title, rdf_type, parent_pred):
    all_items = [s for s in g.subjects(RDF.type, rdf_type) if isinstance(s, URIRef)]
    print(f"\n=== {title} ({len(all_items)} total) ===")
    rows = []
    for s in all_items:
        local = short(s)
        labels = tuple(str(o) for o in g.objects(s, RDFS.label))
        comments = tuple(str(o) for o in g.objects(s, RDFS.comment))
        if pat.search(" ".join((local, *labels, *comments))):
            parents = tuple(short(p) for p in g.objects(s, parent_pred) if isinstance(p, URIRef))
            rows.append((local, labels, parents, str(s)))
    for local, labels, parents, uri in sorted(set(rows)):
        print(f"- {local} | labels={list(labels)} | parent={list(parents)}")
        print(f"    {uri}")

search("Classes (Etypes)", OWL.Class, RDFS.subClassOf)
search("Object Properties", OWL.ObjectProperty, RDFS.subPropertyOf)
search("Data Properties", OWL.DatatypeProperty, RDFS.subPropertyOf)