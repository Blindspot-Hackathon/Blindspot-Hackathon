"""Collect what the action tools need into docs/act_data.json."""
import csv
import json
from pathlib import Path

import pandas as pd

CIVIC = Path("data/civic")


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def surname(name):
    parts = [p for p in name.replace(".", "").split() if p not in ("Jr", "Sr", "II", "III")]
    return parts[-1].lower()


def outline(geometry):
    polys = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    out = []
    for poly in polys:
        rings = []
        for ring in poly:
            thin = []
            for x, y in ring:
                p = [round(x, 4), round(y, 4)]
                if not thin or p != thin[-1]:
                    thin.append(p)
            rings.append(thin)
        out.append(rings)
    return {"type": "MultiPolygon", "coordinates": out}


def station_promises():
    """The same station-to-project match the front page uses."""
    ledger = {r["project_id"]: r for r in rows("data/ledger.csv")}
    annual = {r["source_file"]: r["url"] for r in rows("data/annual_sources.csv")}
    found = {}
    for r in rows("station_map.csv"):
        p = ledger.get(r["project_id"])
        if not r["name_on_map"] or not p:
            continue
        url = annual.get(p["latest_source_file"])
        item = {"id": p["project_id"], "status": p["status"], "listed": p["latest_listed_date"],
                "late": int(p["months_after_deadline"] or 0), "page": int(p["latest_page"]),
                "url": f"{url}#page={p['latest_page']}" if url else ""}
        if item not in found.setdefault(r["name_on_map"], []):
            found[r["name_on_map"]].append(item)
    features = [{"type": "Feature", "geometry": outline(f["geometry"]),
                 "properties": {"name": f["properties"]["LS_name"], "projects": found[f["properties"]["LS_name"]]}}
                for f in json.load(open("data/boundaries.geojson"))["features"]
                if f.get("geometry") and f["properties"].get("LS_name") in found]
    return {"type": "FeatureCollection", "features": features}


base = json.load(open("docs/check_data.json"))
city_end = pd.to_datetime(pd.read_csv("data/city/overflows.csv.gz", usecols=["START_DATE"]).START_DATE,
                          errors="coerce").max().strftime("%Y-%m-%d")

reports = pd.read_csv("data/overflows.csv").merge(pd.read_csv("data/locations.csv"), on="address", how="left")
reports["d"] = pd.to_datetime(reports.date, errors="coerce")
newer = reports[reports.d > city_end]
recent = [[round(r.lat, 4), round(r.lon, 4), r.d.strftime("%Y-%m-%d"), str(r.cause), str(r.address)]
          for r in newer.dropna(subset=["lat", "lon"]).sort_values("d").itertuples()]

sitting = {(r["chamber"], r["district"]): r for r in rows(CIVIC / "sitting_members.csv")}
members = {}
for r in rows(CIVIC / "members_elect.csv"):
    now = sitting.get((r["chamber"], r["district"]))
    same = now is not None and surname(now["name"]) == surname(r["name"])
    members.setdefault(r["chamber"], {})[r["district"]] = {
        "name": r["name"], "email": now["email"] if same else "",
        "sitting": "" if same or now is None else now["name"],
        "sittingEmail": "" if same or now is None else now["email"]}

data = {
    "cityEnd": city_end,
    "reportsEnd": reports.d.max().strftime("%Y-%m-%d"),
    "recent": recent,
    "stations": station_promises(),
    "recentUnplaced": int(len(newer) - len(recent)),
    "council": rows(CIVIC / "council.csv"),
    "members": members,
    "house": json.load(open(CIVIC / "house_districts.geojson")),
    "senate": json.load(open(CIVIC / "senate_districts.geojson")),
    "schools": [[r["name"], float(r["lat"]), float(r["lon"])] for r in rows(CIVIC / "schools.csv")],
    "help": json.load(open(CIVIC / "help.json")),
}
Path("docs/act_data.json").write_text(json.dumps(data, separators=(",", ":")))
print(f"city records to {city_end}; {len(recent)} newer report overflows placed, "
      f"{data['recentUnplaced']} not placed; reports to {data['reportsEnd']}")
