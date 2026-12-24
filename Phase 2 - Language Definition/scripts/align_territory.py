#!/usr/bin/env python3
"""
Phase 2 (Language Definition — Data Layer): Rename Italian headers to English
ontology terms, translate categorical values, build lookup tables, merge
datasets into unified ETypes, and run post-cleaning CQ checks.

Reads:  <base-dir>/cleaned_phase1/
Writes: <base-dir>/cleaned/
Requires: pandas>=2.0, geopandas>=0.14
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd

_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE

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


def banner(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=True)


def write_csv(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


def to_bool(series: pd.Series) -> pd.Series:
    return series.astype(str).str.lower().isin({"true", "1", "yes"})


def build_management_lookup(out_dir: Path) -> None:
    mgmt_rows = [
        ("MGMT_DIRECT", "Directly Managed (Public)", "STRUTTURA / OSPEDALE A GESTIONE DIRETTA", True),
        ("MGMT_CLASSIFIED", "Classified / Assimilated Hospital", "OSPEDALE CLASSIFICATO (L. 132/1968)", False),
        ("MGMT_PRIVATE", "Private Clinic / Care Home", "CASA DI CURA PRIVATA", False),
        ("MGMT_NON_DIRECT", "Non-Directly Managed (Accredited / Contracted)", "STRUTTURA NON DIRETTAMENTE GESTITA", False),
    ]
    df = pd.DataFrame(mgmt_rows, columns=["managementTypeCode", "labelEn", "labelIt", "isPublicDirect"])
    write_csv(df, out_dir / "lookup_management_types.csv")


def align_t1(in_dir: Path, out_dir: Path, summary: dict[str, Any]) -> pd.DataFrame:
    banner("PHASE 2 — T1: MUNICIPALITY")
    gdf = gpd.read_file(in_dir / "p1_t1_comuni.geojson")
    renamed = gdf.rename(columns={
        "PRO_COM_T": "istatCode",
        "COMUNE": "name",
        "COMUNE_A": "altName",
        "COD_PROV": "provinceCode",
        "COD_REG": "regionCode",
        "AREA_KM2": "areaKm2",
        "CENTROID_LAT": "centroidLat",
        "CENTROID_LON": "centroidLon",
        "WIKIDATA_ID": "wikidataId",
        "REFERENCE_DATE": "referenceDate",
    })
    renamed["province"] = "Trento"
    cols = [
        "istatCode", "name", "altName", "province", "provinceCode", "regionCode",
        "areaKm2", "centroidLat", "centroidLon", "wikidataId", "referenceDate", "geometry",
    ]
    renamed = renamed[cols].sort_values("istatCode").reset_index(drop=True)
    renamed.to_file(out_dir / "t1_municipalities.geojson", driver="GeoJSON")
    csv_df = renamed.drop(columns=["geometry"]).copy()
    write_csv(csv_df, out_dir / "t1_municipalities.csv")
    summary["datasets"]["T1_municipalities"] = {"rows": len(csv_df)}
    print(f"  t1_municipalities.csv / .geojson: {len(csv_df)} rows")
    return csv_df


def align_t2(in_dir: Path, out_dir: Path, summary: dict[str, Any]) -> pd.DataFrame:
    banner("PHASE 2 — T2: POPULATION STATISTICS")
    df = read_csv(in_dir / "p1_t2_popolazione.csv")
    out = pd.DataFrame({
        "istatCode": df["PRO_COM_T"],
        "municipalityName": df["COMUNE"],
        "referenceYear": pd.to_numeric(df["ANNO_RIF"], errors="coerce").astype("Int64"),
        "referenceDate": df["DATA_RIF"],
        "residentPopulation": pd.to_numeric(df["POP_TOTALE"], errors="coerce").astype("Int64"),
        "malePopulation": pd.to_numeric(df["POP_MASCHI"], errors="coerce").astype("Int64"),
        "femalePopulation": pd.to_numeric(df["POP_FEMMINE"], errors="coerce").astype("Int64"),
    }).sort_values("istatCode").reset_index(drop=True)
    write_csv(out, out_dir / "t2_population_statistics.csv")

    age_path = in_dir / "p1_t2_popolazione_eta.csv"
    if age_path.exists():
        adf = read_csv(age_path)
        aout = pd.DataFrame({
            "istatCode": adf["PRO_COM_T"],
            "age": pd.to_numeric(adf["ETA"], errors="coerce").astype("Int64"),
            "referenceYear": pd.to_numeric(adf["ANNO_RIF"], errors="coerce").astype("Int64"),
            "residentPopulation": pd.to_numeric(adf["POP_TOTALE"], errors="coerce").astype("Int64"),
            "malePopulation": pd.to_numeric(adf["POP_MASCHI"], errors="coerce").astype("Int64"),
            "femalePopulation": pd.to_numeric(adf["POP_FEMMINE"], errors="coerce").astype("Int64"),
        })
        write_csv(aout, out_dir / "t2_population_by_age.csv")

    summary["datasets"]["T2_population_statistics"] = {"rows": len(out)}
    print(f"  t2_population_statistics.csv: {len(out)} rows")
    return out


def align_t3(in_dir: Path, out_dir: Path, summary: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    banner("PHASE 2 — T3: HOSPITAL")
    df = read_csv(in_dir / "p1_t3_ospedali.csv")
    hosp_mgmt_map = {"01": "MGMT_DIRECT", "04": "MGMT_CLASSIFIED", "05": "MGMT_PRIVATE"}

    out = pd.DataFrame({
        "facilityId": "H_" + df["COD_OSP"].astype(str),
        "sourceCode": df["COD_OSP"],
        "sourceRecordId": df["COD_OSP_OD"],
        "name": df["OSPEDALE"],
        "aslCode": df["COD_ASL"],
        "regionCode": df["COD_REGIONE"],
        "hospitalTypeCode": df["COD_TIPO_OSP"],
        "hospitalType": df["TIPO_OSP"],
        "managementTypeCode": df["COD_TIPO_OSP"].map(hosp_mgmt_map),
        "vatId": df["PARTITA_IVA"],
        "istatCode": df["COD_COMUNE_RESOLVED"],
        "rawIstatCode": df["RAW_COD_COMUNE"],
        "rawMunicipalityName": df["RAW_COMUNE"],
        "istatRemapMethod": df["ISTAT_REMAP_METHOD"],
        "address": df["INDIRIZZO"],
        "cap": df["CAP"],
        "latitude": pd.to_numeric(df["LAT_CLEAN"], errors="coerce"),
        "longitude": pd.to_numeric(df["LON_CLEAN"], errors="coerce"),
        "coordSwapped": to_bool(df["COORD_SWAPPED"]),
        "hasCoordinates": to_bool(df["HAS_COORDS"]),
        "inTrentinoBbox": to_bool(df["IN_TRENTINO_BBOX"]),
        "sourceDataset": "T3_ospedali",
    })
    contacts = pd.DataFrame({
        "contactId": "CT_" + out["facilityId"],
        "facilityId": out["facilityId"],
        "phone": df["TELEFONO"],
        "fax": df["FAX"],
        "email": df["E_MAIL"],
        "website": df["SITO_WEB"],
        "emailRedacted": to_bool(df["EMAIL_REDACTED"]),
        "sourceDataset": "T3_ospedali",
    })
    write_csv(out, out_dir / "t3_hospitals.csv")
    summary["datasets"]["T3_hospitals"] = {"rows": len(out)}
    print(f"  t3_hospitals.csv: {len(out)} rows")
    return out, contacts


def align_t4(
    in_dir: Path, out_dir: Path, drop_missing_coords: bool, summary: dict[str, Any]
) -> pd.DataFrame:
    banner("PHASE 2 — T4: DISPENSARY (merged pharmacies + parapharmacies)")
    f = read_csv(in_dir / "p1_t4_farmacie.csv")
    p = read_csv(in_dir / "p1_t4_parafarmacie.csv")

    pharmacies = pd.DataFrame({
        "facilityId": "D_F_" + f["COD_FARMACIA"].astype(str),
        "sourceCode": f["COD_FARMACIA"],
        "sourceRecordId": f["COD_FARMACIA_OD"],
        "name": f["FARMACIA"],
        "dispensaryCategory": "pharmacy",
        "dispensaryType": f["TIPOLOGIA"],
        "dispensaryTypeEn": f["TIPOLOGIA"].map(lambda x: DISPENSARY_TYPE_EN_MAP.get(x or "", x)),
        "vatId": f["IVA"],
        "startDate": f["DATA_INIZIO"],
        "istatCode": f["COD_COMUNE_RESOLVED"],
        "rawIstatCode": f["RAW_COD_COMUNE"],
        "rawMunicipalityName": f["RAW_COMUNE"],
        "istatRemapMethod": f["ISTAT_REMAP_METHOD"],
        "hamlet": f["FRAZIONE"],
        "address": f["INDIRIZZO"],
        "cap": f["CAP"],
        "latitude": pd.to_numeric(f["LAT_CLEAN"], errors="coerce"),
        "longitude": pd.to_numeric(f["LON_CLEAN"], errors="coerce"),
        "coordSwapped": to_bool(f["COORD_SWAPPED"]),
        "hasCoordinates": to_bool(f["HAS_COORDS"]),
        "inTrentinoBbox": to_bool(f["IN_TRENTINO_BBOX"]),
        "managementTypeCode": None,
        "sourceDataset": "T4_farmacie",
    })

    parapharmacies = pd.DataFrame({
        "facilityId": "D_P_" + p["COD_PARAFARMACIA"].astype(str),
        "sourceCode": p["COD_PARAFARMACIA"],
        "sourceRecordId": p["COD_PARAFARMACIA_OD"],
        "name": p["PARAFARMACIA"],
        "dispensaryCategory": "parapharmacy",
        "dispensaryType": "PARAFARMACIA",
        "dispensaryTypeEn": "Parapharmacy",
        "vatId": p["IVA"],
        "startDate": p["DATA_INIZIO"],
        "istatCode": p["COD_COMUNE_RESOLVED"],
        "rawIstatCode": p["RAW_COD_COMUNE"],
        "rawMunicipalityName": p["RAW_COMUNE"],
        "istatRemapMethod": p["ISTAT_REMAP_METHOD"],
        "hamlet": p["FRAZIONE"],
        "address": p["INDIRIZZO"],
        "cap": p["CAP"],
        "latitude": pd.to_numeric(p["LAT_CLEAN"], errors="coerce"),
        "longitude": pd.to_numeric(p["LON_CLEAN"], errors="coerce"),
        "coordSwapped": to_bool(p["COORD_SWAPPED"]),
        "hasCoordinates": to_bool(p["HAS_COORDS"]),
        "inTrentinoBbox": to_bool(p["IN_TRENTINO_BBOX"]),
        "managementTypeCode": None,
        "sourceDataset": "T4_parafarmacie",
    })

    combined = pd.concat([pharmacies, parapharmacies], ignore_index=True)
    if drop_missing_coords:
        combined = combined[combined["hasCoordinates"]].copy().reset_index(drop=True)
    write_csv(combined, out_dir / "t4_dispensaries.csv")
    summary["datasets"]["T4_dispensaries"] = {"rows": len(combined)}
    print(f"  t4_dispensaries.csv: {len(combined)} rows")
    return combined


def align_t5_sanstrut(
    in_dir: Path, out_dir: Path, drop_sanstrut_hospitals: bool, summary: dict[str, Any]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    banner("PHASE 2 — T5: CARE STRUCTURE & CARE SERVICES")
    df = read_csv(in_dir / "p1_t5_sanstrut.csv")
    mgmt_map = {"1": "MGMT_DIRECT", "2": "MGMT_NON_DIRECT"}

    work = pd.DataFrame({
        "facilityId": "C_" + df["COD_STRUTTURA"].astype(str),
        "sourceCode": df["COD_STRUTTURA"],
        "sourceRecordId": df["COD_STRUTTURA_OD"],
        "name": df["STRUTTURA"],
        "aslCode": df["COD_ASL"],
        "regionCode": df["COD_REGIONE"],
        "vatId": df["PARTITA_IVA"],
        "istatCode": df["COD_COMUNE_RESOLVED"],
        "rawIstatCode": df["RAW_COD_COMUNE"],
        "rawMunicipalityName": df["RAW_COMUNE"],
        "istatRemapMethod": df["ISTAT_REMAP_METHOD"],
        "address": df["INDIRIZZO"],
        "cap": df["CAP"],
        "phone": df["TELEFONO"],
        "fax": df["FAX"],
        "email": df["E_MAIL"],
        "emailRedacted": to_bool(df["EMAIL_REDACTED"]),
        "website": df["SITO_WEB"],
        "serviceCode": df["COD_TIPO_ASSISTENZA"],
        "serviceNameIt": df["ASSISTENZA"],
        "managementTypeCode": df["COD_TIPO_RAPPORTO"].map(mgmt_map),
        "careType": df["TIPO_STRUTTURA"].map(lambda x: T5_STRUCTURE_TYPE_MAP.get(x or "", x)),
        "latitude": pd.to_numeric(df["LAT_CLEAN"], errors="coerce"),
        "longitude": pd.to_numeric(df["LON_CLEAN"], errors="coerce"),
        "coordSwapped": to_bool(df["COORD_SWAPPED"]),
        "hasCoordinates": to_bool(df["HAS_COORDS"]),
        "inTrentinoBbox": to_bool(df["IN_TRENTINO_BBOX"]),
    }).sort_values("sourceRecordId").reset_index(drop=True)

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
    bridge = work[["facilityId", "serviceCode", "sourceRecordId", "careType"]].copy()

    dedup_rows: list[dict[str, Any]] = []
    for fid, grp in work.groupby("facilityId", sort=True):
        def first_nn(col: str) -> Any:
            vals = grp[col].dropna()
            return vals.iloc[0] if len(vals) > 0 else None

        uniq_types = sorted({str(v) for v in grp["careType"].dropna()})
        name_val = first_nn("name") or ""
        dedup_rows.append({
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
        })

    facilities = pd.DataFrame(dedup_rows)
    if drop_sanstrut_hospitals:
        drop_ids = set(facilities.loc[facilities["isHospitalOverlapCandidate"], "facilityId"])
        facilities = facilities[~facilities["facilityId"].isin(drop_ids)].copy().reset_index(drop=True)
        bridge = bridge[~bridge["facilityId"].isin(drop_ids)].copy().reset_index(drop=True)

    contacts = pd.DataFrame({
        "contactId": "CT_" + facilities["facilityId"],
        "facilityId": facilities["facilityId"],
        "phone": facilities["_phone"],
        "fax": facilities["_fax"],
        "email": facilities["_email"],
        "website": facilities["_website"],
        "emailRedacted": facilities["_emailRedacted"],
        "sourceDataset": "T5_sanstrut",
    })
    facilities_out = facilities.drop(columns=["_phone", "_fax", "_email", "_website", "_emailRedacted"])

    write_csv(facilities_out, out_dir / "t5_care_structures.csv")
    write_csv(bridge, out_dir / "t5_facility_care_services.csv")
    write_csv(svc_lookup, out_dir / "lookup_care_services.csv")
    summary["datasets"]["T5_care_structures"] = {"rows": len(facilities_out), "bridge_rows": len(bridge)}
    print(f"  t5_care_structures.csv: {len(facilities_out)} rows | bridge: {len(bridge)} rows")
    return facilities_out, contacts


def align_t5_rehab(in_dir: Path, out_dir: Path, summary: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    banner("PHASE 2 — T5: REHABILITATION STRUCTURE")
    df = read_csv(in_dir / "p1_t5_riabilitazione.csv")
    out = pd.DataFrame({
        "facilityId": "R_" + df["COD_RIA"].astype(str),
        "sourceCode": df["COD_RIA"],
        "sourceRecordId": df["COD_RIA_OD"],
        "name": df["STRUTTURA"],
        "aslCode": df["COD_ASL"],
        "regionCode": df["COD_REGIONE"],
        "istatCode": df["COD_COMUNE_RESOLVED"],
        "rawIstatCode": df["RAW_COD_COMUNE"],
        "rawMunicipalityName": df["RAW_COMUNE"],
        "istatRemapMethod": df["ISTAT_REMAP_METHOD"],
        "address": None,
        "cap": None,
        "latitude": pd.to_numeric(df["LAT_CLEAN"], errors="coerce"),
        "longitude": pd.to_numeric(df["LON_CLEAN"], errors="coerce"),
        "coordSwapped": to_bool(df["COORD_SWAPPED"]),
        "hasCoordinates": to_bool(df["HAS_COORDS"]),
        "inTrentinoBbox": to_bool(df["IN_TRENTINO_BBOX"]),
        "managementTypeCode": None,
        "sourceDataset": "T5_riabilitazione",
    })
    contacts = pd.DataFrame({
        "contactId": "CT_" + out["facilityId"],
        "facilityId": out["facilityId"],
        "phone": df["TELEFONO"],
        "fax": None,
        "email": None,
        "website": None,
        "emailRedacted": False,
        "sourceDataset": "T5_riabilitazione",
    })
    write_csv(out, out_dir / "t5_rehabilitation_structures.csv")
    summary["datasets"]["T5_rehabilitation_structures"] = {"rows": len(out)}
    print(f"  t5_rehabilitation_structures.csv: {len(out)} rows")
    return out, contacts


def align_t5_capacity(in_dir: Path, out_dir: Path, summary: dict[str, Any]) -> pd.DataFrame:
    banner("PHASE 2 — T5: CAPACITY STATISTICS (merged residential + semi-residential)")
    res_df = read_csv(in_dir / "p1_t5_residenziale.csv")
    semi_df = read_csv(in_dir / "p1_t5_semiresidenziale.csv")

    res_out = pd.DataFrame({
        "facilityId": "C_" + res_df["COD_STRUTTURA"].astype(str),
        "sourceRecordId": res_df["COD_STRUTTURA_OD"],
        "structureName": res_df["STRUTTURA"],
        "careSetting": "residential",
        "serviceCode": res_df["COD_TIPO_ASSISTENZA"],
        "referenceYear": pd.to_numeric(res_df["ANNO"], errors="coerce").astype("Int64"),
        "numBeds": pd.to_numeric(res_df["NUM_POSTI"], errors="coerce").astype("Int64"),
        "numUsers": pd.to_numeric(res_df["NUM_UTENTI"], errors="coerce").astype("Int64"),
        "numAssistanceDays": pd.to_numeric(res_df["NUM_GG_ASSISTENZA"], errors="coerce").astype("Int64"),
        "numAdmissions": pd.to_numeric(res_df["NUM_AMMISSIONI"], errors="coerce").astype("Int64"),
        "numDischarges": pd.to_numeric(res_df["NUM_DIMISSIONI"], errors="coerce").astype("Int64"),
        "sourceDataset": "T5_residenziale",
    })
    semi_out = pd.DataFrame({
        "facilityId": "C_" + semi_df["COD_STRUTTURA"].astype(str),
        "sourceRecordId": semi_df["COD_STRUTTURA_OD"],
        "structureName": semi_df["STRUTTURA"],
        "careSetting": "semi-residential",
        "serviceCode": semi_df["COD_TIPO_ASSISTENZA"],
        "referenceYear": pd.to_numeric(semi_df["ANNO"], errors="coerce").astype("Int64"),
        "numBeds": pd.to_numeric(semi_df["NUM_POSTI"], errors="coerce").astype("Int64"),
        "numUsers": pd.to_numeric(semi_df["NUM_UTENTI"], errors="coerce").astype("Int64"),
        "numAssistanceDays": pd.to_numeric(semi_df["NUM_GIORNATE"], errors="coerce").astype("Int64"),
        "numAdmissions": pd.Series([pd.NA] * len(semi_df), dtype="Int64"),
        "numDischarges": pd.Series([pd.NA] * len(semi_df), dtype="Int64"),
        "sourceDataset": "T5_semiresidenziale",
    })

    combined = pd.concat([res_out, semi_out], ignore_index=True)
    combined["isMultiServiceStructure"] = combined.duplicated(
        subset=["facilityId", "careSetting", "referenceYear"], keep=False
    )
    write_csv(combined, out_dir / "t5_capacity_statistics.csv")
    summary["datasets"]["T5_capacity_statistics"] = {"rows": len(combined)}
    print(f"  t5_capacity_statistics.csv: {len(combined)} rows")
    return combined


def build_unified_and_cq_checks(
    out_dir: Path,
    t1_csv: pd.DataFrame,
    t2_pop: pd.DataFrame,
    t3: pd.DataFrame,
    t4: pd.DataFrame,
    t5_care: pd.DataFrame,
    t5_rehab: pd.DataFrame,
    t3_c: pd.DataFrame,
    t5_c: pd.DataFrame,
    r_c: pd.DataFrame,
    cap_df: pd.DataFrame,
    summary: dict[str, Any],
) -> None:
    banner("PHASE 2 — UNIFIED ETYPES & POST-ALIGNMENT CQ CHECKS")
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

    hf_all = pd.concat([
        project(t3, "Hospital"),
        project(t4, "Dispensary"),
        project(t5_care, "CareStructure"),
        project(t5_rehab, "RehabilitationStructure"),
    ], ignore_index=True)
    assert hf_all["facilityId"].is_unique, "ID collision in unified HEALTH_FACILITY!"

    contacts_all = pd.concat([t3_c, t5_c, r_c], ignore_index=True)
    has_any = contacts_all[["phone", "fax", "email", "website"]].notna().any(axis=1)
    contacts_all = contacts_all[has_any].copy().reset_index(drop=True)

    write_csv(hf_all, out_dir / "health_facilities_all.csv")
    write_csv(contacts_all, out_dir / "contact_information.csv")

    all_t1 = set(t1_csv["istatCode"])
    covered = set(hf_all["istatCode"].dropna()) & all_t1
    empty = sorted(all_t1 - covered)
    pop_map = t2_pop.set_index("istatCode")["residentPopulation"].astype(int)
    total_pop = int(pop_map.sum())
    empty_pop = int(pop_map.reindex(empty).sum()) if empty else 0

    n_pharm_ord = int((t4["dispensaryType"] == "ORDINARIA").sum())
    res_beds = int(cap_df.loc[cap_df["careSetting"] == "residential", "numBeds"].sum())
    semi_places = int(cap_df.loc[cap_df["careSetting"] == "semi-residential", "numBeds"].sum())

    summary["unified_tables"] = {"health_facilities_all": len(hf_all), "contact_information": len(contacts_all)}
    summary["cq_checks"] = {
        "cq11_covered": len(covered),
        "cq11_empty": len(empty),
        "cq13_share_pct": round(100.0 * empty_pop / total_pop, 2),
        "cq14_ordinary_pharmacies_per_1000": round(1000.0 * n_pharm_ord / total_pop, 3),
        "cq17_combined_beds": res_beds + semi_places,
    }
    print(f"  health_facilities_all.csv: {len(hf_all)} rows | contact_information.csv: {len(contacts_all)} rows")
    print(f"  CQ11 covered={len(covered)}/{len(all_t1)} | CQ17 combined_beds={res_beds + semi_places:,}")


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Phase 2: Language alignment and EType merging.")
    ap.add_argument("--base-dir", type=Path, default=DEFAULT_BASE_DIR)
    ap.add_argument("--in-dir", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--drop-missing-coords", action="store_true")
    ap.add_argument("--drop-sanstrut-hospitals", action="store_true")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    in_dir = args.base_dir.parent.parent.parent / "Phase 1 - Purpose Definition/cleaned/territory"
    in_dir = Path("/home/truongchd/projects/KG-2026-UniTn/Phase 1 - Purpose Definition/cleaned/territory")
    out_dir = args.out_dir or (args.base_dir / "cleaned" / "territory")
    out_dir.mkdir(parents=True, exist_ok=True)

    summary: dict[str, Any] = {
        "phase": "Phase 2 — Language Definition (Data Layer)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "datasets": {},
    }

    buf = io.StringIO()
    with redirect_stdout(buf):
        build_management_lookup(out_dir)
        t1_csv = align_t1(in_dir, out_dir, summary)
        t2_pop = align_t2(in_dir, out_dir, summary)
        t3, t3_c = align_t3(in_dir, out_dir, summary)
        t4 = align_t4(in_dir, out_dir, args.drop_missing_coords, summary)
        t5_care, t5_c = align_t5_sanstrut(in_dir, out_dir, args.drop_sanstrut_hospitals, summary)
        t5_rehab, r_c = align_t5_rehab(in_dir, out_dir, summary)
        cap_df = align_t5_capacity(in_dir, out_dir, summary)
        build_unified_and_cq_checks(out_dir, t1_csv, t2_pop, t3, t4, t5_care, t5_rehab, t3_c, t5_c, r_c, cap_df, summary)

    report = buf.getvalue()
    (out_dir / "REPORT.txt").write_text(report, encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
