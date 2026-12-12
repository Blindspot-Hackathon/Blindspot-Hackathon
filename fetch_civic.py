"""Representatives, legislative district outlines and public schools for the action tools.

Council contacts come from the city's own page. Legislative outlines come from the Census Bureau, sitting
members and their published emails from Open States, and school points from the National Center for
Education Statistics. The members who take office on 12 January 2027 are kept by hand in
data/civic/members_elect.csv, with the source noted there.
"""
import csv
import io
import json
import re
from pathlib import Path

import requests

OUT = Path("data/civic")
OUT.mkdir(parents=True, exist_ok=True)
COUNCIL_URL = "https://www.houstontx.gov/council/"
TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Legislative/MapServer/{}/query"
SCHOOLS = ("https://services1.arcgis.com/Ua5sjt3LWTPigjyD/arcgis/rest/services/"
           "Public_School_Locations_Current/FeatureServer/0/query")
BOX = "-95.95,29.45,-94.90,30.20"


def get(url, **params):
    r = requests.get(url, params=params or None, timeout=180)
    r.raise_for_status()
    return r


def write(name, header, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def council():
    text = re.sub(r"<(script|style).*?</\1>", "", get(COUNCIL_URL).text, flags=re.S)
    lines = [s.strip() for s in re.sub(r"<[^>]+>", "\n", text).splitlines() if s.strip()]
    rows = []
    for i, line in enumerate(lines):
        m = re.fullmatch(r"(district[a-k]|atlarge[1-5])@houstontx\.gov", line)
        if m:
            key = m.group(1)
            seat = key[-1].upper() if key.startswith("district") else "At-Large " + key[-1]
            rows.append([seat, lines[i - 2].title(), lines[i - 1], line])
    if len(rows) != 16:
        raise SystemExit(f"expected 16 council members, found {len(rows)}; the city page may have changed")
    write("council.csv", ["seat", "name", "phone", "email"], rows)


def districts(layer, name):
    g = get(TIGER.format(layer), where="STATE='48'", geometry=BOX, geometryType="esriGeometryEnvelope",
            inSR=4326, spatialRel="esriSpatialRelIntersects", outFields="BASENAME", outSR=4326,
            maxAllowableOffset=0.0006, geometryPrecision=4, f="geojson").json()
    for f in g["features"]:
        f["properties"] = {"district": f["properties"]["BASENAME"]}
    (OUT / f"{name}_districts.geojson").write_text(json.dumps(g, separators=(",", ":")))


def legislators():
    chambers = {"lower": "house", "upper": "senate"}
    rows = [[chambers[r["current_chamber"]], r["current_district"], r["name"], r["email"]]
            for r in csv.DictReader(io.StringIO(get("https://data.openstates.org/people/current/tx.csv").text))
            if r["current_chamber"] in chambers]
    write("sitting_members.csv", ["chamber", "district", "name", "email"], rows)


def schools():
    g = get(SCHOOLS, where="1=1", geometry=BOX, geometryType="esriGeometryEnvelope", inSR=4326,
            outFields="NAME,LAT,LON", returnGeometry="false", f="json").json()
    if g.get("exceededTransferLimit"):
        raise SystemExit("school query was truncated")
    write("schools.csv", ["name", "lat", "lon"],
          [[a["NAME"].title(), round(a["LAT"], 5), round(a["LON"], 5)] for a in (f["attributes"] for f in g["features"])])


if __name__ == "__main__":
    council()
    districts(2, "house")
    districts(1, "senate")
    legislators()
    schools()
    print("council, districts, legislators and schools written to", OUT)
