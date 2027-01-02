"""Validate and merge Phase 2 language artefacts for Territory and Transportation.

Reads both sibling build scripts (`build_language_territory.py` and
`build_language_transportation.py`) for their ontology constants and LTLO/subclass
mappings, loads both modules' JSON config directories (`terms_mappings.json`,
`ukc_mappings.json`, `oewn_mappings.json`), runs intra-module and cross-module
checks BEFORE writing anything, and emits the merged artefacts to `OUT_DIR`
(default: `languages/merged/`).

Cross-module checks performed before writing:
  1. Shared script constants parity (BASE, UKC_SEARCH, LTLO_NS, OWL_KIND, filenames, kind_labels).
  2. Intra-module validity (no TODOs, unique term names, ukc_ref/UKC ID parity,
     SUBCLASS_OF and LTLO stub integrity, duplicate ConceptID detection separating
     expected (E, O) range-noun sharing from unexpected collisions).
  3. Zero cross-module TTKG26-nn ID collisions (normalized by integer value).
  4. Shared-term parity (kind, custom flag, ConceptID, UKC concept_id, OEWN synset_id;
     warnings on gloss, ILI, query_lemma, and shared_ukc/reused_ukc list drift).
  5. Cross-module lemma consistency across overlapping UKC/OEWN keys.
  6. LTLO parent consistency (explicitly flags Territory `has_identifier -> ltlo:code`
     vs. Transportation D-26 exclusion via `--ltlo-code-policy`).
  7. Duplicate rdfs:label warnings and case-insensitive term name collision errors.

Outputs (in OUT_DIR, skipped with `--check-only`):
  Language_Resource_Table.csv   one row per unique merged term (10 cols default; 13 cols with --oewn)
  TT_Language.ttl               single owl:Ontology in Turtle (LF line endings)
  merge_report.json             JSON summary of checks, warnings, and merge counts

Intended repo path: scripts/merge_languages.py

Examples:
  python3 scripts/merge_languages.py --check-only
  python3 scripts/merge_languages.py --ltlo-code-policy drop-all
  python3 scripts/merge_languages.py --ltlo-code-policy drop-shared --report-json languages/merged/merge_report.json
  python3 scripts/merge_languages.py --ltlo-code-policy keep-territory --comment-style compact --module-col
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any

_HERE = Path(__file__).resolve().parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
DEFAULT_TERRITORY_DIR = DEFAULT_BASE_DIR / "languages" / "territory"
DEFAULT_TRANSPORTATION_DIR = DEFAULT_BASE_DIR / "languages" / "transportation"
DEFAULT_OUT_DIR = DEFAULT_BASE_DIR / "languages" / "merged"
DEFAULT_TERRITORY_SCRIPT = _HERE / "build_language_territory.py"
DEFAULT_TRANSPORTATION_SCRIPT = _HERE / "build_language_transportation.py"

TTKG_RE = re.compile(r"^TTKG26-(\d+)$")
KIND_ORDER = {"E": 0, "O": 1, "D": 2}
MODULE_NAMES = ("territory", "transportation")


@dataclass
class ModuleData:
    name: str
    data_dir: Path
    script_path: Path
    mod: ModuleType
    terms: list[dict[str, Any]]
    kind_labels: dict[str, str]
    ukc_map: dict[str, dict[str, Any]]
    ukc_fetch_date: str
    team_verified_date: str | None
    shared_ids: set[str]
    oewn_map: dict[str, dict[str, Any]]
    oewn_lexicon: str
    oewn_home: str
    ltlo_parents: dict[str, tuple[str, str]]
    ltlo_dp_parents: dict[str, tuple[str, str]]
    ltlo_subclass_of: dict[str, str]
    ltlo_labels: dict[str, str]
    subclass_of: dict[str, str]


@dataclass
class AuditReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def note(self, msg: str) -> None:
        self.notes.append(msg)


def load_python_module(path: Path, mod_name: str) -> ModuleType:
    if not path.is_file():
        raise FileNotFoundError(f"Missing build script: {path}")
    spec = importlib.util.spec_from_file_location(mod_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not create module spec for {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def extract_lemma(entry: dict[str, Any]) -> str:
    ref = entry["ukc_ref"]
    return entry.get("query_lemma") or (
        ref.split(" ", 2)[-1] if ref.startswith("parent") else ref
    )


def extract_ref_ukc_id(entry: dict[str, Any]) -> str | None:
    ref = entry["ukc_ref"]
    if ref.startswith("parent"):
        parts = ref.split(" ")
        if len(parts) >= 2 and parts[1].startswith("UKC-"):
            return parts[1]
        return None
    return entry["concept_id"]


def label_from_term(term: str) -> str:
    if "_" in term:
        return term.replace("_", " ")
    out = ""
    for i, ch in enumerate(term):
        out += (" " + ch.lower()) if ch.isupper() and i else ch.lower()
    return out


def escape_ttl(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r\n", " ")
        .replace("\n", " ")
        .replace("\r", " ")
    )


def normalize_ttkg_id(cid: str) -> int | None:
    m = TTKG_RE.match(cid)
    return int(m.group(1)) if m else None


def join_unique(values: list[str], sep: str = "; ") -> str:
    seen: list[str] = []
    for raw in values:
        item = raw.strip()
        if item and item not in seen:
            seen.append(item)
    return sep.join(seen)


def load_module_data(name: str, data_dir: Path, script_path: Path) -> ModuleData:
    mod = load_python_module(script_path, f"_build_lang_{name}")
    loaded = mod.load_inputs(data_dir)
    if len(loaded) == 8:
        (
            terms,
            kind_labels,
            ukc_map,
            ukc_fetch_date,
            shared_ids,
            oewn_map,
            oewn_lexicon,
            oewn_home,
        ) = loaded
        team_verified_date = None
    elif len(loaded) == 9:
        (
            terms,
            kind_labels,
            ukc_map,
            ukc_fetch_date,
            team_verified_date,
            shared_ids,
            oewn_map,
            oewn_lexicon,
            oewn_home,
        ) = loaded
    else:
        raise ValueError(
            f"Unexpected return tuple length ({len(loaded)}) from {script_path.name}.load_inputs()"
        )

    return ModuleData(
        name=name,
        data_dir=data_dir,
        script_path=script_path,
        mod=mod,
        terms=terms,
        kind_labels=kind_labels,
        ukc_map=ukc_map,
        ukc_fetch_date=ukc_fetch_date,
        team_verified_date=team_verified_date,
        shared_ids=set(shared_ids),
        oewn_map=oewn_map,
        oewn_lexicon=oewn_lexicon,
        oewn_home=oewn_home,
        ltlo_parents=dict(getattr(mod, "LTLO_PARENTS", {})),
        ltlo_dp_parents=dict(getattr(mod, "LTLO_DP_PARENTS", {})),
        ltlo_subclass_of=dict(getattr(mod, "LTLO_SUBCLASS_OF", {})),
        ltlo_labels=dict(getattr(mod, "LTLO_LABELS", {})),
        subclass_of=dict(getattr(mod, "SUBCLASS_OF", {})),
    )


def format_oewn_ili(oewn: dict[str, Any]) -> str:
    if oewn.get("ili_id") is not None:
        return str(oewn["ili_id"])
    if oewn.get("is_oewn_native"):
        return "none (OEWN-native)"
    return "none"


def build_module_verified_by(
    m: ModuleData,
    entry: dict[str, Any],
    ukc: dict[str, Any],
    oewn: dict[str, Any],
    lemma: str,
    include_oewn: bool,
) -> str:
    custom = bool(entry["custom"])
    resolved_cid = entry["concept_id"] if custom else ukc["concept_id"]
    resolved_ukc_parent = ukc["concept_id"] if custom else resolved_cid
    ukc_lemma = ukc["matched_lemma"]
    ukc_via = f" via '{ukc_lemma}'" if ukc_lemma.lower() != lemma.lower() else ""
    ukc_prov = ukc.get("provenance_id")
    ukc_prov_note = f", prov={ukc_prov}" if ukc_prov is not None and ukc_prov != 1 else ""

    if m.name == "transportation" and m.team_verified_date:
        base_ver = (
            f"Team ({m.team_verified_date}); ids found with the UKC API and the en-word.net API ({m.ukc_fetch_date})"
            if include_oewn
            else f"Team ({m.team_verified_date}); ids found with the UKC API ({m.ukc_fetch_date})"
        )
        extras = []
        if ukc_prov_note:
            extras.append(ukc_prov_note.lstrip(", "))
        if ukc_via:
            extras.append(f"UKC{ukc_via}")
        return f"{base_ver} ({'; '.join(extras)})" if extras else base_ver

    if not custom and resolved_cid in m.shared_ids:
        ukc_status = f"Reused/shared; confirmed live in UKC API ({m.ukc_fetch_date})"
    elif custom and resolved_ukc_parent in m.shared_ids:
        ukc_status = f"Parent {resolved_ukc_parent} reused/shared; confirmed live in UKC API ({m.ukc_fetch_date})"
    elif not custom:
        ukc_status = f"Verified in UKC API ({m.ukc_fetch_date}{ukc_prov_note}){ukc_via}"
    else:
        ukc_status = f"Parent {resolved_ukc_parent}{ukc_via} verified in UKC API ({m.ukc_fetch_date}{ukc_prov_note})"

    if not include_oewn:
        return ukc_status

    oewn_id = oewn["synset_id"]
    oewn_lemma = oewn["matched_lemma"]
    via = f" via '{oewn_lemma}'" if oewn_lemma.lower() != lemma.lower() else ""
    oewn_status = (
        f"Parent {oewn_id}{via} verified in OEWN ({m.oewn_lexicon})"
        if custom
        else f"Verified in OEWN ({m.oewn_lexicon}){via}"
    )
    return f"{ukc_status}; {oewn_status}"


def run_checks_and_resolve(
    terr: ModuleData,
    tran: ModuleData,
    ltlo_code_policy: str,
    prefer_shared: str,
    strict_ids: bool,
    report: AuditReport,
) -> tuple[
    dict[str, dict[str, Any]],
    dict[str, tuple[str, str]],
    dict[str, tuple[str, str]],
    dict[str, str],
    dict[str, str],
    dict[str, str],
    list[str],
    dict[str, Any],
]:
    modules = (terr, tran)

    # 1. Script constant parity
    for attr in ("BASE", "UKC_SEARCH", "LTLO_NS", "OWL_KIND", "TERMS_FILE", "UKC_FILE", "OEWN_FILE"):
        v_terr = getattr(terr.mod, attr, None)
        v_tran = getattr(tran.mod, attr, None)
        if v_terr != v_tran:
            report.error(
                f"Constant mismatch for {attr}: territory={v_terr!r} vs transportation={v_tran!r}"
            )
    if terr.kind_labels != tran.kind_labels:
        report.error(
            f"kind_labels mismatch: territory={terr.kind_labels!r} vs transportation={tran.kind_labels!r}"
        )

    # 2. Intra-module validation
    term_maps: dict[str, dict[str, dict[str, Any]]] = {}
    ttkg_usage: dict[int, list[tuple[str, str, str]]] = defaultdict(list)

    for m in modules:
        by_term: dict[str, dict[str, Any]] = {}
        by_lower: dict[str, str] = {}
        by_cid: dict[str, list[tuple[str, str]]] = defaultdict(list)
        placeholder_terms: list[str] = []

        for entry in m.terms:
            tname = entry["term"]
            kind = entry["kind"]
            cid = entry["concept_id"]
            custom = bool(entry["custom"])
            lemma = extract_lemma(entry)
            ukc = m.ukc_map[lemma]
            oewn = m.oewn_map[lemma]

            if tname in by_term:
                report.error(f"[{m.name}] Duplicate term name: {tname!r}")
                continue
            low = tname.lower()
            if low in by_lower and by_lower[low] != tname:
                report.error(
                    f"[{m.name}] Case-insensitive term collision: {by_lower[low]!r} vs {tname!r}"
                )
            by_lower[low] = tname
            by_term[tname] = entry

            # Fail only when the actual mapping files remain unresolved (or a custom term lacks TTKG26-nn)
            if ukc["concept_id"] == "UKC-TODO":
                report.error(
                    f"[{m.name}] Unresolved UKC-TODO in ukc_mappings for term {tname!r} (lemma {lemma!r})"
                )
            if oewn["synset_id"] == "OEWN-TODO":
                report.error(f"[{m.name}] Unresolved OEWN-TODO on term {tname!r}")
            if custom and cid == "UKC-TODO":
                report.error(
                    f"[{m.name}] Custom term {tname!r} uses UKC-TODO instead of a TTKG26-nn ConceptID"
                )

            # Resolve preserved UKC-TODO placeholders from ukc_mappings.json (matches build_language_territory.py)
            resolved_cid = cid if custom else ukc["concept_id"]
            ref_ukc_id = extract_ref_ukc_id(entry)
            is_placeholder = (not custom and cid == "UKC-TODO") or ref_ukc_id == "UKC-TODO"
            if is_placeholder and ukc["concept_id"] != "UKC-TODO":
                placeholder_terms.append(tname)

            # Only compare concrete (non-placeholder) IDs in terms_mappings.json against ukc_mappings.json
            if ref_ukc_id is not None and ref_ukc_id != "UKC-TODO" and ref_ukc_id != ukc["concept_id"]:
                report.error(
                    f"[{m.name}] ukc_ref mismatch for {tname!r} ({lemma!r}): "
                    f"terms has {ref_ukc_id!r}, ukc_mappings has {ukc['concept_id']!r}"
                )
            if not custom and cid != "UKC-TODO" and cid != ukc["concept_id"]:
                report.error(
                    f"[{m.name}] Non-custom ConceptID mismatch for {tname!r}: "
                    f"terms has {cid!r}, ukc_mappings has {ukc['concept_id']!r}"
                )
            if custom and cid != "UKC-TODO" and not cid.startswith("TTKG26-"):
                report.warn(
                    f"[{m.name}] Custom term {tname!r} uses non-TTKG26 ConceptID {cid!r}"
                )

            by_cid[resolved_cid].append((tname, kind))

            ttkg_num = normalize_ttkg_id(resolved_cid)
            if ttkg_num is not None:
                ttkg_usage[ttkg_num].append((m.name, tname, resolved_cid))
            elif resolved_cid.startswith("TTKG26-"):
                report.error(f"[{m.name}] Malformed TTKG26 ID {resolved_cid!r} on term {tname!r}")

        if placeholder_terms:
            report.note(
                f"[{m.name}] Resolved {len(placeholder_terms)} preserved UKC-TODO placeholder(s) "
                f"from {m.mod.UKC_FILE}"
            )

        term_maps[m.name] = by_term

        # Intra-module duplicate ConceptID check
        for cid, items in sorted(by_cid.items()):
            if len(items) > 1:
                kinds = {k for _, k in items}
                desc = ", ".join(f"{t}({k})" for t, k in items)
                if not strict_ids and len(items) == 2 and kinds == {"E", "O"}:
                    report.warn(
                        f"[{m.name}] ConceptID {cid} shared by etype + object property pair: {desc} "
                        f"(use --strict-ids to fail)"
                    )
                else:
                    report.error(
                        f"[{m.name}] Duplicate ConceptID {cid} across terms: {desc}"
                    )

        # SUBCLASS_OF integrity
        for child, parent in sorted(m.subclass_of.items()):
            if child not in by_term or by_term[child]["kind"] != "E":
                report.error(f"[{m.name}] SUBCLASS_OF child {child!r} is missing or not an etype")
            if parent not in by_term or by_term[parent]["kind"] != "E":
                report.error(f"[{m.name}] SUBCLASS_OF parent {parent!r} is missing or not an etype")

        # LTLO_PARENTS / LTLO_DP_PARENTS integrity
        for tname in sorted(m.ltlo_parents):
            if tname not in by_term or by_term[tname]["kind"] != "E":
                report.error(f"[{m.name}] LTLO_PARENTS term {tname!r} is missing or not an etype")
        for tname in sorted(m.ltlo_dp_parents):
            if tname not in by_term or by_term[tname]["kind"] != "D":
                report.error(f"[{m.name}] LTLO_DP_PARENTS term {tname!r} is missing or not a data property")

    # 3. Cross-module TTKG26-nn collision check
    terr_ttkg_nums: set[int] = set()
    tran_ttkg_nums: set[int] = set()
    for num, usages in sorted(ttkg_usage.items()):
        mods_present = {mod_name for mod_name, _, _ in usages}
        raw_forms = {cid for _, _, cid in usages}
        if len(raw_forms) > 1:
            report.warn(
                f"TTKG26-{num:02d} uses inconsistent zero-padding: {sorted(raw_forms)}"
            )
        if "territory" in mods_present:
            terr_ttkg_nums.add(num)
        if "transportation" in mods_present:
            tran_ttkg_nums.add(num)
        if len(mods_present) > 1:
            desc = ", ".join(f"{mn}:{t}({cid})" for mn, t, cid in usages)
            report.error(f"Cross-module TTKG26-{num:02d} collision: {desc}")

    all_nums = sorted(terr_ttkg_nums | tran_ttkg_nums)
    gaps = (
        sorted(set(range(1, max(all_nums) + 1)) - set(all_nums))
        if all_nums
        else []
    )
    report.note(
        f"TTKG26 allocation: territory={len(terr_ttkg_nums)} IDs, "
        f"transportation={len(tran_ttkg_nums)} IDs, "
        f"combined={len(all_nums)} ({f'01..{max(all_nums):02d}' if all_nums else 'none'}), "
        f"gaps={[f'TTKG26-{g:02d}' for g in gaps]}"
    )

    # 4. Cross-module case-insensitive term collisions
    terr_lower = {t.lower(): t for t in term_maps["territory"]}
    tran_lower = {t.lower(): t for t in term_maps["transportation"]}
    for low in sorted(set(terr_lower) & set(tran_lower)):
        if terr_lower[low] != tran_lower[low]:
            report.error(
                f"Cross-module case-insensitive term collision: "
                f"territory:{terr_lower[low]!r} vs transportation:{tran_lower[low]!r}"
            )

    # 5. Cross-module UKC/OEWN lemma consistency
    for lemma in sorted(set(terr.ukc_map) & set(tran.ukc_map)):
        tu = terr.ukc_map[lemma]["concept_id"]
        ru = tran.ukc_map[lemma]["concept_id"]
        if tu != ru:
            report.error(
                f"UKC mapping conflict for lemma {lemma!r}: territory={tu} vs transportation={ru}"
            )
    for lemma in sorted(set(terr.oewn_map) & set(tran.oewn_map)):
        to = terr.oewn_map[lemma]["synset_id"]
        ro = tran.oewn_map[lemma]["synset_id"]
        if to != ro:
            report.error(
                f"OEWN mapping conflict for lemma {lemma!r}: territory={to} vs transportation={ro}"
            )
        t_ili = terr.oewn_map[lemma].get("ili_id")
        r_ili = tran.oewn_map[lemma].get("ili_id")
        if t_ili != r_ili:
            report.warn(
                f"OEWN ILI mismatch for lemma {lemma!r}: territory={t_ili!r} vs transportation={r_ili!r}"
            )

    # 6. Shared-term parity & SUBCLASS_OF merge
    shared_terms = sorted(set(term_maps["territory"]) & set(term_maps["transportation"]))
    shared_cids_actual: set[str] = set()
    for tname in shared_terms:
        te = term_maps["territory"][tname]
        re_ = term_maps["transportation"][tname]
        tl = extract_lemma(te)
        rl = extract_lemma(re_)

        if te["kind"] != re_["kind"]:
            report.error(
                f"Shared term {tname!r} kind mismatch: territory={te['kind']} vs transportation={re_['kind']}"
            )
        if bool(te["custom"]) != bool(re_["custom"]):
            report.error(
                f"Shared term {tname!r} custom flag mismatch: territory={te['custom']} vs transportation={re_['custom']}"
            )
        if te["concept_id"] != re_["concept_id"]:
            report.error(
                f"Shared term {tname!r} ConceptID mismatch: territory={te['concept_id']} vs transportation={re_['concept_id']}"
            )
        else:
            shared_cids_actual.add(te["concept_id"])

        tu = terr.ukc_map[tl]["concept_id"]
        ru = tran.ukc_map[rl]["concept_id"]
        t_resolved_cid = te["concept_id"] if bool(te["custom"]) else tu
        r_resolved_cid = re_["concept_id"] if bool(re_["custom"]) else ru
        if t_resolved_cid != r_resolved_cid:
            report.error(
                f"Shared term {tname!r} ConceptID mismatch: territory={t_resolved_cid} vs transportation={r_resolved_cid}"
            )
        else:
            shared_cids_actual.add(t_resolved_cid)
        if tu != ru:
            report.error(
                f"Shared term {tname!r} UKC concept mismatch: territory={tu} ({tl!r}) vs transportation={ru} ({rl!r})"
            )

        to = terr.oewn_map[tl]["synset_id"]
        ro = tran.oewn_map[rl]["synset_id"]
        if to != ro:
            report.error(
                f"Shared term {tname!r} OEWN synset mismatch: territory={to} ({tl!r}) vs transportation={ro} ({rl!r})"
            )
        if tl.lower() != rl.lower():
            report.warn(
                f"Shared term {tname!r} uses different query_lemma: territory={tl!r} vs transportation={rl!r}"
            )
        if te["gloss"].strip() != re_["gloss"].strip():
            report.warn(
                f"Shared term {tname!r} gloss differs (using {prefer_shared}): "
                f"territory={te['gloss']!r} | transportation={re_['gloss']!r}"
            )

    # Check shared_ukc / reused_ukc metadata symmetry
    for m in modules:
        missing_in_meta = sorted(shared_cids_actual - m.shared_ids)
        extra_in_meta = sorted(m.shared_ids - shared_cids_actual)
        if missing_in_meta:
            report.warn(
                f"[{m.name}] shared/reused UKC list missing shared ConceptID(s): {missing_in_meta}"
            )
        if extra_in_meta:
            report.warn(
                f"[{m.name}] shared/reused UKC list has IDs not shared as terms: {extra_in_meta}"
            )

    # Merge SUBCLASS_OF
    merged_subclass_of: dict[str, str] = {}
    for child in sorted(set(terr.subclass_of) | set(tran.subclass_of)):
        tp = terr.subclass_of.get(child)
        rp = tran.subclass_of.get(child)
        if tp and rp and tp != rp:
            report.error(
                f"SUBCLASS_OF conflict for {child!r}: territory={tp!r} vs transportation={rp!r}"
            )
        else:
            merged_subclass_of[child] = tp or rp  # type: ignore[assignment]

    # 7. LTLO parent conflict check & --ltlo-code-policy resolution
    merged_ltlo_parents: dict[str, tuple[str, str]] = {}
    merged_ltlo_dp_parents: dict[str, tuple[str, str]] = {}
    dropped_ltlo_code_terms: list[str] = []

    def resolve_ltlo_map(
        kind_label: str,
        t_map: dict[str, tuple[str, str]],
        r_map: dict[str, tuple[str, str]],
        out_map: dict[str, tuple[str, str]],
    ) -> None:
        for tname in sorted(set(t_map) | set(r_map)):
            t_val = t_map.get(tname)
            r_val = r_map.get(tname)
            is_shared = tname in shared_terms

            if is_shared and (t_val[0] if t_val else None) != (r_val[0] if r_val else None):
                t_name = t_val[0] if t_val else None
                r_name = r_val[0] if r_val else None
                # Explicitly handle the known Territory `ltlo:code` vs Transportation D-26 conflict
                if t_name == "code" and r_name is None:
                    if ltlo_code_policy == "error":
                        report.error(
                            f"LTLO {kind_label} conflict on shared term {tname!r}: "
                            f"territory maps to ltlo:code, transportation excludes it (D-26). "
                            f"Re-run with --ltlo-code-policy {{drop-shared|drop-all|keep-territory}}."
                        )
                    elif ltlo_code_policy in ("drop-shared", "drop-all"):
                        dropped_ltlo_code_terms.append(tname)
                        report.note(
                            f"Applied --ltlo-code-policy {ltlo_code_policy}: dropped ltlo:code on shared term {tname!r} (aligns with D-26)."
                        )
                    elif ltlo_code_policy == "keep-territory":
                        out_map[tname] = t_val  # type: ignore[assignment]
                        report.warn(
                            f"Applied --ltlo-code-policy keep-territory: shared term {tname!r} inherits ltlo:code "
                            f"(note: Transportation D-26 flags ltlo:code as a 4-digit OSM feature-class code)."
                        )
                else:
                    report.error(
                        f"LTLO {kind_label} conflict on shared term {tname!r}: "
                        f"territory={t_name!r} vs transportation={r_name!r}"
                    )
                continue

            chosen = (r_val or t_val) if prefer_shared == "transportation" else (t_val or r_val)
            assert chosen is not None
            if not is_shared and kind_label == "data property" and chosen[0] == "code" and ltlo_code_policy == "drop-all":
                dropped_ltlo_code_terms.append(tname)
                report.note(
                    f"Applied --ltlo-code-policy drop-all: dropped ltlo:code on {tname!r}."
                )
                continue
            out_map[tname] = chosen

    resolve_ltlo_map("class", terr.ltlo_parents, tran.ltlo_parents, merged_ltlo_parents)
    resolve_ltlo_map("data property", terr.ltlo_dp_parents, tran.ltlo_dp_parents, merged_ltlo_dp_parents)

    if dropped_ltlo_code_terms:
        report.note(f"Properties with ltlo:code removed: {sorted(dropped_ltlo_code_terms)}")

    # Check LTLO stub definition consistency (class vs DP, labels, subclass_of, gloss)
    all_stub_cls_names = {n for n, _ in merged_ltlo_parents.values()}
    all_stub_dp_names = {n for n, _ in merged_ltlo_dp_parents.values()}
    overlap_stubs = sorted(all_stub_cls_names & all_stub_dp_names)
    if overlap_stubs:
        report.error(f"LTLO stub used as both Class and DatatypeProperty: {overlap_stubs}")

    # Collect stub glosses and warn if the two scripts describe the same LTLO stub differently
    stub_cls_glosses: dict[str, set[str]] = defaultdict(set)
    stub_dp_glosses: dict[str, set[str]] = defaultdict(set)
    for m in modules:
        for tname, (sname, sgloss) in m.ltlo_parents.items():
            if tname in merged_ltlo_parents and merged_ltlo_parents[tname][0] == sname:
                stub_cls_glosses[sname].add(sgloss)
        for tname, (sname, sgloss) in m.ltlo_dp_parents.items():
            if tname in merged_ltlo_dp_parents and merged_ltlo_dp_parents[tname][0] == sname:
                stub_dp_glosses[sname].add(sgloss)
    for sname, glosses in sorted({**stub_cls_glosses, **stub_dp_glosses}.items()):
        if len(glosses) > 1:
            report.warn(f"LTLO stub ltlo:{sname} has differing descriptions across scripts: {sorted(glosses)}")

    merged_ltlo_labels: dict[str, str] = {}
    for k in sorted(set(terr.ltlo_labels) | set(tran.ltlo_labels)):
        tv = terr.ltlo_labels.get(k)
        rv = tran.ltlo_labels.get(k)
        if tv and rv and tv != rv:
            report.error(f"LTLO_LABELS conflict for ltlo:{k}: territory={tv!r} vs transportation={rv!r}")
        else:
            merged_ltlo_labels[k] = tv or rv  # type: ignore[assignment]

    merged_ltlo_subclass_of: dict[str, str] = {}
    for c in sorted(set(terr.ltlo_subclass_of) | set(tran.ltlo_subclass_of)):
        tp = terr.ltlo_subclass_of.get(c)
        rp = tran.ltlo_subclass_of.get(c)
        if tp and rp and tp != rp:
            report.error(
                f"LTLO_SUBCLASS_OF conflict for ltlo:{c}: territory={tp!r} vs transportation={rp!r}"
            )
        parent = tp or rp
        assert parent is not None
        if c in all_stub_cls_names and parent in all_stub_cls_names:
            merged_ltlo_subclass_of[c] = parent
        elif c in all_stub_cls_names or parent in all_stub_cls_names:
            report.warn(
                f"Skipped LTLO_SUBCLASS_OF ltlo:{c} -> ltlo:{parent} because one stub is unused in merged output"
            )

    # 8. Build merged canonical term records
    # Ordering: E (transportation, then territory), O (transportation, then territory),
    # D (shared, then transportation, then territory) — preserves file order within each bucket.
    primary, secondary = (tran, terr) if prefer_shared == "transportation" else (terr, tran)
    merged_records: dict[str, dict[str, Any]] = {}

    ordered_keys: list[tuple[str, str]] = []
    seen_terms: set[str] = set()
    for kind in ("E", "O", "D"):
        # Shared first for D (clean core properties block), otherwise module order
        if kind == "D":
            for tname in shared_terms:
                if term_maps["transportation"][tname]["kind"] == kind and tname not in seen_terms:
                    ordered_keys.append((tname, "shared"))
                    seen_terms.add(tname)
        for m in (tran, terr):
            for entry in m.terms:
                tname = entry["term"]
                if entry["kind"] != kind or tname in seen_terms:
                    continue
                mod_tag = "shared" if tname in shared_terms else m.name
                ordered_keys.append((tname, mod_tag))
                seen_terms.add(tname)

    label_owners: dict[str, list[str]] = defaultdict(list)
    for tname, mod_tag in ordered_keys:
        if mod_tag == "shared":
            p_entry = term_maps[primary.name][tname]
            s_entry = term_maps[secondary.name][tname]
            p_mod, s_mod = primary, secondary
            # Keep deterministic territory; transportation ordering for provenance lists
            t_entry = term_maps["territory"][tname]
            r_entry = term_maps["transportation"][tname]
            phase1_name = join_unique([r_entry["phase1_name"], t_entry["phase1_name"]])
            dataset_columns = join_unique(
                list(r_entry["dataset_columns"]) + list(t_entry["dataset_columns"])
            )
            sources = [
                (p_mod, p_entry),
                (s_mod, s_entry),
            ]
        else:
            p_mod = terr if mod_tag == "territory" else tran
            p_entry = term_maps[p_mod.name][tname]
            phase1_name = p_entry["phase1_name"]
            dataset_columns = "; ".join(p_entry["dataset_columns"])
            sources = [(p_mod, p_entry)]

        lemma = extract_lemma(p_entry)
        ukc = p_mod.ukc_map[lemma]
        resolved_cid = p_entry["concept_id"] if bool(p_entry["custom"]) else ukc["concept_id"]
        oewn = p_mod.oewn_map[lemma]
        # Prefer a non-null provenance_id if the secondary module has one (Territory carries prov=1/25)
        if mod_tag == "shared" and ukc.get("provenance_id") is None:
            s_lemma = extract_lemma(sources[1][1])
            s_prov = sources[1][0].ukc_map[s_lemma].get("provenance_id")
            if s_prov is not None:
                ukc = {**ukc, "provenance_id": s_prov}

        lbl = label_from_term(tname)
        label_owners[lbl].append(tname)

        merged_records[tname] = {
            "term": tname,
            "module": mod_tag,
            "kind": p_entry["kind"],
            "kind_label": p_mod.kind_labels[p_entry["kind"]],
            "phase1_name": phase1_name,
            "gloss": p_entry["gloss"],
            "concept_id": resolved_cid,
            "custom": bool(p_entry["custom"]),
            "dataset_columns": dataset_columns,
            "lemma": lemma,
            "ukc": ukc,
            "oewn": oewn,
            "oewn_home": p_mod.oewn_home,
            "label": lbl,
            "sources": sources,
        }

    for lbl, owners in sorted(label_owners.items()):
        if len(owners) > 1:
            report.warn(f"Duplicate rdfs:label {lbl!r} across terms: {owners}")

    stats: dict[str, Any] = {
        "territory_terms": len(terr.terms),
        "transportation_terms": len(tran.terms),
        "shared_terms": shared_terms,
        "merged_terms": len(merged_records),
        "by_kind": {
            k: sum(1 for r in merged_records.values() if r["kind"] == k)
            for k in ("E", "O", "D")
        },
        "custom_by_kind": {
            k: sum(1 for r in merged_records.values() if r["kind"] == k and r["custom"])
            for k in ("E", "O", "D")
        },
        "ttkg26_territory": sorted(f"TTKG26-{n:02d}" for n in terr_ttkg_nums),
        "ttkg26_transportation": sorted(f"TTKG26-{n:02d}" for n in tran_ttkg_nums),
        "ttkg26_gaps": [f"TTKG26-{g:02d}" for g in gaps],
        "ltlo_code_policy": ltlo_code_policy,
        "dropped_ltlo_code_terms": sorted(dropped_ltlo_code_terms),
        "ltlo_class_stubs": sorted(all_stub_cls_names),
        "ltlo_dp_stubs": sorted(all_stub_dp_names),
    }

    return (
        merged_records,
        merged_ltlo_parents,
        merged_ltlo_dp_parents,
        merged_ltlo_subclass_of,
        merged_ltlo_labels,
        merged_subclass_of,
        [t for t, _ in ordered_keys],
        stats,
    )


def write_outputs(
    out_dir: Path,
    terr: ModuleData,
    tran: ModuleData,
    merged_records: dict[str, dict[str, Any]],
    ordered_terms: list[str],
    merged_ltlo_parents: dict[str, tuple[str, str]],
    merged_ltlo_dp_parents: dict[str, tuple[str, str]],
    merged_ltlo_subclass_of: dict[str, str],
    merged_ltlo_labels: dict[str, str],
    merged_subclass_of: dict[str, str],
    include_oewn: bool,
    include_module_col: bool,
    comment_style: str,
    ltlo_code_policy: str,
) -> tuple[Path, Path, int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    base_uri = terr.mod.BASE
    ukc_search = terr.mod.UKC_SEARCH
    ltlo_ns = terr.mod.LTLO_NS
    owl_kind = terr.mod.OWL_KIND

    # Deduplicated stub dicts (prefer deterministic gloss per stub name)
    stub_classes: dict[str, str] = {}
    for sname, sgloss in sorted(set(merged_ltlo_parents.values())):
        stub_classes.setdefault(sname, sgloss)
    stub_dps: dict[str, str] = {}
    for sname, sgloss in sorted(set(merged_ltlo_dp_parents.values())):
        stub_dps.setdefault(sname, sgloss)

    lexicons = join_unique([tran.oewn_lexicon, terr.oewn_lexicon], sep="; ")
    code_note = (
        f" ltlo:code policy: {ltlo_code_policy}."
        if ltlo_code_policy != "error"
        else ""
    )

    ttl_lines = [
        f"@prefix : <{base_uri}> .",
        "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        f"@prefix ltlo: <{ltlo_ns}> .",
        "",
        f"<{base_uri[:-1]}> a owl:Ontology ;",
        '    rdfs:label "Territory and Transportation KG - merged domain language (LTLO subset)"@en ;',
        f'    rdfs:comment "Phase 2 merged output: Territory + Transportation language terms aligned to UKC, '
        f'Open English WordNet ({escape_ttl(lexicons)}), and course LTLO-KG.owl stubs (not owl:imports). '
        f'Custom concepts use non-colliding TTKG26-nn ids.{escape_ttl(code_note)}"@en .',
        "",
    ]

    for sname in sorted(stub_classes):
        sgloss = escape_ttl(stub_classes[sname])
        slabel = escape_ttl(merged_ltlo_labels.get(sname, sname))
        block = [f"ltlo:{sname} a owl:Class ;"]
        if sname in merged_ltlo_subclass_of:
            block.append(f"    rdfs:subClassOf ltlo:{merged_ltlo_subclass_of[sname]} ;")
        block += [
            f'    rdfs:label "{slabel}"@en ;',
            f'    rdfs:comment "{sgloss} (course LTLO-KG.owl)"@en .',
            "",
        ]
        ttl_lines += block

    for sname in sorted(stub_dps):
        sgloss = escape_ttl(stub_dps[sname])
        slabel = escape_ttl(merged_ltlo_labels.get(sname, sname))
        ttl_lines += [
            f"ltlo:{sname} a owl:DatatypeProperty ;",
            f'    rdfs:label "{slabel}"@en ;',
            f'    rdfs:comment "{sgloss} (course LTLO-KG.owl)"@en .',
            "",
        ]

    rows: list[dict[str, str]] = []
    for tname in ordered_terms:
        rec = merged_records[tname]
        kind = rec["kind"]
        custom = rec["custom"]
        cid = rec["concept_id"]
        lemma = rec["lemma"]
        ukc = rec["ukc"]
        oewn = rec["oewn"]

        ukc_cid = ukc["concept_id"]
        ukc_lemma = ukc["matched_lemma"]
        ukc_query = ukc["search_query"]
        ukc_prov = ukc.get("provenance_id")
        resolved_ukc_parent = ukc_cid if custom else cid
        ukc_tag = (
            ukc_lemma
            if ukc_lemma.lower() == lemma.lower()
            else f"{ukc_lemma}; queried: {lemma}"
        )
        ukc_prov_note = (
            f", prov={ukc_prov}" if ukc_prov is not None and ukc_prov != 1 else ""
        )

        oewn_id = oewn["synset_id"]
        oewn_ili = format_oewn_ili(oewn)
        oewn_lemma = oewn["matched_lemma"]
        oewn_tag = (
            oewn_lemma
            if oewn_lemma.lower() == lemma.lower()
            else f"{oewn_lemma}; queried: {lemma}"
        )
        oewn_field = (
            f"parent {oewn_id} ({oewn_tag})" if custom else f"{oewn_id} ({oewn_tag})"
        )
        oewn_link = oewn.get("synset_url") or rec["oewn_home"]

        ltlo_ref = merged_ltlo_parents.get(tname) or merged_ltlo_dp_parents.get(tname)
        if ltlo_ref:
            ltlo_str = f"LTLO {ltlo_ref[0]}; "
        elif (
            tname in merged_subclass_of
            and merged_subclass_of[tname] in merged_ltlo_parents
        ):
            ltlo_str = (
                f"LTLO {merged_ltlo_parents[merged_subclass_of[tname]][0]} "
                f"(via {merged_subclass_of[tname]}); "
            )
        else:
            ltlo_str = ""

        # Combine Verified by notes cleanly across contributing module(s)
        if len(rec["sources"]) == 1:
            s_mod, s_entry = rec["sources"][0]
            s_lemma = extract_lemma(s_entry)
            verified_by = build_module_verified_by(
                s_mod,
                s_entry,
                s_mod.ukc_map[s_lemma],
                s_mod.oewn_map[s_lemma],
                s_lemma,
                include_oewn,
            )
        else:
            parts = []
            for s_mod, s_entry in rec["sources"]:
                s_lemma = extract_lemma(s_entry)
                v = build_module_verified_by(
                    s_mod,
                    s_entry,
                    s_mod.ukc_map[s_lemma],
                    s_mod.oewn_map[s_lemma],
                    s_lemma,
                    include_oewn,
                )
                parts.append(f"[{s_mod.name}] {v}")
            verified_by = " | ".join(parts)

        row: dict[str, str] = {
            "Term": tname,
            "Kind (etype / object property / data property)": rec["kind_label"],
            "Phase 1 name": rec["phase1_name"],
            "Gloss": rec["gloss"],
            "Parent concept in LTLO / UKC": ltlo_str
            + (resolved_ukc_parent if custom else f"{cid} ({ukc_tag})"),
            "ConceptID": cid,
            "Source link": ukc_search.format(ukc_query.replace(" ", "%20")),
        }
        if include_oewn:
            row["OEWN SynsetID"] = oewn_field
            row["OEWN ILI"] = oewn_ili
            row["OEWN Source link"] = oewn_link
        row["Custom (new) term?"] = "yes" if custom else "no"
        row["Dataset columns"] = rec["dataset_columns"]
        row["Verified by"] = verified_by
        if include_module_col:
            row["Module"] = rec["module"]
        rows.append(row)

        # Canonical TTL comment formatting
        if comment_style == "compact":
            comment_meta = (
                f"{cid}; UKC parent {resolved_ukc_parent}; OEWN parent {oewn_id} [{oewn_lemma}]"
                if custom
                else f"{cid}; OEWN {oewn_id} [{oewn_lemma}]"
            )
        else:
            comment_meta = (
                f"{cid}; UKC parent {resolved_ukc_parent} [{ukc_tag}{ukc_prov_note}]; OEWN parent {oewn_id} [{oewn_tag}]"
                if custom
                else f"{cid} [{ukc_tag}{ukc_prov_note}]; OEWN {oewn_id} [{oewn_tag}]"
            )

        block = [f":{tname} a {owl_kind[kind]} ;"]
        if tname in merged_subclass_of:
            block.append(f"    rdfs:subClassOf :{merged_subclass_of[tname]} ;")
        if tname in merged_ltlo_parents:
            comment_meta += f"; LTLO parent {merged_ltlo_parents[tname][0]}"
            block.append(f"    rdfs:subClassOf ltlo:{merged_ltlo_parents[tname][0]} ;")
        if tname in merged_ltlo_dp_parents:
            comment_meta += f"; LTLO parent {merged_ltlo_dp_parents[tname][0]}"
            block.append(f"    rdfs:subPropertyOf ltlo:{merged_ltlo_dp_parents[tname][0]} ;")
        block += [
            f'    rdfs:label "{escape_ttl(rec["label"])}"@en ;',
            f'    rdfs:comment "{escape_ttl(rec["gloss"])} ({escape_ttl(comment_meta)})"@en .',
            "",
        ]
        ttl_lines += block

    ttl_text = "\n".join(ttl_lines)

    # Structural triple count estimate (1 owl:Ontology + stubs + terms)
    n_subjects = 1 + len(stub_classes) + len(stub_dps) + len(ordered_terms)
    n_subclass = len(merged_subclass_of) + len(merged_ltlo_parents) + len(merged_ltlo_subclass_of)
    n_subprop = len(merged_ltlo_dp_parents)
    est_triples = n_subjects * 3 + n_subclass + n_subprop

    assert "UKC-TODO" not in ttl_text and "OEWN-TODO" not in ttl_text, "Unexpected TODO left in TTL output"
    assert len(rows) == len(ordered_terms), "CSV row count mismatch"

    csv_path = out_dir / "Language_Resource_Table.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    ttl_path = out_dir / "TT_Language.ttl"
    ttl_path.write_text(ttl_text, encoding="utf-8", newline="\n")

    return csv_path, ttl_path, est_triples

def write_report_json(path: Path, payload: dict[str, Any]) -> Path:
    resolved = path.resolve()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    return resolved

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate cross-module invariants and merge Territory + Transportation Phase 2 language artefacts."
    )
    parser.add_argument(
        "--territory-dir",
        type=Path,
        default=DEFAULT_TERRITORY_DIR,
        help="Territory JSON config directory (default: languages/territory)",
    )
    parser.add_argument(
        "--transportation-dir",
        type=Path,
        default=DEFAULT_TRANSPORTATION_DIR,
        help="Transportation JSON config directory (default: languages/transportation)",
    )
    parser.add_argument(
        "--territory-script",
        type=Path,
        default=DEFAULT_TERRITORY_SCRIPT,
        help="Path to build_language_territory.py",
    )
    parser.add_argument(
        "--transportation-script",
        type=Path,
        default=DEFAULT_TRANSPORTATION_SCRIPT,
        help="Path to build_language_transportation.py",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Output directory for merged CSV and TTL (default: languages/merged)",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Run all intra-module and cross-module checks without writing output files",
    )
    parser.add_argument(
        "--oewn",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Include or exclude OEWN columns in merged CSV (default: --oewn)",
    )
    parser.add_argument(
        "--module-col",
        action="store_true",
        default=False,
        help="Append a Module column (territory / transportation / shared) to merged CSV",
    )
    parser.add_argument(
        "--ltlo-code-policy",
        choices=("error", "drop-shared", "drop-all", "keep-territory"),
        default="error",
        help=(
            "How to handle Territory's ltlo:code mapping vs. Transportation D-26 exclusion "
            "(default: error, so conflicts are never silently resolved)"
        ),
    )
    parser.add_argument(
        "--comment-style",
        choices=("detailed", "compact"),
        default="detailed",
        help="Canonical rdfs:comment style: detailed (Territory style) or compact (Transportation style)",
    )
    parser.add_argument(
        "--prefer-shared",
        choices=("transportation", "territory"),
        default="transportation",
        help="Which module supplies canonical gloss/primary lemma when a shared term differs (default: transportation)",
    )
    parser.add_argument(
        "--strict-ids",
        action="store_true",
        default=False,
        help="Treat intra-module (E, O) ConceptID sharing as an error instead of a warning",
    )
    parser.add_argument(
        "--fail-on-warning",
        action="store_true",
        default=False,
        help="Exit non-zero if any warning is emitted",
    )
    parser.add_argument(
        "--report-json",
        type=Path,
        default=None,
        help=(
            "Path to write merge_report.json "
            "(default: <out-dir>/merge_report.json; skipped on --check-only or error unless passed)"
        ),
    )
    parser.add_argument(
        "--no-report-json",
        action="store_true",
        default=False,
        help="Disable writing merge_report.json",
    )
    return parser.parse_args()


def print_report(report: AuditReport, stats: dict[str, Any]) -> None:
    print("=== Merge Language Audit ===")
    print(
        f"Modules: territory={stats['territory_terms']}, transportation={stats['transportation_terms']}, "
        f"shared={len(stats['shared_terms'])} {stats['shared_terms']}, merged={stats['merged_terms']}"
    )
    k = stats["by_kind"]
    ck = stats["custom_by_kind"]
    print(
        f"Merged kinds: etypes {k['E']} (custom {ck['E']}), "
        f"object props {k['O']} (custom {ck['O']}), data props {k['D']} (custom {ck['D']})"
    )
    print(f"LTLO stubs: classes={stats['ltlo_class_stubs']}, data props={stats['ltlo_dp_stubs']}")

    if report.notes:
        print("\nNotes:")
        for msg in report.notes:
            print(f"  - {msg}")
    if report.warnings:
        print(f"\nWarnings ({len(report.warnings)}):")
        for msg in report.warnings:
            print(f"  [WARN] {msg}")
    if report.errors:
        print(f"\nErrors ({len(report.errors)}):")
        for msg in report.errors:
            print(f"  [ERR]  {msg}")


def main() -> int:
    args = parse_args()
    terr = load_module_data(
        "territory",
        args.territory_dir.resolve(),
        args.territory_script.resolve(),
    )
    tran = load_module_data(
        "transportation",
        args.transportation_dir.resolve(),
        args.transportation_script.resolve(),
    )

    report = AuditReport()
    (
        merged_records,
        merged_ltlo_parents,
        merged_ltlo_dp_parents,
        merged_ltlo_subclass_of,
        merged_ltlo_labels,
        merged_subclass_of,
        ordered_terms,
        stats,
    ) = run_checks_and_resolve(
        terr=terr,
        tran=tran,
        ltlo_code_policy=args.ltlo_code_policy,
        prefer_shared=args.prefer_shared,
        strict_ids=args.strict_ids,
        report=report,
    )

    print_report(report, stats)

    payload: dict[str, Any] = {
        **stats,
        "status": (
            "error"
            if report.errors
            else ("warning_failed" if (args.fail_on_warning and report.warnings) else "ok")
        ),
        "strict_ids": args.strict_ids,
        "prefer_shared": args.prefer_shared,
        "fail_on_warning": args.fail_on_warning,
        "errors": report.errors,
        "warnings": report.warnings,
        "notes": report.notes,
        "check_only": args.check_only,
    }

    report_path: Path | None = None
    if not args.no_report_json:
        if args.report_json is not None:
            report_path = args.report_json.resolve()
        elif not args.check_only and not report.errors:
            report_path = args.out_dir.resolve() / "merge_report.json"

    if report.errors:
        if report_path is not None:
            write_report_json(report_path, payload)
            print(f"Wrote {report_path}", file=sys.stderr)
        print("\nABORTED: no output files written due to errors above.", file=sys.stderr)
        return 1

    if args.check_only:
        if report_path is not None:
            write_report_json(report_path, payload)
            print(f"Wrote {report_path}")
        print("\nCHECK PASSED (check-only mode; no files written).")
        return 1 if (args.fail_on_warning and report.warnings) else 0

    csv_path, ttl_path, est_triples = write_outputs(
        out_dir=args.out_dir.resolve(),
        terr=terr,
        tran=tran,
        merged_records=merged_records,
        ordered_terms=ordered_terms,
        merged_ltlo_parents=merged_ltlo_parents,
        merged_ltlo_dp_parents=merged_ltlo_dp_parents,
        merged_ltlo_subclass_of=merged_ltlo_subclass_of,
        merged_ltlo_labels=merged_ltlo_labels,
        merged_subclass_of=merged_subclass_of,
        include_oewn=args.oewn,
        include_module_col=args.module_col,
        comment_style=args.comment_style,
        ltlo_code_policy=args.ltlo_code_policy,
    )
    payload["outputs"] = {
        "estimated_triples": est_triples,
        "csv_oewn": args.oewn,
        "module_col": args.module_col,
        "comment_style": args.comment_style,
    }
    if report_path is not None:
        write_report_json(report_path, payload)

    print(
        f"\nWrote {csv_path.name} ({len(ordered_terms)} rows, OEWN={'included' if args.oewn else 'excluded'}, "
        f"Module col={'yes' if args.module_col else 'no'}) "
        f"and {ttl_path.name} (~{est_triples} triples) to {args.out_dir.resolve()}"
    )
    if report_path is not None:
        print(f"Wrote {report_path}")
    return 1 if (args.fail_on_warning and report.warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
