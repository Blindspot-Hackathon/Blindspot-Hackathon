"""Download the city's Lift Station Boundaries layer to data/boundaries.geojson (WGS84)."""
import json, os
import requests

URL = ("https://geohwp.houstontx.gov/arcgis/rest/services/02_BaseData_Boundaries/"
       "Sewer_Network/MapServer/7/query")

features = []
while True:
    r = requests.get(URL, timeout=300, params={
        "where": "1=1", "outFields": "LS_name,Service_Ar,LS_FID_4", "outSR": 4326,
        "f": "geojson", "resultOffset": len(features)})
    r.raise_for_status()
    body = r.json()
    if "features" not in body:
        raise SystemExit(f"unexpected response: {str(body)[:300]}")
    features += body["features"]
    more = body.get("exceededTransferLimit") or body.get("properties", {}).get("exceededTransferLimit")
    if not body["features"] or not more:
        break
os.makedirs("data", exist_ok=True)
json.dump({"type": "FeatureCollection", "features": features}, open("data/boundaries.geojson", "w"))
print(len(features), "polygons saved")
