"""Join overflows to lift station polygons, tag wet days, and compare before and after each project.

Inputs: data/overflows.csv, data/locations.csv, data/rainfall.csv,
data/boundaries.geojson (WGS84, property LS_NAME) and projects.csv.
Results describe what happened around a reported date. They do not show cause.
"""
import csv, json, sys
from collections import defaultdict
from datetime import date, timedelta

WET_INCHES = 0.5   # total over the overflow day and the two days before

def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def key(a):
    return " ".join(a.upper().split())

def in_ring(x, y, ring):
    inside = False
    for (x1, y1, *_), (x2, y2, *_) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside

def contains(geom, x, y):
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return any(in_ring(x, y, p[0]) and not any(in_ring(x, y, h) for h in p[1:]) for p in polys)

def wet_days(path):
    daily = defaultdict(list)
    for r in read(path):
        if r["PRCP"].strip():
            daily[date.fromisoformat(r["DATE"])].append(float(r["PRCP"]))
    mean = {d: sum(v) / len(v) for d, v in daily.items()}
    return {d: sum(mean[d - timedelta(k)] for k in range(3)) >= WET_INCHES
            for d in mean if all(d - timedelta(k) in mean for k in range(3))}

def months(a, b):
    return (b - a).days / 30.44

def main():
    wet = wet_days("data/rainfall.csv")
    loc = {r["address"]: (float(r["lon"]), float(r["lat"])) for r in read("data/locations.csv") if r["lat"]}
    areas = [(f["properties"].get("LS_NAME") or f["properties"].get("LS_name"), f["geometry"])
             for f in json.load(open("data/boundaries.geojson"))["features"] if f.get("geometry")]
    seen, events = set(), []
    for r in read("data/overflows.csv"):
        k = (r["sso_id"], r["date"], r["address"])
        if k in seen:
            continue
        seen.add(k)
        pt = loc.get(key(r["address"]))
        area = next((n for n, g in areas if pt and contains(g, *pt)), "")
        events.append({**r, "day": date.fromisoformat(r["date"]), "area": area,
                       "lat": pt[1] if pt else "", "lon": pt[0] if pt else ""})
    with open("data/joined.csv", "w", newline="", encoding="utf-8") as f:
        fields = ["sso_id", "date", "address", "lat", "lon", "area", "gallons", "zero_flag", "cause", "source_file", "page"]
        w = csv.DictWriter(f, fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(events)
    first, last = min(e["day"] for e in events), min(max(e["day"] for e in events), max(wet))
    names = {n for n, _ in areas}
    out = []
    for p in read("projects.csv"):
        done = date.fromisoformat(p["completion_date"])
        group = {n for n in p["ls_names"].split(";") if n}
        missing = group - names
        if not group or missing:
            print(f"skip {p['project_id']}: no polygon for {sorted(missing) or p['not_found_on_map']}", file=sys.stderr)
            continue
        span = min((done - first).days, (last - done).days, 730)   # equal windows on both sides
        if span < 365:
            print(f"skip {p['project_id']}: under 12 months on one side", file=sys.stderr)
            continue
        for period, a, b in (("before", done - timedelta(span), done), ("after", done + timedelta(1), done + timedelta(span + 1))):
            days = [a + timedelta(i) for i in range((b - a).days)]
            for kind, flag in (("wet", True), ("dry", False)):
                n_days = sum(1 for d in days if wet.get(d) is flag)
                here = sum(1 for e in events if e["area"] in group and a <= e["day"] < b and wet.get(e["day"]) is flag)
                rest = sum(1 for e in events if e["area"] and e["area"] not in group and a <= e["day"] < b and wet.get(e["day"]) is flag)
                out.append([p["project_id"], "; ".join(sorted(group)), done, period, kind, round(months(a, b), 1), n_days,
                            here, rest, round(here / n_days, 4) if n_days else "", round(rest / n_days, 3) if n_days else ""])
    with open("data/before_after.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["project_id", "stations", "completion_date", "period", "day_type", "months", "days",
                    "overflows_in_area", "overflows_elsewhere", "area_per_day", "elsewhere_per_day"])
        w.writerows(out)
    matched = sum(1 for e in events if e["area"])
    print(f"{len(events)} overflows, {matched} inside a polygon, {len({r[0] for r in out})} projects compared")

if __name__ == "__main__":
    main()
