"""Download E. coli results (Water Quality Portal: TCEQ and USGS) and Houston council district outlines."""
import io, json
from pathlib import Path
import pandas as pd
import requests

OUT = Path("data/water")
OUT.mkdir(parents=True, exist_ok=True)
Q = {"countycode": "US:48:201", "characteristicName": "Escherichia coli",
     "startDateLo": "01-01-2021", "mimeType": "csv", "zip": "no"}


def get(url, params):
    r = requests.get(url, params=params, timeout=180)
    r.raise_for_status()
    return r


res = pd.read_csv(io.StringIO(get("https://www.waterqualitydata.us/data/Result/search", Q).text), low_memory=False)
sta = pd.read_csv(io.StringIO(get("https://www.waterqualitydata.us/data/Station/search", Q).text), low_memory=False)
res = res[["MonitoringLocationIdentifier", "ActivityStartDate", "ResultMeasureValue",
           "ResultMeasure/MeasureUnitCode", "OrganizationIdentifier"]]
res.columns = ["station", "date", "value", "unit", "organization"]
res["value"] = pd.to_numeric(res["value"], errors="coerce")
res = res[res["unit"] != "hours"]  # holding times, not counts
# TCEQ leaves the unit blank on E. coli counts; its values are bacteria per 100 mL, the same scale as USGS's MPN/100 ml.
# Anything else (a new unit the portal starts sending) would make the numbers mean something different, so stop instead of mixing it in.
known = {"MPN/100 ml", "MPN/100 mL", "cfu/100 mL", "cfu/100 ml"}
odd = set(res["unit"].dropna().unique()) - known
if odd:
    raise SystemExit(f"E. coli results arrived in units this page does not handle: {sorted(odd)}")
res["unit"] = res["unit"].fillna("per 100 mL (unit blank in source)")
res.dropna(subset=["value"]).sort_values(["station", "date"]).to_csv(OUT / "ecoli_results.csv", index=False)
sta = sta[["MonitoringLocationIdentifier", "MonitoringLocationName", "LatitudeMeasure", "LongitudeMeasure"]]
sta.columns = ["station", "name", "lat", "lon"]
sta.to_csv(OUT / "ecoli_stations.csv", index=False)

# The city's own layer. An older public copy disagreed with the city's records for about 3.5% of overflows.
g = get("https://geohwp.houstontx.gov/arcgis/rest/services/02_BaseData_Boundaries/COH/MapServer/6/query",
        {"where": "1=1", "outFields": "COUNCIL", "outSR": 4326, "geometryPrecision": 5,
         "maxAllowableOffset": 0.0001, "f": "geojson"}).json()
for feature in g["features"]:
    feature["properties"] = {"DISTRICT": feature["properties"]["COUNCIL"]}
(OUT / "council_districts.geojson").write_text(json.dumps(g, separators=(",", ":")))
print(len(res), "results,", len(sta), "stations,", len(g["features"]), "districts")
