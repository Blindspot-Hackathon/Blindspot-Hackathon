"""Is a project's before/after change unusual? Compare it with random groups of other stations.

For each project, draw 5,000 groups of non-project stations whose 'before' count is within
15% of the project's, over the same two windows. Also report a 12-month window, and split
counts by whether a volume was calculated. This does not show cause.
"""
import csv, random
from collections import Counter
from datetime import date, timedelta

DRAWS, FIRST, LAST = 5000, date(2021, 4, 1), date(2026, 10, 31)

def main():
    rows = list(csv.DictReader(open("data/joined.csv", encoding="utf-8")))
    projects = [p for p in csv.DictReader(open("projects.csv", encoding="utf-8")) if p["ls_names"]]
    in_any = {n for p in projects for n in p["ls_names"].split(";")}
    areas = sorted({r["area"] for r in rows if r["area"]} - in_any)
    out = []
    for p in projects:
        done, group = date.fromisoformat(p["completion_date"]), set(p["ls_names"].split(";"))
        for span in (365, min(730, (done - FIRST).days, (LAST - done).days)):
            windows = [[r for r in rows if done - timedelta(span) <= date.fromisoformat(r["date"]) < done],
                       [r for r in rows if done < date.fromisoformat(r["date"]) <= done + timedelta(span)]]
            before, after = (Counter(r["area"] for r in w) for w in windows)
            hb, ha = sum(before[n] for n in group), sum(after[n] for n in group)
            if hb == 0:
                raise ValueError(f"Cannot match {p['project_id']} to a positive baseline when its baseline is zero")
            rng, ratios, pool = random.Random(1), [], list(areas)
            attempts = 0
            while len(ratios) < DRAWS and attempts < DRAWS * 100:
                attempts += 1
                rng.shuffle(pool)
                b = a = 0
                for n in pool:
                    if b + before[n] > hb * 1.15 or not before[n]:
                        continue
                    b, a = b + before[n], a + after[n]
                    if b >= hb * 0.85:
                        break
                if b >= hb * 0.85:
                    ratios.append((a + 0.5) / (b + 0.5))
            if len(ratios) < DRAWS:
                raise RuntimeError(f"Unable to construct comparison groups for {p['project_id']}; check the baseline and matching tolerance")
            seen = (ha + 0.5) / (hb + 0.5)
            extreme = sum((x >= seen) if ha >= hb else (x <= seen) for x in ratios) / DRAWS
            measured = [sum(r["area"] in group and r["zero_flag"] == "0" for r in w) for w in windows]
            out.append([p["project_id"], span, hb, ha, measured[0], measured[1], round(seen, 2),
                        round(sorted(ratios)[DRAWS // 2], 2), round(extreme, 4)])
    with open("data/placebo.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["project_id", "window_days", "before", "after", "before_with_volume", "after_with_volume",
                    "change_ratio", "typical_ratio", "share_of_random_groups_as_extreme"])
        w.writerows(out)
    for row in out:
        print(*row)

if __name__ == "__main__":
    main()
