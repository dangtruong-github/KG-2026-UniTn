#!/usr/bin/env python3
"""
Profile all raw Territory datasets (T1-T5 + CKAN extras) and save results to:
  ../profiling/profiling_output.txt

Uses Python stdlib + pandas; uses geopandas/shapefile if installed for T1 boundaries.
"""

from __future__ import annotations

import io
import json
import sys
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw"
CKAN_DIR = RAW_DIR / "ckan_discovered"
OUT_DIR = BASE_DIR / "profiling"
OUT_TXT = OUT_DIR / "profiling_output.txt"

OBSOLETE_ISTAT = {
    "022041": "Carano -> Ville di Fiemme",
    "022088": "Fondo -> Borgo d'Anaunia",
    "022145": "Pozza di Fassa -> San Giovanni di Fassa",
    "022217": "Vigo di Fassa -> San Giovanni di Fassa",
}


def read_bytes_smart_csv(raw_bytes: bytes, label: str = "") -> tuple[pd.DataFrame, str, str]:
    """Decode bytes and detect delimiter (',' vs ';')."""
    text = None
    used_enc = "utf-8"
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            used_enc = enc
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw_bytes.decode("latin-1", errors="replace")
        used_enc = "latin-1(replace)"

    first_line = text.splitlines()[0] if text.splitlines() else ""
    sep = ";" if first_line.count(";") > first_line.count(",") else ","
    df = pd.read_csv(io.StringIO(text), sep=sep, dtype=str, keep_default_na=True)
    df.columns = [c.strip() for c in df.columns]
    return df, used_enc, sep


