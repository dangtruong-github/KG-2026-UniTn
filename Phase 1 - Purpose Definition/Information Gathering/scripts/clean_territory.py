#!/usr/bin/env python3
"""
Phase 1 (Information Gathering): Structural cleaning, noise removal,
format standardisation, spatial reprojection, ISTAT resolution, and GDPR
email redaction for raw Territory datasets (T1-T5 + optional CKAN extras).

Reads:  <base-dir>/raw/
Writes: <base-dir>/cleaned_phase1/
Requires: pandas>=2.0, geopandas>=0.14, shapely>=2.0
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import unicodedata
import zipfile
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE

TRENTINO_LAT_MIN, TRENTINO_LAT_MAX = 45.5, 46.7
TRENTINO_LON_MIN, TRENTINO_LON_MAX = 10.3, 12.1

KNOWN_PRE_MERGER_NAME_MAP: dict[str, str] = {
    "022041": "Ville di Fiemme",       # Carano
    "022088": "Borgo d'Anaunia",       # Fondo
    "022145": "San Giovanni di Fassa", # Pozza di Fassa
    "022217": "San Giovanni di Fassa", # Vigo di Fassa
}

NULL_PLACEHOLDERS = {"", "-", "--", "n.d.", "nd", "n/a", "null", "none"}

INSTITUTIONAL_LOCAL_TOKENS = {
    "info", "segreteria", "direzione", "ufficio", "urp", "amministrazione",
    "accettazione", "prenotazioni", "prenotazione", "cup", "farmacia",
    "parafarmacia", "comune", "protocollo", "rsa", "apsp", "casa", "centro",
    "ospedale", "presidio", "servizio", "servizi", "reparto", "ambulatorio",
    "poliambulatorio", "laboratorio", "diagnostica", "consultorio",
    "psichiatria", "dialisi", "hospice", "comunita", "sportello", "contact",
    "contatti", "support", "help", "privacy", "dpo", "pec", "mail", "email",
    "postacertificata", "sanita", "salute", "assistenza", "welfare", "sociale",
    "aziendale", "contabilita", "risorse", "umane", "ufficiotecnico",
    "clinica", "villa", "san", "santa", "santo", "maso", "monte", "alto",
    "basso", "val", "valle", "trento", "rovereto", "arco", "pergine", "cles",
    "cavalese", "borgo", "tione", "primiero", "fiemme", "fassa",
}

EXCLUDED_CKAN_NOTES: list[tuple[str, str]] = [
    ("visualizzazione-presenze-nei-pronto-soccorso_STATOPS001.json",
     "Real-time ER presence feed — excluded by static temporal scope boundary."),
    ("drg-dei-ricoveri-ospedalieri-e-delle-case-di-cura_DRG001.csv",
     "Province-wide aggregate DRG counts (2017) — no facility/municipality key."),
    ("prestazioni-specialistiche_PRESTAZIONI001.csv",
     "Province-wide aggregate public specialist services (2017) — no facility key."),
    ("prestazioni-specialistiche-delle-strutture-private_PRESTAZIONIACC001.csv",
     "Province-wide aggregate private specialist services (2017) — no facility key."),
    ("accessi-pronto-soccorso-apss_ACCESSIPS001.csv",
     "2017 ER visit totals (7 hospitals) — optional extension outside core CQ1-CQ18."),
    ("ospedali-open-data_dbexport.csv / .geojson",
     "Municipality of Trento subset (6 rows incl. Ser.D.) — covered by T3_ospedali / T5_sanstrut."),
]


def banner(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def read_smart_csv(path: Path) -> tuple[pd.DataFrame, str, str]:
    raw = path.read_bytes()
    text = None
    used_enc = "utf-8"
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            used_enc = enc
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw.decode("latin-1", errors="replace")
        used_enc = "latin-1(replace)"
    first_line = text.splitlines()[0] if text.splitlines() else ""
    sep = ";" if first_line.count(";") > first_line.count(",") else ","
    df = pd.read_csv(io.StringIO(text), sep=sep, dtype=str, keep_default_na=True)
    df.columns = [c.strip() for c in df.columns]
    return df, used_enc, sep


def write_csv(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


def clean_text(val: Any) -> str | None:
    if val is None or pd.isna(val):
        return None
    s = str(val).replace("\xa0", " ")
    s = re.sub(r"\bATTIVITA`", "ATTIVITÀ", s)
    s = re.sub(r"\bAttivita`", "Attività", s)
    s = re.sub(r"\battivita`", "attività", s)
    s = s.replace("`", "'")
    s = re.sub(r"\s+", " ", s).strip()
    return None if s.lower() in NULL_PLACEHOLDERS else s


def norm_key(val: str | None) -> str:
    if not val:
        return ""
    s = unicodedata.normalize("NFKD", str(val))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower().replace("`", "'").replace("’", "'")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def zfill_code(val: Any, width: int) -> str | None:
    s = clean_text(val)
    if s is None:
        return None
    if re.fullmatch(r"\d+(\.0+)?", s):
        s = s.split(".")[0]
    return s.zfill(width) if s.isdigit() and len(s) <= width else s


def clean_phone(val: Any) -> str | None:
    s = clean_text(val)
    if s is None:
        return None
    lead_plus = s.startswith("+")
    digits = re.sub(r"\D", "", s)
    if not digits:
        return None
    return f"+{digits}" if lead_plus else digits


def clean_website(val: Any) -> str | None:
    s = clean_text(val)
    if s is None:
        return None
    s = s.lower().rstrip("/")
    return s if "." in s else None


def is_personal_email(email: str) -> bool:
    local, sep, _ = email.lower().strip().partition("@")
    if not sep or "." not in local:
        return False
    parts = local.split(".")
    if len(parts) != 2:
        return False
    a, b = parts
    if not (re.fullmatch(r"[a-z]{2,}", a) and re.fullmatch(r"[a-z]{2,}", b)):
        return False
    return not (a in INSTITUTIONAL_LOCAL_TOKENS or b in INSTITUTIONAL_LOCAL_TOKENS)


def sanitize_email(val: Any, redact_personal: bool) -> tuple[str | None, bool]:
    s = clean_text(val)
    if s is None or "@" not in s:
        return None, False
    s_clean = s.lower()
    if redact_personal and is_personal_email(s_clean):
        return None, True
    return s_clean, False


def clean_date_iso(val: Any) -> tuple[str | None, bool]:
    s = clean_text(val)
    if s is None:
        return None, False
    dt = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    if pd.isna(dt):
        dt = pd.to_datetime(s, dayfirst=True, errors="coerce")
    if pd.isna(dt):
        return None, True
    return dt.strftime("%Y-%m-%d"), False


def parse_coord_pair(
    lat_series: pd.Series, lon_series: pd.Series
) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series, pd.Series]:
    lat = pd.to_numeric(lat_series.astype(str).str.strip().str.replace(",", ".", regex=False), errors="coerce")
    lon = pd.to_numeric(lon_series.astype(str).str.strip().str.replace(",", ".", regex=False), errors="coerce")
    valid_both = lat.notna() & lon.notna()
    swapped = (
        valid_both
        & lon.between(TRENTINO_LAT_MIN, TRENTINO_LAT_MAX)
        & lat.between(TRENTINO_LON_MIN, TRENTINO_LON_MAX)
    )
    lat_fixed = lat.where(~swapped, lon).round(7)
    lon_fixed = lon.where(~swapped, lat).round(7)
    in_tn = (
        valid_both
        & lat_fixed.between(TRENTINO_LAT_MIN, TRENTINO_LAT_MAX)
        & lon_fixed.between(TRENTINO_LON_MIN, TRENTINO_LON_MAX)
    )
    return lat_fixed, lon_fixed, swapped, valid_both, in_tn


def load_manual_istat_map(path: Path | None) -> dict[str, str]:
    if path is None or not path.exists():
        return {}
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        return {str(k).strip().zfill(6): str(v).strip().zfill(6) for k, v in data.items()}
    df = pd.read_csv(path, dtype=str)
    c0, c1 = df.columns[0], df.columns[1]
    return {
        str(r[c0]).strip().zfill(6): str(r[c1]).strip().zfill(6)
        for _, r in df.dropna(subset=[c0, c1]).iterrows()
    }


def resolve_istat_codes(
    df: pd.DataFrame,
    source_name: str,
    t1_gdf_4326: gpd.GeoDataFrame,
    manual_map: dict[str, str],
    audit_records: list[dict[str, Any]],
) -> pd.DataFrame:
    out = df.copy()
    t1_valid = set(t1_gdf_4326["PRO_COM_T"])
    t1_code_to_name = dict(zip(t1_gdf_4326["PRO_COM_T"], t1_gdf_4326["COMUNE"]))

    name_to_code: dict[str, str] = {}
    for _, row in t1_gdf_4326.iterrows():
        code = row["PRO_COM_T"]
        for cand in (row.get("COMUNE"), row.get("COMUNE_A")):
            k = norm_key(cand)
            if k:
                name_to_code[k] = code

    def match_t1_by_name(target: str | None) -> str | None:
        tk = norm_key(target)
        if not tk:
            return None
        if tk in name_to_code:
            return name_to_code[tk]
        matches = [c for nm, c in name_to_code.items() if nm.startswith(tk + " ") or tk.startswith(nm + " ")]
        uniq = sorted(set(matches))
        return uniq[0] if len(uniq) == 1 else None

    resolved_codes: list[str | None] = []
    methods: list[str] = []
    needs_pip_indices: list[int] = []

    for idx, row in out.iterrows():
        raw_code = row["RAW_COD_COMUNE"]
        if raw_code in t1_valid:
            resolved_codes.append(raw_code)
            methods.append("direct_t1")
        elif raw_code in manual_map and manual_map[raw_code] in t1_valid:
            resolved_codes.append(manual_map[raw_code])
            methods.append("manual_override")
        elif raw_code in KNOWN_PRE_MERGER_NAME_MAP:
            matched = match_t1_by_name(KNOWN_PRE_MERGER_NAME_MAP[raw_code])
            if matched:
                resolved_codes.append(matched)
                methods.append("known_name_lookup")
            else:
                resolved_codes.append(None)
                methods.append("pending_pip")
                needs_pip_indices.append(idx)
        else:
            resolved_codes.append(None)
            methods.append("pending_pip")
            needs_pip_indices.append(idx)

    out["COD_COMUNE_RESOLVED"] = resolved_codes
    out["ISTAT_REMAP_METHOD"] = methods

    pip_candidates = [
        idx for idx in needs_pip_indices
        if pd.notna(out.at[idx, "LAT_CLEAN"]) and pd.notna(out.at[idx, "LON_CLEAN"])
    ]
    if pip_candidates:
        pts_gdf = gpd.GeoDataFrame(
            {"_row_idx": pip_candidates},
            geometry=[Point(float(out.at[i, "LON_CLEAN"]), float(out.at[i, "LAT_CLEAN"])) for i in pip_candidates],
            crs="EPSG:4326",
        )
        joined = gpd.sjoin(
            pts_gdf,
            t1_gdf_4326[["PRO_COM_T", "geometry"]],
            how="left",
            predicate="intersects",
        ).drop_duplicates(subset=["_row_idx"], keep="first")
        for _, jrow in joined.iterrows():
            if pd.notna(jrow["PRO_COM_T"]):
                ridx = int(jrow["_row_idx"])
                out.at[ridx, "COD_COMUNE_RESOLVED"] = str(jrow["PRO_COM_T"])
                out.at[ridx, "ISTAT_REMAP_METHOD"] = "spatial_pip"

    for idx in needs_pip_indices:
        if out.at[idx, "ISTAT_REMAP_METHOD"] == "pending_pip":
            matched = match_t1_by_name(out.at[idx, "RAW_COMUNE"])
            if matched:
                out.at[idx, "COD_COMUNE_RESOLVED"] = matched
                out.at[idx, "ISTAT_REMAP_METHOD"] = "t1_name_exact"
            else:
                out.at[idx, "ISTAT_REMAP_METHOD"] = "unmapped"

    remapped = out[out["ISTAT_REMAP_METHOD"] != "direct_t1"]
    if len(remapped) > 0:
        grouped = (
            remapped.groupby(
                ["RAW_COD_COMUNE", "RAW_COMUNE", "COD_COMUNE_RESOLVED", "ISTAT_REMAP_METHOD"],
                dropna=False,
            )
            .size()
            .reset_index(name="rows")
        )
        for _, g in grouped.iterrows():
            new_code = None if pd.isna(g["COD_COMUNE_RESOLVED"]) else str(g["COD_COMUNE_RESOLVED"])
            audit_records.append(
                {
                    "sourceDataset": source_name,
                    "rawIstatCode": None if pd.isna(g["RAW_COD_COMUNE"]) else str(g["RAW_COD_COMUNE"]),
                    "rawMunicipalityName": None if pd.isna(g["RAW_COMUNE"]) else str(g["RAW_COMUNE"]),
                    "newIstatCode": new_code,
                    "newMunicipalityName": t1_code_to_name.get(new_code) if new_code else None,
                    "method": str(g["ISTAT_REMAP_METHOD"]),
                    "rows": int(g["rows"]),
                }
            )
    return out


def clean_t1(raw_dir: Path, out_dir: Path, summary: dict[str, Any]) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    banner("PHASE 1 — T1: ISTAT MUNICIPALITIES")
    zip_path = raw_dir / "istat_limiti_2026_g.zip"
    with zipfile.ZipFile(zip_path) as zf:
        com_shp = next(n for n in zf.namelist() if "Com" in n and n.lower().endswith(".shp"))

    gdf = gpd.read_file(f"zip://{zip_path}!{com_shp}", encoding="utf-8")
    rows_before = len(gdf)
    gdf["COD_PROV"] = gdf["COD_PROV"].astype(str).str.strip().str.zfill(3)
    tn = gdf[gdf["COD_PROV"] == "022"].copy()

    tn_proj = tn.to_crs(epsg=32632) if (tn.crs is not None and tn.crs.is_geographic) else tn.copy()
    tn_proj["AREA_KM2"] = (tn_proj.geometry.area / 1_000_000.0).round(4)
    centroids_4326 = gpd.GeoSeries(tn_proj.geometry.centroid, crs=tn_proj.crs).to_crs(epsg=4326)

    tn_4326 = tn_proj.to_crs(epsg=4326)
    tn_4326["PRO_COM_T"] = tn_4326["PRO_COM_T"].astype(str).str.strip().str.zfill(6)
    tn_4326["COMUNE"] = tn_4326["COMUNE"].map(clean_text)
    tn_4326["COMUNE_A"] = tn_4326["COMUNE_A"].map(clean_text) if "COMUNE_A" in tn_4326.columns else None
    tn_4326["COD_REG"] = tn_4326["COD_REG"].map(lambda x: zfill_code(x, 2))
    tn_4326["CENTROID_LAT"] = centroids_4326.y.round(6).values
    tn_4326["CENTROID_LON"] = centroids_4326.x.round(6).values
    tn_4326["REFERENCE_DATE"] = "2026-01-01"

    osm_path = raw_dir / "osm_comuni_trentino.json"
    wikidata_map: dict[str, str | None] = {}
    if osm_path.exists():
        osm_data = json.loads(osm_path.read_text(encoding="utf-8"))
        for el in osm_data.get("elements", []):
            tags = el.get("tags", {})
            ic = zfill_code(tags.get("ref:ISTAT"), 6)
            if ic:
                wikidata_map[ic] = clean_text(tags.get("wikidata"))
    tn_4326["WIKIDATA_ID"] = tn_4326["PRO_COM_T"].map(wikidata_map) if wikidata_map else None

    keep_cols = [
        "PRO_COM_T", "COMUNE", "COMUNE_A", "COD_PROV", "COD_REG",
        "AREA_KM2", "CENTROID_LAT", "CENTROID_LON", "WIKIDATA_ID", "REFERENCE_DATE", "geometry",
    ]
    tn_4326 = tn_4326[keep_cols].sort_values("PRO_COM_T").reset_index(drop=True)
    tn_4326.to_file(out_dir / "p1_t1_comuni.geojson", driver="GeoJSON")
    tn_csv = tn_4326.drop(columns=["geometry"]).copy()
    write_csv(tn_csv, out_dir / "p1_t1_comuni.csv")

    print(f"  Filtered COD_PROV=022: {rows_before} -> {len(tn_4326)}")
    summary["datasets"]["T1"] = {"rows_before": rows_before, "rows_after": len(tn_4326)}
    return tn_4326, tn_csv


def clean_t2(raw_dir: Path, out_dir: Path, include_age_brackets: bool, summary: dict[str, Any]) -> None:
    banner("PHASE 1 — T2: DEMO ISTAT POSAS")
    zip_path = raw_dir / "demo_istat_posas_2025_comuni.zip"
    with zipfile.ZipFile(zip_path) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        raw_text = zf.read(csv_name).decode("utf-8-sig")

    lines = raw_text.splitlines()
    header_idx = next(i for i, ln in enumerate(lines[:10]) if ln.count(";") >= 5)
    yr_match = re.search(r"(20\d{2})", " ".join(lines[:header_idx])) or re.search(r"(20\d{2})", zip_path.name)
    ref_year = int(yr_match.group(1)) if yr_match else 2025

    df = pd.read_csv(io.StringIO("\n".join(lines[header_idx:])), sep=";", dtype=str, keep_default_na=True)
    df.columns = [c.strip() for c in df.columns]
    rows_before = len(df)

    code_col = next(c for c in df.columns if "CODICE" in c.upper() or "PRO_COM" in c.upper())
    name_col = next((c for c in df.columns if c.strip().lower() == "comune"), df.columns[1])
    age_col = next(c for c in df.columns if "ET" in c.upper())
    pop_col = next((c for c in df.columns if c.strip().lower() == "totale"), [c for c in df.columns if "TOT" in c.upper()][-1])
    m_col = next((c for c in df.columns if "maschi" in c.lower() and "totale" in c.lower()), None)
    f_col = next((c for c in df.columns if "femmine" in c.lower() and "totale" in c.lower()), None)

    df["PRO_COM_T"] = df[code_col].map(lambda x: zfill_code(x, 6))
    df["ETA_STR"] = df[age_col].astype(str).str.strip().str.lower()
    tn = df[df["PRO_COM_T"].fillna("").str.startswith("022")].copy()

    tot = tn[tn["ETA_STR"].isin({"999", "totale"})].copy()
    out_df = pd.DataFrame({
        "PRO_COM_T": tot["PRO_COM_T"],
        "COMUNE": tot[name_col].map(clean_text),
        "ANNO_RIF": ref_year,
        "DATA_RIF": f"{ref_year}-01-01",
        "POP_TOTALE": pd.to_numeric(tot[pop_col].str.strip(), errors="coerce").astype("Int64"),
        "POP_MASCHI": pd.to_numeric(tot[m_col].str.strip(), errors="coerce").astype("Int64") if m_col else pd.NA,
        "POP_FEMMINE": pd.to_numeric(tot[f_col].str.strip(), errors="coerce").astype("Int64") if f_col else pd.NA,
    }).sort_values("PRO_COM_T").reset_index(drop=True)
    write_csv(out_df, out_dir / "p1_t2_popolazione.csv")

    if include_age_brackets:
        detail = tn[~tn["ETA_STR"].isin({"999", "totale"})].copy()
        age_df = pd.DataFrame({
            "PRO_COM_T": detail["PRO_COM_T"],
            "ETA": pd.to_numeric(detail["ETA_STR"].str.replace("+", "", regex=False), errors="coerce").astype("Int64"),
            "ANNO_RIF": ref_year,
            "POP_TOTALE": pd.to_numeric(detail[pop_col].str.strip(), errors="coerce").astype("Int64"),
            "POP_MASCHI": pd.to_numeric(detail[m_col].str.strip(), errors="coerce").astype("Int64") if m_col else pd.NA,
            "POP_FEMMINE": pd.to_numeric(detail[f_col].str.strip(), errors="coerce").astype("Int64") if f_col else pd.NA,
        }).sort_values(["PRO_COM_T", "ETA"]).reset_index(drop=True)
        write_csv(age_df, out_dir / "p1_t2_popolazione_eta.csv")

    print(f"  Filtered Trentino total-age rows: {rows_before} -> {len(out_df)} (refYear={ref_year})")
    summary["datasets"]["T2"] = {"rows_before": rows_before, "rows_after": len(out_df), "reference_year": ref_year}


def clean_apss_table(
    path: Path,
    source_name: str,
    t1_gdf: gpd.GeoDataFrame,
    manual_map: dict[str, str],
    redact_personal: bool,
    audit_records: list[dict[str, Any]],
    out_path: Path,
    code_cols: dict[str, int],
    date_cols: tuple[str, ...] = (),
) -> pd.DataFrame:
    df, enc, sep = read_smart_csv(path)
    out = pd.DataFrame({c: df[c].map(clean_text) for c in df.columns})

    for col, width in code_cols.items():
        if col in out.columns:
            out[col] = df[col].map(lambda x, w=width: zfill_code(x, w))

    for col in ("TELEFONO", "FAX"):
        if col in out.columns:
            out[col] = df[col].map(clean_phone)

    if "SITO_WEB" in out.columns:
        out["SITO_WEB"] = df["SITO_WEB"].map(clean_website)

    if "E_MAIL" in out.columns:
        cleaned_emails, redacted_flags = zip(*[sanitize_email(v, redact_personal) for v in df["E_MAIL"]])
        out["E_MAIL"] = list(cleaned_emails)
        out["EMAIL_REDACTED"] = list(redacted_flags)

    for col in date_cols:
        if col in out.columns:
            dates, bad = zip(*[clean_date_iso(v) for v in df[col]])
            out[col] = list(dates)
            out[f"{col}_INVALID"] = list(bad)

    if {"LATITUDINE_P", "LONGITUDINE_P"}.issubset(df.columns):
        lat, lon, sw, vb, in_tn = parse_coord_pair(df["LATITUDINE_P"], df["LONGITUDINE_P"])
        out["LAT_CLEAN"] = lat
        out["LON_CLEAN"] = lon
        out["COORD_SWAPPED"] = sw
        out["HAS_COORDS"] = vb
        out["IN_TRENTINO_BBOX"] = in_tn

    if "COD_COMUNE" in out.columns:
        out["RAW_COD_COMUNE"] = out["COD_COMUNE"]
        out["RAW_COMUNE"] = out["COMUNE"] if "COMUNE" in out.columns else None
        out = resolve_istat_codes(out, source_name, t1_gdf, manual_map, audit_records)

    write_csv(out, out_path)
    print(f"  {source_name}: {len(out)} rows (enc={enc}, sep={sep!r}) -> {out_path.name}")
    return out


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Phase 1: Clean and standardise raw Territory datasets.")
    ap.add_argument("--base-dir", type=Path, default=DEFAULT_BASE_DIR)
    ap.add_argument("--raw-dir", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--istat-map", type=Path, default=None)
    ap.add_argument("--include-extras", action="store_true")
    ap.add_argument("--include-age-brackets", action="store_true")
    ap.add_argument("--keep-personal-emails", action="store_true")
    ap.add_argument("--strict-unmapped-istat", action="store_true")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    raw_dir = args.raw_dir or (args.base_dir / "raw" / "territory")
    out_dir = args.out_dir or (args.base_dir / "cleaned" / "territory")
    out_dir.mkdir(parents=True, exist_ok=True)

    manual_map = load_manual_istat_map(args.istat_map)
    redact = not args.keep_personal_emails
    audit_records: list[dict[str, Any]] = []
    summary: dict[str, Any] = {
        "phase": "Phase 1 — Information Gathering",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "datasets": {},
        "excluded_ckan_files": [{"file": f, "reason": r} for f, r in EXCLUDED_CKAN_NOTES],
    }

    buf = io.StringIO()
    with redirect_stdout(buf):
        t1_gdf, _ = clean_t1(raw_dir, out_dir, summary)
        clean_t2(raw_dir, out_dir, args.include_age_brackets, summary)

        banner("PHASE 1 — T3/T4/T5 APSS STRUCTURAL CLEANING")
        clean_apss_table(
            raw_dir / "apss_ospedali.csv", "T3_ospedali", t1_gdf, manual_map, redact, audit_records,
            out_dir / "p1_t3_ospedali.csv",
            code_cols={"COD_OSP": 6, "COD_ASL": 3, "COD_REGIONE": 3, "COD_TIPO_OSP": 2, "PARTITA_IVA": 11, "COD_COMUNE": 6, "CAP": 5},
        )
        clean_apss_table(
            raw_dir / "apss_farmacie.csv", "T4_farmacie", t1_gdf, manual_map, redact, audit_records,
            out_dir / "p1_t4_farmacie.csv",
            code_cols={"IVA": 11, "COD_COMUNE": 6, "CAP": 5},
            date_cols=("DATA_INIZIO",),
        )
        clean_apss_table(
            raw_dir / "apss_parafarmacie.csv", "T4_parafarmacie", t1_gdf, manual_map, redact, audit_records,
            out_dir / "p1_t4_parafarmacie.csv",
            code_cols={"IVA": 11, "COD_COMUNE": 6, "CAP": 5},
            date_cols=("DATA_INIZIO",),
        )
        clean_apss_table(
            raw_dir / "apss_strutture_sanitarie.csv", "T5_sanstrut", t1_gdf, manual_map, redact, audit_records,
            out_dir / "p1_t5_sanstrut.csv",
            code_cols={"COD_STRUTTURA": 6, "COD_ASL": 3, "COD_REGIONE": 3, "PARTITA_IVA": 11, "COD_COMUNE": 6, "CAP": 5},
        )
        clean_apss_table(
            raw_dir / "ckan_discovered" / "strutture-di-riabilitazione_RIASTRUT001.csv",
            "T5_riabilitazione", t1_gdf, manual_map, redact, audit_records,
            out_dir / "p1_t5_riabilitazione.csv",
            code_cols={"COD_RIA": 6, "COD_ASL": 3, "COD_REGIONE": 3, "COD_COMUNE": 6},
        )
        clean_apss_table(
            raw_dir / "apss_assistenza_residenziale.csv", "T5_residenziale", t1_gdf, manual_map, redact, audit_records,
            out_dir / "p1_t5_residenziale.csv",
            code_cols={"COD_STRUTTURA": 6},
        )
        clean_apss_table(
            raw_dir / "ckan_discovered" / "assistenza-semiresidenziale_ASSSEMIRESIDENZIALE001.csv",
            "T5_semiresidenziale", t1_gdf, manual_map, redact, audit_records,
            out_dir / "p1_t5_semiresidenziale.csv",
            code_cols={"COD_STRUTTURA": 6},
        )

        if args.include_extras:
            banner("PHASE 1 — OPTIONAL EXTRAS")
            ca = raw_dir / "ckan_discovered" / "continuita-assitenziale-ex-gm_CONTASS001.csv"
            if ca.exists():
                clean_apss_table(
                    ca, "extra_contass", t1_gdf, manual_map, redact, audit_records,
                    out_dir / "p1_extra_contass.csv",
                    code_cols={"COD_CA": 3, "COD_COMUNE": 6},
                )
            pp = raw_dir / "ckan_discovered" / "punti-prelievo_PUNTIPREL001.csv"
            if pp.exists():
                clean_apss_table(
                    pp, "extra_puntiprel", t1_gdf, manual_map, redact, audit_records,
                    out_dir / "p1_extra_puntiprel.csv",
                    code_cols={"COD_PPREL": 3, "COD_COMUNE": 6},
                )

        audit_df = pd.DataFrame(
            audit_records,
            columns=[
                "sourceDataset", "rawIstatCode", "rawMunicipalityName",
                "newIstatCode", "newMunicipalityName", "method", "rows",
            ],
        )
        write_csv(audit_df, out_dir / "istat_remap_audit.csv")
        unmapped = int(audit_df.loc[audit_df["method"] == "unmapped", "rows"].sum()) if len(audit_df) else 0
        summary["istat_unmapped_rows"] = unmapped
        print(f"\n  ISTAT remap audit saved | unmapped rows={unmapped}")

    report = buf.getvalue()
    (out_dir / "REPORT.txt").write_text(report, encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(report)

    if args.strict_unmapped_istat and summary["istat_unmapped_rows"] > 0:
        print(f"[ERROR] {summary['istat_unmapped_rows']} row(s) have unmapped ISTAT codes.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
