"""Cross-check against the CEA Engineers review for Bayou City Waterkeeper (May 2026), which says
"a lift station improvement off Clinton Drive appears to have addressed the root cause of
high-volume overflows near Woodland Park". It gives no station, date or data.

Woodland Park lies inside the CLINTON DRIVE #2 service area (LS-18: electrical and backup power
work, listed complete in 2021). Our data starts in April 2021, so there is no before period.
This only counts overflows near the park by year, so the claim can be compared with the record.
Writes data/clinton_check.csv.
"""
import csv, math
from collections import Counter
from stations import read, group, GROUPS

PARK = (-95.3628, 29.7837)      # Woodland Park, 212 Parkview St (approximate centre)
RADII_KM = (0.5, 1.0, 1.5)      # the claim names no distance, so show several
HIGH_GALLONS = 1000              # "high-volume": our threshold, stated on the page

def km(lon, lat):
    return math.hypot((lon - PARK[0]) * 96.6, (lat - PARK[1]) * 111.0)

def main():
    structure = {(r["sso_id"], r["date"], r["address"]): r["structure_cause_raw"].split(" / ")[0]
                 for r in read("data/overflows.csv")}
    events = [r for r in read("data/joined.csv") if r["lat"]]
    last = max(r["date"] for r in events)
    out = []
    for radius in RADII_KM:
        by_year = {}
        for r in events:
            if km(float(r["lon"]), float(r["lat"])) > radius:
                continue
            c = by_year.setdefault(r["date"][:4], Counter())
            g = group(r["cause"], structure[(r["sso_id"], r["date"], r["address"])])
            high = r["gallons"] != "" and float(r["gallons"]) >= HIGH_GALLONS
            c["overflows"] += 1
            c[g] += 1
            c["high_volume"] += high
            c["high_volume_wet_weather"] += high and g == "wet_weather"
            c["not_calculated"] += r["zero_flag"] == "1"
        for year in sorted(by_year):
            months = "Apr-Dec" if year == "2021" else ("Jan-" + ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
                                                                   "Sep", "Oct", "Nov", "Dec"][int(last[5:7])]
                                                       if year == last[:4] else "Jan-Dec")
            c = by_year[year]
            out.append({"radius_km": radius, "year": year, "months": months, "overflows": c["overflows"],
                        **{g: c[g] for g in GROUPS}, "high_volume": c["high_volume"],
                        "high_volume_wet_weather": c["high_volume_wet_weather"], "not_calculated": c["not_calculated"]})
    with open("data/clinton_check.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
    for r in out:
        if r["radius_km"] == 1.0:
            print(r["year"], r["months"], r["overflows"], "overflows,", r["high_volume_wet_weather"], "high-volume wet weather")

if __name__ == "__main__":
    main()
