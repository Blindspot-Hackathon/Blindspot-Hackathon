"""Recompute engine results straight from the source CSVs, without using any of the engine's inputs."""
import json
import math

import pandas as pd

o = pd.read_csv("data/city/overflows.csv.gz", low_memory=False)
o["d"] = pd.to_datetime(o.START_DATE, errors="coerce")
o = o[(o.d >= "2021-05-01") & (o.d < "2026-05-01")].dropna(subset=["LATITUDE", "LONGITUDE"])
lat, lon = o.LATITUDE.round(4), o.LONGITUDE.round(4)
spots = [(29.716, -95.48), (29.7604, -95.3698), (29.8131, -95.3098), (29.6197, -95.2831)]
out = {"spots": [], "districts": {}}
for y, x in spots:
    east = (lon - x) * math.pi / 180 * ((y + lat) * math.pi / 360).map(math.cos)
    north = (lat - y) * math.pi / 180
    near = o[((east ** 2 + north ** 2) ** 0.5) * 3958.8 <= 0.25]
    out["spots"].append({"lat": y, "lon": x, "total": len(near), "publicSystem": int((near.SYSTEM == "Public System").sum())})
out["total"] = len(o)
# The city's own district column, as a second opinion on point-in-polygon assignment.
out["districts"] = o.COUNCIL.value_counts().to_dict()
print(json.dumps(out))
