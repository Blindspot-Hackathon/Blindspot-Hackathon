"""Turn monthly SSO report PDFs into one CSV, and log every mismatch."""
import csv, re, sys
from pathlib import Path
import pdfplumber

PERMIT = re.compile(r"^(?:WQ\s?00)?(\d{5})-?(\d{3})$")
DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
NUM = re.compile(r"^\d[\d,]*(\.\d+)?$")
MONTHS = "january february march april may june july august september october november december".split()
FIELDS = ["sso_id", "date", "address", "gallons", "zero_flag", "cause", "source_file", "page",
          "tpdes", "structure_cause_raw", "end_date", "raw"]

def clean(c):
    return re.sub(r"\s+", " ", c or "").strip()

def iso(m):
    return f"{m[2]}-{int(m[0]):02d}-{int(m[1]):02d}"

def parse_row(cells):
    """Columns are: ID, [TPDES], address, flow location, [reached waters], gallons,
    structure, cause, start date, start time, end date, ... so count back from the start date."""
    cells = [clean(c) for c in cells]
    if len(cells) < 9 or not re.fullmatch(r"\d{4,6}", cells[0]):
        return None
    d = next((i for i, c in enumerate(cells) if DATE.match(c)), None)
    if d is None or d < 5:
        return None
    permit = PERMIT.match(cells[1])
    gallons = float(cells[d - 3].replace(",", "")) if NUM.match(cells[d - 3]) else None
    end = DATE.match(cells[d + 2]) if d + 2 < len(cells) else None
    return {
        "sso_id": cells[0], "tpdes": f"WQ00{permit[1]}{permit[2]}" if permit else "",
        "date": iso(DATE.match(cells[d]).groups()), "end_date": iso(end.groups()) if end else "",
        "address": cells[2 if permit else 1],
        "gallons": "" if gallons is None else gallons,
        "zero_flag": "" if gallons is None else int(gallons == 0),
        "cause": cells[d - 1], "structure_cause_raw": f"{cells[d - 2]} / {cells[d - 1]}",
        "raw": " | ".join(cells),
    }

def report_month(name, text):
    for source in (name.lower().replace("_", " ").replace("-", " "), text[:600].lower()):
        m = re.search(r"(" + "|".join(MONTHS) + r")\s+(20\d\d)", source)
        if m:
            return f"{m.group(2)}-{MONTHS.index(m.group(1)) + 1:02d}"
    return ""

def stated_total(text):
    for pat in (r"total\s+(?:number\s+of\s+)?ssos?\D{0,15}?(\d+)", r"(\d+)\s+total\s+ssos?",
                r"ssos?\s+total\D{0,10}?(\d+)",
                r"total\s+number\s+of\s+(\d+)\s+ssos?\s*:"):  # label wrapped across lines (Oct 2026)
        m = re.search(pat, text, re.I)
        if m:
            return int(m.group(1))
    return None

def parse_pdf(path):
    rows, text = [], ""
    with pdfplumber.open(path) as pdf:
        for n, page in enumerate(pdf.pages, 1):
            text += (page.extract_text() or "") + "\n"
            for table in page.extract_tables():
                for r in filter(None, map(parse_row, table)):
                    r.update(source_file=path.name, page=n)
                    rows.append(r)
    return rows, text

def main(folder):
    all_rows, log = [], []
    for path in sorted(Path(folder).glob("*.pdf")):
        try:
            rows, text = parse_pdf(path)
        except Exception as e:
            log.append((path.name, "crash", repr(e)))
            continue
        month, total = report_month(path.name, text), stated_total(text)
        if not rows:
            log.append((path.name, "no_rows", "nothing parsed"))
        if total is None:
            log.append((path.name, "no_total", "stated total not found"))
        elif total != len(rows):
            log.append((path.name, "total_mismatch", f"report says {total}, parsed {len(rows)}"))
        if not month:
            log.append((path.name, "no_month", "report month not found"))
        ids = [r["sso_id"] for r in rows]
        for i in sorted({i for i in ids if ids.count(i) > 1}):
            log.append((path.name, "duplicate_id", i))
        for r in rows:
            if month and not r["date"].startswith(month):
                log.append((path.name, "date_outside_month", f"{r['sso_id']} {r['date']}"))
            if r["gallons"] == "" or not r["address"]:
                log.append((path.name, "missing_field", f"{r['sso_id']} page {r['page']}"))
        all_rows += rows
        print(f"{path.name}: {len(rows)} rows")
    Path("data").mkdir(exist_ok=True)
    with open("data/overflows.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(all_rows)
    with open("data/validation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_file", "check", "detail"])
        w.writerows(log)
    print(f"{len(all_rows)} rows, {len(log)} issues logged")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/raw")