def load_csv_path(path: Path) -> tuple[pd.DataFrame, str, str]:
    raw = path.read_bytes()
    if raw[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            csv_names = [n for n in zf.namelist() if n.lower().endswith((".csv", ".txt"))]
            target = csv_names[0] if csv_names else zf.namelist()[0]
            print(f"    (Note: {path.name} is a ZIP containing {zf.namelist()}; reading {target})")
            return read_bytes_smart_csv(zf.read(target), path.name)
    return read_bytes_smart_csv(raw, path.name)


def print_header(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def profile_df(name: str, path: Path) -> pd.DataFrame | None:
    if not path.exists():
        print(f"  [MISSING] {name}: {path}")
        return None
    print_header(f"DATASET: {name} ({path.name}, {path.stat().st_size:,} B)")
    try:
        df, enc, sep = load_csv_path(path)
    except Exception as exc:
        print(f"  [ERROR] Could not read {path.name}: {exc}")
        return None

    print(f"  Encoding: {enc} | Delimiter: {sep!r} | Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(f"  Columns: {list(df.columns)}")
    print("\n  Column summary (non-null, null%, unique, sample):")
    for col in df.columns:
        nn = int(df[col].notna().sum())
        null_pct = 100.0 * (len(df) - nn) / len(df) if len(df) else 0.0
        nu = int(df[col].nunique(dropna=True))
        sample_vals = df[col].dropna().unique()[:4].tolist()
        print(f"    - {col:24s} | non-null={nn:4d} ({null_pct:5.1f}% null) | uniq={nu:4d} | sample={sample_vals}")

    # Categorical summaries for useful columns
    cat_hints = (
        "TIPO", "ASSISTENZA", "TIPOLOGIA", "ANNO", "COD_TIPO",
        "PROVINCIA", "SIGLA", "STATO", "REGIONE", "ASL", "SERVIZIO",
    )
    for col in df.columns:
        if any(h in col.upper() for h in cat_hints) and df[col].nunique(dropna=False) <= 25:
            print(f"\n  Value counts [{col}]:")
            vc = df[col].value_counts(dropna=False)
            for k, v in vc.items():
                print(f"    {repr(k)}: {v}")

    # Numeric column sums
    num_hints = ("NUM_", "POSTI", "UTENTI", "RICOVER", "DIMISS", "GIORNAT", "ACCESSI", "TOT")
    for col in df.columns:
        if any(h in col.upper() for h in num_hints):
            s = pd.to_numeric(df[col].str.replace(",", ".", regex=False), errors="coerce")
            if s.notna().any():
                print(
                    f"\n  Numeric [{col}]: valid={int(s.notna().sum())}, "
                    f"sum={s.sum():,.0f}, mean={s.mean():.2f}, median={s.median():.2f}, "
                    f"min={s.min():.0f}, max={s.max():.0f}"
                )

    # Coordinate checks
    lat_col = next((c for c in df.columns if "LATITUDINE_P" in c.upper() or c.upper() in {"LAT", "LATITUDE"}), None)
    lon_col = next((c for c in df.columns if "LONGITUDINE_P" in c.upper() or c.upper() in {"LON", "LNG", "LONGITUDE"}), None)
    if lat_col and lon_col:
        lat = pd.to_numeric(df[lat_col].str.replace(",", ".", regex=False), errors="coerce")
        lon = pd.to_numeric(df[lon_col].str.replace(",", ".", regex=False), errors="coerce")
        valid_both = lat.notna() & lon.notna()
        normal_tn = valid_both & lat.between(45.5, 46.7) & lon.between(10.3, 12.1)
        swapped = valid_both & lon.between(45.5, 46.7) & lat.between(10.3, 12.1)
        other_bad = valid_both & ~normal_tn & ~swapped
        print(f"\n  Coordinate check ({lat_col}, {lon_col}):")
        print(f"    valid_both={int(valid_both.sum())} | in_Trentino={int(normal_tn.sum())} | "
              f"swapped_lat_lon={int(swapped.sum())} | out_of_range={int(other_bad.sum())} | "
              f"missing={int((~valid_both).sum())}")
        if swapped.any():
            id_col = next((c for c in df.columns if c.upper().startswith("COD_")), df.columns[0])
            print(f"    Swapped IDs: {df.loc[swapped, id_col].tolist()}")

    # Duplicate check on probable primary ID columns
    for col in df.columns:
        if col.upper() in {"COD_STRUTTURA", "COD_STRUTTURA_OD", "COD_OSP", "COD_OSP_OD",
                           "COD_FARMACIA", "COD_PARAFARMACIA", "COD_RIA", "COD_RIA_OD", "COD_MINIST"}:
            dups = int(df[col].duplicated(keep=False).sum())
            print(f"  Duplicate check [{col}]: unique={int(df[col].nunique())}, rows_in_dups={dups}")

    # Check obsolete ISTAT codes if COD_COMUNE present
    istat_col = next((c for c in df.columns if "COD_COMUNE" in c.upper() or "ISTAT" in c.upper()), None)
    if istat_col:
        codes = df[istat_col].dropna().str.strip().str.zfill(6)
        found_obs = sorted(set(codes).intersection(OBSOLETE_ISTAT.keys()))
        print(f"  ISTAT check [{istat_col}]: unique_codes={codes.nunique()}, non_022={(~codes.str.startswith('022')).sum()}")
        if found_obs:
            print("    Obsolete pre-merger ISTAT codes found:")
            for code in found_obs:
                print(f"      {code} ({OBSOLETE_ISTAT[code]}): {int((codes == code).sum())} rows")
        bad_len = codes[codes.str.len() != 6].unique().tolist()
        if bad_len:
            print(f"    Non-6-digit codes: {bad_len[:10]}")

    return df


def profile_t1_istat(zip_path: Path) -> set[str]:
    print_header(f"T1: ISTAT BOUNDARIES ({zip_path.name})")
    trento_codes: set[str] = set()
    if not zip_path.exists():
        print(f"  [MISSING] {zip_path}")
        return trento_codes

    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        com_shps = [n for n in names if "Com" in n and n.lower().endswith(".shp")]
        print(f"  ZIP members ({len(names)} total); municipality SHPs: {com_shps}")

    if not com_shps:
        return trento_codes

    shp_uri = f"zip://{zip_path}!{com_shps[0]}"
    try:
        import geopandas as gpd  # type: ignore

        gdf = gpd.read_file(shp_uri)
        print(f"  CRS: {gdf.crs} | Italy municipalities: {len(gdf)}")
        print(f"  Columns: {list(gdf.columns)}")
        tn = gdf[gdf["COD_PROV"].astype(str).str.zfill(3) == "022"].copy()
        tn["PRO_COM_T"] = tn["PRO_COM_T"].astype(str).str.zfill(6)
        trento_codes = set(tn["PRO_COM_T"])
        print(f"  Trentino (COD_PROV=022) municipalities: {len(tn)}")
        print(f"  Sample: {tn[['PRO_COM_T', 'COMUNE']].head(5).to_dict('records')}")
        return trento_codes
    except ImportError:
        print("  [INFO] geopandas not installed; trying pyshp (shapefile) fallback...")
    try:
        import shapefile  # type: ignore

        with zipfile.ZipFile(zip_path) as zf:
            stem = com_shps[0][:-4]
            dbf = io.BytesIO(zf.read(stem + ".dbf"))
            shp = io.BytesIO(zf.read(stem + ".shp"))
            prj = zf.read(stem + ".prj").decode("utf-8", errors="ignore") if stem + ".prj" in zf.namelist() else "unknown"
            sf = shapefile.Reader(shp=shp, dbf=dbf)
            fields = [f[0] for f in sf.fields[1:]]
            print(f"  CRS (.prj): {prj[:120]}... | Fields: {fields}")
            prov_idx = fields.index("COD_PROV")
            pro_com_idx = fields.index("PRO_COM_T")
            for rec in sf.records():
                if str(rec[prov_idx]).zfill(3) == "022":
                    trento_codes.add(str(rec[pro_com_idx]).zfill(6))
            print(f"  Trentino (COD_PROV=022) municipalities: {len(trento_codes)}")
            return trento_codes
    except Exception as exc:
        print(f"  [WARN] Install geopandas or pyshp to inspect shapefile geometries ({exc}).")
        return trento_codes


def profile_t1_osm(json_path: Path) -> set[str]:
    print_header(f"T1-OSM: OVERPASS MUNICIPALITIES ({json_path.name})")
    osm_codes: set[str] = set()
    if not json_path.exists():
        print(f"  [MISSING] {json_path}")
        return osm_codes
    data = json.loads(json_path.read_text(encoding="utf-8"))
    elems = data.get("elements", [])
    print(f"  Elements: {len(elems)}")
    missing_istat, missing_pop, missing_wd = 0, 0, 0
    for el in elems:
        tags = el.get("tags", {})
        istat = tags.get("ref:ISTAT")
        if istat:
            osm_codes.add(str(istat).strip().zfill(6))
        else:
            missing_istat += 1
        if "population" not in tags:
            missing_pop += 1
        if "wikidata" not in tags:
            missing_wd += 1
    print(f"  Unique ref:ISTAT={len(osm_codes)} | missing_istat={missing_istat} | "
          f"missing_population={missing_pop} | missing_wikidata={missing_wd}")
    return osm_codes


def profile_t2_posas(zip_path: Path, tn_codes: set[str]) -> pd.DataFrame | None:
    print_header(f"T2: DEMO ISTAT POSAS ({zip_path.name})")
    if not zip_path.exists():
        print(f"  [MISSING] {zip_path}")
        return None
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        print(f"  ZIP members: {names}")
        csv_name = next((n for n in names if n.lower().endswith(".csv")), names[0])
        raw_text = zf.read(csv_name).decode("utf-8-sig")
        lines = raw_text.splitlines()
        # Skip leading banner line(s) until the semicolon-delimited header row
        header_idx = next(i for i, ln in enumerate(lines[:10]) if ln.count(";") >= 5)
        df = pd.read_csv(
            io.StringIO("\n".join(lines[header_idx:])),
            sep=";",
            dtype=str,
            keep_default_na=True,
        )
        df.columns = [c.strip() for c in df.columns]
    enc, sep = "utf-8-sig", ";"
    print(f"  Reading {csv_name} | skipped={header_idx} banner line(s) | enc={enc} | sep={sep!r} | shape={df.shape}")
    print(f"  Columns: {list(df.columns)}")
    code_col = next((c for c in df.columns if "CODICE" in c.upper() or "PRO_COM" in c.upper() or "ISTAT" in c.upper()), df.columns[0])
    # Exact "Totale" first; fallback to LAST column containing "TOT" (grand total, not male subtotal)
    tot_candidates = [c for c in df.columns if "TOT" in c.upper()]
    pop_col = next((c for c in df.columns if c.strip().lower() == "totale"), tot_candidates[-1] if tot_candidates else None)
    age_col = next((c for c in df.columns if "ET" in c.upper()), None)
    print(f"  Detected code_col={code_col}, age_col={age_col}, pop_col={pop_col}")

    df["_istat"] = df[code_col].astype(str).str.strip().str.zfill(6)
    tn = df[df["_istat"].str.startswith("022")].copy()
    print(f"  Rows starting with 022: {len(tn)} | unique municipalities: {tn['_istat'].nunique()}")
    if age_col:
        print(f"  Sample {age_col} values: {tn[age_col].dropna().unique()[:8].tolist()} ... tail: {tn[age_col].dropna().unique()[-5:].tolist()}")
        tot_rows = tn[tn[age_col].astype(str).str.strip().str.lower().isin({"totale", "999"})]
    else:
        tot_rows = tn
    if pop_col and len(tot_rows) > 0:
        pop_vals = pd.to_numeric(tot_rows[pop_col], errors="coerce")
        na_count = int(pop_vals.isna().sum())
        print(
            f"  Total-age rows: {len(tot_rows)} | unique munis: {tot_rows['_istat'].nunique()} | "
            f"sum({pop_col})={pop_vals.sum():,.0f} | min={pop_vals.min():,.0f} | max={pop_vals.max():,.0f} | "
            f"non_numeric={na_count}"
        )
        if tn_codes:
            pop_set = set(tot_rows["_istat"])
            print(f"  vs T1: in_T1_only={sorted(tn_codes - pop_set)} | in_T2_only={sorted(pop_set - tn_codes)}")
        return tot_rows[["_istat", pop_col]].rename(columns={pop_col: "pop"}).copy()
    return None


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()

    with redirect_stdout(buf):
        print("TERRITORY KG — RAW DATASET PROFILING REPORT")
        print(f"Base dir: {BASE_DIR}")
        print(f"Raw dir:  {RAW_DIR}")

        # 1. T1 & T2
        tn_istat = profile_t1_istat(RAW_DIR / "istat_limiti_2026_g.zip")
        osm_codes = profile_t1_osm(RAW_DIR / "osm_comuni_trentino.json")
        if tn_istat and osm_codes:
            print_header("T1 CROSS-CHECK: ISTAT 2026 vs OSM")
            print(f"  In ISTAT only: {sorted(tn_istat - osm_codes)}")
            print(f"  In OSM only:   {sorted(osm_codes - tn_istat)}")
        t1_ref = tn_istat or osm_codes
        pop_df = profile_t2_posas(RAW_DIR / "demo_istat_posas_2025_comuni.zip", t1_ref)

        # 2. Core APSS datasets
        dfs: dict[str, pd.DataFrame | None] = {
            "T3_ospedali": profile_df("T3_ospedali", RAW_DIR / "apss_ospedali.csv"),
            "T4_farmacie": profile_df("T4_farmacie", RAW_DIR / "apss_farmacie.csv"),
            "T4_parafarmacie": profile_df("T4_parafarmacie", RAW_DIR / "apss_parafarmacie.csv"),
            "T5_sanstrut": profile_df("T5_sanstrut", RAW_DIR / "apss_strutture_sanitarie.csv"),
            "T5_residenziale": profile_df("T5_residenziale", RAW_DIR / "apss_assistenza_residenziale.csv"),
            "T5_semiresidenziale": profile_df(
                "T5_semiresidenziale", CKAN_DIR / "assistenza-semiresidenziale_ASSSEMIRESIDENZIALE001.csv"
            ),
            "T5_riabilitazione": profile_df(
                "T5_riabilitazione", CKAN_DIR / "strutture-di-riabilitazione_RIASTRUT001.csv"
            ),
            "extra_contass": profile_df(
                "extra_contass", CKAN_DIR / "continuita-assitenziale-ex-gm_CONTASS001.csv"
            ),
            "extra_puntiprel": profile_df(
                "extra_puntiprel", CKAN_DIR / "punti-prelievo_PUNTIPREL001.csv"
            ),
            "extra_tn_ospedali_csv": profile_df(
                "extra_tn_ospedali_csv", CKAN_DIR / "ospedali-open-data_dbexport.csv"
            ),
        }

        # Quick schema peek for large procedure/activity tables
        for label, fname in [
            ("extra_prestazioni_pub", "prestazioni-specialistiche_PRESTAZIONI001.csv"),
            ("extra_prestazioni_priv", "prestazioni-specialistiche-delle-strutture-private_PRESTAZIONIACC001.csv"),
            ("extra_drg", "drg-dei-ricoveri-ospedalieri-e-delle-case-di-cura_DRG001.csv"),
            ("extra_accessips", "accessi-pronto-soccorso-apss_ACCESSIPS001.csv"),
        ]:
            p = CKAN_DIR / fname
            if p.exists():
                d, enc, sep = load_csv_path(p)
                print_header(f"SCHEMA PEEK: {label} ({p.name})")
                print(f"  enc={enc} | sep={sep!r} | shape={d.shape} | cols={list(d.columns)}")
                print(d.head(2).to_string())

        # 3. Cross-table join & CQ feasibility checks
        print_header("CROSS-TABLE JOIN & CQ FEASIBILITY CHECKS")
        san = dfs["T5_sanstrut"]
        san_ids = set(san["COD_STRUTTURA"].dropna().str.strip()) if (san is not None and "COD_STRUTTURA" in san.columns) else set()
        print(f"  SANSTRUT001 unique COD_STRUTTURA: {len(san_ids)}")

        for key, id_col in [
            ("T5_residenziale", "COD_STRUTTURA"),
            ("T5_semiresidenziale", "COD_STRUTTURA"),
            ("T5_riabilitazione", "COD_RIA"),
            ("T3_ospedali", "COD_OSP"),
        ]:
            d = dfs[key]
            if d is None or id_col not in d.columns:
                continue
            ids = set(d[id_col].dropna().str.strip())
            matched = ids & san_ids
            unmatched = sorted(ids - san_ids)
            print(f"  {key} ({id_col}): {len(ids)} unique | matched_in_SANSTRUT={len(matched)} | unmatched={len(unmatched)}")
            if unmatched:
                print(f"    unmatched sample: {unmatched[:15]}")

        # Municipality coverage across T3, T4, T5 (raw COD_COMUNE, zero-padded to 6 digits)
        if t1_ref:
            print(f"\n  Municipality coverage check against T1 ({len(t1_ref)} municipalities):")
            all_covered: set[str] = set()
            for key in ("T3_ospedali", "T4_farmacie", "T4_parafarmacie", "T5_sanstrut", "T5_riabilitazione"):
                d = dfs[key]
                if d is None:
                    continue
                c_col = next((c for c in d.columns if "COD_COMUNE" in c.upper()), None)
                if not c_col:
                    print(f"    {key}: no COD_COMUNE column")
                    continue
                codes = set(d[c_col].dropna().str.strip().str.zfill(6))
                in_t1 = codes & t1_ref
                not_in_t1 = sorted(codes - t1_ref)
                all_covered |= in_t1
                print(f"    {key:20s}: {len(in_t1):3d} T1 munis covered | codes_not_in_T1={not_in_t1}")

            no_fac = sorted(t1_ref - all_covered)
            print(f"\n  Municipalities with NO T3/T4/T5 facility (raw codes, pre-remap): {len(no_fac)}")
            print(f"    codes: {no_fac}")
            if pop_df is not None and no_fac:
                p_vals = pd.to_numeric(pop_df.loc[pop_df["_istat"].isin(no_fac), "pop"], errors="coerce")
                print(f"    population in those municipalities (raw pre-remap): {p_vals.sum():,.0f}")

        # Duplicate facility check in SANSTRUT and ASSRESIDENZIALE (CQ17 double-counting risk)
        res = dfs["T5_residenziale"]
        if res is not None and "COD_STRUTTURA" in res.columns:
            dup_r = res[res.duplicated(subset=["COD_STRUTTURA"], keep=False)]
            print(f"\n  CQ17 check — T5_residenziale duplicate COD_STRUTTURA rows: {len(dup_r)} "
                  f"(unique structures: {res['COD_STRUTTURA'].nunique()} / {len(res)} rows)")
            if "NUM_POSTI" in res.columns:
                n = pd.to_numeric(res["NUM_POSTI"], errors="coerce")
                print(f"    T5_residenziale total NUM_POSTI (row sum): {n.sum():,.0f}")
                print(f"    T5_residenziale NUM_POSTI by structure max (dedup check): "
                      f"{pd.concat([res[['COD_STRUTTURA']], n.rename('p')], axis=1).groupby('COD_STRUTTURA')['p'].max().sum():,.0f}")

        if san is not None and "STRUTTURA" in san.columns:
            hosp_rows = san[san["STRUTTURA"].fillna("").str.upper().str.contains("OSPEDAL")]
            print(f"\n  D-08 check — SANSTRUT rows containing 'OSPEDAL': {len(hosp_rows)} "
                  f"(unique COD_STRUTTURA: {hosp_rows['COD_STRUTTURA'].nunique()})")

        # Print exact PDF doc text availability check
        for pdf_name in ("apss_ospedali_doc.pdf", "apss_strutture_sanitarie_doc.pdf"):
            p = RAW_DIR / pdf_name
            if p.exists():
                print(f"\n  Metadata PDF present: {pdf_name} ({p.stat().st_size:,} B)")

    report = buf.getvalue()
    OUT_TXT.write_text(report, encoding="utf-8")
    print(f"Profiling report written to: {OUT_TXT} ({len(report):,} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
