"""Sewer capital projects the city's public map still lists as in design or construction.

Source: City of Houston GeoHWP, 04_BaseData_Operations/CIP, layer "CIP Wastewater".
Dates are the city's and may move. Smaller repairs are not on this map.
Writes data/city/sewer_projects.json.
"""
import json
from datetime import datetime, timedelta, timezone

import requests

URL = "https://geohwp.houstontx.gov/arcgis/rest/services/04_BaseData_Operations/CIP/MapServer/1/query"
STAGES = {"E": "design", "C": "construction"}
SINCE = "2026-01-01"


def year(ms):
    return (datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=ms)).year if ms else None


def main():
    r = requests.get(URL, params={
        "where": f"PROJ_STAGE IN ('E','C') AND CON_END_YR >= date '{SINCE}'",
        "outFields": "PROJ_SCOPE,PROJ_STAGE,CON_END_YR,CIP_NUM", "outSR": 4326,
        "geometryPrecision": 4, "maxAllowableOffset": 0.0001, "f": "geojson"}, timeout=90)
    r.raise_for_status()
    features = r.json()["features"]
    projects = []
    for f in features:
        g, p = f.get("geometry"), f["properties"]
        if not g:
            continue
        lines = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        projects.append({
            "id": p["CIP_NUM"], "name": " ".join(str(p["PROJ_SCOPE"]).split()),
            "stage": STAGES[p["PROJ_STAGE"]], "end": year(p["CON_END_YR"]),
            "lines": [[[round(y, 4), round(x, 4)] for x, y, *_ in line] for line in lines]})
    if len(projects) < 50:
        raise SystemExit(f"Only {len(projects)} projects returned; keeping the old file.")
    projects.sort(key=lambda p: (p["id"] or "", p["name"]))
    with open("data/city/sewer_projects.json", "w", encoding="utf-8") as out:
        json.dump(projects, out, separators=(",", ":"))
    print(len(projects), "projects in design or construction")


if __name__ == "__main__":
    main()
