#!/usr/bin/env python3
"""
Clean and standardise raw Territory datasets (T1-T5 + optional CKAN extras)
for the Trentino Territory & Transportation KG (Phase 1B).

Expected layout (auto-detects whether placed in Information Gathering/ or
Information Gathering/scripts/):
  Information Gathering/
    scripts/clean_standardise.py
    raw/
      istat_limiti_2026_g.zip
      osm_comuni_trentino.json          (optional read-only Wikidata enrichment)
      demo_istat_posas_2025_comuni.zip
      apss_ospedali.csv
      apss_farmacie.csv
      apss_parafarmacie.csv
      apss_strutture_sanitarie.csv
      apss_assistenza_residenziale.csv
      ckan_discovered/
        assistenza-semiresidenziale_ASSSEMIRESIDENZIALE001.csv
        strutture-di-riabilitazione_RIASTRUT001.csv
        continuita-assitenziale-ex-gm_CONTASS001.csv   (optional, --include-extras)
        punti-prelievo_PUNTIPREL001.csv                 (optional, --include-extras)
    cleaned/                                            (generated outputs)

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

# ---------------------------------------------------------------------------
# Paths & constants
# ---------------------------------------------------------------------------
_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE

TRENTINO_LAT_MIN, TRENTINO_LAT_MAX = 45.5, 46.7
TRENTINO_LON_MIN, TRENTINO_LON_MAX = 10.3, 12.1

# Only pre-merger codes verified in profile_dataset.py; successor PRO_COM_T
# values are resolved dynamically against T1 (never hardcoded by guess).
KNOWN_PRE_MERGER_NAME_MAP: dict[str, str] = {
    "022041": "Ville di Fiemme",       # Carano
    "022088": "Borgo d'Anaunia",       # Fondo
    "022145": "San Giovanni di Fassa", # Pozza di Fassa
    "022217": "San Giovanni di Fassa", # Vigo di Fassa
}

NULL_PLACEHOLDERS = {"", "-", "--", "n.d.", "nd", "n/a", "null", "none"}

ITALIAN_TO_ENGLISH_SERVICE: dict[str, str] = {
    "ASSISTENZA AGLI ANZIANI": "Elderly Assistance",
    "ATTIVITÀ CLINICA": "Clinical Activity",
    "ASSISTENZA PSICHIATRICA": "Psychiatric Assistance",
    "DIAGNOSTICA STRUMENTALE E PER IMMAGINI": "Instrumental and Imaging Diagnostics",
    "ASSISTENZA AI DISABILI PSICHICI": "Mental Disability Assistance",
    "ATTIVITÀ DI LABORATORIO": "Laboratory Activity",
    "ATTIVITÀ DI CONSULTORIO MATERNO-INFANTILE": "Maternal-Child Counseling Clinic",
    "ASSISTENZA IDROTERMALE": "Hydrothermal / Spa Therapy",
    "ASSISTENZA PER TOSSICODIPENDENTI": "Substance Addiction Assistance",
    "ASSISTENZA AI MALATI TERMINALI": "Hospice / Palliative Care",
    "ASSISTENZA AI DISABILI FISICI": "Physical Disability Assistance",
    "ASSISTENZA AIDS": "AIDS Assistance",
}

T5_STRUCTURE_TYPE_MAP: dict[str, str] = {
    "STRUTTURA RESIDENZIALE": "residential",
    "STRUTTURA SEMIRESIDENZIALE": "semi-residential",
    "AMBULATORIO E LABORATORIO": "outpatient-ambulatory",
    "ALTRO TIPO DI STRUTTURA TERRITORIALE": "other-territorial",
}

DISPENSARY_TYPE_EN_MAP: dict[str, str] = {
    "ORDINARIA": "Ordinary Pharmacy",
    "DISPENSARIO": "Pharmaceutical Dispensary",
    "SUCCURSALE": "Branch Pharmacy (Succursale)",
    "DISPENSARIO STAGIONALE": "Seasonal Dispensary",
    "PARAFARMACIA": "Parapharmacy",
}

# Institutional tokens excluded from GDPR personal firstname.lastname email redaction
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

# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------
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
    """Trim, collapse whitespace, fix ASCII backticks, map blank placeholders to None."""
    if val is None or pd.isna(val):
        return None
    s = str(val).replace("\xa0", " ")
    s = re.sub(r"\bATTIVITA`", "ATTIVITÀ", s)
    s = re.sub(r"\bAttivita`", "Attività", s)
    s = re.sub(r"\battivita`", "attività", s)
    s = s.replace("`", "'")
    s = re.sub(r"\s+", " ", s).strip()
    if s.lower() in NULL_PLACEHOLDERS:
        return None
    return s


def norm_key(val: str | None) -> str:
    """Accent-, apostrophe-, punctuation-, and case-insensitive match key."""
    if not val:
        return ""
    s = unicodedata.normalize("NFKD", str(val))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower().replace("`", "'").replace("’", "'")
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return s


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
    """Heuristic check for personal firstname.lastname@domain addresses (GDPR)."""
    local, sep, _ = email.lower().strip().partition("@")
    if not sep or "." not in local:
        return False
    parts = local.split(".")
    if len(parts) != 2:
        return False
    a, b = parts
    if not (re.fullmatch(r"[a-z]{2,}", a) and re.fullmatch(r"[a-z]{2,}", b)):
        return False
    if a in INSTITUTIONAL_LOCAL_TOKENS or b in INSTITUTIONAL_LOCAL_TOKENS:
        return False
    return True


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
    """Parse lat/lon floats, swap inverted Trentino pairs, flag bbox validity."""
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
    """
    Resolve rawIstatCode -> current T1 6-digit istatCode via:
      1. direct_t1
      2. manual_override (--istat-map)
      3. known_name_lookup (KNOWN_PRE_MERGER_NAME_MAP matched against T1 names)
      4. spatial_pip (point-in-polygon vs T1 EPSG:4326 polygons, after swap fix)
      5. t1_name_exact (normalized rawMunicipalityName match vs T1 names)
      6. unmapped (istatCode=None, logged loudly)
    """
    out = df.copy()
    t1_valid = set(t1_gdf_4326["istatCode"])
    t1_code_to_name = dict(zip(t1_gdf_4326["istatCode"], t1_gdf_4326["name"]))

    # Build normalized name -> PRO_COM_T index covering official & alt names
    name_to_code: dict[str, str] = {}
    for _, row in t1_gdf_4326.iterrows():
        code = row["istatCode"]
        for cand in (row.get("name"), row.get("altName")):
            k = norm_key(cand)
            if k:
                name_to_code[k] = code

    def match_t1_by_name(target: str | None) -> str | None:
        tk = norm_key(target)
        if not tk:
            return None
        if tk in name_to_code:
            return name_to_code[tk]
        # Handle bilingual Ladin names, e.g. "San Giovanni di Fassa - Sèn Jan"
        matches = [c for nm, c in name_to_code.items() if nm.startswith(tk + " ") or tk.startswith(nm + " ")]
        uniq = sorted(set(matches))
        return uniq[0] if len(uniq) == 1 else None

    resolved_codes: list[str | None] = []
    methods: list[str] = []
    needs_pip_indices: list[int] = []

    for idx, row in out.iterrows():
        raw_code = row["rawIstatCode"]
        raw_name = row.get("rawMunicipalityName")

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

    out["istatCode"] = resolved_codes
    out["istatRemapMethod"] = methods

    # Step 4: Spatial point-in-polygon for unresolved rows with valid coords
    pip_candidates = [
        idx for idx in needs_pip_indices
        if pd.notna(out.at[idx, "latitude"]) and pd.notna(out.at[idx, "longitude"])
    ]
    if pip_candidates:
        pts_gdf = gpd.GeoDataFrame(
            {"_row_idx": pip_candidates},
            geometry=[Point(float(out.at[i, "longitude"]), float(out.at[i, "latitude"])) for i in pip_candidates],
            crs="EPSG:4326",
        )
        joined = gpd.sjoin(
            pts_gdf,
            t1_gdf_4326[["istatCode", "geometry"]],
            how="left",
            predicate="intersects",
        ).drop_duplicates(subset=["_row_idx"], keep="first")
        for _, jrow in joined.iterrows():
            if pd.notna(jrow["istatCode"]):
                ridx = int(jrow["_row_idx"])
                out.at[ridx, "istatCode"] = str(jrow["istatCode"])
                out.at[ridx, "istatRemapMethod"] = "spatial_pip"

    # Step 5: Exact name fallback / unmapped finalisation
    for idx in needs_pip_indices:
        if out.at[idx, "istatRemapMethod"] == "pending_pip":
            matched = match_t1_by_name(out.at[idx, "rawMunicipalityName"])
            if matched:
                out.at[idx, "istatCode"] = matched
                out.at[idx, "istatRemapMethod"] = "t1_name_exact"
            else:
                out.at[idx, "istatRemapMethod"] = "unmapped"

    # Audit every non-direct row
    remapped = out[out["istatRemapMethod"] != "direct_t1"]
    if len(remapped) > 0:
        grouped = (
            remapped.groupby(
                ["rawIstatCode", "rawMunicipalityName", "istatCode", "istatRemapMethod"],
                dropna=False,
            )
            .size()
            .reset_index(name="rows")
        )
        for _, g in grouped.iterrows():
            new_code = None if pd.isna(g["istatCode"]) else str(g["istatCode"])
            audit_records.append(
                {
                    "sourceDataset": source_name,
                    "rawIstatCode": None if pd.isna(g["rawIstatCode"]) else str(g["rawIstatCode"]),
                    "rawMunicipalityName": None if pd.isna(g["rawMunicipalityName"]) else str(g["rawMunicipalityName"]),
                    "newIstatCode": new_code,
                    "newMunicipalityName": t1_code_to_name.get(new_code) if new_code else None,
                    "method": str(g["istatRemapMethod"]),
                    "rows": int(g["rows"]),
                }
            )
        print(f"  ISTAT remap ({source_name}): {len(remapped)} rows non-direct")
        for _, g in grouped.iterrows():
            nc = "UNMAPPED" if pd.isna(g["istatCode"]) else str(g["istatCode"])
            nn = t1_code_to_name.get(nc, "?")
            print(
                f"    {g['rawIstatCode']} ({g['rawMunicipalityName']}) -> "
                f"{nc} ({nn}) | method={g['istatRemapMethod']} | rows={int(g['rows'])}"
            )
    else:
        print(f"  ISTAT remap ({source_name}): 0 rows needed remapping")

    return out


# ---------------------------------------------------------------------------
# Dataset cleaners
# ---------------------------------------------------------------------------
def clean_t1_municipalities(
    raw_dir: Path, out_dir: Path, summary: dict[str, Any]
) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    banner("T1: ISTAT MUNICIPALITIES (Limiti 2026)")
    zip_path = raw_dir / "istat_limiti_2026_g.zip"
    with zipfile.ZipFile(zip_path) as zf:
        com_shps = [n for n in zf.namelist() if "Com" in n and n.lower().endswith(".shp")]
    if not com_shps:
        raise FileNotFoundError(f"No municipality shapefile found in {zip_path}")

    gdf = gpd.read_file(f"zip://{zip_path}!{com_shps[0]}", encoding="utf-8")
    rows_before = len(gdf)
    src_crs = str(gdf.crs)
    print(f"  Loaded {com_shps[0]} | CRS={src_crs} | Italy rows={rows_before}")

    gdf["COD_PROV"] = gdf["COD_PROV"].astype(str).str.strip().str.zfill(3)
    tn = gdf[gdf["COD_PROV"] == "022"].copy()
    rows_after = len(tn)
    print(f"  Filtered COD_PROV=022: {rows_before} -> {rows_after} (removed {rows_before - rows_after} non-Trentino)")

    # Compute true metric area and centroids in projected CRS (EPSG:32632)
    tn_proj = tn.to_crs(epsg=32632) if (tn.crs is not None and tn.crs.is_geographic) else tn.copy()
    tn_proj["areaKm2"] = (tn_proj.geometry.area / 1_000_000.0).round(4)
    centroids_4326 = gpd.GeoSeries(tn_proj.geometry.centroid, crs=tn_proj.crs).to_crs(epsg=4326)

    tn_4326 = tn_proj.to_crs(epsg=4326)
    tn_4326["istatCode"] = tn_4326["PRO_COM_T"].astype(str).str.strip().str.zfill(6)
    tn_4326["name"] = tn_4326["COMUNE"].map(clean_text)
    tn_4326["altName"] = tn_4326["COMUNE_A"].map(clean_text) if "COMUNE_A" in tn_4326.columns else None

    bad_enc = tn_4326[
        tn_4326["name"].fillna("").str.contains(r"[ÃâÂ\ufffd]", regex=True)
        | tn_4326["altName"].fillna("").str.contains(r"[ÃâÂ\ufffd]", regex=True)
    ]
    if len(bad_enc) > 0:
        print(f"  [WARN] Possible mojibake in T1 names: {bad_enc[['istatCode', 'name', 'altName']].to_dict('records')}")

    tn_4326["province"] = "Trento"
    tn_4326["provinceCode"] = "022"
    tn_4326["regionCode"] = tn_4326["COD_REG"].map(lambda x: zfill_code(x, 2))
    tn_4326["centroidLat"] = centroids_4326.y.round(6).values
    tn_4326["centroidLon"] = centroids_4326.x.round(6).values
    tn_4326["referenceDate"] = "2026-01-01"

    assert tn_4326["istatCode"].is_unique, "Duplicate istatCode in T1!"
    assert tn_4326["istatCode"].str.fullmatch(r"022\d{3}").all(), "Non-022xxxxxx code in T1!"

    # Optional read-only cross-check + Wikidata ID enrichment from OSM
    osm_path = raw_dir / "osm_comuni_trentino.json"
    wikidata_map: dict[str, str | None] = {}
    if osm_path.exists():
        osm_data = json.loads(osm_path.read_text(encoding="utf-8"))
        for el in osm_data.get("elements", []):
            tags = el.get("tags", {})
            ic = zfill_code(tags.get("ref:ISTAT"), 6)
            if ic:
                wikidata_map[ic] = clean_text(tags.get("wikidata"))
        osm_set = set(wikidata_map.keys())
        t1_set = set(tn_4326["istatCode"])
        print(f"  OSM cross-check: in_T1_only={sorted(t1_set - osm_set)} | in_OSM_only={sorted(osm_set - t1_set)}")
        tn_4326["wikidataId"] = tn_4326["istatCode"].map(wikidata_map)
    else:
        tn_4326["wikidataId"] = None

    cols = [
        "istatCode", "name", "altName", "province", "provinceCode", "regionCode",
        "areaKm2", "centroidLat", "centroidLon", "wikidataId", "referenceDate", "geometry",
    ]
    tn_4326 = tn_4326[cols].sort_values("istatCode").reset_index(drop=True)

    # Validate Trentino bbox after reprojection
    bounds = tn_4326.total_bounds  # minx, miny, maxx, maxy
    print(f"  Reprojected CRS=EPSG:4326 | bounds=({bounds[1]:.4f}..{bounds[3]:.4f} N, {bounds[0]:.4f}..{bounds[2]:.4f} E)")

    geojson_path = out_dir / "t1_municipalities.geojson"
    csv_path = out_dir / "t1_municipalities.csv"
    tn_4326.to_file(geojson_path, driver="GeoJSON")
    tn_csv = tn_4326.drop(columns=["geometry"]).copy()
    write_csv(tn_csv, csv_path)

    summary["datasets"]["T1_municipalities"] = {
        "rows_before": rows_before,
        "rows_removed": rows_before - rows_after,
        "removal_reason": "Filtered to Autonomous Province of Trento (COD_PROV=022)",
        "rows_after": rows_after,
        "source_crs": src_crs,
        "output_crs": "EPSG:4326",
        "outputs": [geojson_path.name, csv_path.name],
    }
    return tn_4326, tn_csv


def clean_t2_population(
    raw_dir: Path,
    out_dir: Path,
    t1_codes: set[str],
    include_age_brackets: bool,
    summary: dict[str, Any],
) -> pd.DataFrame:
    banner("T2: DEMO ISTAT POSAS")
    zip_path = raw_dir / "demo_istat_posas_2025_comuni.zip"
    with zipfile.ZipFile(zip_path) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        raw_text = zf.read(csv_name).decode("utf-8-sig")

    lines = raw_text.splitlines()
    header_idx = next(i for i, ln in enumerate(lines[:10]) if ln.count(";") >= 5)
    banner_text = " ".join(lines[:header_idx])
    yr_match = re.search(r"(20\d{2})", banner_text) or re.search(r"(20\d{2})", zip_path.name)
    ref_year = int(yr_match.group(1)) if yr_match else 2025
    ref_date = f"{ref_year}-01-01"

    df = pd.read_csv(
        io.StringIO("\n".join(lines[header_idx:])),
        sep=";",
        dtype=str,
        keep_default_na=True,
    )
    df.columns = [c.strip() for c in df.columns]
    rows_before = len(df)

    code_col = next(c for c in df.columns if "CODICE" in c.upper() or "PRO_COM" in c.upper())
    name_col = next((c for c in df.columns if c.strip().lower() == "comune"), df.columns[1])
    age_col = next(c for c in df.columns if "ET" in c.upper())
    tot_candidates = [c for c in df.columns if "TOT" in c.upper()]
    pop_col = next((c for c in df.columns if c.strip().lower() == "totale"), tot_candidates[-1])
    m_col = next((c for c in df.columns if "maschi" in c.lower() and "totale" in c.lower()), None)
    f_col = next((c for c in df.columns if "femmine" in c.lower() and "totale" in c.lower()), None)

    print(f"  Read {csv_name} | skipped={header_idx} banner line(s) | rows={rows_before} | refYear={ref_year}")
    print(f"  Columns used: code={code_col}, age={age_col}, pop={pop_col}, male={m_col}, female={f_col}")

    df["istatCode"] = df[code_col].map(lambda x: zfill_code(x, 6))
    df["ageStr"] = df[age_col].astype(str).str.strip().str.lower()
    tn = df[df["istatCode"].fillna("").str.startswith("022")].copy()
    print(f"  Trentino rows: {len(tn)} | unique munis: {tn['istatCode'].nunique()}")

    is_total = tn["ageStr"].isin({"999", "totale"})
    tot_rows = tn[is_total].copy()
    detail_rows = tn[~is_total].copy()

    tot_rows["residentPopulation"] = pd.to_numeric(tot_rows[pop_col].str.strip(), errors="coerce")
    if m_col:
        tot_rows["malePopulation"] = pd.to_numeric(tot_rows[m_col].str.strip(), errors="coerce")
    if f_col:
        tot_rows["femalePopulation"] = pd.to_numeric(tot_rows[f_col].str.strip(), errors="coerce")

    non_numeric = int(tot_rows["residentPopulation"].isna().sum())
    assert non_numeric == 0, f"Found {non_numeric} non-numeric Totale values in T2!"

    # Integrity check 1: male + female == total
    if m_col and f_col:
        mf_mismatch = int((tot_rows["malePopulation"] + tot_rows["femalePopulation"] != tot_rows["residentPopulation"]).sum())
        print(f"  Check male+female==total mismatches: {mf_mismatch}")

    # Integrity check 2: sum(single-year ages) == age 999 total
    detail_rows["pop_num"] = pd.to_numeric(detail_rows[pop_col].str.strip(), errors="coerce")
    age_sums = detail_rows.groupby("istatCode")["pop_num"].sum()
    chk = tot_rows.set_index("istatCode")["residentPopulation"].compare(age_sums.reindex(tot_rows["istatCode"]))
    print(f"  Check sum(ages)==total(999) mismatches: {len(chk)}")

    # Align against T1
    t2_set = set(tot_rows["istatCode"])
    print(f"  vs T1: in_T1_only={sorted(t1_codes - t2_set)} | in_T2_only={sorted(t2_set - t1_codes)}")

    out_df = pd.DataFrame(
        {
            "istatCode": tot_rows["istatCode"],
            "municipalityName": tot_rows[name_col].map(clean_text),
            "referenceYear": ref_year,
            "referenceDate": ref_date,
            "residentPopulation": tot_rows["residentPopulation"].astype("Int64"),
            "malePopulation": tot_rows["malePopulation"].astype("Int64") if m_col else pd.NA,
            "femalePopulation": tot_rows["femalePopulation"].astype("Int64") if f_col else pd.NA,
        }
    ).sort_values("istatCode").reset_index(drop=True)

    out_path = out_dir / "t2_population_statistics.csv"
    write_csv(out_df, out_path)
    outputs = [out_path.name]

    if include_age_brackets:
        age_out = pd.DataFrame(
            {
                "istatCode": detail_rows["istatCode"],
                "age": pd.to_numeric(detail_rows["ageStr"].str.replace("+", "", regex=False), errors="coerce").astype("Int64"),
                "referenceYear": ref_year,
                "residentPopulation": detail_rows["pop_num"].astype("Int64"),
                "malePopulation": pd.to_numeric(detail_rows[m_col].str.strip(), errors="coerce").astype("Int64") if m_col else pd.NA,
                "femalePopulation": pd.to_numeric(detail_rows[f_col].str.strip(), errors="coerce").astype("Int64") if f_col else pd.NA,
            }
        ).sort_values(["istatCode", "age"]).reset_index(drop=True)
        age_path = out_dir / "t2_population_by_age.csv"
        write_csv(age_out, age_path)
        outputs.append(age_path.name)

    tot_pop = int(out_df["residentPopulation"].sum())
    print(f"  Cleaned total-age rows: {len(out_df)} | sum(residentPopulation)={tot_pop:,}")

    summary["datasets"]["T2_population_statistics"] = {
        "rows_before": rows_before,
        "rows_removed": rows_before - len(out_df),
        "removal_reason": "Filtered to Trentino (022*) and aggregated age-999 municipality totals",
        "rows_after": len(out_df),
        "reference_year": ref_year,
        "total_population": tot_pop,
        "min_population": int(out_df["residentPopulation"].min()),
        "max_population": int(out_df["residentPopulation"].max()),
        "outputs": outputs,
    }
    return out_df


def build_management_lookup(out_dir: Path) -> pd.DataFrame:
    mgmt_rows = [
        ("MGMT_DIRECT", "Directly Managed (Public)", "STRUTTURA / OSPEDALE A GESTIONE DIRETTA", True),
        ("MGMT_CLASSIFIED", "Classified / Assimilated Hospital", "OSPEDALE CLASSIFICATO (L. 132/1968)", False),
        ("MGMT_PRIVATE", "Private Clinic / Care Home", "CASA DI CURA PRIVATA", False),
        ("MGMT_NON_DIRECT", "Non-Directly Managed (Accredited / Contracted)", "STRUTTURA NON DIRETTAMENTE GESTITA", False),
    ]
    df = pd.DataFrame(mgmt_rows, columns=["managementTypeCode", "labelEn", "labelIt", "isPublicDirect"])
    write_csv(df, out_dir / "lookup_management_types.csv")
    return df


def clean_t3_hospitals(
    raw_dir: Path,
    out_dir: Path,
    t1_gdf_4326: gpd.GeoDataFrame,
    manual_map: dict[str, str],
    redact_personal_emails: bool,
    audit_records: list[dict[str, Any]],
    summary: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    banner("T3: APSS HOSPITALS (apss_ospedali.csv)")
    df, enc, sep = read_smart_csv(raw_dir / "apss_ospedali.csv")
    rows_before = len(df)
    print(f"  Loaded {rows_before} rows | enc={enc} | sep={sep!r}")

    lat, lon, swapped, valid_both, in_tn = parse_coord_pair(df["LATITUDINE_P"], df["LONGITUDINE_P"])
    emails_clean, emails_redacted = zip(*[sanitize_email(v, redact_personal_emails) for v in df["E_MAIL"]])

    hosp_mgmt_map = {"01": "MGMT_DIRECT", "04": "MGMT_CLASSIFIED", "05": "MGMT_PRIVATE"}
    cod_osp = df["COD_OSP"].map(lambda x: zfill_code(x, 6))

    cleaned = pd.DataFrame(
        {
            "facilityId": "H_" + cod_osp.astype(str),
            "sourceCode": cod_osp,
            "sourceRecordId": df["COD_OSP_OD"].map(clean_text),
            "name": df["OSPEDALE"].map(clean_text),
            "aslCode": df["COD_ASL"].map(lambda x: zfill_code(x, 3)),
            "regionCode": df["COD_REGIONE"].map(lambda x: zfill_code(x, 3)),
            "hospitalTypeCode": df["COD_TIPO_OSP"].map(lambda x: zfill_code(x, 2)),
            "hospitalType": df["TIPO_OSP"].map(clean_text),
            "managementTypeCode": df["COD_TIPO_OSP"].map(lambda x: hosp_mgmt_map.get(zfill_code(x, 2) or "")),
            "vatId": df["PARTITA_IVA"].map(lambda x: zfill_code(x, 11)),
            "rawIstatCode": df["COD_COMUNE"].map(lambda x: zfill_code(x, 6)),
            "rawMunicipalityName": df["COMUNE"].map(clean_text),
            "address": df["INDIRIZZO"].map(clean_text),
            "cap": df["CAP"].map(lambda x: zfill_code(x, 5)),
            "latitude": lat,
            "longitude": lon,
            "coordSwapped": swapped,
            "hasCoordinates": valid_both,
            "inTrentinoBbox": in_tn,
            "sourceDataset": "T3_ospedali",
        }
    )
    cleaned = resolve_istat_codes(cleaned, "T3_ospedali", t1_gdf_4326, manual_map, audit_records)
    assert cleaned["facilityId"].is_unique, "Duplicate facilityId in T3_ospedali!"

    contacts = pd.DataFrame(
        {
            "contactId": "CT_" + cleaned["facilityId"],
            "facilityId": cleaned["facilityId"],
            "phone": df["TELEFONO"].map(clean_phone),
            "fax": df["FAX"].map(clean_phone),
            "email": list(emails_clean),
            "website": df["SITO_WEB"].map(clean_website),
            "emailRedacted": list(emails_redacted),
            "sourceDataset": "T3_ospedali",
        }
    )

    n_redacted = int(sum(emails_redacted))
    print(f"  Swapped coords fixed: {int(swapped.sum())} | Personal emails redacted (GDPR): {n_redacted}")
    write_csv(cleaned, out_dir / "t3_hospitals.csv")

    summary["datasets"]["T3_hospitals"] = {
        "rows_before": rows_before,
        "rows_removed": 0,
        "rows_after": len(cleaned),
        "coords_swapped_fixed": int(swapped.sum()),
        "personal_emails_redacted": n_redacted,
        "outputs": ["t3_hospitals.csv"],
    }
    return cleaned, contacts


def clean_t4_dispensaries(
    raw_dir: Path,
    out_dir: Path,
    t1_gdf_4326: gpd.GeoDataFrame,
    manual_map: dict[str, str],
    drop_missing_coords: bool,
    audit_records: list[dict[str, Any]],
    summary: dict[str, Any],
) -> pd.DataFrame:
    banner("T4: APSS PHARMACIES & PARAPHARMACIES")
    farm_df, f_enc, f_sep = read_smart_csv(raw_dir / "apss_farmacie.csv")
    para_df, p_enc, p_sep = read_smart_csv(raw_dir / "apss_parafarmacie.csv")
    print(f"  apss_farmacie.csv: {len(farm_df)} rows (enc={f_enc}, sep={f_sep!r})")
    print(f"  apss_parafarmacie.csv: {len(para_df)} rows (enc={p_enc}, sep={p_sep!r})")

    # Pharmacies
    f_lat, f_lon, f_sw, f_vb, f_in = parse_coord_pair(farm_df["LATITUDINE_P"], farm_df["LONGITUDINE_P"])
    f_dates, f_bad_dates = zip(*[clean_date_iso(v) for v in farm_df["DATA_INIZIO"]])
    f_code = farm_df["COD_FARMACIA"].map(clean_text)
    f_type = farm_df["TIPOLOGIA"].map(clean_text)
    pharmacies = pd.DataFrame(
        {
            "facilityId": "D_F_" + f_code.astype(str),
            "sourceCode": f_code,
            "sourceRecordId": farm_df["COD_FARMACIA_OD"].map(clean_text),
            "name": farm_df["FARMACIA"].map(clean_text),
            "dispensaryCategory": "pharmacy",
            "dispensaryType": f_type,
            "dispensaryTypeEn": f_type.map(lambda x: DISPENSARY_TYPE_EN_MAP.get(x or "", x)),
            "vatId": farm_df["IVA"].map(lambda x: zfill_code(x, 11)),
            "startDate": list(f_dates),
            "rawIstatCode": farm_df["COD_COMUNE"].map(lambda x: zfill_code(x, 6)),
            "rawMunicipalityName": farm_df["COMUNE"].map(clean_text),
            "hamlet": farm_df["FRAZIONE"].map(clean_text),
            "address": farm_df["INDIRIZZO"].map(clean_text),
            "cap": farm_df["CAP"].map(lambda x: zfill_code(x, 5)),
            "latitude": f_lat,
            "longitude": f_lon,
            "coordSwapped": f_sw,
            "hasCoordinates": f_vb,
            "inTrentinoBbox": f_in,
            "managementTypeCode": None,
            "sourceDataset": "T4_farmacie",
        }
    )
    pharmacies = resolve_istat_codes(pharmacies, "T4_farmacie", t1_gdf_4326, manual_map, audit_records)

    # Parapharmacies
    p_lat, p_lon, p_sw, p_vb, p_in = parse_coord_pair(para_df["LATITUDINE_P"], para_df["LONGITUDINE_P"])
    p_dates, p_bad_dates = zip(*[clean_date_iso(v) for v in para_df["DATA_INIZIO"]])
    p_code = para_df["COD_PARAFARMACIA"].map(clean_text)
    parapharmacies = pd.DataFrame(
        {
            "facilityId": "D_P_" + p_code.astype(str),
            "sourceCode": p_code,
            "sourceRecordId": para_df["COD_PARAFARMACIA_OD"].map(clean_text),
            "name": para_df["PARAFARMACIA"].map(clean_text),
            "dispensaryCategory": "parapharmacy",
            "dispensaryType": "PARAFARMACIA",
            "dispensaryTypeEn": "Parapharmacy",
            "vatId": para_df["IVA"].map(lambda x: zfill_code(x, 11)),
            "startDate": list(p_dates),
            "rawIstatCode": para_df["COD_COMUNE"].map(lambda x: zfill_code(x, 6)),
            "rawMunicipalityName": para_df["COMUNE"].map(clean_text),
            "hamlet": para_df["FRAZIONE"].map(clean_text),
            "address": para_df["INDIRIZZO"].map(clean_text),
            "cap": para_df["CAP"].map(lambda x: zfill_code(x, 5)),
            "latitude": p_lat,
            "longitude": p_lon,
            "coordSwapped": p_sw,
            "hasCoordinates": p_vb,
            "inTrentinoBbox": p_in,
            "managementTypeCode": None,
            "sourceDataset": "T4_parafarmacie",
        }
    )
    parapharmacies = resolve_istat_codes(parapharmacies, "T4_parafarmacie", t1_gdf_4326, manual_map, audit_records)

    combined = pd.concat([pharmacies, parapharmacies], ignore_index=True)
    rows_before = len(combined)
    missing_coords = int((~combined["hasCoordinates"]).sum())
    bad_dates_total = int(sum(f_bad_dates) + sum(p_bad_dates))

    rows_removed = 0
    removal_reason = "None (missing-coordinate pharmacies retained with hasCoordinates=False)"
    if drop_missing_coords and missing_coords > 0:
        combined = combined[combined["hasCoordinates"]].copy().reset_index(drop=True)
        rows_removed = missing_coords
        removal_reason = "Dropped records with missing coordinates (--drop-missing-coords)"

    assert combined["facilityId"].is_unique, "Duplicate facilityId in T4_dispensaries!"
    print(
        f"  Combined dispensaries: {rows_before} -> {len(combined)} | "
        f"missing_coords={missing_coords} | unparseable_dates={bad_dates_total}"
    )

    write_csv(combined, out_dir / "t4_dispensaries.csv")
    summary["datasets"]["T4_dispensaries"] = {
        "rows_before": rows_before,
        "pharmacies_raw": len(farm_df),
        "parapharmacies_raw": len(para_df),
        "rows_removed": rows_removed,
        "removal_reason": removal_reason,
        "rows_after": len(combined),
        "missing_coordinates": missing_coords,
        "unparseable_dates": bad_dates_total,
        "outputs": ["t4_dispensaries.csv"],
    }
    return combined


def clean_t5_sanstrut(
    raw_dir: Path,
    out_dir: Path,
    t1_gdf_4326: gpd.GeoDataFrame,
    manual_map: dict[str, str],
    redact_personal_emails: bool,
    drop_sanstrut_hospitals: bool,
    audit_records: list[dict[str, Any]],
    summary: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    banner("T5: APSS CARE STRUCTURES (apss_strutture_sanitarie.csv)")
    df, enc, sep = read_smart_csv(raw_dir / "apss_strutture_sanitarie.csv")
    rows_before = len(df)
    print(f"  Loaded {rows_before} rows | enc={enc} | sep={sep!r}")

    lat, lon, swapped, valid_both, in_tn = parse_coord_pair(df["LATITUDINE_P"], df["LONGITUDINE_P"])
    emails_clean, emails_redacted = zip(*[sanitize_email(v, redact_personal_emails) for v in df["E_MAIL"]])
    mgmt_map = {"1": "MGMT_DIRECT", "2": "MGMT_NON_DIRECT"}

    swapped_ids = df.loc[swapped, "COD_STRUTTURA_OD"].tolist()
    if swapped_ids:
        print(f"  Fixed {len(swapped_ids)} swapped lat/lon rows: {swapped_ids}")

    cod_str = df["COD_STRUTTURA"].map(lambda x: zfill_code(x, 6))
    svc_code = df["COD_TIPO_ASSISTENZA"].map(clean_text)
    svc_name_it = df["ASSISTENZA"].map(clean_text)
    tipo_str_it = df["TIPO_STRUTTURA"].map(clean_text)

    work = pd.DataFrame(
        {
            "facilityId": "C_" + cod_str.astype(str),
            "sourceCode": cod_str,
            "sourceRecordId": df["COD_STRUTTURA_OD"].map(clean_text),
            "name": df["STRUTTURA"].map(clean_text),
            "aslCode": df["COD_ASL"].map(lambda x: zfill_code(x, 3)),
            "regionCode": df["COD_REGIONE"].map(lambda x: zfill_code(x, 3)),
            "vatId": df["PARTITA_IVA"].map(lambda x: zfill_code(x, 11)),
            "rawIstatCode": df["COD_COMUNE"].map(lambda x: zfill_code(x, 6)),
            "rawMunicipalityName": df["COMUNE"].map(clean_text),
            "address": df["INDIRIZZO"].map(clean_text),
            "cap": df["CAP"].map(lambda x: zfill_code(x, 5)),
            "phone": df["TELEFONO"].map(clean_phone),
            "fax": df["FAX"].map(clean_phone),
            "email": list(emails_clean),
            "emailRedacted": list(emails_redacted),
            "website": df["SITO_WEB"].map(clean_website),
            "serviceCode": svc_code,
            "serviceNameIt": svc_name_it,
            "managementTypeCode": df["COD_TIPO_RAPPORTO"].map(lambda x: mgmt_map.get(clean_text(x) or "")),
            "structureTypeIt": tipo_str_it,
            "careType": tipo_str_it.map(lambda x: T5_STRUCTURE_TYPE_MAP.get(x or "", x)),
            "latitude": lat,
            "longitude": lon,
            "coordSwapped": swapped,
            "hasCoordinates": valid_both,
            "inTrentinoBbox": in_tn,
            "sourceDataset": "T5_sanstrut",
        }
    )

    # Resolve obsolete ISTAT codes AFTER swapping lat/lon so PIP uses true positions
    work = resolve_istat_codes(work, "T5_sanstrut", t1_gdf_4326, manual_map, audit_records)
    work = work.sort_values("sourceRecordId").reset_index(drop=True)

    # 1) Care service lookup derived directly from CSV (avoids S06/S08 guesswork)
    svc_lookup = (
        work[["serviceCode", "serviceNameIt"]]
        .dropna(subset=["serviceCode"])
        .drop_duplicates()
        .sort_values("serviceCode")
        .reset_index(drop=True)
    )
    svc_lookup["serviceNameEn"] = svc_lookup["serviceNameIt"].map(
        lambda x: ITALIAN_TO_ENGLISH_SERVICE.get((x or "").upper(), x)
    )
    unknown_svcs = svc_lookup[~svc_lookup["serviceNameIt"].str.upper().isin(ITALIAN_TO_ENGLISH_SERVICE)]
    if len(unknown_svcs) > 0:
        print(f"  [WARN] Unmapped Italian ASSISTENZA labels: {unknown_svcs['serviceNameIt'].tolist()}")

    # 2) Facility <-> CareService bridge table (preserves all 258 service assignments)
    bridge = work[["facilityId", "serviceCode", "sourceRecordId", "careType"]].copy()
    assert bridge["sourceRecordId"].is_unique, "Duplicate COD_STRUTTURA_OD in T5_sanstrut!"

    # 3) Deduplicated facility table (1 row per unique COD_STRUTTURA)
    conflicts: list[str] = []
    dedup_rows: list[dict[str, Any]] = []
    for fid, grp in work.groupby("facilityId", sort=True):
        def first_nn(col: str) -> Any:
            vals = grp[col].dropna()
            return vals.iloc[0] if len(vals) > 0 else None

        uniq_types = sorted({str(v) for v in grp["careType"].dropna()})
        uniq_mgmt = sorted({str(v) for v in grp["managementTypeCode"].dropna()})
        uniq_istat = sorted({str(v) for v in grp["istatCode"].dropna()})
        if len(uniq_mgmt) > 1:
            conflicts.append(f"{fid}: multiple managementTypeCode={uniq_mgmt}")
        if len(uniq_istat) > 1:
            conflicts.append(f"{fid}: multiple istatCode={uniq_istat}")
        lats = grp["latitude"].dropna()
        lons = grp["longitude"].dropna()
        if len(lats) > 1 and (lats.max() - lats.min() > 0.0005 or lons.max() - lons.min() > 0.0005):
            conflicts.append(f"{fid}: coordinate spread >0.0005 deg across service rows")

        name_val = first_nn("name") or ""
        dedup_rows.append(
            {
                "facilityId": fid,
                "sourceCode": first_nn("sourceCode"),
                "name": name_val,
                "aslCode": first_nn("aslCode"),
                "regionCode": first_nn("regionCode"),
                "vatId": first_nn("vatId"),
                "careType": uniq_types[0] if uniq_types else None,
                "careTypesAll": "|".join(uniq_types) if uniq_types else None,
                "serviceCodesAll": "|".join(sorted({str(v) for v in grp["serviceCode"].dropna()})),
                "serviceRowCount": int(len(grp)),
                "managementTypeCode": first_nn("managementTypeCode"),
                "istatCode": first_nn("istatCode"),
                "rawIstatCode": first_nn("rawIstatCode"),
                "rawMunicipalityName": first_nn("rawMunicipalityName"),
                "istatRemapMethod": first_nn("istatRemapMethod"),
                "address": first_nn("address"),
                "cap": first_nn("cap"),
                "latitude": first_nn("latitude"),
                "longitude": first_nn("longitude"),
                "coordSwapped": bool(grp["coordSwapped"].any()),
                "hasCoordinates": bool(pd.notna(first_nn("latitude")) and pd.notna(first_nn("longitude"))),
                "inTrentinoBbox": bool(grp["inTrentinoBbox"].any()),
                "isHospitalOverlapCandidate": "OSPEDAL" in name_val.upper(),
                "sourceDataset": "T5_sanstrut",
                "_phone": first_nn("phone"),
                "_fax": first_nn("fax"),
                "_email": first_nn("email"),
                "_website": first_nn("website"),
                "_emailRedacted": bool(grp["emailRedacted"].any()),
            }
        )

    facilities = pd.DataFrame(dedup_rows)
    if conflicts:
        print(f"  [NOTE] Multi-service attribute differences ({len(conflicts)}):")
        for c in conflicts[:15]:
            print(f"    - {c}")

    hosp_candidates = int(facilities["isHospitalOverlapCandidate"].sum())
    rows_removed_hosp = 0
    if drop_sanstrut_hospitals and hosp_candidates > 0:
        drop_ids = set(facilities.loc[facilities["isHospitalOverlapCandidate"], "facilityId"])
        facilities = facilities[~facilities["facilityId"].isin(drop_ids)].copy().reset_index(drop=True)
        bridge = bridge[~bridge["facilityId"].isin(drop_ids)].copy().reset_index(drop=True)
        rows_removed_hosp = len(drop_ids)

    contacts = pd.DataFrame(
        {
            "contactId": "CT_" + facilities["facilityId"],
            "facilityId": facilities["facilityId"],
            "phone": facilities["_phone"],
            "fax": facilities["_fax"],
            "email": facilities["_email"],
            "website": facilities["_website"],
            "emailRedacted": facilities["_emailRedacted"],
            "sourceDataset": "T5_sanstrut",
        }
    )
    facilities_out = facilities.drop(columns=["_phone", "_fax", "_email", "_website", "_emailRedacted"])

    n_redacted = int(sum(emails_redacted))
    print(
        f"  Deduplicated: {rows_before} service rows -> {len(facilities_out)} unique facilities | "
        f"hospital_overlap_candidates={hosp_candidates} | personal_emails_redacted={n_redacted}"
    )

    write_csv(facilities_out, out_dir / "t5_care_structures.csv")
    write_csv(bridge, out_dir / "t5_facility_care_services.csv")
    write_csv(svc_lookup, out_dir / "lookup_care_services.csv")

    summary["datasets"]["T5_care_structures"] = {
        "rows_before": rows_before,
        "rows_removed_dedup": rows_before - (len(facilities_out) + rows_removed_hosp),
        "rows_removed_hospital_overlap": rows_removed_hosp,
        "rows_after": len(facilities_out),
        "bridge_rows_after": len(bridge),
        "care_services_count": len(svc_lookup),
        "coords_swapped_fixed": len(swapped_ids),
        "swapped_ids": swapped_ids,
        "hospital_overlap_candidates": hosp_candidates,
        "personal_emails_redacted": n_redacted,
        "outputs": [
            "t5_care_structures.csv",
            "t5_facility_care_services.csv",
            "lookup_care_services.csv",
        ],
    }
    return facilities_out, bridge, svc_lookup, contacts


def clean_t5_rehabilitation(
    raw_dir: Path,
    out_dir: Path,
    t1_gdf_4326: gpd.GeoDataFrame,
    manual_map: dict[str, str],
    audit_records: list[dict[str, Any]],
    summary: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    banner("T5: REHABILITATION STRUCTURES (RIASTRUT001.csv)")
    path = raw_dir / "ckan_discovered" / "strutture-di-riabilitazione_RIASTRUT001.csv"
    df, enc, sep = read_smart_csv(path)
    rows_before = len(df)
    print(f"  Loaded {rows_before} rows | enc={enc} | sep={sep!r}")

    lat, lon, swapped, valid_both, in_tn = parse_coord_pair(df["LATITUDINE_P"], df["LONGITUDINE_P"])
    cod_ria = df["COD_RIA"].map(lambda x: zfill_code(x, 6))
    cleaned = pd.DataFrame(
        {
            "facilityId": "R_" + cod_ria.astype(str),
            "sourceCode": cod_ria,
            "sourceRecordId": df["COD_RIA_OD"].map(clean_text),
            "name": df["STRUTTURA"].map(clean_text),
            "aslCode": df["COD_ASL"].map(lambda x: zfill_code(x, 3)),
            "regionCode": df["COD_REGIONE"].map(lambda x: zfill_code(x, 3)),
            "rawIstatCode": df["COD_COMUNE"].map(lambda x: zfill_code(x, 6)),
            "rawMunicipalityName": df["COMUNE"].map(clean_text),
            "address": None,
            "cap": None,
            "latitude": lat,
            "longitude": lon,
            "coordSwapped": swapped,
            "hasCoordinates": valid_both,
            "inTrentinoBbox": in_tn,
            "managementTypeCode": None,
            "sourceDataset": "T5_riabilitazione",
        }
    )
    cleaned = resolve_istat_codes(cleaned, "T5_riabilitazione", t1_gdf_4326, manual_map, audit_records)
    contacts = pd.DataFrame(
        {
            "contactId": "CT_" + cleaned["facilityId"],
            "facilityId": cleaned["facilityId"],
            "phone": df["TELEFONO"].map(clean_phone),
            "fax": None,
            "email": None,
            "website": None,
            "emailRedacted": False,
            "sourceDataset": "T5_riabilitazione",
        }
    )
    write_csv(cleaned, out_dir / "t5_rehabilitation_structures.csv")
    summary["datasets"]["T5_rehabilitation_structures"] = {
        "rows_before": rows_before,
        "rows_removed": 0,
        "rows_after": len(cleaned),
        "outputs": ["t5_rehabilitation_structures.csv"],
    }
    return cleaned, contacts


def clean_t5_capacity(
    raw_dir: Path,
    out_dir: Path,
    valid_care_ids: set[str],
    summary: dict[str, Any],
) -> pd.DataFrame:
    banner("T5: CAPACITY STATISTICS (residential + semi-residential)")
    res_df, r_enc, r_sep = read_smart_csv(raw_dir / "apss_assistenza_residenziale.csv")
    semi_path = raw_dir / "ckan_discovered" / "assistenza-semiresidenziale_ASSSEMIRESIDENZIALE001.csv"
    semi_df, s_enc, s_sep = read_smart_csv(semi_path)
    print(f"  residenziale: {len(res_df)} rows (enc={r_enc}, sep={r_sep!r})")
    print(f"  semiresidenziale: {len(semi_df)} rows (enc={s_enc}, sep={s_sep!r})")
    
    res_out = pd.DataFrame(
        {
            "facilityId": "C_" + res_df["COD_STRUTTURA"].map(lambda x: zfill_code(x, 6)).astype(str),
            "sourceRecordId": res_df["COD_STRUTTURA_OD"].map(clean_text),
            "structureName": res_df["STRUTTURA"].map(clean_text),
            "careSetting": "residential",
            "serviceCode": res_df["COD_TIPO_ASSISTENZA"].map(clean_text),
            "referenceYear": pd.to_numeric(res_df["ANNO"].str.strip(), errors="coerce").astype("Int64"),
            "numBeds": pd.to_numeric(res_df["NUM_POSTI"].str.strip(), errors="coerce").astype("Int64"),
            "numUsers": pd.to_numeric(res_df["NUM_UTENTI"].str.strip(), errors="coerce").astype("Int64"),
            "numAssistanceDays": pd.to_numeric(res_df["NUM_GG_ASSISTENZA"].str.strip(), errors="coerce").astype("Int64"),
            "numAdmissions": pd.to_numeric(res_df["NUM_AMMISSIONI"].str.strip(), errors="coerce").astype("Int64"),
            "numDischarges": pd.to_numeric(res_df["NUM_DIMISSIONI"].str.strip(), errors="coerce").astype("Int64"),
            "sourceDataset": "T5_residenziale",
        }
    )

    semi_out = pd.DataFrame(
        {
            "facilityId": "C_" + semi_df["COD_STRUTTURA"].map(lambda x: zfill_code(x, 6)).astype(str),
            "sourceRecordId": semi_df["COD_STRUTTURA_OD"].map(clean_text),
            "structureName": semi_df["STRUTTURA"].map(clean_text),
            "careSetting": "semi-residential",
            "serviceCode": semi_df["COD_TIPO_ASSISTENZA"].map(clean_text),
            "referenceYear": pd.to_numeric(semi_df["ANNO"].str.strip(), errors="coerce").astype("Int64"),
            "numBeds": pd.to_numeric(semi_df["NUM_POSTI"].str.strip(), errors="coerce").astype("Int64"),
            "numUsers": pd.to_numeric(semi_df["NUM_UTENTI"].str.strip(), errors="coerce").astype("Int64"),
            "numAssistanceDays": pd.to_numeric(semi_df["NUM_GIORNATE"].str.strip(), errors="coerce").astype("Int64"),
            "numAdmissions": pd.Series([pd.NA] * len(semi_df), dtype="Int64"),
            "numDischarges": pd.Series([pd.NA] * len(semi_df), dtype="Int64"),
            "sourceDataset": "T5_semiresidenziale",
        }
    )

    combined = pd.concat([res_out, semi_out], ignore_index=True)
    combined["isMultiServiceStructure"] = combined.duplicated(
        subset=["facilityId", "careSetting", "referenceYear"], keep=False
    )

    # FK check against cleaned T5_care_structures
    unmatched_fk = sorted(set(combined["facilityId"]) - valid_care_ids)
    print(f"  FK check vs t5_care_structures: unmatched={unmatched_fk}")

    # Inspect duplicate COD_STRUTTURA rows for CQ17
    dups = combined[combined["isMultiServiceStructure"]].sort_values(["facilityId", "serviceCode"])
    if len(dups) > 0:
        print(f"  CQ17 multi-service rows ({len(dups)} rows across {dups['facilityId'].nunique()} structures):")
        for _, r in dups.iterrows():
            print(
                f"    {r['facilityId']} | {r['sourceRecordId']} | svc={r['serviceCode']} | "
                f"beds={r['numBeds']} | users={r['numUsers']} | days={r['numAssistanceDays']} | {r['structureName']}"
            )

    res_only = combined[combined["careSetting"] == "residential"]
    semi_only = combined[combined["careSetting"] == "semi-residential"]
    res_raw_sum = int(res_only["numBeds"].sum())
    res_dedup_max = int(res_only.groupby("facilityId")["numBeds"].max().sum())
    semi_sum = int(semi_only["numBeds"].sum())
    print(
        f"  Beds check (2017): residential_beds={res_raw_sum:,} | semi_res={semi_sum:,} | "
        f"combined_total={res_raw_sum + semi_sum:,} "
        f"(diagnostic naive dedup_max={res_dedup_max:,} / {res_dedup_max + semi_sum:,} NOT used)"
    )

    write_csv(combined, out_dir / "t5_capacity_statistics.csv")
    summary["datasets"]["T5_capacity_statistics"] = {
        "rows_before": len(res_df) + len(semi_df),
        "rows_removed": 0,
        "rows_after": len(combined),
        "residential_rows": len(res_out),
        "semi_residential_rows": len(semi_out),
        "multi_service_rows": int(len(dups)),
        "multi_service_structures": int(dups["facilityId"].nunique()) if len(dups) else 0,
        "semi_residential_places": semi_sum,
        "unmatched_fk": unmatched_fk,
        "outputs": ["t5_capacity_statistics.csv"],
        "residential_beds_sum": res_raw_sum,
        "semi_residential_places": semi_sum,
        "combined_beds_sum": res_raw_sum + semi_sum,
        "residential_beds_dedup_max_diagnostic": res_dedup_max,
    }

    return combined


def clean_optional_extras(
    raw_dir: Path,
    out_dir: Path,
    t1_gdf_4326: gpd.GeoDataFrame,
    manual_map: dict[str, str],
    audit_records: list[dict[str, Any]],
    summary: dict[str, Any],
) -> None:
    banner("OPTIONAL EXTRAS (--include-extras)")
    ckan_dir = raw_dir / "ckan_discovered"

    # Note APSS filename spelling: "assitenziale" (single 's')
    ca_path = ckan_dir / "continuita-assitenziale-ex-gm_CONTASS001.csv"
    if ca_path.exists():
        df, _, _ = read_smart_csv(ca_path)
        lat, lon, sw, vb, in_tn = parse_coord_pair(df["LATITUDINE_P"], df["LONGITUDINE_P"])
        ca = pd.DataFrame(
            {
                "facilityId": "CA_" + df["COD_CA"].map(lambda x: zfill_code(x, 3)).astype(str),
                "sourceRecordId": df["COD_CA_OD"].map(clean_text),
                "rawIstatCode": df["COD_COMUNE"].map(lambda x: zfill_code(x, 6)),
                "rawMunicipalityName": df["COMUNE"].map(clean_text),
                "address": df["INDIRIZZO"].map(clean_text),
                "phone": df["TELEFONO"].map(clean_phone),
                "latitude": lat,
                "longitude": lon,
                "coordSwapped": sw,
                "hasCoordinates": vb,
                "inTrentinoBbox": in_tn,
                "sourceDataset": "extra_contass",
            }
        )
        ca = resolve_istat_codes(ca, "extra_contass", t1_gdf_4326, manual_map, audit_records)
        write_csv(ca, out_dir / "extra_continuity_care.csv")
        summary["datasets"]["extra_contass"] = {"rows_after": len(ca), "outputs": ["extra_continuity_care.csv"]}

    pp_path = ckan_dir / "punti-prelievo_PUNTIPREL001.csv"
    if pp_path.exists():
        df, _, _ = read_smart_csv(pp_path)
        lat, lon, sw, vb, in_tn = parse_coord_pair(df["LATITUDINE_P"], df["LONGITUDINE_P"])
        pp = pd.DataFrame(
            {
                "facilityId": "PP_" + df["COD_PPREL"].map(lambda x: zfill_code(x, 3)).astype(str),
                "sourceRecordId": df["COD_PPREL_OD"].map(clean_text),
                "rawIstatCode": df["COD_COMUNE"].map(lambda x: zfill_code(x, 6)),
                "rawMunicipalityName": df["COMUNE"].map(clean_text),
                "address": df["INDIRIZZO"].map(clean_text),
                "phone": df["TELEFONO"].map(clean_phone),
                "notes": df["NOTE"].map(clean_text),
                "latitude": lat,
                "longitude": lon,
                "coordSwapped": sw,
                "hasCoordinates": vb,
                "inTrentinoBbox": in_tn,
                "sourceDataset": "extra_puntiprel",
            }
        )
        pp = resolve_istat_codes(pp, "extra_puntiprel", t1_gdf_4326, manual_map, audit_records)
        write_csv(pp, out_dir / "extra_blood_draw_points.csv")
        summary["datasets"]["extra_puntiprel"] = {"rows_after": len(pp), "outputs": ["extra_blood_draw_points.csv"]}


def build_unified_tables(
    out_dir: Path,
    t3: pd.DataFrame,
    t4: pd.DataFrame,
    t5_care: pd.DataFrame,
    t5_rehab: pd.DataFrame,
    t3_contacts: pd.DataFrame,
    t5_contacts: pd.DataFrame,
    rehab_contacts: pd.DataFrame,
    summary: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    banner("UNIFIED CORE TABLES (HEALTH_FACILITY & CONTACT_INFORMATION)")
    union_cols = [
        "facilityId", "facilityClass", "name", "address", "cap",
        "istatCode", "rawIstatCode", "latitude", "longitude",
        "hasCoordinates", "inTrentinoBbox", "managementTypeCode",
        "isHospitalOverlapCandidate", "sourceDataset",
    ]

    def project(df: pd.DataFrame, fclass: str) -> pd.DataFrame:
        p = df.copy()
        p["facilityClass"] = fclass
        if "isHospitalOverlapCandidate" not in p.columns:
            p["isHospitalOverlapCandidate"] = False
        return p[union_cols]

    hf_all = pd.concat(
        [
            project(t3, "Hospital"),
            project(t4, "Dispensary"),
            project(t5_care, "CareStructure"),
            project(t5_rehab, "RehabilitationStructure"),
        ],
        ignore_index=True,
    )
    assert hf_all["facilityId"].is_unique, "ID collision detected across unified HEALTH_FACILITY!"

    contacts_all = pd.concat([t3_contacts, t5_contacts, rehab_contacts], ignore_index=True)
    has_any_contact = contacts_all[["phone", "fax", "email", "website"]].notna().any(axis=1)
    contacts_dropped = int((~has_any_contact).sum())
    contacts_all = contacts_all[has_any_contact].copy().reset_index(drop=True)
    assert contacts_all["facilityId"].isin(set(hf_all["facilityId"])).all(), "Orphan contact FK!"

    write_csv(hf_all, out_dir / "health_facilities_all.csv")
    write_csv(contacts_all, out_dir / "contact_information.csv")

    print(
        f"  health_facilities_all.csv: {len(hf_all)} unique facilities "
        f"(with coords: {int(hf_all['hasCoordinates'].sum())}, missing coords: {int((~hf_all['hasCoordinates']).sum())})"
    )
    print(f"  contact_information.csv: {len(contacts_all)} rows (dropped {contacts_dropped} empty contact rows)")

    summary["unified_tables"] = {
        "health_facilities_all": len(hf_all),
        "health_facilities_with_coords": int(hf_all["hasCoordinates"].sum()),
        "health_facilities_missing_coords": int((~hf_all["hasCoordinates"]).sum()),
        "contact_information_rows": len(contacts_all),
        "contact_rows_dropped_all_empty": contacts_dropped,
    }
    return hf_all, contacts_all


def compute_post_clean_cq_checks(
    t1_csv: pd.DataFrame,
    t2_pop: pd.DataFrame,
    t4_disp: pd.DataFrame,
    hf_all: pd.DataFrame,
    cap_df: pd.DataFrame,
    summary: dict[str, Any],
) -> None:
    banner("POST-CLEANING CQ CHECKS (CQ6 / CQ11 / CQ13 / CQ14 / CQ17)")
    all_t1 = set(t1_csv["istatCode"])
    covered = set(hf_all["istatCode"].dropna()) & all_t1
    empty_munis = sorted(all_t1 - covered)

    pop_map = t2_pop.set_index("istatCode")["residentPopulation"].astype(int)
    total_pop = int(pop_map.sum())
    empty_pop = int(pop_map.reindex(empty_munis).sum()) if empty_munis else 0

    print(f"  CQ6/CQ11: covered={len(covered)}/{len(all_t1)} | empty={len(empty_munis)}")
    print(f"  CQ13: residents in municipalities with NO T3/T4/T5 facility={empty_pop:,} / {total_pop:,} ({100*empty_pop/total_pop:.2f}%)")

    n_pharm_all = int((t4_disp["dispensaryCategory"] == "pharmacy").sum())
    n_pharm_ord = int((t4_disp["dispensaryType"] == "ORDINARIA").sum())
    n_disp_all = len(t4_disp)
    print(
        f"  CQ14 (province-wide per 1,000): "
        f"ordinary_pharmacies({n_pharm_ord})={1000*n_pharm_ord/total_pop:.3f} | "
        f"all_pharmacies({n_pharm_all})={1000*n_pharm_all/total_pop:.3f} | "
        f"all_dispensaries({n_disp_all})={1000*n_disp_all/total_pop:.3f}"
    )

    res = cap_df[cap_df["careSetting"] == "residential"]
    semi = cap_df[cap_df["careSetting"] == "semi-residential"]
    beds_raw = int(res["numBeds"].sum())
    beds_dedup = int(res.groupby("facilityId")["numBeds"].max().sum())
    semi_places = int(semi["numBeds"].sum())
    print(
        f"  CQ17 (2017): residential_beds={beds_raw:,} | semi_residential={semi_places:,} | "
        f"combined_total={beds_raw + semi_places:,} "
        f"(naive dedup_max={beds_dedup:,} / {beds_dedup + semi_places:,} disproved by bed-days)"
    )

    summary["post_clean_cq_checks"] = {
        "cq11_covered_municipalities": len(covered),
        "cq11_empty_municipalities": len(empty_munis),
        "cq11_empty_codes": empty_munis,
        "cq13_residents_without_facility": empty_pop,
        "cq13_total_population": total_pop,
        "cq13_share_pct": round(100.0 * empty_pop / total_pop, 2),
        "cq14_ordinary_pharmacies_per_1000": round(1000.0 * n_pharm_ord / total_pop, 3),
        "cq14_all_pharmacies_per_1000": round(1000.0 * n_pharm_all / total_pop, 3),
        "cq14_all_dispensaries_per_1000": round(1000.0 * n_disp_all / total_pop, 3),
        "cq17_residential_beds_sum": beds_raw,
        "cq17_semi_residential_places": semi_places,
        "cq17_combined_beds_sum": beds_raw + semi_places,
        "cq17_naive_dedup_max_diagnostic": beds_dedup,
    }


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Clean and standardise Territory KG raw datasets.")
    ap.add_argument("--base-dir", type=Path, default=DEFAULT_BASE_DIR)
    ap.add_argument("--raw-dir", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--istat-map", type=Path, default=None, help="Optional JSON/CSV manual old->new ISTAT map")
    ap.add_argument("--include-extras", action="store_true", help="Also clean CONTASS001 and PUNTIPREL001")
    ap.add_argument("--include-age-brackets", action="store_true", help="Also export t2_population_by_age.csv")
    ap.add_argument("--keep-personal-emails", action="store_true", help="Disable GDPR personal email redaction")
    ap.add_argument("--drop-missing-coords", action="store_true", help="Drop T4 rows lacking lat/lon")
    ap.add_argument("--drop-sanstrut-hospitals", action="store_true", help="Drop T5 'OSPEDAL' overlap candidates")
    ap.add_argument("--strict-unmapped-istat", action="store_true", help="Exit code 1 if any ISTAT code stays unmapped")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    raw_dir = args.raw_dir or (args.base_dir / "raw")
    out_dir = args.out_dir or (args.base_dir / "cleaned")
    out_dir.mkdir(parents=True, exist_ok=True)

    manual_map = load_manual_istat_map(args.istat_map)
    redact_personal = not args.keep_personal_emails
    audit_records: list[dict[str, Any]] = []
    summary: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "raw_dir": str(raw_dir),
        "out_dir": str(out_dir),
        "flags": {
            "include_extras": args.include_extras,
            "include_age_brackets": args.include_age_brackets,
            "redact_personal_emails": redact_personal,
            "drop_missing_coords": args.drop_missing_coords,
            "drop_sanstrut_hospitals": args.drop_sanstrut_hospitals,
            "strict_unmapped_istat": args.strict_unmapped_istat,
        },
        "datasets": {},
        "excluded_ckan_files": [
            {"file": fn, "reason": reason} for fn, reason in EXCLUDED_CKAN_NOTES
        ],
    }

    buf = io.StringIO()
    with redirect_stdout(buf):
        print("TERRITORY KG — CLEANING & STANDARDISATION REPORT")
        print(f"Generated (UTC): {summary['generated_at_utc']}")
        print(f"Raw dir:         {raw_dir}")
        print(f"Cleaned dir:     {out_dir}")

        t1_gdf, t1_csv = clean_t1_municipalities(raw_dir, out_dir, summary)
        t2_pop = clean_t2_population(raw_dir, out_dir, set(t1_csv["istatCode"]), args.include_age_brackets, summary)
        build_management_lookup(out_dir)

        t3, t3_contacts = clean_t3_hospitals(
            raw_dir, out_dir, t1_gdf, manual_map, redact_personal, audit_records, summary
        )
        t4 = clean_t4_dispensaries(
            raw_dir, out_dir, t1_gdf, manual_map, args.drop_missing_coords, audit_records, summary
        )
        t5_care, _, _, t5_contacts = clean_t5_sanstrut(
            raw_dir, out_dir, t1_gdf, manual_map, redact_personal,
            args.drop_sanstrut_hospitals, audit_records, summary,
        )
        t5_rehab, rehab_contacts = clean_t5_rehabilitation(
            raw_dir, out_dir, t1_gdf, manual_map, audit_records, summary
        )
        cap_df = clean_t5_capacity(raw_dir, out_dir, set(t5_care["facilityId"]), summary)

        if args.include_extras:
            clean_optional_extras(raw_dir, out_dir, t1_gdf, manual_map, audit_records, summary)

        hf_all, _ = build_unified_tables(
            out_dir, t3, t4, t5_care, t5_rehab, t3_contacts, t5_contacts, rehab_contacts, summary
        )
        compute_post_clean_cq_checks(t1_csv, t2_pop, t4, hf_all, cap_df, summary)

        # Write ISTAT remap audit CSV
        banner("ISTAT REMAP AUDIT & EXCLUDED CKAN FILES")
        audit_df = pd.DataFrame(
            audit_records,
            columns=[
                "sourceDataset", "rawIstatCode", "rawMunicipalityName",
                "newIstatCode", "newMunicipalityName", "method", "rows",
            ],
        )
        write_csv(audit_df, out_dir / "istat_remap_audit.csv")
        unmapped_rows = int(audit_df.loc[audit_df["method"] == "unmapped", "rows"].sum()) if len(audit_df) else 0
        print(f"  Total non-direct ISTAT rows logged: {int(audit_df['rows'].sum()) if len(audit_df) else 0} | unmapped={unmapped_rows}")
        summary["istat_unmapped_rows"] = unmapped_rows

        print("  Excluded CKAN files (documented for Sources.md):")
        for fn, reason in EXCLUDED_CKAN_NOTES:
            print(f"    - {fn}: {reason}")

    report_text = buf.getvalue()
    (out_dir / "cleaning_report.txt").write_text(report_text, encoding="utf-8")
    (out_dir / "cleaning_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    print(report_text)
    print(f"Wrote outputs + cleaning_report.txt + cleaning_summary.json to: {out_dir}")

    if args.strict_unmapped_istat and summary["istat_unmapped_rows"] > 0:
        print(f"[ERROR] {summary['istat_unmapped_rows']} row(s) have unmapped ISTAT codes.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())