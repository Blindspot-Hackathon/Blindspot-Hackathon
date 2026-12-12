"""Daily rainfall (inches) at Houston Intercontinental and Hobby from NOAA NCEI."""
from datetime import date
import requests

URL = "https://www.ncei.noaa.gov/access/services/data/v1"

r = requests.get(URL, timeout=300, params={
    "dataset": "daily-summaries", "stations": "USW00012960,USW00012918",
    "startDate": "2021-03-01", "endDate": date.today().isoformat(),
    "dataTypes": "PRCP", "units": "standard", "format": "csv"})
r.raise_for_status()
open("data/rainfall.csv", "w", encoding="utf-8").write(r.text)
print(len(r.text.splitlines()) - 1, "station-days saved")
