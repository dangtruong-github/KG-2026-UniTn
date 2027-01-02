"""Profile the Trentino Trasporti GTFS feeds and check that each Competency Question can be answered.

Scope: Transportation part of the group project only (the Territory part - municipalities and
health facilities - is done by a teammate in a separate repository, see PROCESS_LOG.md D-21).

Dataset (in ../raw):
  D1  gtfs_urbano.zip, gtfs_extraurbano.zip   Trentino Trasporti GTFS

Output: ../profiling/profiling_output.txt (and printed).
Run with the project venv:
  .venv/Scripts/python "Phase 1 - Purpose Definition/Information Gathering/scripts/profile_datasets.py"
"""
import zipfile
from pathlib import Path

import pandas as pd

_HERE = Path(__file__).resolve().parent.parent
DEFAULT_BASE_DIR = _HERE.parent if _HERE.name == "scripts" else _HERE
RAW = DEFAULT_BASE_DIR / "raw/transportation"
OUT = DEFAULT_BASE_DIR / "profiling"
OUT.mkdir(exist_ok=True)
lines = []


def log(msg=""):
    print(msg)
    lines.append(str(msg))


# ---------- load both feeds, prefix every id with the feed (D-09 / D-11) ----------
feeds = {}
for prefix, fname in (("U", "gtfs_urbano.zip"), ("E", "gtfs_extraurbano.zip")):
    z = zipfile.ZipFile(RAW / fname)
    feeds[prefix] = {n[:-4]: pd.read_csv(z.open(n), dtype=str) for n in z.namelist() if n.endswith(".txt")}


def cat(name, id_cols):
    out = []
    for p, f in feeds.items():
        d = f[name].copy()
        d["feed"] = p
        for c in id_cols:
            d[c] = p + "_" + d[c]
        out.append(d)
    return pd.concat(out, ignore_index=True)


stops = cat("stops", ["stop_id"])
routes = cat("routes", ["route_id"])
trips = cat("trips", ["trip_id", "route_id", "service_id"])
st = cat("stop_times", ["trip_id", "stop_id"])
cal = cat("calendar", ["service_id"])
st["stop_sequence"] = st.stop_sequence.astype(int)
x = (st.merge(trips[["trip_id", "route_id", "service_id", "trip_headsign"]], on="trip_id")
       .merge(routes[["route_id", "route_short_name", "route_long_name", "route_type"]], on="route_id")
       .merge(cal, on="service_id")
       .merge(stops[["stop_id", "stop_name", "wheelchair_boarding"]], on="stop_id"))
WEEKDAY, SUNDAY = x.monday == "1", x.sunday == "1"

log(f"stops {len(stops)} (urbano {sum(stops.feed == 'U')}, extraurbano {sum(stops.feed == 'E')}), "
    f"routes {len(routes)}, trips {len(trips)}, stop times {len(st)}, service calendars {len(cal)}")
log(f"stop_id values in both feeds: {len(set(feeds['U']['stops'].stop_id) & set(feeds['E']['stops'].stop_id))}; "
    f"route_id values in both feeds: {len(set(feeds['U']['routes'].route_id) & set(feeds['E']['routes'].route_id))}")
log(f"stops never visited by a trip: {len(set(stops.stop_id) - set(st.stop_id))}")
log(f"timetable validity: {cal.start_date.min()} -> {cal.end_date.max()}")
log()

# ---------- CQ checks ----------
log(f"CQ1 route_type: {routes.route_type.value_counts().to_dict()}  (3 bus, 2 rail, 5 cable car)")

S_TRENTO = "Trento. Autostaz. Dante"
S_CLES_RAIL, S_TRENTO_RAIL = "Cles Ferrovia", "Trento Ftm"
for name in (S_TRENTO, S_CLES_RAIL, S_TRENTO_RAIL):
    log(f"   stop '{name}' found: {name in set(stops.stop_name)}")

