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
res.dropna(subset=["value"]).sort_values(["station", "date"]).to_csv(OUT / "ecoli_results.csv", index=False)
sta = sta[["MonitoringLocationIdentifier", "MonitoringLocationName", "LatitudeMeasure", "LongitudeMeasure"]]
sta.columns = ["station", "name", "lat", "lon"]
sta.to_csv(OUT / "ecoli_stations.csv", index=False)

g = get("https://services.arcgis.com/su8ic9KbA7PYVxPS/ArcGIS/rest/services/City_Council_Districts/FeatureServer/0/query",
        {"where": "1=1", "outFields": "DISTRICT", "outSR": 4326, "geometryPrecision": 4,
         "maxAllowableOffset": 0.0005, "f": "geojson"}).json()
(OUT / "council_districts.geojson").write_text(json.dumps(g, separators=(",", ":")))
print(len(res), "results,", len(sta), "stations,", len(g["features"]), "districts")
