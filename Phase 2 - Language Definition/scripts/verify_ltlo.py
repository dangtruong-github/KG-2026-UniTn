#!/usr/bin/env python3
"""Read-only verifier for LTLO-KG.owl against local territory/transportation artifacts."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, deque
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, OWL, RDF, RDFS, URIRef, XSD
from rdflib.collection import Collection
from rdflib.util import guess_format

SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
DCT = Namespace("http://purl.org/dc/terms/")
DC = Namespace("http://purl.org/dc/elements/1.1/")

BUILTIN_NS = (str(RDF), str(RDFS), str(OWL), str(XSD))
LABEL_PREDS = (RDFS.label, SKOS.prefLabel, SKOS.altLabel)
DESC_PREDS = (RDFS.comment, SKOS.definition, DCT.description, DC.description)
STOPWORDS = {"has", "is", "of", "the", "a", "an", "ltlo", "id", "val", "value"}


def load_graph(path: Path) -> Graph:
    if not path.exists():
        raise FileNotFoundError(f"Graph file not found: {path}")
    candidates: list[str] = []
    guessed = guess_format(str(path))
    if guessed:
        candidates.append(guessed)
    for fmt in ("xml", "turtle", "n3", "nt", "json-ld"):
        if fmt not in candidates:
            candidates.append(fmt)

    last_err: Exception | None = None
    for fmt in candidates:
        g = Graph()
        try:
            g.parse(str(path), format=fmt)
            return g
        except Exception as exc:  # try next RDF syntax
            last_err = exc
    raise RuntimeError(f"Failed to parse {path} with formats {candidates}: {last_err}")


def local_name(uri: URIRef | str) -> str:
    return re.split(r"[#/]", str(uri).rstrip("#/"))[-1]


def qname_or_local(g: Graph, node) -> str:
    if isinstance(node, URIRef):
        try:
            return g.namespace_manager.qname(node)
        except Exception:
            return local_name(node)
    return str(node)


def detect_ltlo_ns(g: Graph) -> str | None:
    ns_list = [(p, str(ns)) for p, ns in g.namespaces()]
    for prefix, ns in ns_list:
        if prefix.lower() == "ltlo":
            return ns
    for _, ns in ns_list:
        if "ltlo" in ns.lower():
            return ns
    counts: Counter[str] = Counter()
    for s in g.subjects():
        if isinstance(s, URIRef) and "ltlo" in str(s).lower():
            uri = str(s)
            base = uri[: uri.rfind("#") + 1] if "#" in uri else uri[: uri.rfind("/") + 1]
            if base:
                counts[base] += 1
    return counts.most_common(1)[0][0] if counts else None


def render_expr(g: Graph, node, stack: frozenset = frozenset()) -> str:
    if node in stack:
        return "<cycle>"
    if isinstance(node, URIRef):
        return qname_or_local(g, node)
    if isinstance(node, Literal):
        return repr(str(node))
    if not isinstance(node, BNode):
        return str(node)

    next_stack = stack | {node}
    for list_pred, op in ((OWL.unionOf, " OR "), (OWL.intersectionOf, " AND ")):
        head = g.value(node, list_pred)
        if head is not None:
            try:
                members = [render_expr(g, m, next_stack) for m in Collection(g, head)]
                return "(" + op.join(members) + ")"
            except Exception:
                return f"_:malformed_list({str(node)[:8]})"

    one_of = g.value(node, OWL.oneOf)
    if one_of is not None:
        try:
            members = [render_expr(g, m, next_stack) for m in Collection(g, one_of)]
            return "{" + ", ".join(members) + "}"
        except Exception:
            return f"_:malformed_enum({str(node)[:8]})"

    comp = g.value(node, OWL.complementOf)
    if comp is not None:
        return f"NOT({render_expr(g, comp, next_stack)})"

    on_prop = g.value(node, OWL.onProperty)
    if on_prop is not None:
        parts = [f"on {qname_or_local(g, on_prop)}"]
        for pred, kw in (
            (OWL.someValuesFrom, "some"),
            (OWL.allValuesFrom, "only"),
            (OWL.hasValue, "value"),
            (OWL.onClass, "onClass"),
            (OWL.onDataRange, "onDataRange"),
            (OWL.qualifiedCardinality, "exactly"),
            (OWL.cardinality, "exactly"),
            (OWL.minQualifiedCardinality, "min"),
            (OWL.minCardinality, "min"),
            (OWL.maxQualifiedCardinality, "max"),
            (OWL.maxCardinality, "max"),
        ):
            val = g.value(node, pred)
            if val is not None:
                parts.append(f"{kw} {render_expr(g, val, next_stack)}")
        return "Restriction[" + " ".join(parts) + "]"

    return f"_:{str(node)[:8]}"


def get_texts(g: Graph, node: URIRef, preds: tuple[URIRef, ...], with_lang: bool = True) -> list[str]:
    out: list[str] = []
    for p in preds:
        for o in g.objects(node, p):
            if with_lang and isinstance(o, Literal) and o.language:
                out.append(f"{o}@{o.language}")
            else:
                out.append(str(o))
    return list(dict.fromkeys(out))


def super_properties(g: Graph, prop: URIRef) -> list[URIRef]:
    seen = {prop}
    order: list[URIRef] = []
    q: deque[URIRef] = deque([prop])
    while q:
        curr = q.popleft()
        for sup in g.objects(curr, RDFS.subPropertyOf):
            if isinstance(sup, URIRef) and sup not in seen:
                seen.add(sup)
                order.append(sup)
                q.append(sup)
    return order


def term_pattern(term: str) -> re.Pattern[str]:
    base = term.lower().strip()
    variants = {
        base,
        base.replace("_", " "),
        base.replace("_", "-"),
        base.replace("_", ""),
    }
    expanded = set(variants)
    for v in variants:
        if "centre" in v:
            expanded.add(v.replace("centre", "center"))
        if "center" in v:
            expanded.add(v.replace("center", "centre"))
    alts = "|".join(re.escape(v) for v in sorted(expanded, key=len, reverse=True))
    return re.compile(rf"(?<![a-zA-Z])(?:{alts})(?![a-zA-Z])", re.IGNORECASE)


def split_tokens(text: str) -> set[str]:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    raw = re.split(r"[^a-zA-Z0-9]+", spaced.lower())
    return {t for t in raw if t and t not in STOPWORDS and len(t) > 1}


def load_ttl_graphs(project_root: Path) -> tuple[dict[str, Graph], dict[str, str]]:
    graphs: dict[str, Graph] = {}
    errors: dict[str, str] = {}
    for ttl in sorted(project_root.glob("languages/*/TT_Language.ttl")):
        rel = ttl.relative_to(project_root).as_posix()
        try:
            graphs[rel] = load_graph(ttl)
        except Exception as exc:
            errors[rel] = str(exc)
    return graphs, errors


def check_terms(g: Graph, project_root: Path, terms: list[str]) -> dict:
    results: dict[str, dict] = {}
    text_files = sorted(
        list(project_root.glob("languages/**/*"))
        + list(project_root.glob("scripts/*.py"))
        + ([project_root / "info.md"] if (project_root / "info.md").exists() else [])
    )
    csv_files = sorted(project_root.glob("cleaned/*/*.csv"))

    for term in terms:
        pat = term_pattern(term)
        owl_hits: list[dict] = []
        owl_count = 0
        for s, p, o in g:
            s_hit = isinstance(s, URIRef) and pat.search(str(s))
            o_hit = (isinstance(o, URIRef) or isinstance(o, Literal)) and pat.search(str(o))
            if s_hit or o_hit:
                owl_count += 1
                if len(owl_hits) < 20:
                    owl_hits.append(
                        {
                            "s": qname_or_local(g, s),
                            "p": qname_or_local(g, p),
                            "o": qname_or_local(g, o) if isinstance(o, URIRef) else str(o)[:120],
                        }
                    )

        csv_hits: list[dict] = []
        for path in csv_files:
            rel = path.relative_to(project_root).as_posix()
            col_counts: Counter[str] = Counter()
            col_samples: dict[str, list[str]] = {}
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    for col, val in row.items():
                        if col is None or val is None:
                            continue
                        if pat.search(val):
                            col_counts[col] += 1
                            bucket = col_samples.setdefault(col, [])
                            if val not in bucket and len(bucket) < 5:
                                bucket.append(val[:100])
            for col, cnt in col_counts.items():
                csv_hits.append(
                    {"file": rel, "column": col, "rows": cnt, "samples": col_samples[col]}
                )

        file_hits: list[dict] = []
        for path in text_files:
            if not path.is_file() or path.suffix.lower() not in {".csv", ".ttl", ".md", ".json", ".py"}:
                continue
            rel = path.relative_to(project_root).as_posix()
            matches: list[dict] = []
            total = 0
            with path.open("r", encoding="utf-8", errors="replace") as f:
                for idx, line in enumerate(f, 1):
                    if pat.search(line):
                        total += 1
                        if len(matches) < 8:
                            matches.append({"line": idx, "text": line.strip()[:140]})
            if total:
                file_hits.append({"file": rel, "count": total, "samples": matches})

        results[term] = {
            "pattern": pat.pattern,
            "owl_found": owl_count > 0,
            "owl_triple_count": owl_count,
            "owl_hits": owl_hits,
            "cleaned_csv_hits": csv_hits,
            "project_file_hits": file_hits,
        }
    return results


def ttl_references(ttl_graphs: dict[str, Graph], uri: URIRef) -> dict[str, dict]:
    name = local_name(uri)
    refs: dict[str, dict] = {}
    for rel, tg in ttl_graphs.items():
        exact = sum(1 for s, p, o in tg if uri in (s, p, o))
        by_local = sum(
            1
            for s, p, o in tg
            if any(isinstance(x, URIRef) and local_name(x) == name for x in (s, p, o))
        )
        if exact or by_local:
            refs[rel] = {"exact_uri_triples": exact, "same_local_name_triples": by_local}
    return refs


def inspect_properties(
    g: Graph,
    ltlo_ns: str | None,
    prop_names: list[str],
    ttl_graphs: dict[str, Graph],
) -> dict:
    wanted = set(prop_names)
    all_props: set[URIRef] = set()
    for ptype in (OWL.DatatypeProperty, OWL.ObjectProperty, OWL.AnnotationProperty, RDF.Property):
        for s in g.subjects(RDF.type, ptype):
            if isinstance(s, URIRef):
                all_props.add(s)
    for p in g.predicates():
        if isinstance(p, URIRef):
            all_props.add(p)

    out: dict[str, dict] = {}
    for target in prop_names:
        if target not in wanted:
            continue
        exact_ltlo: list[URIRef] = []
        other_ns: list[URIRef] = []
        for p in sorted(all_props, key=str):
            if str(p).startswith(BUILTIN_NS):
                continue
            if local_name(p) == target:
                if ltlo_ns and str(p).startswith(ltlo_ns):
                    exact_ltlo.append(p)
                else:
                    other_ns.append(p)

        chosen = exact_ltlo if exact_ltlo else ([] if ltlo_ns else other_ns)
        entries = []
        for p in chosen:
            direct_dom = [render_expr(g, d) for d in g.objects(p, RDFS.domain)]
            direct_rng = [render_expr(g, r) for r in g.objects(p, RDFS.range)]
            inh_dom: dict[str, list[str]] = {}
            inh_rng: dict[str, list[str]] = {}
            for sup in super_properties(g, p):
                sd = [render_expr(g, d) for d in g.objects(sup, RDFS.domain)]
                sr = [render_expr(g, r) for r in g.objects(sup, RDFS.range)]
                if sd:
                    inh_dom[qname_or_local(g, sup)] = sd
                if sr:
                    inh_rng[qname_or_local(g, sup)] = sr

            subj_types: Counter[str] = Counter()
            obj_kinds: Counter[str] = Counter()
            samples: list[dict] = []
            abox_count = 0
            for s, o in g.subject_objects(p):
                abox_count += 1
                stypes = [qname_or_local(g, t) for t in g.objects(s, RDF.type)] or ["(untyped)"]
                for st in stypes:
                    subj_types[st] += 1
                if isinstance(o, Literal):
                    dt = qname_or_local(g, o.datatype) if o.datatype else (
                        f"rdf:langString@{o.language}" if o.language else "xsd:string(implicit)"
                    )
                    obj_kinds[dt] += 1
                elif isinstance(o, URIRef):
                    otypes = [qname_or_local(g, t) for t in g.objects(o, RDF.type)] or ["URIRef(untyped)"]
                    for ot in otypes:
                        obj_kinds[ot] += 1
                else:
                    obj_kinds["BNode"] += 1
                if len(samples) < 3:
                    samples.append({"s": qname_or_local(g, s), "o": str(o)[:80]})

            warnings: list[str] = []
            if not direct_dom and not inh_dom:
                warnings.append("No explicit direct or inherited rdfs:domain")
            if not direct_rng and not inh_rng:
                warnings.append("No explicit direct or inherited rdfs:range")

            entries.append(
                {
                    "uri": str(p),
                    "qname": qname_or_local(g, p),
                    "rdf_types": sorted({qname_or_local(g, t) for t in g.objects(p, RDF.type)}),
                    "labels": get_texts(g, p, LABEL_PREDS),
                    "comments": get_texts(g, p, DESC_PREDS),
                    "direct_domains": direct_dom,
                    "direct_ranges": direct_rng,
                    "inherited_domains": inh_dom,
                    "inherited_ranges": inh_rng,
                    "sub_properties": sorted(
                        qname_or_local(g, sp) for sp in g.subjects(RDFS.subPropertyOf, p)
                    ),
                    "inverse_of": [qname_or_local(g, inv) for inv in g.objects(p, OWL.inverseOf)],
                    "abox_triple_count": abox_count,
                    "abox_subject_types": dict(subj_types.most_common(10)),
                    "abox_object_kinds": dict(obj_kinds.most_common(10)),
                    "abox_samples": samples,
                    "ttl_references": ttl_references(ttl_graphs, p),
                    "warnings": warnings,
                }
            )

        out[target] = {
            "status": "OK" if entries else "MISSING",
            "matches": entries,
            "other_namespace_matches": [str(u) for u in other_ns],
        }
    return out


def collect_csv_headers(project_root: Path) -> list[tuple[str, str, set[str]]]:
    headers: list[tuple[str, str, set[str]]] = []
    for path in sorted(project_root.glob("cleaned/*/*.csv")):
        rel = path.relative_to(project_root).as_posix()
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            row = next(reader, None)
            if not row:
                continue
            for col in row:
                headers.append((rel, col, split_tokens(col)))
    return headers


def load_keywords(args: argparse.Namespace) -> list[str] | None:
    kws: list[str] = []
    if args.keywords:
        kws.extend(k.strip() for k in args.keywords if k.strip())
    if args.keywords_file:
        raw = args.keywords_file.read_text(encoding="utf-8")
        for chunk in re.split(r"[\r\n,]+", raw):
            c = chunk.strip()
            if c and not c.startswith("#"):
                kws.append(c)
    return list(dict.fromkeys(kws)) if kws else None


def audit_data_properties(
    g: Graph,
    ltlo_ns: str | None,
    keywords: list[str] | None,
    match_fields: set[str],
    project_root: Path,
    ttl_graphs: dict[str, Graph],
) -> dict:
    dt_props = sorted({s for s in g.subjects(RDF.type, OWL.DatatypeProperty) if isinstance(s, URIRef)}, key=str)
    if ltlo_ns:
        ltlo_dt = [p for p in dt_props if str(p).startswith(ltlo_ns)]
        ext_dt = [str(p) for p in dt_props if not str(p).startswith(ltlo_ns)]
    else:
        ltlo_dt = dt_props
        ext_dt = []

    typed_other = (
        {s for s in g.subjects(RDF.type, OWL.DatatypeProperty)}
        | {s for s in g.subjects(RDF.type, OWL.ObjectProperty)}
        | {s for s in g.subjects(RDF.type, OWL.AnnotationProperty)}
    )
    untyped_literal: list[str] = []
    for p in sorted({s for s in g.subjects(RDF.type, RDF.Property) if isinstance(s, URIRef)}, key=str):
        if p in typed_other or str(p).startswith(BUILTIN_NS):
            continue
        ranges = list(g.objects(p, RDFS.range))
        if any(str(r).startswith(str(XSD)) or r == RDFS.Literal for r in ranges):
            untyped_literal.append(str(p))

    headers = collect_csv_headers(project_root)
    artifact_texts: dict[str, str] = {}
    for p in sorted(
        list(project_root.glob("languages/**/*"))
        + list(project_root.glob("scripts/align_*.py"))
        + list(project_root.glob("scripts/build_language_*.py"))
    ):
        if p.is_file() and p.suffix.lower() in {".csv", ".ttl", ".md", ".py"}:
            artifact_texts[p.relative_to(project_root).as_posix()] = p.read_text(
                encoding="utf-8", errors="replace"
            )

    details: list[dict] = []
    for p in ltlo_dt:
        name = local_name(p)
        labels = get_texts(g, p, LABEL_PREDS, with_lang=False)
        comments = get_texts(g, p, DESC_PREDS, with_lang=False)
        hay_parts: list[str] = []
        if "name" in match_fields:
            hay_parts.append(name)
            hay_parts.append(re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name))
        if "label" in match_fields:
            hay_parts.extend(labels)
        if "comment" in match_fields:
            hay_parts.extend(comments)
        hay = " ".join(hay_parts).lower()

        matched_kws = [kw for kw in keywords if kw.lower() in hay] if keywords else None

        name_pat = re.compile(rf"(?<![a-zA-Z0-9_]){re.escape(name)}(?![a-zA-Z0-9_])", re.IGNORECASE)
        mentioned_in = [rel for rel, txt in artifact_texts.items() if name_pat.search(txt)]

        p_tokens = split_tokens(name)
        scored_cols = []
        for rel, col, c_tokens in headers:
            overlap = p_tokens & c_tokens
            if overlap:
                score = len(overlap) / max(len(p_tokens), 1)
                scored_cols.append((score, len(overlap), f"{rel}::{col}"))
        scored_cols.sort(key=lambda x: (-x[0], -x[1], x[2]))

        details.append(
            {
                "uri": str(p),
                "qname": qname_or_local(g, p),
                "local_name": name,
                "labels": get_texts(g, p, LABEL_PREDS),
                "comments": get_texts(g, p, DESC_PREDS),
                "domains": [render_expr(g, d) for d in g.objects(p, RDFS.domain)],
                "ranges": [render_expr(g, r) for r in g.objects(p, RDFS.range)],
                "abox_triple_count": sum(1 for _ in g.subject_objects(p)),
                "matched_keywords": matched_kws,
                "ttl_references": ttl_references(ttl_graphs, p),
                "mentioned_in_artifacts": mentioned_in,
                "candidate_csv_columns": [item[2] for item in scored_cols[:3]],
            }
        )

    omitted_by_kw = (
        [d for d in details if not d["matched_keywords"]] if keywords is not None else None
    )
    unreferenced = [
        d for d in details if not d["ttl_references"] and not d["mentioned_in_artifacts"]
    ]

    return {
        "total_ltlo_datatype_properties": len(details),
        "external_datatype_properties": ext_dt,
        "untyped_literal_rdf_properties": untyped_literal,
        "keywords_used": keywords,
        "match_fields": sorted(match_fields),
        "omitted_by_keyword_count": len(omitted_by_kw) if omitted_by_kw is not None else None,
        "omitted_by_keyword": omitted_by_kw,
        "unreferenced_in_repo_count": len(unreferenced),
        "unreferenced_in_repo": [d["qname"] for d in unreferenced],
        "all_properties": details,
    }


def print_summary(report: dict) -> None:
    meta = report["meta"]
    print(f"OWL: {meta['owl_path']} ({meta['triple_count']} triples)")
    print(f"Detected LTLO namespace: {meta['ltlo_namespace'] or 'NOT FOUND (fell back to local names)'}")
    if meta["ttl_load_errors"]:
        print(f"TTL parse warnings: {meta['ttl_load_errors']}")

    print("\n=== 1. Term checks ===")
    for term, res in report["terms"].items():
        status = "FOUND" if res["owl_found"] else "ABSENT"
        print(
            f"[{status} in OWL] {term}: {res['owl_triple_count']} OWL triples, "
            f"{len(res['cleaned_csv_hits'])} CSV cols, {len(res['project_file_hits'])} project files"
        )
        for hit in res["owl_hits"][:5]:
            print(f"  OWL: ({hit['s']}, {hit['p']}, {hit['o']})")
        for hit in res["cleaned_csv_hits"][:5]:
            print(f"  CSV: {hit['file']}::{hit['column']} ({hit['rows']} rows) e.g. {hit['samples'][:3]}")
        for hit in res["project_file_hits"][:5]:
            print(f"  FILE: {hit['file']} ({hit['count']} lines)")

    print("\n=== 2. Property domains/ranges ===")
    for name, res in report["properties"].items():
        print(f"[{res['status']}] {name}")
        for m in res["matches"]:
            print(f"  {m['qname']} ({', '.join(m['rdf_types']) or 'untyped'})")
            print(f"    direct domain : {m['direct_domains'] or '—'}")
            print(f"    direct range  : {m['direct_ranges'] or '—'}")
            if m["inherited_domains"]:
                print(f"    inh. domain   : {m['inherited_domains']}")
            if m["inherited_ranges"]:
                print(f"    inh. range    : {m['inherited_ranges']}")
            if m["abox_triple_count"]:
                print(
                    f"    ABox usage    : {m['abox_triple_count']} triples | "
                    f"subj={m['abox_subject_types']} | obj={m['abox_object_kinds']}"
                )
            if m["ttl_references"]:
                print(f"    TTL refs      : {m['ttl_references']}")
            for w in m["warnings"]:
                print(f"    WARN          : {w}")
        if res["other_namespace_matches"]:
            print(f"  other-ns matches: {res['other_namespace_matches']}")

    print("\n=== 3. LTLO DatatypeProperty audit ===")
    dp = report["data_properties"]
    print(f"Total LTLO owl:DatatypeProperty: {dp['total_ltlo_datatype_properties']}")
    if dp["untyped_literal_rdf_properties"]:
        print(f"Untyped literal rdf:Property (review!): {dp['untyped_literal_rdf_properties']}")
    if dp["omitted_by_keyword"] is not None:
        print(f"Omitted by keyword filter: {dp['omitted_by_keyword_count']}")
        for item in dp["omitted_by_keyword"]:
            print(
                f"  - {item['qname']} | domain={item['domains'] or '—'} | "
                f"range={item['ranges'] or '—'} | csv_hints={item['candidate_csv_columns'] or '—'}"
            )
    else:
        print("No --keywords/--keywords-file passed; showing repo-unreferenced properties instead:")
        print(f"Unreferenced in languages/ or align/build scripts ({dp['unreferenced_in_repo_count']}):")
        for qn in dp["unreferenced_in_repo"]:
            print(f"  - {qn}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--owl", type=Path, required=True, help="Path to external LTLO-KG.owl")
    ap.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Root of the project tree (default: parent of scripts/)",
    )
    ap.add_argument("--terms", nargs="+", default=["chemist", "community_centre"])
    ap.add_argument("--properties", nargs="+", default=["code", "type"])
    ap.add_argument("--keywords", nargs="*", help="Keyword filter terms used in alignment scripts")
    ap.add_argument("--keywords-file", type=Path, help="File with newline- or comma-separated keywords")
    ap.add_argument(
        "--match-fields",
        default="name,label,comment",
        help="Comma-separated fields for keyword filter: name,label,comment",
    )
    ap.add_argument("--expect-omitted", type=int, help="Fail (exit 1) if omitted count differs")
    ap.add_argument("--out", type=Path, help="Optional JSON report output path")
    args = ap.parse_args()

    owl_path = args.owl.resolve()
    project_root = args.project_root.resolve()
    match_fields = {f.strip() for f in args.match_fields.split(",") if f.strip()}
    keywords = load_keywords(args)

    g = load_graph(owl_path)
    ltlo_ns = detect_ltlo_ns(g)
    ttl_graphs, ttl_errors = load_ttl_graphs(project_root)

    report = {
        "meta": {
            "owl_path": str(owl_path),
            "project_root": str(project_root),
            "triple_count": len(g),
            "ltlo_namespace": ltlo_ns,
            "ttl_files_loaded": sorted(ttl_graphs.keys()),
            "ttl_load_errors": ttl_errors,
        },
        "terms": check_terms(g, project_root, args.terms),
        "properties": inspect_properties(g, ltlo_ns, args.properties, ttl_graphs),
        "data_properties": audit_data_properties(
            g, ltlo_ns, keywords, match_fields, project_root, ttl_graphs
        ),
    }

    print_summary(report)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nSaved JSON report to {args.out}")

    failed = False
    for name, res in report["properties"].items():
        if res["status"] != "OK":
            print(f"FAIL: required property '{name}' not found in LTLO-KG.owl", file=sys.stderr)
            failed = True
    if args.expect_omitted is not None:
        if keywords is None:
            print("FAIL: --expect-omitted requires --keywords or --keywords-file", file=sys.stderr)
            failed = True
        elif report["data_properties"]["omitted_by_keyword_count"] != args.expect_omitted:
            actual = report["data_properties"]["omitted_by_keyword_count"]
            print(
                f"FAIL: expected {args.expect_omitted} omitted data properties, got {actual}",
                file=sys.stderr,
            )
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())