# Routes are always counted by route_id: different lines can have the same short name (e.g. line 1 in Trento and in Rovereto).
at = x[x.stop_name == S_TRENTO]
log(f"CQ2 routes serving '{S_TRENTO}': {at.route_id.nunique()} e.g. {sorted(at.route_short_name.unique())[:8]}")

acc = stops[stops.wheelchair_boarding == "1"]
r_acc = x[x.wheelchair_boarding == "1"].route_id.nunique()
log(f"CQ3 wheelchair-accessible stops: {len(acc)} (urbano only; values 1/2/empty: "
    f"{stops.wheelchair_boarding.value_counts(dropna=False).to_dict()}); routes with >=1 accessible stop: {r_acc}")

rail = x[x.route_type == "2"]
longest = rail.groupby("trip_id").stop_sequence.count().idxmax()
seq = rail[rail.trip_id == longest].sort_values("stop_sequence").stop_name.tolist()
log(f"CQ4 ordered stops of the rail route (longest trip): {len(seq)} stops, {seq[0]} ... {seq[-1]}")

log(f"CQ5 stops served by train: {rail.stop_id.nunique()}")

a = x[x.stop_name == S_CLES_RAIL][["trip_id", "stop_sequence", "departure_time", "route_short_name"]]
b = x[x.stop_name == S_TRENTO_RAIL][["trip_id", "stop_sequence", "arrival_time"]]
ab = a.merge(b, on="trip_id", suffixes=("_a", "_b"))
ab = ab[ab.stop_sequence_a < ab.stop_sequence_b]
log(f"CQ6 routes going directly from '{S_CLES_RAIL}' to '{S_TRENTO_RAIL}': {sorted(ab.route_short_name.unique())} "
    f"({ab.trip_id.nunique()} trips)")

wk = x[(x.stop_name == S_TRENTO) & WEEKDAY].departure_time.dropna()
log(f"CQ7 weekday first / last departure at '{S_TRENTO}': {wk.min()} / {wk.max()}")


def minutes(t):
    h, m, s = map(int, t.split(":"))
    return h * 60 + m + s / 60


dur = [minutes(arr) - minutes(dep) for dep, arr in zip(ab.departure_time, ab.arrival_time)]
log(f"CQ8 travel time Cles -> Trento by train: min {min(dur):.0f} min, max {max(dur):.0f} min")

sun = x[SUNDAY]
log(f"CQ9 Sunday trips: {sun.trip_id.nunique()}; routes with Sunday service: {sun.route_id.nunique()}; "
    f"routes at '{S_TRENTO}' on Sundays: {sun[sun.stop_name == S_TRENTO].route_id.nunique()}")

nxt = sun[(sun.stop_name == S_TRENTO) & (sun.departure_time >= "10:00:00")]
log(f"CQ10 Sunday departures from '{S_TRENTO}' after 10:00: {len(nxt)}, first {nxt.departure_time.min()}")

log(f"CQ11 validity periods: {sorted(set(zip(cal.start_date, cal.end_date)))[:5]} ... ({cal[['start_date', 'end_date']].drop_duplicates().shape[0]} distinct)")

per_route = x[WEEKDAY].groupby(["route_id", "route_short_name"]).trip_id.nunique().sort_values(ascending=False)
log(f"CQ12 weekday (Monday-pattern) trips per route: max {per_route.index[0][1]} ({per_route.index[0][0]}) = {per_route.iloc[0]}, "
    f"median {per_route.median():.0f}, routes {len(per_route)}")

n_routes = x.groupby("stop_id").route_id.nunique()
log(f"CQ13 stops served by only one route: {(n_routes == 1).sum()} of {len(n_routes)}")

no_sun = set(stops.stop_id) - set(sun.stop_id)
log(f"CQ14 stops with no Sunday service: {len(no_sun)}")
log(f"   (calendar_dates exceptions not considered, D-15: "
    f"{sum(len(f['calendar_dates']) for f in feeds.values())} rows)")

(OUT / "profiling_transportation.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
