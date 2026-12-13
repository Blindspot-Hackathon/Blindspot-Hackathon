"""Recompute every hand-written number in the technical notes, the importance note and the demo script
from the CSVs, and fail if the text no longer matches. Run after run_all.py --offline.

Each check rebuilds a phrase from the data and requires it to appear word for word in the file.
Numbers in those files that no check covers are listed at the end for a person to review.
"""
import csv, re, sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from stations import group
import json
import repeat

def read(path):
    return list(csv.DictReader(open(path, encoding="utf-8-sig")))

def pct0(x): return f"{x:.0%}"
def pct1(x): return f"{x:.1%}"
def share_text(s): return "under 0.1%" if s < 0.001 else pct0(s)

overflows = read("data/overflows.csv")
joined = read("data/joined.csv")
ledger = read("data/ledger.csv")
placebo = read("data/placebo.csv")
before_after = read("data/before_after.csv")
projects = {p["project_id"]: p for p in read("projects.csv")}
station_map = Counter(r["project_id"] for r in read("station_map.csv"))
structure = {(r["sso_id"], r["date"], r["address"]): r["structure_cause_raw"].split(" / ")[0] for r in overflows}
def grp(r): return group(r["cause"], structure[(r["sso_id"], r["date"], r["address"])])

total = len(overflows)
zero = sum(r["zero_flag"] == "1" for r in overflows)
months = read("data/zero_by_month.csv")
def zero_share(prefix):
    m = [r for r in months if r["month"].startswith(prefix)]
    return sum(int(r["volume_not_calculated"]) for r in m) / sum(int(r["overflows"]) for r in m)
placed = sum(bool(r["area"]) for r in joined)
validation = read("data/validation.csv")
total_problems = {r["source_file"] for r in validation if r["check"] in ("no_total", "total_mismatch")}
n_reports = len(read("data/sources.csv"))
spot = read("data/spot_check.csv")
spot_ok = all(all(r[k] == "1" for k in ("id_ok", "address_ok", "date_ok", "gallons_ok")) for r in spot)
late = {r["project_id"]: int(r["months_after_deadline"]) for r in ledger if r["months_after_deadline"] not in ("", "0")}
station_power = sum(grp(r) == "station_or_power" for r in overflows)
by_year = Counter(r["date"][:4] for r in overflows)

areas = read("data/areas.csv")
waiting = [a for a in areas if a["status_fy2026"].startswith("Project in design")]
repeat_test = {r["stage"] + str(r["half_life_days"]): r for r in read("data/repeat_test.csv")}
held = next(r for r in read("data/repeat_test.csv") if r["stage"] == "held-out test")
plain = repeat.evaluate(repeat.load(), repeat.TEST, repeat.END, 100000)["hits_in_top"]
rankings = {r["address"]: r for r in read("data/rankings.csv")}

def window(pid, longest=True):
    rows = sorted((r for r in placebo if r["project_id"] == pid), key=lambda r: int(r["window_days"]))
    return rows[-1] if longest else rows[0]

def elsewhere(pid, period):
    return sum(int(r["overflows_elsewhere"]) for r in before_after if r["project_id"] == pid and r["period"] == period)

def station_overflows_near(pid):
    """Station, pump or power overflows in the project's areas over its longest window, both sides."""
    p, w = projects[pid], int(window(pid)["window_days"])
    done, names = date.fromisoformat(p["completion_date"]), set(p["ls_names"].split(";"))
    return sum(r["area"] in names and done - timedelta(w) < date.fromisoformat(r["date"]) <= done + timedelta(w + 1)
               and grp(r) == "station_or_power" for r in joined)

README = [
    f"{len(ledger)} numbered projects",
    f"All {len(read('data/ledger_rows.csv'))} source rows matched",
    f"LS-16 ({late['LS-16']} months), LS-05 and LS-06 ({late['LS-05']})" if late["LS-05"] == late["LS-06"] else "LS-05/LS-06 differ",
    f"LS-08, LS-09 and LS-20 ({late['LS-08']})" if late["LS-08"] == late["LS-09"] == late["LS-20"] else "LS-08/09/20 differ",
    f"LS-19 ({late['LS-19']})",
    f"{['Zero', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine'][len(late)]} are listed as completed after",
    f"{n_reports} monthly reports give {total:,} overflows",
    f"({n_reports - len(total_problems)} of {n_reports})",
    f"{zero:,} ({pct1(zero / total)}) have a reported volume of 0",
    f"The share was {pct0(zero_share('2021'))} in April to December 2021 and {pct0(zero_share('2026'))} in January to October 2026",
    f"{placed:,} overflows ({pct1(placed / len(joined))}) were placed inside a lift station service area",
    f"A random sample of {len(spot)} rows matched" if spot_ok else "spot check has failures",
    f"Across all {total:,} overflows, {station_power} name a station",
    f"counts {sum(int(a['overflows']) for a in waiting)} overflows inside the outlines",
    f", {sum(int(a['wet_weather']) for a in waiting)} attributed to wet weather",
    f"{held['hits_in_top']} of the top {held['top']} addresses had another overflow",
    f"against {pct0(float(held['base_rate']))} of all {int(held['addresses_known']):,} known addresses",
    f"Plain counting of all past overflows scored {plain}",
]
# Sensitivity paragraph in the technical notes
sens = json.load(open("data/sensitivity.json"))
lo = {r["period"]: r for r in sens["location"] if r["project"] == "LS-06"}
ls06w = window("LS-06")
README.append(f"from {ls06w['before']} before and {ls06w['after']} after at the original points")
README.append(f"to {lo['before']['shift_100m_min']}\u2013{lo['before']['shift_100m_max']} before and {lo['after']['shift_100m_min']}\u2013{lo['after']['shift_100m_max']} after")
vol = {r["period"]: r for r in sens["volume"] if r["project"] == "LS-06"}
README.append(f"{vol['before']['calculated']} of {vol['before']['events']} before and {vol['after']['calculated']} of {vol['after']['events']} after records")
wet = {(r["threshold_inches"], r["period"]): r for r in sens["rainfall"] if r["project"] == "LS-06" and r["type"] == "wet"}
for t in (0.25, 0.5, 1.0):
    b_, a_ = wet[(t, "before")], wet[(t, "after")]
    README.append(f"{b_['per_day']:.3f} \u2192 {a_['per_day']:.3f}")
