"""Retry addresses the Census geocoder missed, using cleaned spellings. Updates data/locations.csv."""
import csv, io, re
import requests
from geocode import URL

FIXES = [(r"\bFWY\b.*", "FWY"), (r"\s*(#|APT\b|UNIT\b|STE\b).*$", ""), (r"\s*\(.*?\)", ""),
         (r"^(\d+)\s*[-/]\s*\d+\b", r"\1"), (r"^(\d+)[A-Z]\b", r"\1"), (r"\bN FWY\b", "NORTH FWY"),
         (r"\bS FWY\b", "SOUTH FWY"), (r"\bSW FWY\b", "SOUTHWEST FWY"), (r"\bE FWY\b", "EAST FWY"),
         (r"\bST RD\b", "ST"), (r"\bMT\b", "MOUNT")]

def clean(a):
    for pat, new in FIXES:
        a = re.sub(pat, new, a)
    return " ".join(a.split())

def main():
    rows = list(csv.DictReader(open("data/locations.csv", encoding="utf-8")))
    misses = [r for r in rows if r["match_status"] == "miss"]
    # second try: same address without a city, so places just outside Houston can match
    for city, status in (("Houston", "match_cleaned"), ("", "match_no_city")):
        todo = [r for r in misses if r["match_status"] == "miss"]
        buf = io.StringIO()
        w = csv.writer(buf)
        for i, r in enumerate(todo):
            w.writerow([i, clean(r["address"]), city, "TX", ""])
        res = requests.post(URL, data={"benchmark": "Public_AR_Current"},
                            files={"addressFile": ("a.csv", buf.getvalue(), "text/csv")}, timeout=600)
        res.raise_for_status()
        for row in csv.reader(io.StringIO(res.text)):
            if len(row) > 5 and row[2] == "Match":
                lon, lat = map(float, row[5].split(","))
                if 29.4 < lat < 30.2 and -95.9 < lon < -94.9:   # reject matches outside the Houston area
                    todo[int(row[0])].update(lat=str(lat), lon=str(lon), match_status=status)
    with open("data/locations.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["address", "lat", "lon", "match_status"])
        w.writeheader()
        w.writerows(rows)
    left = sum(r["match_status"] == "miss" for r in rows)
    print(f"recovered {len(misses) - left} of {len(misses)} missed addresses; {left} still unmatched")

if __name__ == "__main__":
    main()
