"""Geocode overflow addresses with the US Census batch geocoder. Writes data/locations.csv."""
import csv, io
import requests

URL = "https://geocoding.geo.census.gov/geocoder/locations/addressbatch"

def key(a):
    return " ".join(a.upper().split())

def main():
    rows = list(csv.DictReader(open("data/overflows.csv", encoding="utf-8")))
    addresses = sorted({key(r["address"]) for r in rows if r["address"]})
    found = {}
    for start in range(0, len(addresses), 1000):
        buf = io.StringIO()
        w = csv.writer(buf)
        for i, a in enumerate(addresses[start:start + 1000], start):
            w.writerow([i, a, "Houston", "TX", ""])
        r = requests.post(URL, data={"benchmark": "Public_AR_Current"},
                          files={"addressFile": ("a.csv", buf.getvalue(), "text/csv")}, timeout=600)
        r.raise_for_status()
        for row in csv.reader(io.StringIO(r.text)):
            if len(row) > 5 and row[2] == "Match":
                lon, lat = row[5].split(",")
                found[addresses[int(row[0])]] = (lat, lon)
    with open("data/locations.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["address", "lat", "lon", "match_status"])
        for a in addresses:
            lat, lon = found.get(a, ("", ""))
            w.writerow([a, lat, lon, "match" if a in found else "miss"])
    print(f"matched {len(found)} of {len(addresses)} addresses ({len(found) / max(len(addresses), 1):.0%})")

if __name__ == "__main__":
    main()