f = [r for r in sens["forecast"] if r["variant"] == "as_written"]
README.append(f"{f[0]['hits_in_top']}, {f[1]['hits_in_top']} and {f[2]['hits_in_top']} of the top 100")
README.append(f"versus baseline rates of {pct1(f[0]['base_rate'])}, {pct1(f[1]['base_rate'])} and {pct1(f[2]['base_rate'])}")
if station_overflows_near("LS-06"):
    README.append("LS-06 HAS station overflows: rewrite the 'not a test' paragraph")
ls22 = next(r for r in ledger if r["project_id"] == "LS-22")
README.append("LS-22 is listed for 2026 and was shown as in progress on June 30, 2026"
              if ls22["status"] == "In Progress" and ls22["latest_listed_date"] == "2026" else "LS-22 status changed")

IMPORTANCE = [f"list {by_year['2024']:,} overflows in 2024 and {by_year['2025']:,} in 2025"]

# Numbers the demo script will say out loud. Keep in step with docs/demo_script.md 
city_points = json.load(open("docs/check_data.json"))["points"]
toolkit = json.load(open("docs/toolkit_data.json"))
ls06 = projects["LS-06"]
done = date.fromisoformat(ls06["completion_date"])
DEMO = [
    f"{len(city_points):,} overflows in five years",
    f"about {len(city_points) / 1826:.0f} a day",
    f"{['Zero', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine'][len(late)]} projects are listed as finished after their first deadline",
    f"listed complete on {done:%B} {done.day}, {done.year}",
    f"In the {round(int(window('LS-06')['window_days']) / 30.44)} months before, its station areas had {window('LS-06')['before']} overflows",
    f"months after, {window('LS-06')['after']}",
    "Across the other station areas, overflows fell" if elsewhere("LS-06", "after") < elsewhere("LS-06", "before")
    else "LS-06 elsewhere did not fall",
    "none of those overflows was blamed on pumps or power" if not station_overflows_near("LS-06") else "LS-06 HAS station overflows",
    f"{pct1(zero / total)} of overflows",
    f"6768 Renwick Drive: #{rankings['6768 RENWICK DR']['rank_by_count']} by count, #{int(rankings['6768 RENWICK DR']['rank_by_gallons']):,} by gallons",
    f"{len(toolkit['hoods'])} neighborhoods",
]

# Clinton Drive cross-check paragraph in the README
clinton = {r["year"]: r for r in read("data/clinton_check.csv") if r["radius_km"] == "1.0"}
hv = {y: clinton[y]["high_volume_wet_weather"] for y in clinton}
README += [
    f"numbered {hv['2021']} in April to December 2021, {hv['2022']} in 2022, {hv['2023']} in 2023, {hv['2024']} in 2024, "
    f"{hv['2025']} in 2025 and {hv['2026']} in January to October 2026",
    f"went from {clinton['2022']['overflows']} in 2022 to {clinton['2024']['overflows']} in 2024",
    "mostly blockages and pipe failures" if all(int(clinton[y]["blockage"]) + int(clinton[y]["pipe_failure"])
                                               > int(clinton[y]["overflows"]) / 2 for y in ("2023", "2024", "2025"))
    else "Clinton causes changed",
    "Most overflows there since 2024 have no calculated volume" if all(int(clinton[y]["not_calculated"]) * 2 > int(clinton[y]["overflows"])
                                                                       for y in ("2024", "2025", "2026")) else "Clinton zeros changed",
    "1 km radius and 1,000-gallon threshold",
]

def check(path, phrases):
    if not Path(path).exists():
        print(f"-- {path}: not written yet, values it should use:")
        for p in phrases:
            print("     ", p)
        return 0, ""
    text = " ".join(Path(path).read_text(encoding="utf-8").split())
    bad = [p for p in phrases if p not in text]
    for p in bad:
        print(f"FAIL {path}: expected text not found: {p!r}")
    print(f"{'ok  ' if not bad else 'FAIL'} {path}: {len(phrases) - len(bad)} of {len(phrases)} checks pass")
    return len(bad), text

def unchecked(path, text, phrases):
    covered = " ".join(phrases)
    nums = set(re.findall(r"(?<![\w.-])\d+(?:,\d{3})*(?:\.\d+)?%?", text))
    left = sorted(n for n in nums if n not in covered and not re.fullmatch(r"20[23]\d|1|2|3", n))
    if left:
        print(f"     not covered in {path} (check by eye): {', '.join(left)}")

failures = 0
for path, phrases in (("docs/technical.md", README), ("docs/importance.md", IMPORTANCE), ("docs/demo_script.md", DEMO)):
    n, text = check(path, phrases)
    failures += n
    if text:
        unchecked(path, text, phrases)
sys.exit(1 if failures else 0)
