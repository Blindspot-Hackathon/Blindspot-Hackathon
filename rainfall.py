"""Daily rainfall (inches) at Houston Intercontinental and Hobby from NOAA NCEI."""
import csv, io, os
from datetime import date, timedelta
import requests

URL = "https://www.ncei.noaa.gov/access/services/data/v1"
STATIONS = ("USW00012960", "USW00012918")
START, END = date(2021, 3, 1), date(2026, 10, 31)   # fixed, so reruns give the same window

r = requests.get(URL, timeout=300, params={
    "dataset": "daily-summaries", "stations": ",".join(STATIONS),
    "startDate": START.isoformat(), "endDate": END.isoformat(),
    "dataTypes": "PRCP", "units": "standard", "format": "csv"})
r.raise_for_status()
rows = list(csv.DictReader(io.StringIO(r.text)))
have = {(x["STATION"], x["DATE"]) for x in rows if x["PRCP"].strip()}
days = [(START + timedelta(i)).isoformat() for i in range((END - START).days + 1)]
for s in STATIONS:
    gaps = [d for d in days if (s, d) not in have]
    print(f"{s}: {len(gaps)} missing days {gaps[:5]}")
empty = [d for d in days if not any((s, d) in have for s in STATIONS)]
if empty:   # keep the old file rather than save one with holes
    raise SystemExit(f"{len(empty)} days have no reading at either station, first {empty[:5]}")
os.makedirs("data", exist_ok=True)
with open("data/rainfall.csv", "w", encoding="utf-8", newline="") as f:
    f.write(r.text)
print(len(rows), "station-days saved")
