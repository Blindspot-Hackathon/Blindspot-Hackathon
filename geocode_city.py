"""Place report overflows the address geocoder missed, using the city map record with the same ID and date."""
import pandas as pd

reports = pd.read_csv("data/overflows.csv", dtype=str)
locations = pd.read_csv("data/locations.csv", dtype=str, keep_default_na=False)
city = pd.read_csv("data/city/overflows.csv.gz", usecols=["EXC_ID", "START_DATE", "LATITUDE", "LONGITUDE"])
city = city.dropna()
city["key"] = city.EXC_ID.astype(int).astype(str) + "|" + pd.to_datetime(city.START_DATE).dt.strftime("%Y-%m-%d")
where = city.drop_duplicates("key").set_index("key")[["LATITUDE", "LONGITUDE"]]

found = {}
for r in reports.itertuples():
    k = f"{r.sso_id}|{r.date}"
    if k in where.index:
        found.setdefault(" ".join(str(r.address).upper().split()), where.loc[k])
filled = 0
for i, r in locations.iterrows():
    if r.match_status == "miss" and r.address in found:
        lat, lon = found[r.address].LATITUDE, found[r.address].LONGITUDE
        if 29.4 < lat < 30.2 and -95.9 < lon < -94.9:
            locations.loc[i, ["lat", "lon", "match_status"]] = [f"{lat:.6f}", f"{lon:.6f}", "match_city"]
            filled += 1
locations.to_csv("data/locations.csv", index=False, lineterminator="\r\n")
print(f"placed {filled} addresses from city records; {int((locations.match_status == 'miss').sum())} still unplaced")
