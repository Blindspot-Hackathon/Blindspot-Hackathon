"""Count overflows inside the city's consent decree capacity areas.

Downloads the area outlines (if data/cd_areas.geojson is missing) and writes data/areas.csv.
Status text is copied by hand from pages 24 and 25 of the FY2026 annual report.
"""
import csv, json, os
from datetime import date
import requests

URL = ("https://geohwp.houstontx.gov/arcgis/rest/services/Consent_Decree/ConsentDecree_Areas/MapServer/0/query"
       "?where=1%3D1&outFields=CDAREANAME&outSR=4326&f=geojson")
DESIGN, NOT = "Project in design, no approved deadline", "Not a capacity constraint"
STATUS = {"1": DESIGN, "2": DESIGN, "3": DESIGN, "4": NOT, "5": DESIGN, "7": NOT, "8": DESIGN, "10": NOT,
          "11": "Pipe work, expected complete by March 2031", "12": DESIGN}
SINCE = date(2025, 11, 1)

def inside(x, y, ring):
    hit = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit

def contains(geometry, x, y):
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    return any(inside(x, y, p[0]) and not any(inside(x, y, h) for h in p[1:]) for p in polygons)

def norm(a):
    """Same spelling rule geocode.py used to write locations.csv, so raw report addresses find their point."""
    return " ".join(a.upper().split())

def main():
    path = "data/cd_areas.geojson"
    if not os.path.exists(path):
        r = requests.get(URL, timeout=60)
        r.raise_for_status()
        open(path, "w", encoding="utf-8").write(r.text)
    areas = {}
    for f in json.load(open(path, encoding="utf-8"))["features"]:
        areas.setdefault(f["properties"]["CDAREANAME"].split()[1], []).append(f["geometry"])
    where = {r["address"]: (float(r["lon"]), float(r["lat"]))
             for r in csv.DictReader(open("data/locations.csv", encoding="utf-8")) if r["lat"]}
    rows = list(csv.DictReader(open("data/overflows.csv", encoding="utf-8-sig")))
    out = []
    for number, shapes in sorted(areas.items(), key=lambda a: int(a[0])):
        mine = [r for r in rows if norm(r["address"]) in where and any(contains(g, *where[norm(r["address"])]) for g in shapes)]
        recent = [r for r in mine if date.fromisoformat(r["date"]) >= SINCE]
        wet = lambda rs: sum("wet weather" in r["cause"].lower() for r in rs)
        out.append({"area": number, "status_fy2026": STATUS[number], "overflows": len(mine),
                    "wet_weather": wet(mine), "overflows_last_12_months": len(recent), "wet_weather_last_12_months": wet(recent)})
    with open("data/areas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(r)

if __name__ == "__main__":
    main()
