"""Phase 2 data layer: clean the GTFS feeds and rename their columns to the language terms.

Scope: Transportation part only (D-21). The Territory datasets (OSM municipalities, APSS health facilities)
are cleaned by the teammate; a reference version of that code is in the Territory hand-off folder.

Input : Phase 1 - Purpose Definition/Information Gathering/raw/gtfs_*.zip
Output: Phase 2 - Language Definition/Cleaned Data/*.csv  (one file per etype)
        Phase 2 - Language Definition/Cleaned Data/cleaning_report.txt

Column names are the data / object property terms of Language_Resource_Table.csv without the
"has_" prefix (e.g. has_short_name -> short_name). Object properties hold the identifier of the
target entity (e.g. route = identifier of the route).

Cleaning decisions applied (see PROCESS_LOG.md): D-06, D-09/D-11, D-13 .. D-15.

Run:  .venv/Scripts/python "Phase 2 - Language Definition/scripts/clean_datasets.py"
"""
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "Phase 1 - Purpose Definition" / "Information Gathering" / "raw"
OUT = ROOT / "Phase 2 - Language Definition" / "Cleaned Data"
OUT.mkdir(exist_ok=True)
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MODE_NAMES = {"3": "bus", "2": "train", "5": "cable car"}
report = []


def log(msg):
    print(msg)
    report.append(msg)


def spaces(s):
    return s.fillna("").str.strip().str.replace(r"\s+", " ", regex=True)


def pid(p, s):  # D-09 / D-11: feed prefix on every GTFS identifier
    return p + "_" + s


def pad_time(t):  # D-14: zero-padded HH:MM:SS, values >= 24:00:00 kept (service after midnight)
    if pd.isna(t):
        return t
    h, m, s = t.split(":")
    return f"{int(h):02d}:{m}:{s}"


stops, routes, trips, stimes, cals = [], [], [], [], []
for p, fname in (("U", "gtfs_urbano.zip"), ("E", "gtfs_extraurbano.zip")):
    z = zipfile.ZipFile(RAW / fname)
    f = {n[:-4]: pd.read_csv(z.open(n), dtype=str) for n in z.namelist() if n.endswith(".txt")}

    s = f["stops"]
    wb = s["wheelchair_boarding"] if "wheelchair_boarding" in s else pd.Series(pd.NA, index=s.index)
    stops.append(pd.DataFrame({
        "identifier": pid(p, s.stop_id), "name": spaces(s.stop_name),
        "latitude": s.stop_lat.astype(float).round(6), "longitude": s.stop_lon.astype(float).round(6),
        "wheelchair_boarding": wb.map({"1": "true", "2": "false"}),  # D-13: 0 / empty = unknown
    }))
    r = f["routes"]
    routes.append(pd.DataFrame({
        "identifier": pid(p, r.route_id), "short_name": spaces(r.route_short_name),
        "long_name": spaces(r.route_long_name), "transport_mode": r.route_type}))
    t = f["trips"]
    trips.append(pd.DataFrame({
        "identifier": pid(p, t.trip_id), "route": pid(p, t.route_id), "service_calendar": pid(p, t.service_id),
        "headsign": spaces(t.trip_headsign), "direction": t.direction_id}))
    st = f["stop_times"]
    stimes.append(pd.DataFrame({
        "trip": pid(p, st.trip_id), "stop": pid(p, st.stop_id), "stop_sequence": st.stop_sequence.astype(int),
        "arrival_time": st.arrival_time.map(pad_time), "departure_time": st.departure_time.map(pad_time)}))
    c = f["calendar"]
    cal = pd.DataFrame({"identifier": pid(p, c.service_id)})
    for d in DAYS:
        cal[d] = c[d].map({"1": "true", "0": "false"})
    for col in ("start_date", "end_date"):
        cal[col] = pd.to_datetime(c[col], format="%Y%m%d").dt.strftime("%Y-%m-%d")
    cals.append(cal)
    log(f"GTFS {p}: calendar_dates exceptions not modelled (D-15): {len(f['calendar_dates'])} rows")

stop = pd.concat(stops, ignore_index=True)
route = pd.concat(routes, ignore_index=True)
trip = pd.concat(trips, ignore_index=True)
stop_time = pd.concat(stimes, ignore_index=True)
service_calendar = pd.concat(cals, ignore_index=True)
transport_mode = pd.DataFrame({"identifier": sorted(route.transport_mode.unique())})
transport_mode["name"] = transport_mode.identifier.map(MODE_NAMES)

# ---------- integrity checks ----------
assert transport_mode.name.notna().all(), transport_mode
for name, df in (("stop", stop), ("route", route), ("trip", trip), ("service_calendar", service_calendar)):
    assert df.identifier.is_unique, name
assert not stop_time.duplicated(["trip", "stop_sequence"]).any()          # identifying set of StopTime
assert set(trip.route) <= set(route.identifier)
assert set(trip.service_calendar) <= set(service_calendar.identifier)
assert set(stop_time.trip) <= set(trip.identifier) and set(stop_time.stop) <= set(stop.identifier)
assert stop.latitude.between(45.0, 47.0).all() and stop.longitude.between(10.0, 12.5).all()

log(f"Stop: {len(stop)} (wheelchair true/false/unknown: {(stop.wheelchair_boarding == 'true').sum()}/"
    f"{(stop.wheelchair_boarding == 'false').sum()}/{stop.wheelchair_boarding.isna().sum()})")
log(f"Route: {len(route)}, TransportMode: {len(transport_mode)}, Trip: {len(trip)}, "
    f"ServiceCalendar: {len(service_calendar)}, StopTime: {len(stop_time)} "
    f"(no time: {stop_time.arrival_time.isna().sum()}, after midnight: {(stop_time.departure_time >= '24').sum()})")

files = {"stop": stop, "route": route, "transport_mode": transport_mode, "trip": trip,
         "stop_time": stop_time, "service_calendar": service_calendar}
for name, df in files.items():
    df.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8")
    log(f"  wrote {name}.csv  ({len(df)} rows, columns: {', '.join(df.columns)})")
(OUT / "cleaning_report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
