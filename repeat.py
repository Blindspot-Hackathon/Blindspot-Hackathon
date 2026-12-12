"""Do places that overflowed before overflow again? Backtested ranking of addresses.

Each address gets a score: its past overflows, each weighted by 0.5 ** (age / half_life).
The half-life is chosen on November 2024 to October 2025. The score is then tested on
November 2025 to October 2026, which played no part in the choice. Writes data/repeat_test.csv
and data/watchlist.csv.
"""
import csv
from collections import defaultdict
from datetime import date

HALF_LIVES = [90, 180, 365, 730, 100000]
TUNE, TEST, END = date(2024, 11, 1), date(2025, 11, 1), date(2026, 11, 1)
TOP = 100

def load():
    events = defaultdict(list)
    for r in csv.DictReader(open("data/overflows.csv", encoding="utf-8-sig")):
        events[" ".join(r["address"].upper().split())].append(date.fromisoformat(r["date"]))
    return events

def rank(events, cut, half_life):
    score = {a: sum(0.5 ** ((cut - d).days / half_life) for d in ds if d < cut) for a, ds in events.items()}
    return sorted((a for a in score if score[a]), key=lambda a: (-score[a], a))

def evaluate(events, cut, end, half_life):
    ranked = rank(events, cut, half_life)
    again = {a for a in ranked if any(cut <= d < end for d in events[a])}
    hits = sum(a in again for a in ranked[:TOP])
    return {"addresses_known": len(ranked), "hits_in_top": hits, "top": TOP,
            "hit_rate": round(hits / TOP, 3), "base_rate": round(len(again) / len(ranked), 3)}

def main():
    events = load()
    best = max(HALF_LIVES, key=lambda h: evaluate(events, TUNE, TEST, h)["hits_in_top"])
    rows = [{"stage": "choose half-life", "half_life_days": h, **evaluate(events, TUNE, TEST, h)} for h in HALF_LIVES]
    rows.append({"stage": "held-out test", "half_life_days": best, **evaluate(events, TEST, END, best)})
    with open("data/repeat_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open("data/watchlist.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["rank", "address", "overflows_all", "overflows_last_12_months", "latest"])
        for i, a in enumerate(rank(events, END, best)[:TOP], 1):
            w.writerow([i, a, len(events[a]), sum(d >= TEST for d in events[a]), max(events[a]).isoformat()])
    for r in rows:
        print(r)

if __name__ == "__main__":
    main()
