"""Turn monthly SSO report PDFs into one CSV, and log every mismatch."""
import csv, re, sys
from pathlib import Path
import pdfplumber

WQ = re.compile(r"WQ\s?\d{7,10}")
DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
TIME = re.compile(r"\b\d{1,2}:\d{2}\b")
NUM = re.compile(r"^\d[\d,]*(\.\d+)?$")
MONTHS = "january february march april may june july august september october november december".split()
FIELDS = ["sso_id", "date", "address", "gallons", "zero_flag", "cause", "source_file", "page",
          "tpdes", "structure_cause_raw", "end_date", "raw"]

def clean(c):
    return re.sub(r"\s+", " ", c or "").strip()

def iso(m):
    return f"{m[2]}-{int(m[0]):02d}-{int(m[1]):02d}"

def parse_row(cells):
    """Anchor on content (ID, permit, dates), because column layout changes between years."""
    cells = [clean(c) for c in cells]
    joined = " | ".join(c for c in cells if c)
    permit = WQ.search(joined)
    head = re.match(r"^\D{0,3}(\d{4,6})\b", joined)
    dates = DATE.findall(joined)
    if not (permit and head and dates):
        return None
    cells = [c for c in cells if c]
    p = next(i for i, c in enumerate(cells) if WQ.search(c))
    d = next((i for i, c in enumerate(cells) if i > p and DATE.search(c)), len(cells))
    middle = cells[p + 1:d]
    address = middle[0] if middle else ""
    # Volume is the last purely numeric cell between the address and the start date.
    nums = [i for i, c in enumerate(middle) if i > 0 and NUM.match(c)]
    v = nums[-1] if nums else None
    gallons = float(middle[v].replace(",", "")) if v is not None else None
    after = middle[v + 1:] if v is not None else middle[1:]
    return {
        "sso_id": head.group(1), "tpdes": permit.group(0).replace(" ", ""),
        "date": iso(dates[0]), "end_date": iso(dates[1]) if len(dates) > 1 else "",
        "address": address,
        "gallons": "" if gallons is None else gallons,
        "zero_flag": "" if gallons is None else int(gallons == 0),
        "cause": TIME.sub("", after[-1]).strip() if after else "",
        "structure_cause_raw": " / ".join(after), "raw": joined,
    }

def report_month(name, text):
    for source in (name.lower().replace("_", " ").replace("-", " "), text[:600].lower()):
        m = re.search(r"(" + "|".join(MONTHS) + r")\s+(20\d\d)", source)
        if m:
            return f"{m.group(2)}-{MONTHS.index(m.group(1)) + 1:02d}"
    return ""

def stated_total(text):
    for pat in (r"total\s+(?:number\s+of\s+)?ssos?\D{0,15}?(\d+)", r"(\d+)\s+total\s+ssos?",
                r"ssos?\s+total\D{0,10}?(\d+)"):
        m = re.search(pat, text, re.I)
        if m:
            return int(m.group(1))
    return None

def parse_pdf(path):
    rows, text, permits_in_text = [], "", 0
    with pdfplumber.open(path) as pdf:
        for n, page in enumerate(pdf.pages, 1):
            t = page.extract_text() or ""
            text += t + "\n"
            permits_in_text += len(WQ.findall(t))
            found = []
            # Ruled tables first; fall back to text alignment if that finds nothing.
            for settings in ({}, {"vertical_strategy": "text", "horizontal_strategy": "text"}):
                for table in page.extract_tables(settings):
                    found += [r for r in map(parse_row, table) if r]
                if found:
                    break
            for r in found:
                r.update(source_file=path.name, page=n)
            rows += found
    return rows, text, permits_in_text

def main(folder):
    all_rows, log = [], []
    for path in sorted(Path(folder).glob("*.pdf")):
        try:
            rows, text, permits = parse_pdf(path)
        except Exception as e:
            log.append((path.name, "crash", repr(e)))
            continue
        month, total = report_month(path.name, text), stated_total(text)
        if not rows:
            log.append((path.name, "no_rows", "nothing parsed"))
        if permits != len(rows):
            log.append((path.name, "permit_count", f"{permits} permit numbers in text, {len(rows)} rows parsed"))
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
