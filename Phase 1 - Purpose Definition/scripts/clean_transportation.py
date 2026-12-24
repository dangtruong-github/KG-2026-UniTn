#!/usr/bin/env python3
"""
Phase 1 (Information Gathering): Structural cleaning, noise removal,
ID-collision resolution (U_/E_), coordinate validation, and format
standardisation for Trentino Trasporti GTFS feeds.

Reads:  <base-dir>/raw/transportation/
Writes: <base-dir>/cleaned_phase1/transportation/
        (p1_gtfs_*.csv, REPORT.txt, SUMMARY.json)
Requires: pandas>=2.0
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import zipfile
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE

TRENTINO_LAT_MIN, TRENTINO_LAT_MAX = 45.0, 47.0
TRENTINO_LON_MIN, TRENTINO_LON_MAX = 10.0, 12.5

NULL_PLACEHOLDERS = {"", "-", "--", "n.d.", "nd", "n/a", "null", "none"}

FEEDS: tuple[tuple[str, str], ...] = (
    ("U", "gtfs_urbano.zip"),
    ("E", "gtfs_extraurbano.zip"),
)

ID_COLUMNS: dict[str, list[str]] = {
    "agency": ["agency_id"],
    "stops": ["stop_id", "parent_station", "zone_id"],
    "routes": ["route_id", "agency_id"],
    "trips": ["trip_id", "route_id", "service_id", "block_id", "shape_id"],
    "stop_times": ["trip_id", "stop_id"],
    "calendar": ["service_id"],
    "calendar_dates": ["service_id"],
}

GTFS_TIME_RE = re.compile(r"^\d{1,2}:[0-5]\d:[0-5]\d$")


def banner(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def write_csv(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


def clean_text(val: Any) -> str | None:
    if val is None or pd.isna(val):
        return None
    s = str(val).replace("\xa0", " ").replace("`", "'")
    s = re.sub(r"\s+", " ", s).strip()
    return None if s.lower() in NULL_PLACEHOLDERS else s


def clean_gtfs_date(val: Any) -> tuple[str | None, bool]:
    s = clean_text(val)
    if s is None:
        return None, False
    if re.fullmatch(r"\d{8}", s):
        dt = pd.to_datetime(s, format="%Y%m%d", errors="coerce")
    else:
        dt = pd.to_datetime(s, errors="coerce")
    if pd.isna(dt):
        return None, True
    return dt.strftime("%Y-%m-%d"), False


def clean_gtfs_time(val: Any) -> tuple[str | None, bool]:
    """Zero-pad HH:MM:SS while preserving valid post-midnight times (>= 24:00:00, D-14)."""
    s = clean_text(val)
    if s is None:
        return None, False
    if not GTFS_TIME_RE.match(s):
        return None, True
    h, m, sec = s.split(":")
    return f"{int(h):02d}:{m}:{sec}", False


def read_gtfs_table(zf: zipfile.ZipFile, table_name: str) -> pd.DataFrame | None:
    target = f"{table_name}.txt"
    match = next((n for n in zf.namelist() if Path(n).name == target), None)
    if match is None:
        return None
    raw = zf.read(match)
    text = None
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw.decode("latin-1", errors="replace")
    df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=True)
    df.columns = [c.strip() for c in df.columns]
    return df


def prefix_id_col(series: pd.Series, prefix: str) -> pd.Series:
    return series.map(lambda x: f"{prefix}_{x}" if x is not None and not pd.isna(x) else None)


def combine_and_clean(
    feeds: dict[str, dict[str, pd.DataFrame]],
    table_name: str,
    summary: dict[str, Any],
) -> pd.DataFrame | None:
    parts: list[pd.DataFrame] = []
    id_cols = ID_COLUMNS.get(table_name, [])

    for prefix, tables in feeds.items():
        if table_name not in tables:
            continue
        cleaned = pd.DataFrame({c: tables[table_name][c].map(clean_text) for c in tables[table_name].columns})
        cleaned.insert(0, "FEED", prefix)
        for col in id_cols:
            if col in cleaned.columns:
                cleaned[col] = prefix_id_col(cleaned[col], prefix)
        parts.append(cleaned)

    if not parts:
        return None

    combined = pd.concat(parts, ignore_index=True)
    rows_before = len(combined)
    combined = combined.drop_duplicates().reset_index(drop=True)
    dups_removed = rows_before - len(combined)

    summary["datasets"][table_name] = {
        "rows_before": rows_before,
        "exact_duplicates_removed": dups_removed,
        "rows_after": len(combined),
    }
    return combined


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Phase 1: Clean and standardise raw GTFS feeds.")
    ap.add_argument("--base-dir", type=Path, default=DEFAULT_BASE_DIR)
    ap.add_argument("--raw-dir", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--drop-unvisited-stops", action="store_true")
    ap.add_argument("--drop-out-of-bbox", action="store_true")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    raw_dir = args.raw_dir or (args.base_dir / "raw" / "transportation")
    out_dir = args.out_dir or (args.base_dir / "cleaned" / "transportation")
    out_dir.mkdir(parents=True, exist_ok=True)

    summary: dict[str, Any] = {
        "phase": "Phase 1 — Information Gathering (Transportation GTFS)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "flags": {
            "drop_unvisited_stops": args.drop_unvisited_stops,
            "drop_out_of_bbox": args.drop_out_of_bbox,
        },
        "datasets": {},
        "raw_id_overlaps_between_feeds": {},
        "excluded_tables": {},
    }

    buf = io.StringIO()
    with redirect_stdout(buf):
        print("TRANSPORTATION KG — PHASE 1 CLEANING & STANDARDISATION REPORT")
        print(f"Generated (UTC): {summary['generated_at_utc']}")

        banner("LOADING GTFS FEEDS")
        wanted = ["agency", "stops", "routes", "trips", "stop_times", "calendar", "calendar_dates"]
        feeds: dict[str, dict[str, pd.DataFrame]] = {}
        for prefix, fname in FEEDS:
            zip_path = raw_dir / fname
            if not zip_path.exists():
                raise FileNotFoundError(f"Missing GTFS feed: {zip_path}")
            feeds[prefix] = {}
            with zipfile.ZipFile(zip_path) as zf:
                for tbl in wanted:
                    df = read_gtfs_table(zf, tbl)
                    if df is not None:
                        feeds[prefix][tbl] = df
            print(f"  Loaded {fname} ({prefix}): {sorted(feeds[prefix].keys())}")

        # Report raw ID overlaps (resolved by U_/E_ prefixing, D-09/D-11)
        for tbl, key in (("stops", "stop_id"), ("routes", "route_id"), ("trips", "trip_id"), ("calendar", "service_id")):
            if tbl in feeds["U"] and tbl in feeds["E"]:
                u_ids = set(feeds["U"][tbl][key].map(clean_text).dropna())
                e_ids = set(feeds["E"][tbl][key].map(clean_text).dropna())
                summary["raw_id_overlaps_between_feeds"][key] = len(u_ids & e_ids)
        print(f"  Raw ID overlaps (U vs E, prefixed): {summary['raw_id_overlaps_between_feeds']}")

        agency = combine_and_clean(feeds, "agency", summary)
        routes = combine_and_clean(feeds, "routes", summary)
        trips = combine_and_clean(feeds, "trips", summary)
        stops = combine_and_clean(feeds, "stops", summary)
        stop_times = combine_and_clean(feeds, "stop_times", summary)
        calendar = combine_and_clean(feeds, "calendar", summary)
        calendar_dates = combine_and_clean(feeds, "calendar_dates", summary)

        assert stops is not None and routes is not None and trips is not None and stop_times is not None and calendar is not None

        # Log calendar_dates exclusion note (D-15)
        cal_dates_rows = len(calendar_dates) if calendar_dates is not None else 0
        summary["excluded_tables"]["calendar_dates"] = {
            "rows": cal_dates_rows,
            "reason": "Exceptions not modelled in core KG (D-15); cleaned copy kept for audit.",
        }

        banner("STOPS VALIDATION")
        lat = pd.to_numeric(stops["stop_lat"].astype(str).str.replace(",", ".", regex=False), errors="coerce")
        lon = pd.to_numeric(stops["stop_lon"].astype(str).str.replace(",", ".", regex=False), errors="coerce")
        valid_both = lat.notna() & lon.notna()
        swapped = (
            valid_both
            & lon.between(TRENTINO_LAT_MIN, TRENTINO_LAT_MAX)
            & lat.between(TRENTINO_LON_MIN, TRENTINO_LON_MAX)
        )
        stops["LAT_CLEAN"] = lat.where(~swapped, lon).round(6)
        stops["LON_CLEAN"] = lon.where(~swapped, lat).round(6)
        stops["COORD_SWAPPED"] = swapped
        stops["HAS_COORDS"] = valid_both
        stops["IN_TRENTINO_BBOX"] = (
            valid_both
            & stops["LAT_CLEAN"].between(TRENTINO_LAT_MIN, TRENTINO_LAT_MAX)
            & stops["LON_CLEAN"].between(TRENTINO_LON_MIN, TRENTINO_LON_MAX)
        )
        stops["IS_VISITED_BY_TRIP"] = stops["stop_id"].isin(set(stop_times["stop_id"].dropna()))

        if args.drop_unvisited_stops:
            stops = stops[stops["IS_VISITED_BY_TRIP"]].copy()
        if args.drop_out_of_bbox:
            stops = stops[stops["IN_TRENTINO_BBOX"]].copy()
        stops = stops.reset_index(drop=True)

        summary["datasets"]["stops"].update({
            "rows_after": len(stops),
            "coords_swapped_fixed": int(swapped.sum()),
            "out_of_bbox": int((valid_both & ~stops["IN_TRENTINO_BBOX"]).sum()),
            "unvisited_stops": int((~stops["IS_VISITED_BY_TRIP"]).sum()),
        })
        print(f"  stops: {len(stops):,} rows | swapped={int(swapped.sum())} | unvisited={int((~stops['IS_VISITED_BY_TRIP']).sum())}")

        banner("STOP_TIMES TIME STANDARDISATION & FK CLEANUP")
        stop_times["stop_sequence"] = pd.to_numeric(stop_times["stop_sequence"], errors="coerce").astype("Int64")
        arr_vals, arr_bad = zip(*[clean_gtfs_time(v) for v in stop_times["arrival_time"]])
        dep_vals, dep_bad = zip(*[clean_gtfs_time(v) for v in stop_times["departure_time"]])
        stop_times["arrival_time"] = list(arr_vals)
        stop_times["departure_time"] = list(dep_vals)
        stop_times["ARRIVAL_TIME_INVALID"] = list(arr_bad)
        stop_times["DEPARTURE_TIME_INVALID"] = list(dep_bad)

        st_before = len(stop_times)
        stop_times = stop_times[
            stop_times["trip_id"].isin(set(trips["trip_id"].dropna()))
            & stop_times["stop_id"].isin(set(stops["stop_id"].dropna()))
        ].sort_values(["trip_id", "stop_sequence"]).reset_index(drop=True)
        orphans_removed = st_before - len(stop_times)
        post_midnight = int(stop_times["departure_time"].fillna("").str.match(r"^(2[4-9]|3\d):").sum())

        summary["datasets"]["stop_times"].update({
            "rows_after": len(stop_times),
            "invalid_arrival_times": int(sum(arr_bad)),
            "invalid_departure_times": int(sum(dep_bad)),
            "post_midnight_departures": post_midnight,
            "orphans_removed": orphans_removed,
        })
        print(f"  stop_times: {len(stop_times):,} rows | post_midnight={post_midnight:,} | orphans_removed={orphans_removed}")

        banner("CALENDAR ISO DATE STANDARDISATION")
        s_vals, s_bad = zip(*[clean_gtfs_date(v) for v in calendar["start_date"]])
        e_vals, e_bad = zip(*[clean_gtfs_date(v) for v in calendar["end_date"]])
        calendar["start_date"] = list(s_vals)
        calendar["end_date"] = list(e_vals)
        calendar["DATE_INVALID"] = [a or b for a, b in zip(s_bad, e_bad)]
        summary["datasets"]["calendar"].update({
            "min_start_date": str(calendar["start_date"].min()),
            "max_end_date": str(calendar["end_date"].max()),
            "invalid_dates": int(calendar["DATE_INVALID"].sum()),
        })
        print(f"  calendar: {len(calendar):,} rows | {calendar['start_date'].min()} -> {calendar['end_date'].max()}")

        if calendar_dates is not None:
            d_vals, d_bad = zip(*[clean_gtfs_date(v) for v in calendar_dates["date"]])
            calendar_dates["date"] = list(d_vals)
            calendar_dates["DATE_INVALID"] = list(d_bad)
            print(f"  calendar_dates (D-15 audit copy): {len(calendar_dates):,} rows")

        banner("EXPORTING PHASE 1 TABLES")
        exports: dict[str, pd.DataFrame | None] = {
            "p1_gtfs_agency.csv": agency,
            "p1_gtfs_stops.csv": stops,
            "p1_gtfs_routes.csv": routes,
            "p1_gtfs_trips.csv": trips,
            "p1_gtfs_stop_times.csv": stop_times,
            "p1_gtfs_calendar.csv": calendar,
            "p1_gtfs_calendar_dates.csv": calendar_dates,
        }
        for fname, df in exports.items():
            if df is not None:
                write_csv(df, out_dir / fname)
                print(f"  wrote {fname}: {len(df):,} rows")

    report = buf.getvalue()
    (out_dir / "REPORT.txt").write_text(report, encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    print(report)
    print(f"Wrote outputs + REPORT.txt + SUMMARY.json to: {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
