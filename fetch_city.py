"""Download the city's overflow, stoppage and odor records and the citywide boundaries.

Source: Houston Public Works public map server (geohwp.houstontx.gov). Writes gzipped CSVs
to data/city/. Free-text notes, comments and parcel IDs are deliberately not requested.
"""
import csv, gzip, io, json, os, sys, time
from datetime import datetime, timedelta, timezone
import requests

BASE = "https://geohwp.houstontx.gov/arcgis/rest/services"
OPS = BASE + "/04_BaseData_Operations/SSO_Stoppages_Odor/MapServer"
PLACE = ["ADDRESS", "LONGITUDE", "LATITUDE", "SERVICE_AR", "LS_NAME", "WATERSHED", "FLOODPLAIN",
         "COUNCIL", "SUPERNEIGH", "TRACTGEOID", "START_DATE"]
LAYERS = {
    "overflows": (5, PLACE + ["EXC_ID", "ZIP_CODE", "MH_NUMBER", "SYSTEM", "STRUCTTYPE", "FLOW_LOC", "POT_IMPACT",
                              "CAUSE", "CAUSECLASS", "WETWEATHER", "NOT_OBS", "GPM", "TOT_VOL_L", "DURATION",
                              "ASSET_TYPE", "PIPE_DIAM"]),
    "stoppages": (1, PLACE + ["INSPECT_ID", "TYPE_OF_IN", "ASSET_TYPE", "STATUS"]),
    "odor": (8, PLACE + ["REQUEST_ID", "ZIP_CODE"]),
}
BOUNDARIES = {
    "service_areas": "02_BaseData_Boundaries/Sewer_Network/MapServer/0",
    "city_limits": "02_BaseData_Boundaries/COH/MapServer/7",
    "super_neighborhoods": "02_BaseData_Boundaries/COH/MapServer/1",
}

TABLES = {
    "tracts": "03_BaseData_External/Census/MapServer/2",
    "blockgroup_ej": "03_BaseData_External/Census/MapServer/11",
}

PIPES = "01_BaseData_Infrastructure/Sewer_Network/MapServer/11"
PIPE_FIELDS = ["UFID", "INSTALLED", "MATERIAL", "PIPE_DIAM", "REHAB_MAT", "REHABBED", "LIFECYSTAT",
               "Shape.STLength()", "TRACTGEOID", "LS_NAME", "LONGITUDE", "LATITUDE"]

def fetch_pipes():
    rows, last = [], -1
    expected = get(f"{BASE}/{PIPES}/query", where="1=1", returnCountOnly="true")["count"]
    while True:
        got = get(f"{BASE}/{PIPES}/query", where=f"OBJECTID>{last}", outFields=",".join(["OBJECTID"] + PIPE_FIELDS),
                  orderByFields="OBJECTID", returnGeometry="false", resultRecordCount=2000)["features"]
        if not got:
            break
        for f in got:
            a = f["attributes"]
            v = a.get("INSTALLED")
            if isinstance(v, (int, float)) and abs(v) > 1e10:
                a["INSTALLED"] = (datetime(1970, 1, 1) + timedelta(milliseconds=v)).date().isoformat()
            rows.append(a)
        last = rows[-1]["OBJECTID"]
    if len(rows) != expected:
        sys.exit(f"pipes: got {len(rows)}, server reports {expected}")
    save("pipes", PIPE_FIELDS, rows)
    print("pipes", len(rows))

def get(url, **params):
    for attempt in range(4):
        try:
            r = requests.get(url, params={**params, "f": params.get("f", "json")}, timeout=120)
            r.raise_for_status()
            data = r.json()
            if "error" in data:
                raise RuntimeError(data["error"])
            return data
        except (requests.RequestException, ValueError, RuntimeError):
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))

def protect(name, a):
    """Private-property, stoppage and odor records can point at one household, so drop the
    address and manhole and round the location to about 100 metres."""
    if name != "overflows" or a.get("SYSTEM") != "Public System":
        for k in ("ADDRESS", "MH_NUMBER"):
            if k in a:
                a[k] = ""
        for k in ("LONGITUDE", "LATITUDE"):
            if a.get(k) not in (None, ""):
                a[k] = round(float(a[k]), 3)
    return a

def save(name, fields, rows):
    with open(f"data/city/{name}.csv.gz", "wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as g:
        text = io.TextIOWrapper(g, encoding="utf-8", newline="")
        w = csv.DictWriter(text, ["OBJECTID"] + fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
        text.flush()

def fetch(name, layer, fields):
    url = f"{OPS}/{layer}/query"
    expected = get(url, where="1=1", returnCountOnly="true")["count"]
    rows, last = [], -1
    while True:
        got = get(url, where=f"OBJECTID>{last}", outFields=",".join(["OBJECTID"] + fields),
                  orderByFields="OBJECTID", returnGeometry="false", resultRecordCount=2000)["features"]
        if not got:
            break
        for f in got:
            a = f["attributes"]
            if a.get("START_DATE") is not None:
                a["START_DATE"] = datetime.fromtimestamp(a["START_DATE"] / 1000, timezone.utc).date().isoformat()
            rows.append(protect(name, a))
        last = got[-1]["attributes"]["OBJECTID"]
    if len(rows) != expected:
        sys.exit(f"{name}: got {len(rows)}, server reports {expected}")
    save(name, fields, rows)
    print(name, len(rows), "records")

def main():
    os.makedirs("data/city", exist_ok=True)
    fetch_pipes()
    for name, (layer, fields) in LAYERS.items():
        fetch(name, layer, fields)
    for name, path in BOUNDARIES.items():
        data = get(f"{BASE}/{path}/query", where="1=1", outFields="*", outSR=4326, geometryPrecision=5,
                   maxAllowableOffset=0.0001, f="geojson")
        json.dump(data, open(f"data/city/{name}.geojson", "w"), separators=(",", ":"))
        print(name, len(data["features"]), "shapes")
    for name, path in TABLES.items():
        rows, last = [], -1
        while True:
            got = get(f"{BASE}/{path}/query", where=f"OBJECTID>{last}", outFields="*", orderByFields="OBJECTID",
                      returnGeometry="false", resultRecordCount=2000)["features"]
            if not got:
                break
            rows += [f["attributes"] for f in got]
            last = rows[-1]["OBJECTID"]
        keep = [k for k in rows[0] if k != "OBJECTID" and not k.startswith("Shape")]
        save(name, keep, rows)
        print(name, len(rows), "rows")

if __name__ == "__main__":
    main()
