"""Check for new monthly reports and rebuild the action page data and feeds.

Stops without publishing if the result has fewer rows or reports than before, which would mean a
download or a PDF layout failed. The front page is not rebuilt here, so its numbers change only after review.
"""
import csv
import subprocess
import sys


def count(path):
    with open(path, newline="", encoding="utf-8") as f:
        return sum(1 for _ in csv.DictReader(f))


before = {p: count(p) for p in ("data/overflows.csv", "data/sources.csv")}
for step in (["scrape.py"], ["parse.py", "data/raw"], ["geocode.py"], ["geocode_retry.py"], ["geocode_city.py"]):
    subprocess.run([sys.executable, *step], check=True)
for path, old in before.items():
    new = count(path)
    print(f"{path}: {old} rows before, {new} now")
    if new < old:
        sys.exit(f"Refusing to publish: {path} lost rows.")
with open("data/validation.csv", newline="", encoding="utf-8") as f:
    broken = [r for r in csv.DictReader(f) if r["check"] in ("crash", "no_rows", "no_total", "total_mismatch")]
if broken:
    sys.exit("Refusing to publish: a report did not parse cleanly: " + "; ".join(f"{r['source_file']} ({r['check']})" for r in broken[:5]))
for step in (["build_act.py"], ["alerts.py"]):
    subprocess.run([sys.executable, *step], check=True)
