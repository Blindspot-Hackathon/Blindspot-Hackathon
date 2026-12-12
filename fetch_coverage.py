"""Who runs the sewer outside city service, and which county commissioner covers a spot.

Writes docs/coverage.json so the action page can name a provider anywhere in the Houston area.
"""
import json
from pathlib import Path

import requests

COH = "https://geohwp.houstontx.gov/arcgis/rest/services/02_BaseData_Boundaries/Water_Districts/MapServer"
PRECINCTS = ("https://services5.arcgis.com/GtNPpPrhcOMhYgh4/ArcGIS/rest/services/"
             "Community_Demographics_Dashboard___Precincts/FeatureServer/0/query")
BOX = {"geometry": "-95.95,29.45,-94.90,30.20", "geometryType": "esriGeometryEnvelope", "inSR": 4326,
       "spatialRel": "esriSpatialRelIntersects"}
COMMISSIONERS = {
    "1": ["Rodney Ellis", "https://www.hcp1.net/"],
    "2": ["Adrian Garcia", "https://www.hcp2.com/"],
    "3": ["Tom Ramsey", "https://www.pct3.com/"],
    "4": ["Lesley Briones", "https://cp4.harriscountytx.gov/"],
}


def layer(url, fields):
    features, offset = [], 0
    while True:
        params = {"where": "1=1", "outFields": fields, "outSR": 4326, "geometryPrecision": 4,
                  "maxAllowableOffset": 0.0004, "resultOffset": offset, "resultRecordCount": 500, "f": "geojson", **BOX}
        page = requests.get(url, params=params, timeout=120).json()
        if "features" not in page:
            raise SystemExit(f"{url}: {page}")
        features += page["features"]
        offset += len(page["features"])
        if not page["features"] or not page.get("properties", {}).get("exceededTransferLimit", page.get("exceededTransferLimit")):
            return [f for f in features if f.get("geometry")]


def slim(features, props):
    return {"type": "FeatureCollection",
            "features": [{"type": "Feature", "geometry": f["geometry"], "properties": props(f["properties"])} for f in features]}


def title(name):
    keep = {"MUD", "PUD", "WCID", "FWSD", "LLC", "MMD", "HOA", "II", "III", "IV", "MWD", "ISD", "WSC", "SUD"}
    return " ".join(w if w.upper() in keep else w.capitalize() for w in name.split()) if name.isupper() else name


sewer = layer(f"{COH}/3/query", "NAME")
# Only districts that typically run sewers; management, drainage and river authorities are left out.
districts = [f for f in layer(f"{COH}/1/query", "NAME,TYPE") if f["properties"]["TYPE"] in ("MUD", "WCID", "FWSD", "SUD")]
served = requests.get(f"{COH}/0/query", params={"where": "STATUS='ACTIVE'", "outFields": "NAME,OPERATOR,OP_PHONE",
                                                "returnGeometry": "false", "f": "json"}, timeout=60).json()["features"]
precincts = layer(PRECINCTS, "PCT_NO")
if len(precincts) < 4 or not sewer or not districts:
    raise SystemExit("A layer came back incomplete.")

operators = {}
for f in served:
    a = f["attributes"]
    if (a["OPERATOR"] or "").strip() and (a["OP_PHONE"] or "").strip():
        operators[a["NAME"].strip().upper()] = [a["OPERATOR"].strip(), a["OP_PHONE"].strip()]
out = {
    "sewer": slim(sewer, lambda p: {"name": title(p["NAME"].strip())}),
    "districts": slim(districts, lambda p: {"name": title(p["NAME"].strip()), "type": p["TYPE"]}),
    "precincts": slim(precincts, lambda p: {"precinct": str(p["PCT_NO"])}),
    "commissioners": COMMISSIONERS,
    "operators": operators,
}
Path("docs/coverage.json").write_text(json.dumps(out, separators=(",", ":")))
print(f"{len(sewer)} sewer provider areas, {len(districts)} water districts, {len(operators)} operators with phones, "
      f"{len(precincts)} precinct shapes")
