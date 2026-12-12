"""Build docs/check.html: pick a spot, see the overflow record around it, and write to your council member."""
import json
import re
from pathlib import Path

import pandas as pd

from sitenav import nav

START, END = "2021-05-01", "2026-05-01"


def flow(s):
    """0 stayed on site, 1 entered a storm sewer, 2 reached or was near water, 3 not recorded."""
    t = str(s).lower().replace("’", "'")
    if "storm" in t:
        return 0 if ("contained on sit" in t or "cont'd on site" in t) and "not cont" not in t else 1
    if "within 5" in t or t.strip() == "drainage ditch" or ("bayou" in t and "not" not in t):
        return 2
    return 0 if "cont" in t else 3


o = pd.read_csv("data/city/overflows.csv.gz", low_memory=False)
o["d"] = pd.to_datetime(o.START_DATE, errors="coerce")
o = o[(o.d >= START) & (o.d < END)].dropna(subset=["LATITUDE", "LONGITUDE"])
causes = []


def cause_id(c):
    c = re.sub(r"^.*? - ", "", str(c).strip()) if str(c) != "nan" else "Not recorded"
    if c not in causes:
        causes.append(c)
    return causes.index(c)


points = [[round(r.LATITUDE, 4), round(r.LONGITUDE, 4), r.d.strftime("%Y-%m"),
           int(r.SYSTEM == "Public System"), flow(r.FLOW_LOC), cause_id(r.CAUSE)] for r in o.itertuples()]

res = pd.read_csv("data/water/ecoli_results.csv").sort_values("date")
sta = pd.read_csv("data/water/ecoli_stations.csv").set_index("station")
water = []
for sid, g in res.groupby("station"):
    s = sta.loc[sid]
    recent = g[g.date >= "2024-01-01"]
    if len(recent) < 5:
        continue
    water.append([round(s.lat, 4), round(s["lon"], 4), s["name"], g.date.iloc[-1], float(g.value.iloc[-1]),
                  len(recent), int((recent.value > 399).sum())])

city = json.load(open("data/city/city_limits.geojson"))
city["features"] = [f for f in city["features"] if f["properties"].get("SERVICE_TY") != "LIMITED"]
for f in city["features"]:
    f["properties"] = {}
areas = json.load(open("data/cd_areas.geojson"))
status = pd.read_csv("data/areas.csv", dtype={"area": str}).set_index("area").status_fy2026.to_dict()
for f in areas["features"]:
    name = f["properties"]["CDAREANAME"]
    f["properties"] = {"name": name, "status": status.get(name.split()[-1], "")}
districts = json.load(open("data/water/council_districts.geojson"))

data = {"points": points, "causes": causes, "water": water, "city": city, "areas": areas, "districts": districts}
Path("docs/check_data.json").write_text(json.dumps(data, separators=(",", ":")))
Path("docs/check.html").write_text(Path("check_template.html").read_text().replace("@SITENAV@", nav("check.html")))
print(len(points), "overflows,", len(water), "bacteria stations")
