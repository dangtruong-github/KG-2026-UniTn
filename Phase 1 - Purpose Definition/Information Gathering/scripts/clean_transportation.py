#!/usr/bin/env python3
"""
Phase 1 (Information Gathering): Structural cleaning, noise removal,
ID-collision resolution, coordinate validation, and format standardisation
for raw Trentino Trasporti GTFS feeds (gtfs_urbano.zip, gtfs_extraurbano.zip).

Reads:  <base-dir>/raw/transportation/
Writes: <base-dir>/cleaned_phase1/transportation/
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

# ---------------------------------------------------------------------------
# Paths & constants
# ---------------------------------------------------------------------------
_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE

# Same Trentino bounding box used in phase1_clean_raw.py (Territory)
TRENTINO_LAT_MIN, TRENTINO_LAT_MAX = 45.5, 46.7
TRENTINO_LON_MIN, TRENTINO_LON_MAX = 10.3, 12.1

NULL_PLACEHOLDERS = {"", "-", "--", "n.d.", "nd", "n/a", "null", "none"}

FEEDS: tuple[tuple[str, str], ...] = (
    ("U", "gtfs_urbano.zip"),
    ("E", "gtfs_extraurbano.zip"),
)

# GTFS identifier columns to prefix with feed ("U_" / "E_") to prevent collisions
ID_COLUMNS: dict[str, list[str]] = {
    "agency": ["agency_id"],
    "stops": ["stop_id", "parent_station", "zone_id"],
    "routes": ["route_id", "agency_id"],
    "trips": ["trip_id", "route_id", "service_id", "block_id", "shape_id"],
    "stop_times": ["trip_id", "stop_id"],
    "calendar": ["service_id"],
    "calendar_dates": ["service_id"],
    "shapes": ["shape_id"],
    "transfers": ["from_stop_id", "to_stop_id"],
    "frequencies": ["trip_id"],
}

GTFS_TIME_RE = re.compile(r"^\d{1,2}:[0-5]\d:[0-5]\d$")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def banner(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def write_csv(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


def clean_text(val: Any) -> str | None:
    """Trim, collapse whitespace, fix non-breaking spaces/backticks, map placeholders to None."""
    if val is None or pd.isna(val):
        return None
    s = str(val).replace("\xa0", " ").replace("`", "'")
    s = re.sub(r"\s+", " ", s).strip()
    return None if s.lower() in NULL_PLACEHOLDERS else s


def clean_gtfs_date(val: Any) -> tuple[str | None, bool]:
    """Convert GTFS YYYYMMDD -> ISO YYYY-MM-DD, flagging invalid values."""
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
    """Zero-pad HH:MM:SS while preserving valid GTFS post-midnight times (>= 24:00:00)."""
    s = clean_text(val)
    if s is None:
        return None, False
    if not GTFS_TIME_RE.match(s):
        return None, True
    h, m, sec = s.split(":")
    return f"{int(h):02d}:{m}:{sec}", False


def read_gtfs_table(zf: zipfile.ZipFile, table_name: str) -> pd.DataFrame | None:
    """Read a GTFS .txt table from an open zip archive with encoding fallback."""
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


def clean_frame_text(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    for col in df.columns:
        out[col] = df[col].map(clean_text)
    return out


# ---------------------------------------------------------------------------
# Loading & cleaning pipeline
# ---------------------------------------------------------------------------
def load_feeds(raw_dir: Path, include_shapes: bool) -> dict[str, dict[str, pd.DataFrame]]:
    banner("PHASE 1 — LOADING GTFS FEEDS")
    wanted = ["agency", "stops", "routes", "trips", "stop_times", "calendar", "calendar_dates", "transfers", "frequencies"]
    if include_shapes:
        wanted.append("shapes")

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
    return feeds


def report_raw_id_overlaps(feeds: dict[str, dict[str, pd.DataFrame]], summary: dict[str, Any]) -> None:
    overlaps: dict[str, int] = {}
    for tbl, key in (("stops", "stop_id"), ("routes", "route_id"), ("trips", "trip_id"), ("calendar", "service_id")):
        if tbl in feeds["U"] and tbl in feeds["E"]:
            u_ids = set(feeds["U"][tbl][key].map(clean_text).dropna())
            e_ids = set(feeds["E"][tbl][key].map(clean_text).dropna())
            overlaps[key] = len(u_ids & e_ids)
    summary["raw_id_overlaps_between_feeds"] = overlaps
    print(f"  Raw ID overlaps (U vs E, resolved via prefixing): {overlaps}")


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
        cleaned = clean_frame_text(tables[table_name])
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


def clean_stops(stops: pd.DataFrame, stop_times: pd.DataFrame, drop_unvisited: bool, drop_out_of_bbox: bool, summary: dict[str, Any]) -> pd.DataFrame:
    banner("PHASE 1 — STOPS (coordinates, bbox, unvisited check)")
    out = stops.copy()
    lat = pd.to_numeric(out["stop_lat"].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    lon = pd.to_numeric(out["stop_lon"].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    valid_both = lat.notna() & lon.notna()
    swapped = (
        valid_both
        & lon.between(TRENTINO_LAT_MIN, TRENTINO_LAT_MAX)
        & lat.between(TRENTINO_LON_MIN, TRENTINO_LON_MAX)
    )
    out["LAT_CLEAN"] = lat.where(~swapped, lon).round(7)
    out["LON_CLEAN"] = lon.where(~swapped, lat).round(7)
    out["COORD_SWAPPED"] = swapped
    out["HAS_COORDS"] = valid_both
    out["IN_TRENTINO_BBOX"] = (
        valid_both
        & out["LAT_CLEAN"].between(TRENTINO_LAT_MIN, TRENTINO_LAT_MAX)
        & out["LON_CLEAN"].between(TRENTINO_LON_MIN, TRENTINO_LON_MAX)
    )

    visited_ids = set(stop_times["stop_id"].dropna())
    out["IS_VISITED_BY_TRIP"] = out["stop_id"].isin(visited_ids)

    n_swapped = int(swapped.sum())
    n_missing = int((~valid_both).sum())
    n_out_bbox = int((valid_both & ~out["IN_TRENTINO_BBOX"]).sum())
    n_unvisited = int((~out["IS_VISITED_BY_TRIP"]).sum())

    rows_before = len(out)
    removed_unvisited = 0
    removed_bbox = 0

    if drop_unvisited and n_unvisited > 0:
        out = out[out["IS_VISITED_BY_TRIP"]].copy()
        removed_unvisited = n_unvisited
    if drop_out_of_bbox and n_out_bbox > 0:
        out = out[out["IN_TRENTINO_BBOX"]].copy()
        removed_bbox = n_out_bbox

    out = out.reset_index(drop=True)
    wb_counts = out["wheelchair_boarding"].value_counts(dropna=False).to_dict() if "wheelchair_boarding" in out.columns else {}
    print(
        f"  stops: {rows_before} -> {len(out)} | swapped_coords={n_swapped} | "
        f"missing_coords={n_missing} | out_of_bbox={n_out_bbox} (dropped={removed_bbox}) | "
        f"unvisited={n_unvisited} (dropped={removed_unvisited})"
    )
    print(f"  wheelchair_boarding distribution: {wb_counts}")

    summary["datasets"]["stops"].update({
        "rows_after": len(out),
        "coords_swapped_fixed": n_swapped,
        "missing_coords": n_missing,
        "out_of_bbox": n_out_bbox,
        "removed_out_of_bbox": removed_bbox,
        "unvisited_stops": n_unvisited,
        "removed_unvisited": removed_unvisited,
        "wheelchair_boarding_counts": {str(k): int(v) for k, v in wb_counts.items()},
    })
    return out


def clean_stop_times(stop_times: pd.DataFrame, valid_trip_ids: set[str], valid_stop_ids: set[str], summary: dict[str, Any]) -> pd.DataFrame:
    banner("PHASE 1 — STOP_TIMES (time standardisation & FK checks)")
    out = stop_times.copy()
    out["stop_sequence"] = pd.to_numeric(out["stop_sequence"], errors="coerce").astype("Int64")

    arr_vals, arr_bad = zip(*[clean_gtfs_time(v) for v in out["arrival_time"]])
    dep_vals, dep_bad = zip(*[clean_gtfs_time(v) for v in out["departure_time"]])
    out["arrival_time"] = list(arr_vals)
    out["departure_time"] = list(dep_vals)
    out["ARRIVAL_TIME_INVALID"] = list(arr_bad)
    out["DEPARTURE_TIME_INVALID"] = list(dep_bad)

    n_bad_arr = int(sum(arr_bad))
    n_bad_dep = int(sum(dep_bad))
    n_post_midnight = int(out["departure_time"].fillna("").str.match(r"^(2[4-9]|3\d):").sum())
    orphan_trips = int((~out["trip_id"].isin(valid_trip_ids)).sum())
    orphan_stops = int((~out["stop_id"].isin(valid_stop_ids)).sum())

    rows_before = len(out)
    out = out[out["trip_id"].isin(valid_trip_ids) & out["stop_id"].isin(valid_stop_ids)].copy()
    out = out.sort_values(["trip_id", "stop_sequence"]).reset_index(drop=True)
    orphans_removed = rows_before - len(out)

    print(
        f"  stop_times: {rows_before} -> {len(out)} | bad_arr={n_bad_arr} | bad_dep={n_bad_dep} | "
        f"post_midnight_departures={n_post_midnight} | orphan_trips={orphan_trips} | "
        f"orphan_stops={orphan_stops} (removed={orphans_removed})"
    )
    summary["datasets"]["stop_times"].update({
        "rows_after": len(out),
        "invalid_arrival_times": n_bad_arr,
        "invalid_departure_times": n_bad_dep,
        "post_midnight_departures": n_post_midnight,
        "orphan_trip_refs": orphan_trips,
        "orphan_stop_refs": orphan_stops,
        "orphans_removed": orphans_removed,
    })
    return out


def clean_calendar_tables(cal: pd.DataFrame | None, cal_dates: pd.DataFrame | None, summary: dict[str, Any]) -> tuple[pd.DataFrame | None, pd.DataFrame | None]:
    banner("PHASE 1 — CALENDAR & CALENDAR_DATES (ISO date standardisation)")
    if cal is not None:
        s_vals, s_bad = zip(*[clean_gtfs_date(v) for v in cal["start_date"]])
        e_vals, e_bad = zip(*[clean_gtfs_date(v) for v in cal["end_date"]])
        cal = cal.copy()
        cal["start_date"] = list(s_vals)
        cal["end_date"] = list(e_vals)
        cal["DATE_INVALID"] = [a or b for a, b in zip(s_bad, e_bad)]
        print(
            f"  calendar: {len(cal)} rows | validity={cal['start_date'].min()} -> {cal['end_date'].max()} | "
            f"invalid_dates={int(cal['DATE_INVALID'].sum())}"
        )
        summary["datasets"]["calendar"].update({
            "min_start_date": str(cal["start_date"].min()),
            "max_end_date": str(cal["end_date"].max()),
            "invalid_dates": int(cal["DATE_INVALID"].sum()),
        })

    if cal_dates is not None:
        d_vals, d_bad = zip(*[clean_gtfs_date(v) for v in cal_dates["date"]])
        cal_dates = cal_dates.copy()
        cal_dates["date"] = list(d_vals)
        cal_dates["DATE_INVALID"] = list(d_bad)
        print(
            f"  calendar_dates: {len(cal_dates)} rows | invalid_dates={int(cal_dates['DATE_INVALID'].sum())}"
        )
        summary["datasets"]["calendar_dates"].update({
            "invalid_dates": int(cal_dates["DATE_INVALID"].sum()),
        })
    return cal, cal_dates


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Phase 1: Clean and standardise Trentino Trasporti GTFS feeds.")
    ap.add_argument("--base-dir", type=Path, default=DEFAULT_BASE_DIR)
    ap.add_argument("--raw-dir", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--drop-unvisited-stops", action="store_true", help="Drop stops never referenced in stop_times")
    ap.add_argument("--drop-out-of-bbox", action="store_true", help="Drop stops outside Trentino bounding box")
    ap.add_argument("--include-shapes", action="store_true", help="Also clean and export shapes.txt")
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
            "include_shapes": args.include_shapes,
        },
        "datasets": {},
    }

    buf = io.StringIO()
    with redirect_stdout(buf):
        print("TRANSPORTATION KG — PHASE 1 CLEANING & STANDARDISATION REPORT")
        print(f"Generated (UTC): {summary['generated_at_utc']}")

        feeds = load_feeds(raw_dir, args.include_shapes)
        report_raw_id_overlaps(feeds, summary)

        agency = combine_and_clean(feeds, "agency", summary)
        routes = combine_and_clean(feeds, "routes", summary)
        trips = combine_and_clean(feeds, "trips", summary)
        stops_raw = combine_and_clean(feeds, "stops", summary)
        stop_times_raw = combine_and_clean(feeds, "stop_times", summary)
        calendar_raw = combine_and_clean(feeds, "calendar", summary)
        calendar_dates_raw = combine_and_clean(feeds, "calendar_dates", summary)

        assert routes is not None and trips is not None and stops_raw is not None and stop_times_raw is not None

        stops = clean_stops(stops_raw, stop_times_raw, args.drop_unvisited_stops, args.drop_out_of_bbox, summary)
        stop_times = clean_stop_times(
            stop_times_raw,
            valid_trip_ids=set(trips["trip_id"].dropna()),
            valid_stop_ids=set(stops["stop_id"].dropna()),
            summary=summary,
        )
        calendar, calendar_dates = clean_calendar_tables(calendar_raw, calendar_dates_raw, summary)

        banner("PHASE 1 — EXPORTING CLEANED GTFS CSV TABLES")
        exports: dict[str, pd.DataFrame | None] = {
            "p1_gtfs_agency.csv": agency,
            "p1_gtfs_routes.csv": routes,
            "p1_gtfs_trips.csv": trips,
            "p1_gtfs_stops.csv": stops,
            "p1_gtfs_stop_times.csv": stop_times,
            "p1_gtfs_calendar.csv": calendar,
            "p1_gtfs_calendar_dates.csv": calendar_dates,
        }
        for opt_tbl in ("transfers", "frequencies", "shapes"):
            if opt_tbl == "shapes" and not args.include_shapes:
                continue
            df_opt = combine_and_clean(feeds, opt_tbl, summary)
            if df_opt is not None:
                exports[f"p1_gtfs_{opt_tbl}.csv"] = df_opt

        for fname, df in exports.items():
            if df is not None:
                write_csv(df, out_dir / fname)
                print(f"  Wrote {fname}: {len(df):,} rows")

    report = buf.getvalue()
    (out_dir / "REPORT.txt").write_text(report, encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    print(report)
    print(f"Done. Outputs written to: {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
