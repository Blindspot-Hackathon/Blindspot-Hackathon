"""Build the promise ledger: every numbered project in the annual reports, year by year.

Writes data/ledger_rows.csv (one row per project per report, with page) and
data/ledger.csv (one row per project, with its date history).
"""
import csv, re
from datetime import date, datetime
from pathlib import Path
import pdfplumber

ID = re.compile(r"^([A-Z]{1,4})\s?-\s?(\d{1,3}[A-Za-z]?)$")

def clean(c):
    return " ".join((c or "").split())

def report_year(name):
    return int(re.search(r"fy(\d{4})", name, re.I)[1])

def read_report(path):
    year, rows, header = report_year(path.name), [], {}
    with pdfplumber.open(path) as pdf:
        for n, page in enumerate(pdf.pages, 1):
            for table in page.extract_tables():
                for raw in table:
                    cells = [clean(c) for c in raw]
                    low = [c.lower() for c in cells]
                    if cells and low[0].startswith("project #"):
                        date = next((i for i, c in enumerate(low) if re.search(r"timeframe|completion|deadline|date|year", c)), None)
                        status = next((i for i, c in enumerate(low) if "status" in c), None)
                        header = {"width": len(cells), "date": date, "status": status, "title": cells[1],
                                  "date_label": cells[date] if date is not None else ""}
                        continue
                    m = ID.match(cells[0]) if cells else None
                    if not m or header.get("width") != len(cells) or header["date"] is None or header["status"] is None:
                        continue
                    # keep line breaks in the name cell: one line per station or segment
                    names = [clean(x) for x in (raw[1] or "").split("\n") if clean(x)]
                    rows.append({"fy": year, "project_id": f"{m[1]}-{m[2]}", "kind": header["title"],
                                 "name": " | ".join(names), "description": cells[2] if len(cells) > 4 else "",
                                 "date_label": header["date_label"], "date_text": cells[header["date"]],
                                 "status": cells[header["status"]].replace("Comp lete", "Complete"),
                                 "source_file": path.name, "page": n})
    return rows

# Third non-material modification of the consent decree (2024), Exhibit A: these lift station
# projects are listed with a CY2023 deadline and paragraph 4 extends the schedule by 60 days.
EXTENDED_60_DAYS = {"LS-06", "LS-09", "LS-10", "LS-16", "LS-20"}
EXTENSION_SOURCE = ("005-cd_annual_report_fy2024.pdf", 126)

def parse_date(text):
    m = re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s*(20\d\d)", text)
    return datetime.strptime(f"{m[1]} {m[2]} {m[3]}", "%B %d %Y").date() if m else None

def year_in(text):
    m = re.search(r"20\d\d", text)
    return int(m[0]) if m else None

def summarise(rows):
    projects = {}
    for r in rows:
        projects.setdefault(r["project_id"], []).append(r)
    out = []
    for pid, history in sorted(projects.items()):
        history.sort(key=lambda r: r["fy"])
        latest = history[-1]
        deadline = next((r for r in history if r["date_label"].startswith("CD Deadline") and year_in(r["date_text"])), None)
        deadline_year = year_in(deadline["date_text"]) if deadline else None
        fiscal = bool(deadline) and ("FY" in deadline["date_label"] or "Fiscal" in deadline["date_label"])
        listed = parse_date(latest["date_text"])
        months_after = ""
        if deadline_year and listed:
            limit = date(deadline_year, 6, 30) if fiscal else date(deadline_year, 12, 31)
            if pid in EXTENDED_60_DAYS:
                limit = date(2024, 2, 29)
            if pid == "LS-08":  # FY2023 report, page 9: approved force majeure extension to September 30, 2023
                limit = date(2023, 9, 30)
            months_after = max(0, round((listed - limit).days / 30.44))
        steps = []
        for r in history:
            step = parse_date(r["date_text"])
            text = step.isoformat() if step else r["date_text"]
            if not steps or steps[-1][1] != text:
                steps.append((r["fy"], text))
        complete = latest["status"].replace(" ", "").lower().startswith("complete")
        out.append({"project_id": pid, "name": latest["name"], "status": "Complete" if complete else latest["status"],
                    "deadline_first_listed": f"{'FY' if fiscal else 'CY'}{deadline_year}" if deadline_year else "",
                    "latest_listed_date": listed.isoformat() if listed else latest["date_text"],
                    "months_after_deadline": months_after,
                    "extension_on_file": "60 days (2024 modification)" if pid in EXTENDED_60_DAYS else
                    "Force majeure, to 2023-09-30 (FY2023 report)" if pid == "LS-08" else "",
                    "date_history": " > ".join(f"FY{y}: {t}" for y, t in steps),
                    "latest_source_file": latest["source_file"], "latest_page": latest["page"],
                    "deadline_source_file": deadline["source_file"] if deadline else "",
                    "deadline_page": deadline["page"] if deadline else ""})
    return out

def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def main(folder="data/raw_annual"):
    rows = []
    for path in sorted(Path(folder).glob("*.pdf"), key=lambda p: report_year(p.name)):
        found = read_report(path)
        print(path.name, len(found), "project rows")
        rows += found
    write("data/ledger_rows.csv", rows)
    projects = summarise(rows)
    write("data/ledger.csv", projects)
    late = [p for p in projects if p["months_after_deadline"] not in ("", 0)]
    print(len(projects), "projects;", len(late), "with a listed date after the first-listed deadline")

if __name__ == "__main__":
    main()
