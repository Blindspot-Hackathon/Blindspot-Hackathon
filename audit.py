"""Share of overflows with no calculated volume, and top locations by gallons vs count."""
import csv, re
from collections import defaultdict

rows = [r for r in csv.DictReader(open("data/overflows.csv", encoding="utf-8")) if r["gallons"] != ""]
unique = list({(r["sso_id"], r["date"], r["address"]): r for r in rows}.values())

def write(name, header, data):
    with open(f"data/{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(data)

for key, fn in (("month", lambda r: r["date"][:7]), ("cause", lambda r: " ".join(re.sub(r"[\u2010-\u2015?-]", "-", r["cause"]).upper().split()))):
    g = defaultdict(list)
    for r in unique:
        g[fn(r)].append(int(r["zero_flag"]))
    write(f"zero_by_{key}", [key, "overflows", "volume_not_calculated", "share"],
          [(k, len(v), sum(v), round(sum(v) / len(v), 3)) for k, v in sorted(g.items())])

loc = defaultdict(lambda: [0, 0.0])
for r in unique:
    a = " ".join(r["address"].upper().split())
    loc[a][0] += 1
    loc[a][1] += float(r["gallons"])
by_count = sorted(loc, key=lambda a: -loc[a][0])
by_gal = sorted(loc, key=lambda a: -loc[a][1])
rc = {a: i for i, a in enumerate(by_count, 1)}
rg = {a: i for i, a in enumerate(by_gal, 1)}
top = sorted(set(by_count[:20]) | set(by_gal[:20]), key=lambda a: rc[a])
write("rankings", ["address", "count", "gallons", "rank_by_count", "rank_by_gallons"],
      [(a, loc[a][0], loc[a][1], rc[a], rg[a]) for a in top])
print(f"{len(unique)} overflows audited, {sum(int(r['zero_flag']) for r in unique)} with no calculated volume")
