"""Check the city map-server records against the overflows parsed from the monthly reports."""
import csv, gzip

def main():
    city = {(int(float(r["EXC_ID"])), r["START_DATE"]): r
            for r in csv.DictReader(gzip.open("data/city/overflows.csv.gz", "rt"))
            if r["EXC_ID"] and r["SYSTEM"] == "Public System"}
    end = max(d for _, d in city)
    ours = [r for r in csv.DictReader(open("data/overflows.csv", encoding="utf-8-sig")) if r["date"] <= end]
    found = [(r, city[int(r["sso_id"]), r["date"]]) for r in ours if (int(r["sso_id"]), r["date"]) in city]
    same_volume = sum(abs(float(r["gallons"] or 0) - float(c["TOT_VOL_L"] or 0)) < 1.5 for r, c in found)
    print(f"through {end}: {len(ours)} report overflows, {len(found)} found with the same ID and date, "
          f"{same_volume} with the same volume")

if __name__ == "__main__":
    main()
