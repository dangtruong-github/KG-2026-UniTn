#!/usr/bin/env python3
"""
Phase 2 (Language Definition — Data Layer): Rename Phase 1 GTFS columns to
Language_Resource_Table.csv terms (without "has_" prefix), map boolean/code
values, build transport_mode.csv, run integrity checks, and export one CSV
per EType.

Reads:  <base-dir>/cleaned_phase1/transportation/
Writes: <base-dir>/cleaned/transportation/
        (stop.csv, route.csv, transport_mode.csv, trip.csv, stop_time.csv,
         service_calendar.csv, REPORT.txt, SUMMARY.json)
Requires: pandas>=2.0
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

import pandas as pd

_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MODE_NAMES = {"3": "bus", "2": "train", "5": "cable car"}


def banner(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=True)


def write_csv(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Phase 2: Align GTFS tables to Language Definition ETypes.")
    ap.add_argument("--base-dir", type=Path, default=DEFAULT_BASE_DIR)
    ap.add_argument("--in-dir", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None)
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    in_dir = args.base_dir.parent.parent.parent / "Phase 1 - Purpose Definition/cleaned/transportation"
    in_dir = Path("/home/truongchd/projects/KG-2026-UniTn/Phase 1 - Purpose Definition/cleaned/transportation")
    out_dir = args.out_dir or (args.base_dir / "cleaned" / "transportation")
    out_dir.mkdir(parents=True, exist_ok=True)

    summary: dict[str, Any] = {
        "phase": "Phase 2 — Language Definition (Transportation Data Layer)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "datasets": {},
        "integrity_checks": {},
    }

    buf = io.StringIO()
    with redirect_stdout(buf):
        print("TRANSPORTATION KG — PHASE 2 LANGUAGE ALIGNMENT REPORT")
        print(f"Generated (UTC): {summary['generated_at_utc']}")

        banner("ALIGNING GTFS TABLES TO ETYPES")
        p1_stops = read_csv(in_dir / "p1_gtfs_stops.csv")
        p1_routes = read_csv(in_dir / "p1_gtfs_routes.csv")
        p1_trips = read_csv(in_dir / "p1_gtfs_trips.csv")
        p1_st = read_csv(in_dir / "p1_gtfs_stop_times.csv")
        p1_cal = read_csv(in_dir / "p1_gtfs_calendar.csv")

        # Stop
        wb = p1_stops["wheelchair_boarding"] if "wheelchair_boarding" in p1_stops else pd.Series(pd.NA, index=p1_stops.index)
        stop = pd.DataFrame({
            "identifier": p1_stops["stop_id"],
            "name": p1_stops["stop_name"],
            "latitude": pd.to_numeric(p1_stops["LAT_CLEAN"], errors="coerce").round(6),
            "longitude": pd.to_numeric(p1_stops["LON_CLEAN"], errors="coerce").round(6),
            "wheelchair_boarding": wb.map({"1": "true", "2": "false"}),  # D-13: 0 / empty = unknown
        })

        # Route & TransportMode
        route = pd.DataFrame({
            "identifier": p1_routes["route_id"],
            "short_name": p1_routes["route_short_name"],
            "long_name": p1_routes["route_long_name"],
            "transport_mode": p1_routes["route_type"],
        })
        transport_mode = pd.DataFrame({"identifier": sorted(route["transport_mode"].dropna().unique())})
        transport_mode["name"] = transport_mode["identifier"].map(MODE_NAMES)

        # Trip
        trip = pd.DataFrame({
            "identifier": p1_trips["trip_id"],
            "route": p1_trips["route_id"],
            "service_calendar": p1_trips["service_id"],
            "headsign": p1_trips["trip_headsign"],
            "direction": p1_trips["direction_id"] if "direction_id" in p1_trips else pd.NA,
        })

        # StopTime
        stop_time = pd.DataFrame({
            "trip": p1_st["trip_id"],
            "stop": p1_st["stop_id"],
            "stop_sequence": pd.to_numeric(p1_st["stop_sequence"], errors="coerce").astype("Int64"),
            "arrival_time": p1_st["arrival_time"],
            "departure_time": p1_st["departure_time"],
        })

        # ServiceCalendar
        service_calendar = pd.DataFrame({"identifier": p1_cal["service_id"]})
        for d in DAYS:
            service_calendar[d] = p1_cal[d].map({"1": "true", "0": "false"})
        service_calendar["start_date"] = p1_cal["start_date"]
        service_calendar["end_date"] = p1_cal["end_date"]

        # Optional D-15 log
        cd_path = in_dir / "p1_gtfs_calendar_dates.csv"
        cd_rows = len(read_csv(cd_path)) if cd_path.exists() else 0
        print(f"  calendar_dates exceptions not modelled (D-15): {cd_rows:,} rows")

        banner("INTEGRITY CHECKS")
        assert transport_mode["name"].notna().all(), f"Unmapped transport_mode: {transport_mode}"
        for name, df in (("stop", stop), ("route", route), ("trip", trip), ("service_calendar", service_calendar)):
            assert df["identifier"].is_unique, f"Duplicate identifier in {name}"
        assert not stop_time.duplicated(["trip", "stop_sequence"]).any(), "Duplicate (trip, stop_sequence) in stop_time"
        assert set(trip["route"]) <= set(route["identifier"]), "Orphan route FK in trip"
        assert set(trip["service_calendar"]) <= set(service_calendar["identifier"]), "Orphan service_calendar FK in trip"
        assert set(stop_time["trip"]) <= set(trip["identifier"]), "Orphan trip FK in stop_time"
        assert set(stop_time["stop"]) <= set(stop["identifier"]), "Orphan stop FK in stop_time"
        assert stop["latitude"].between(45.0, 47.0).all() and stop["longitude"].between(10.0, 12.5).all(), "Stop coordinates outside Trentino bbox"

        summary["integrity_checks"] = {
            "all_passed": True,
            "calendar_dates_unmodelled_rows_d15": cd_rows,
            "wheelchair_true": int((stop["wheelchair_boarding"] == "true").sum()),
            "wheelchair_false": int((stop["wheelchair_boarding"] == "false").sum()),
            "wheelchair_unknown": int(stop["wheelchair_boarding"].isna().sum()),
            "stop_time_no_arrival_time": int(stop_time["arrival_time"].isna().sum()),
            "stop_time_after_midnight": int((stop_time["departure_time"].fillna("") >= "24").sum()),
        }
        print(
            f"  Stop: {len(stop):,} (wheelchair true/false/unknown: "
            f"{summary['integrity_checks']['wheelchair_true']}/"
            f"{summary['integrity_checks']['wheelchair_false']}/"
            f"{summary['integrity_checks']['wheelchair_unknown']})"
        )
        print(
            f"  Route: {len(route):,}, TransportMode: {len(transport_mode):,}, Trip: {len(trip):,}, "
            f"ServiceCalendar: {len(service_calendar):,}, StopTime: {len(stop_time):,} "
            f"(no time: {summary['integrity_checks']['stop_time_no_arrival_time']}, "
            f"after midnight: {summary['integrity_checks']['stop_time_after_midnight']:,})"
        )

        banner("EXPORTING ETYPE CSV FILES")
        files = {
            "stop": stop,
            "route": route,
            "transport_mode": transport_mode,
            "trip": trip,
            "stop_time": stop_time,
            "service_calendar": service_calendar,
        }
        for name, df in files.items():
            write_csv(df, out_dir / f"{name}.csv")
            summary["datasets"][name] = {"rows": len(df), "columns": list(df.columns)}
            print(f"  wrote {name}.csv  ({len(df):,} rows, columns: {', '.join(df.columns)})")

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