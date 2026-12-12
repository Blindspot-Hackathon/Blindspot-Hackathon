"""Join the ledger to the map: writes projects.csv (for the comparison) and data/evidence.csv.

station_map.csv is a hand-written, reviewable list of how each station named in the annual
reports is spelled on the city's boundary map. A blank means we could not find it.
"""
import csv, re
from datetime import date, timedelta

def read(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))

def group(cause, structure):
    c = cause.lower()
    if re.search(r"pump|lift|power|mechanic|electric", c + " " + structure.lower()):
        return "station_or_power"
    if "wet weather" in c:
        return "wet_weather"
    if "structural failure" in c:
        return "pipe_failure"
    if re.search(r"grease|rags|wipes|root|blockage|debris", c):
        return "blockage"
    return "other"

GROUPS = ["station_or_power", "blockage", "pipe_failure", "wet_weather", "other"]

def main():
    ledger = {p["project_id"]: p for p in read("data/ledger.csv")}
    on_map, missing = {}, {}
    for r in read("station_map.csv"):
        (on_map if r["name_on_map"] else missing).setdefault(r["project_id"], []).append(r["name_on_map"] or r["name_in_report"])
    structure = {(r["sso_id"], r["date"], r["address"]): r["structure_cause_raw"].split(" / ")[0] for r in read("data/overflows.csv")}
    events = [r for r in read("data/joined.csv") if r["area"]]
    end = max(date.fromisoformat(r["date"]) for r in events)

    evidence, projects = [], []
    for pid, p in sorted(ledger.items()):
        if not pid.startswith("LS-"):
            continue
        names = set(on_map.get(pid, []))
        mine = [r for r in events if r["area"] in names]
        recent = [r for r in mine if date.fromisoformat(r["date"]) > end - timedelta(365)]
        counts = {g: 0 for g in GROUPS}
        for r in recent:
            counts[group(r["cause"], structure[(r["sso_id"], r["date"], r["address"])])] += 1
        evidence.append({"project_id": pid, "stations_on_map": len(names), "stations_not_found": "; ".join(missing.get(pid, [])),
                         "overflows_since_april_2021": len(mine) if names else "",
                         "overflows_last_12_months": len(recent) if names else "",
                         **{g: counts[g] if names else "" for g in GROUPS}})
        if p["status"] == "Complete" and re.fullmatch(r"\d{4}-\d\d-\d\d", p["latest_listed_date"]):
            projects.append([pid, p["latest_listed_date"], ";".join(sorted(names)), ";".join(missing.get(pid, [])),
                             "Houston Public Works annual reports"])
    projects += [["CP-09", "2025-08-29", "", "West Hollow", "Houston Public Works annual reports"],
                 ["CP-10", "2025-07-15", "", "Green Crest", "Houston Public Works annual reports"]]
    with open("projects.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["project_id", "completion_date", "ls_names", "not_found_on_map", "source"])
        w.writerows(projects)
    with open("data/evidence.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(evidence[0]))
        w.writeheader()
        w.writerows(evidence)
    print(len(evidence), "lift station projects;", len(projects), "with an exact completion date")

if __name__ == "__main__":
    main()
