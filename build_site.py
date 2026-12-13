"""Build docs/index.html from the CSVs in data/. Run after analyze.py."""
import csv, json, os, re
from collections import Counter, defaultdict
from datetime import date, timedelta
from html import escape
from math import log10

import repeat as repeat_mod
from shell import apply as shell
from analyze import WET_INCHES, contains as in_geom
from stations import group as cause_group

CITY = "https://www.houstonpublicworks.org/wastewater-cd"
REPO = "https://github.com/Blindspot-Hackathon/Blindspot-Hackathon"

def read(path):
    return list(csv.DictReader(open(path, encoding="utf-8-sig")))

def simplify(ring, tol=0.0002):
    out = [ring[0]]
    for p in ring[1:-1]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > tol:
            out.append(p)
    out.append(ring[-1])
    return [[round(p[0], 5), round(p[1], 5)] for p in out]

def table(head, rows):
    h = "".join(f"<th>{escape(str(c))}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f"<div class='table-scroll'><table><tr>{h}</tr>{b}</table></div>"

def markdown(path, skip=()):
    """Headings, bullets, paragraphs and links only: enough for docs/importance.md. Sections named in skip are left out."""
    def inline(t):
        t = escape(t, quote=False)
        links = []   # [text](url) first, then bare addresses; placeholders keep the two passes apart
        def keep(html):
            links.append(html)
            return f"\0{len(links) - 1}\0"
        t = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", lambda m: keep(f'<a href="{m[2]}">{m[1]}</a>'), t)
        t = re.sub(r"(https?://[^\s)<]+)", lambda m: keep(f'<a href="{m[1]}">{m[1]}</a>'), t)
        return re.sub(r"\0(\d+)\0", lambda m: links[int(m[1])], t)
    out, in_list = [], False
    skipping = False
    for line in open(path, encoding="utf-8").read().splitlines():
        if line.startswith("#"):
            skipping = line.lstrip("# ").strip() in skip
        if skipping:
            continue
        bullet = line.startswith("- ")
        if in_list and not bullet:
            out.append("</ul>")
        if bullet and not in_list:
            out.append("<ul>")
        in_list = bullet
        if bullet:
            out.append(f"<li>{inline(line[2:])}</li>")
        elif line.startswith("#"):
            level = 2 if line.startswith("# ") else 3   # "#" is the section title, "##" a subhead under it
            out.append(f"<h{level}>{inline(line.lstrip('# '))}</h{level}>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    return "".join(out) + ("</ul>" if in_list else "")

def causes(stations, done, days):
    """Cause counts in the project's areas, over the same windows analyze.py uses."""
    span = timedelta(days)
    before, after = Counter(), Counter()
    for r in rows:
        if r["area"] in stations:
            d = date.fromisoformat(r["date"])
            c = " ".join(r["cause"].upper().split()) or "NOT STATED"
            if done - span <= d < done:
                before[c] += 1
            elif done < d <= done + span:
                after[c] += 1
    names = sorted(set(before) | set(after), key=lambda c: (-(before[c] + after[c]), c))
    return table(["Reported cause", "Before", "After"], [(c.capitalize(), before[c], after[c]) for c in names])

rows = read("data/joined.csv")
urls = {r["source_file"]: r["url"] for r in read("data/sources.csv")} if os.path.exists("data/sources.csv") else {}
projects = read("projects.csv")
ba = read("data/before_after.csv")
placebo = read("data/placebo.csv")

STATION = re.compile(r"pump|lift|wet ?well|power|mechanic|electric", re.I)
details = {(r["sso_id"], r["date"], r["address"]): r["structure_cause_raw"] for r in read("data/overflows.csv")}

def station_note(pid):
    p = next(x for x in projects if x["project_id"] == pid)
    done, group = date.fromisoformat(p["completion_date"]), set(p["ls_names"].split(";"))
    span = timedelta(int([x for x in placebo if x["project_id"] == pid][-1]["window_days"]))
    counts = []
    for a, b in ((done - span, done - timedelta(1)), (done + timedelta(1), done + span)):
        mine = [r for r in rows if r["area"] in group and a <= date.fromisoformat(r["date"]) <= b]
        counts.append(sum(bool(STATION.search(details[(r["sso_id"], r["date"], r["address"])])) for r in mine))
    return (f"<p><b>Attributed to a pump, lift station or power problem: {counts[0]} before, {counts[1]} after.</b> "
            "Most overflows in a station's area come from grease, rags or damaged pipes, which station work may not target. "
            "These counts therefore do not test whether the station work succeeded.</p>")

def verdict(pid):
    """The random-group test result for one project, in one or two sentences."""
    r = [x for x in placebo if x["project_id"] == pid][-1]
    share = float(r["share_of_random_groups_as_extreme"])
    word = "rose" if int(r["after"]) >= int(r["before"]) else "fell"
    tested = sorted({x["project_id"] for x in placebo})
    strong = all(float(x["share_of_random_groups_as_extreme"]) < 0.05 / len(tested) for x in placebo if x["project_id"] == pid)
    if strong:
        verdict = "This change is unusual in both time windows."
    elif share < 0.05:
        verdict = f"Borderline. {len(tested)} projects were tested, and a result like this can arise by chance."
    else:
        verdict = "This change could easily be ordinary variation."
    often = "Fewer than 1 in 1,000" if share < 0.001 else f"{share:.0%}"
    return verdict, f"{often} of random groups of other stations {word} at least this much.", r

def check(pid):
    v, line, r = verdict(pid)
    return station_note(pid) + (f"<p><b>{v}</b> {line} "
            f"Counting only overflows with a calculated volume: {r['before_with_volume']} before, {r['after_with_volume']} after.</p>")

by_area = defaultdict(list)
for r in rows:
    if r["area"]:
        by_area[r["area"]].append(r)
in_project = {n: p["project_id"] for p in projects for n in p["ls_names"].split(";") if n}

features = []
for f in json.load(open("data/boundaries.geojson"))["features"]:
    name, g = f["properties"].get("LS_name"), f.get("geometry")
    ev = by_area.get(name)
    if not ev or not g:
        continue
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    features.append({"type": "Feature",
        "geometry": {"type": "MultiPolygon", "coordinates": [[simplify(r) for r in p] for p in polys]},
        "properties": {"name": name, "n": len(ev), "zero": sum(e["zero_flag"] == "1" for e in ev),
            "g": round(sum(float(e["gallons"] or 0) for e in ev)),
            "project": in_project.get(name, ""),
            "recent": [[e["date"], e["address"], e["gallons"], e["source_file"], e["page"]]
                       for e in sorted(ev, key=lambda e: e["date"], reverse=True)[:5]]}})

total = len(rows)
zero = sum(r["zero_flag"] == "1" for r in rows)
years = defaultdict(list)
for r in rows:
    years[r["date"][:4]].append(r["zero_flag"] == "1")
year_rows = [(y, len(v), sum(v), f"{sum(v) / len(v):.0%}") for y, v in sorted(years.items())]
rank = read("data/rankings.csv")
def ranked(col):
    return table(["Address", "Overflows", "Reported gallons", "Rank by count", "Rank by gallons"],
        [(r["address"], r["count"], f"{float(r['gallons']):,.0f}", r["rank_by_count"], r["rank_by_gallons"])
         for r in sorted(rank, key=lambda r: int(r[col]))[:10]])

by_address = defaultdict(list)
for r in rows:
    by_address[" ".join(r["address"].upper().split())].append(r)
addresses = [[a, len(v), [[e["date"], e["source_file"], e["page"]] for e in sorted(v, key=lambda e: e["date"], reverse=True)[:3]],
              float(v[0]["lat"]) if v[0]["lat"] else None, float(v[0]["lon"]) if v[0]["lon"] else None]
             for a, v in sorted(by_address.items(), key=lambda i: -len(i[1]))]

cards = []
for p in projects:
    mine = [b for b in ba if b["project_id"] == p["project_id"]]
    head = f"<h3 id='{p['project_id']}'>{p['project_id']}: reported complete {p['completion_date']}</h3>"
    if not mine:
        cards.append(head + f"<p>Not compared. Station not found on the city boundary map: {escape(p['not_found_on_map'].replace(';', '; '))}.</p>")
        continue
    def add(period, col):
        return sum(int(b[col]) for b in mine if b["period"] == period)
    note = f" Not on the map, so left out: {escape(p['not_found_on_map'].replace(';', '; '))}." if p["not_found_on_map"] else ""
    cards.append(head + f"<p>Stations: {escape(p['ls_names'].replace(';', '; '))}.{note}</p>"
        f"<p class='big'>Overflows in these areas: <b>{add('before', 'overflows_in_area')} before, "
        f"{add('after', 'overflows_in_area')} after</b>. All other areas: {add('before', 'overflows_elsewhere')} before, "
        f"{add('after', 'overflows_elsewhere')} after.</p>" + check(p["project_id"]) +
        f"<p><a href='project-{p['project_id']}.html'>Monthly chart and every overflow</a></p><p>Each window is {mine[0]['months']} months. A wet day had at least 0.5 inches over it and the two days before.</p>"
        + causes(set(p["ls_names"].split(";")), date.fromisoformat(p["completion_date"]),
                 sum(int(b["days"]) for b in mine if b["period"] == "before"))
        + table(["Period", "Days", "Count of days", "In these areas", "Elsewhere"],
                [(b["period"], b["day_type"], b["days"], b["overflows_in_area"], b["overflows_elsewhere"]) for b in mine]))

cards = [f"<article class='card pcard'>{c}</article>" for c in cards]
page = open("index_template.html", encoding="utf-8").read()

def js(value):
    return json.dumps(value, separators=(",", ":")).replace("</", "<\\/")

ledger = read("data/ledger.csv")
evidence = {e["project_id"]: e for e in read("data/evidence.csv")}
annual = {r["source_file"]: r["url"] for r in read("data/annual_sources.csv")}

def cite(source, page, label):
    return f"<a href='{escape(annual[source])}#page={page}'>{label} p.{page}</a>" if source in annual else f"{escape(source)} p.{page}"

late = sorted((p for p in ledger if p["months_after_deadline"] not in ("", "0")), key=lambda p: -int(p["months_after_deadline"]))
open_now = [p for p in ledger if p["status"] != "Complete"]
ledger_summary = (
    f"<p class='big'>We followed {len(ledger)} numbered projects through six city annual reports. "
    f"<b>{len(late)} are listed as completed after the deadline first shown for them</b>, allowing for extensions we found on file.</p>"
    + table(["Project", "Deadline first listed", "Extension on file", "Listed complete", "Months after"],
            [(p["project_id"], p["deadline_first_listed"], p["extension_on_file"] or "none found", p["latest_listed_date"], p["months_after_deadline"]) for p in late])
    + "<p>This is what the reports list. It is not a finding that the city violated the consent decree: extensions may exist that these reports do not show.</p>"
    + "<p><a href='ledger.html'>see every project, its date history and the overflows in its service areas</a></p>")

body_rows = []
stations = defaultdict(list)
for r in read("station_map.csv"):
    stations[r["project_id"]].append(r["name_in_report"])

def project_name(p):
    if p["project_id"] in stations:
        return ", ".join(stations[p["project_id"]])
    return p["name"].replace(" | ", " ").replace("d iversion", "diversion")

def status_chip(s):
    if s == "Complete":
        return "<span class='chip ok'>Complete</span>"
    if "progress" in s.lower() or "design" in s.lower():
        return f"<span class='chip wait'>{escape(s)}</span>"
    return f"<span class='chip'>{escape(s)}</span>"

for p in sorted(ledger, key=lambda p: (["LS", "FM", "CP"].index(p["project_id"][:2]), p["project_id"])):
    e = evidence.get(p["project_id"])
    near = "not mapped"
    if e and e["overflows_last_12_months"] != "":
        near = (f"<b>{e['overflows_last_12_months']}</b><br><small>station or power {e['station_or_power']}, blockage {e['blockage']}, "
                f"pipe {e['pipe_failure']}, wet weather {e['wet_weather']}, other {e['other']}</small>")
        if e["stations_not_found"]:
            near += f"<br><small>Not on map: {escape(e['stations_not_found'])}</small>"
    sources = cite(p["latest_source_file"], p["latest_page"], "latest report")
    if p["deadline_source_file"]:
        sources += "<br>" + cite(p["deadline_source_file"], p["deadline_page"], "first deadline")
    if p["extension_on_file"].startswith("60"):
        sources += "<br>" + cite("005-cd_annual_report_fy2024.pdf", 126, "extension")
    body_rows.append(f"<tr><td><b>{p['project_id']}</b><br><small>{escape(project_name(p))}</small></td>"
                     f"<td>{status_chip(p['status'])}</td><td>{escape(p['date_history'])}</td><td>{p['months_after_deadline']}</td>"
                     f"<td>{near}</td><td>{sources}</td></tr>")
ledger_page = (f"<title>Promise ledger</title>{{STYLE}}<p class='eyebrow'>Every numbered consent decree project</p><h1>Promise ledger</h1>"
    f"<p>{len(ledger)} numbered consent decree projects from the FY2021 to FY2026 annual reports. {len(open_now)} are not listed as complete. "
    "Date history shows the date or year each report listed. Overflow counts cover November 2025 to October 2026 and are shown only for lift station projects. "
    "An overflow in a station service area is not necessarily something its project could prevent.</p>"
    "<div class='table-scroll'><table><tr><th>Project</th><th>Status</th><th>Date history</th><th>Months after deadline</th><th>Overflows in the service areas, last 12 months</th><th>Sources</th></tr>"
    + "".join(body_rows) + "</table></div>")

test = read("data/repeat_test.csv")[-1]
watch_html = (f"<p>We ranked addresses using only overflows before November 2025, giving recent ones more weight. "
    f"Of the top {test['top']}, <b>{test['hits_in_top']} had another overflow</b> in the next 12 months, against "
    f"{float(test['base_rate']):.0%} of all {int(test['addresses_known']):,} known addresses. Most of the top 100 did not, "
    "so treat this as a list of places to inspect, not a forecast.</p><p>The 25 highest-ranked addresses today:</p>"
    + table(["Rank", "Address", "All reported overflows", "Last 12 months", "Latest"],
            [(w["rank"], w["address"], w["overflows_all"], w["overflows_last_12_months"], w["latest"]) for w in read("data/watchlist.csv")[:25]])
    + f"<p><a href='{REPO}/blob/main/data/watchlist.csv'>Download the top 100</a></p>")

areas = read("data/areas.csv")
waiting = [a for a in areas if a["status_fy2026"].startswith("Project in design")]
annual_url = annual["005-cd_annual_report_fy2026.pdf"]
areas_html = (f"<p>The city's FY2026 annual report lists these areas as having a project in design, with no approved deadline "
    f"(<a href='{annual_url}#page=24'>report p.24</a>). It says the plan was submitted on March 31, 2023 and is being discussed with EPA. "
    f"Inside their outlines we count <b>{sum(int(a['overflows']) for a in waiting)} overflows, "
    f"{sum(int(a['wet_weather']) for a in waiting)} of them attributed to wet weather</b>. Capacity areas have dashed amber outlines on the map. "
    "Overflows are placed by street address, so ones near an edge may be missed. Area 6 has no outline on the city layer.</p>"
    + table(["Area", "Status in FY2026 report", "Overflows since April 2021", "Wet weather", "Last 12 months"],
            [(a["area"], a["status_fy2026"], a["overflows"], a["wet_weather"], a["overflows_last_12_months"]) for a in areas]))
area_geo = json.load(open("data/cd_areas.geojson"))


# data for the "check a place" tool and the map controls
CAUSE_GROUPS = ["station_or_power", "blockage", "pipe_failure", "wet_weather", "other"]

def went(raw):
    """The city's Flow Location field: 0 contained on site, 1 storm sewer, 2 bayou/ditch/within 5 ft, 3 not stated."""
    for cell in raw.split(" | "):
        c = cell.lower().strip()
        if "not contained" in c:
            return 1
        if "contained" in c:
            return 0
        if "within 5" in c or "bayou/surface" in c or c == "drainage ditch":
            return 2
        if c.startswith("storm sewer") or ("cross" in c and "connection" in c):
            return 1
    return 3

raw_of = {(r["sso_id"], r["date"], r["address"]): r["raw"] for r in read("data/overflows.csv")}
went_all = Counter(went(raw_of[(r["sso_id"], r["date"], r["address"])]) for r in rows)
first_m, last_m = min(r["date"][:7] for r in rows), max(r["date"][:7] for r in rows)
TMONTHS, (yy, mm) = [], (int(first_m[:4]), int(first_m[5:]))
while f"{yy}-{mm:02d}" <= last_m:
    TMONTHS.append(f"{yy}-{mm:02d}")
    yy, mm = (yy + 1, 1) if mm == 12 else (yy, mm + 1)
month_i = {m: i for i, m in enumerate(TMONTHS)}
src_files = sorted({r["source_file"] for r in rows})
src_i = {f: i for i, f in enumerate(src_files)}
paddr, paddr_i, pcause, pcause_i, pts = [], {}, [], {}, []
for r in rows:
    if not r["lat"]:
        continue
    k = (r["sso_id"], r["date"], r["address"])
    a, c = " ".join(r["address"].split()), " ".join(r["cause"].split())
    if a not in paddr_i:
        paddr_i[a] = len(paddr)
        paddr.append(a)
    if c not in pcause_i:
        pcause_i[c] = len(pcause)
        pcause.append(c)
    gal = -2 if r["gallons"] == "" else -1 if r["zero_flag"] == "1" else round(float(r["gallons"]))
    pts.append([round(float(r["lat"]), 5), round(float(r["lon"]), 5), month_i[r["date"][:7]],
                CAUSE_GROUPS.index(cause_group(r["cause"], details[k].split(" / ")[0])), went(raw_of[k]),
                gal, src_i[r["source_file"]], int(r["page"]), paddr_i[a], int(r["date"][8:]), pcause_i[c]])

compared = {x["project_id"] for x in placebo}
ledger_by = {p["project_id"]: p for p in ledger}
area_proj = defaultdict(list)
for r in read("station_map.csv"):
    p = ledger_by.get(r["project_id"])
    if r["name_on_map"] and p:
        src = annual.get(p["latest_source_file"])
        area_proj[r["name_on_map"]].append([p["project_id"], project_name(p), p["status"], p["latest_listed_date"],
            p["months_after_deadline"], f"{src}#page={p['latest_page']}" if src else "", p["project_id"] in compared])

loc = {r["address"]: (float(r["lat"]), float(r["lon"])) for r in read("data/locations.csv") if r["lat"]}
top_places = [[int(r["rank_by_count"]), int(r["rank_by_gallons"]), r["address"], *loc.get(r["address"], (None, None)),
               int(r["count"]), round(float(r["gallons"]))] for r in rank]
watch_pts = [[int(w["rank"]), w["address"], *loc.get(w["address"], (None, None)), int(w["overflows_all"]),
              int(w["overflows_last_12_months"])] for w in read("data/watchlist.csv")]

def busiest(test):
    c = Counter(" ".join(r["address"].split()) for r in rows if r["lat"] and test(r))
    a = c.most_common(1)[0][0]
    r = next(r for r in rows if " ".join(r["address"].split()) == a and r["lat"])
    return a, c[a], float(r["lat"]), float(r["lon"])

suggest = []
by_count = sorted(rank, key=lambda r: int(r["rank_by_count"]))
for r in by_count[:2]:
    if r["address"] in loc:
        suggest.append([r["address"].title(), f"#{r['rank_by_count']} by number of overflows ({r['count']}), "
                        f"#{int(r['rank_by_gallons']):,} by reported gallons", *loc[r["address"]]])
ls06 = next((p for p in projects if p["project_id"] == "LS-06"), None)
if ls06:
    names = set(ls06["ls_names"].split(";"))
    a, n, la, lo = busiest(lambda r: r["area"] in names)
    suggest.append([f"Around the LS-06 stations", f"Listed complete {ls06['completion_date']}. Overflows nearby did not fall. "
                    f"Busiest address: {a.title()} ({n})", la, lo])
area1 = [f["geometry"] for f in area_geo["features"] if f["properties"]["CDAREANAME"] == "Area 1"]
if area1:
    a, n, la, lo = busiest(lambda r: any(in_geom(g, float(r["lon"]), float(r["lat"])) for g in area1))
    suggest.append(["Capacity Area 1", f"Project in design, no approved deadline. Busiest address: {a.title()} ({n})", la, lo])

validation = read("data/validation.csv")
total_problems = {r["source_file"] for r in validation if r["check"] in ("no_total", "total_mismatch")}
other_issues = [r for r in validation if r["check"] not in ("no_total", "total_mismatch")]
spot = read("data/spot_check.csv")
spot_ok = sum(all(r[k] == "1" for k in ("id_ok", "address_ok", "date_ok", "gallons_ok")) for r in spot)
with_point = sum(bool(r["lat"]) for r in rows)
placed = sum(bool(r["area"]) for r in rows)
n_ledger_rows = len(read("data/ledger_rows.csv"))


# deadline slip timeline: one row per project listed as finished late

def slip_svg(items):
    def points(h):
        out = []
        for part in h.split(" > "):
            fy, d = (x.strip() for x in part.split(":", 1))
            out.append((fy, d, date.fromisoformat(d) if len(d) == 10 else date(int(d), 12, 31)))
        return out
    rows_ = [(p, points(p["date_history"])) for p in items]
    lo = date(min(d.year for _, ps in rows_ for *_, d in ps), 1, 1)
    hi = date(max(d.year for _, ps in rows_ for *_, d in ps) + 1, 1, 1)
    W, L, RW, top, step = 900, 70, 150, 34, 38
    x = lambda d: L + (d - lo).days / (hi - lo).days * (W - L - RW)
    H = top + step * len(rows_) + 10
    s = [f"<svg class='slip' viewBox='0 0 {W} {H}' role='img' aria-label='How each late project deadline moved across annual reports'>"]
    for y in range(lo.year, hi.year + 1):
        xx = x(date(y, 1, 1))
        s.append(f"<line x1='{xx:.1f}' x2='{xx:.1f}' y1='{top - 14}' y2='{H - 6}' stroke='#e3e9f0'/>"
                 f"<text x='{xx + 4:.1f}' y='{top - 18}' font-size='12' fill='#5f6e83' font-family='IBM Plex Mono,monospace'>{y}</text>")
    for i, (p, ps) in enumerate(rows_):
        cy = top + 14 + i * step
        s.append(f"<g class='row'><text x='0' y='{cy + 4}' font-size='14' font-weight='600' fill='#0d2a52'>{p['project_id']}</text>")
        s.append(f"<line x1='{x(ps[0][2]):.1f}' x2='{x(ps[-1][2]):.1f}' y1='{cy}' y2='{cy}' stroke='#e8a297' stroke-width='3' stroke-linecap='round'/>")
        for j, (fy, d, dd) in enumerate(ps):
            last = j == len(ps) - 1
            fill = "#0d2a52" if last else ("#fff" if j == 0 else "#e8a297")
            s.append(f"<circle cx='{x(dd):.1f}' cy='{cy}' r='{7 if last or j == 0 else 5}' fill='{fill}' stroke='#0d2a52' stroke-width='2'>"
                     f"<title>{fy} report: {d}{' (listed complete)' if last else ''}</title></circle>")
        s.append(f"<text x='{W - RW + 12}' y='{cy + 4}' font-size='13' fill='#c63a2b' font-weight='600'>+{p['months_after_deadline']} month{'' if p['months_after_deadline'] == '1' else 's'}</text></g>")
    s.append("</svg>")
    key = ("<p class='sub' style='font-size:13px'>Open circle: first deadline shown. Pink: a later report's date. "
           "Navy: the date listed as complete.</p>")
    return "".join(s) + key

# slopegraph: rank by count (left) against rank by gallons (right, log scale)
def slope_svg(rank, n=15):
    top_ = sorted(rank, key=lambda r: int(r["rank_by_count"]))[:n]
    worst = max(int(r["rank_by_gallons"]) for r in rank)
    W, H, pad = 900, 560, 34
    xl, xr = 330, 640
    yl = lambda i: pad + i * (H - 2 * pad) / (n - 1)
    yr = lambda g: pad + log10(g) / log10(worst) * (H - 2 * pad)
    s = [f"<svg class='slope' viewBox='0 0 {W} {H}' role='img' aria-label='Top {n} places by number of overflows and their rank by gallons'>",
         f"<text x='{xl}' y='16' font-size='12' text-anchor='end' fill='#5f6e83' font-family='IBM Plex Mono,monospace'>Rank by number of overflows</text>",
         f"<text x='{xr}' y='16' font-size='12' fill='#5f6e83' font-family='IBM Plex Mono,monospace'>Rank by reported gallons</text>"]
    for g in (1, 10, 100, 1000):
        if g <= worst:
            s.append(f"<line x1='{xr}' x2='{xr + 8}' y1='{yr(g):.1f}' y2='{yr(g):.1f}' stroke='#9fb0c4'/>"
                     f"<text x='{xr + 12}' y='{yr(g) + 4:.1f}' font-size='11' fill='#5f6e83' font-family='IBM Plex Mono,monospace'>#{g:,}</text>")
    s.append(f"<line x1='{xr}' x2='{xr}' y1='{pad}' y2='{H - pad}' stroke='#9fb0c4'/>")
    for i, r in enumerate(top_):
        g = int(r["rank_by_gallons"])
        col = "#c63a2b" if g > 100 else "#0d2a52"
        s.append(f"<g class='row'><title>{escape(r['address'])}: {r['count']} overflows, {float(r['gallons']):,.0f} gallons recorded. "
                 f"#{r['rank_by_count']} by count, #{g:,} by gallons</title>"
                 f"<text x='{xl - 12}' y='{yl(i) + 4:.1f}' font-size='13' text-anchor='end'>#{r['rank_by_count']} {escape(r['address'].title())} "
                 f"<tspan fill='#5f6e83'>({r['count']})</tspan></text>"
                 f"<line x1='{xl}' x2='{xr}' y1='{yl(i):.1f}' y2='{yr(g):.1f}' stroke='{col}' stroke-width='2'/>"
                 f"<circle cx='{xl}' cy='{yl(i):.1f}' r='4' fill='#0d2a52'/><circle cx='{xr}' cy='{yr(g):.1f}' r='4' fill='{col}'/>"
                 f"<text x='{xr + 60}' y='{yr(g) + 4:.1f}' font-size='12' fill='{col}' font-weight='600'>#{g:,}</text></g>")
    s.append("</svg>")
    dropped = sum(int(r["rank_by_gallons"]) > 100 for r in top_)
    return (f"<p class='intro'><b>{dropped} of the {n} places with the most overflows rank below #100 by gallons.</b> "
            "Red lines fall outside the gallon top 100. Hover a line for the numbers.</p>" + "".join(s))

watch_line = (f"Places were ranked using only overflows before {repeat_mod.TEST:%B %Y}. {test['hits_in_top']} of the top {test['top']} "
              f"overflowed again in the next 12 months, against {float(test['base_rate']):.0%} of all known addresses.")

# front page: skyline, the "follow the promise" chart, the waiting areas card and the lift station ledger

def skyline_svg():
    """Hero scene: a Houston street cut away to show the sewer under it. Skyline, traffic, houses with their sewer
    lines, the main, a lift station, and one overflow running down the gutter into a storm drain and the bayou.
    Drawn from a fixed seed so every build is the same. Motion stops for people who ask for reduced motion."""
    import random
    from math import exp
    rnd, W, H = random.Random(11), 1440, 384
    F = 330                                # lowest drawn part; below is plain soil the figures strip overlaps
    G, ROAD, SOIL = 150, 156, 186          # building base, road top, road bottom / soil top
    MAIN, MAIN_H = 266, 22                 # sanitary main
    STORM = 214                            # storm drain centre line
    BAYOU = 1262                           # bayou starts here
    LS = 1150                              # lift station

    def layer(color, cx, spread, base, peak, wmin, wmax, gap, x0=-10, x1=W, tops=False):
        out, x = [], x0
        while x < x1:
            w = rnd.randint(wmin, wmax)
            h = int(base * rnd.uniform(.5, 1.1) + peak * exp(-((x + w / 2 - cx) / spread) ** 2) * rnd.uniform(.6, 1))
            out.append(f"<rect x='{x}' y='{G - h}' width='{w}' height='{h + 2}'/>")
            if tops and h > 70:
                k = rnd.random()
                if k < .3:
                    out.append(f"<rect x='{x + w * .2:.0f}' y='{G - h - 12}' width='{w * .6:.0f}' height='14'/>")
                elif k < .5:
                    out.append(f"<rect x='{x + w / 2 - 1:.0f}' y='{G - h - 26}' width='2' height='28'/>")
                elif k < .7:
                    out.append(f"<polygon points='{x},{G - h} {x + w},{G - h - 16} {x + w},{G - h}'/>")
            x += w + rnd.randint(0, gap)
        return f"<g fill='{color}'>{''.join(out)}</g>"

    def car(color, length=44, bus=False):
        if bus:
            return (f"<rect x='0' y='-16' width='{length}' height='14' rx='3' fill='{color}'/>"
                    + "".join(f"<rect x='{6 + i * 11}' y='-13' width='7' height='5' rx='1' fill='#e9f3fb'/>" for i in range(int((length - 10) / 11)))
                    + f"<circle cx='9' cy='-1' r='3' fill='#1f2833'/><circle cx='{length - 9}' cy='-1' r='3' fill='#1f2833'/>")
        return (f"<path d='M2 -4 Q2 -10 8 -10 L{length * .28:.0f} -10 L{length * .38:.0f} -17 L{length * .72:.0f} -17 "
                f"L{length * .84:.0f} -10 L{length - 4} -10 Q{length} -10 {length} -5 L{length} -3 L2 -3 Z' fill='{color}'/>"
                f"<path d='M{length * .41:.0f} -15 L{length * .7:.0f} -15 L{length * .79:.0f} -10.5 L{length * .33:.0f} -10.5 Z' fill='#e9f3fb' opacity='.9'/>"
                f"<circle cx='{length * .22:.0f}' cy='-2' r='3.2' fill='#1f2833'/><circle cx='{length * .78:.0f}' cy='-2' r='3.2' fill='#1f2833'/>"
                f"<rect x='{length - 3}' y='-8' width='3' height='2' fill='#ffd66b'/>")

    def house(x, w, roof, wall):
        h = 26 + (x * 7) % 10
        return (f"<rect x='{x}' y='{G - h}' width='{w}' height='{h}' fill='{wall}'/>"
                f"<polygon points='{x - 4},{G - h} {x + w / 2},{G - h - 18} {x + w + 4},{G - h}' fill='{roof}'/>"
                f"<rect x='{x + w * .2:.0f}' y='{G - h + 8}' width='8' height='8' fill='#e9f3fb'/>"
                f"<rect x='{x + w * .6:.0f}' y='{G - 14}' width='8' height='14' fill='{roof}'/>")

    def tree(x, s=1):
        return (f"<rect x='{x - 1.5}' y='{G - 14 * s}' width='3' height='{14 * s}' fill='#6b5a45'/>"
                f"<circle cx='{x}' cy='{G - 18 * s}' r='{9 * s}' fill='#4f9467'/><circle cx='{x - 5 * s}' cy='{G - 13 * s}' r='{6 * s}' fill='#5ea877'/>")

    def manhole(x, overflow=False):
        shaft = (f"<rect x='{x - 9}' y='{SOIL}' width='18' height='{MAIN - SOIL}' fill='#a6adb8'/>"
                 f"<rect x='{x - 6}' y='{SOIL}' width='12' height='{MAIN - SOIL}' fill='#6d7480'/>"
                 + "".join(f"<rect x='{x - 4}' y='{y}' width='8' height='1.6' fill='#c3ccd8'/>" for y in range(SOIL + 8, MAIN - 2, 9)))
        cover = f"<ellipse cx='{x}' cy='{ROAD + 22}' rx='11' ry='3' fill='#232c38'/><ellipse cx='{x}' cy='{ROAD + 21.5}' rx='8' ry='1.8' fill='#3d4757'/>"
        if not overflow:
            return shaft + cover
        drops = "".join(f"<circle class='drop d{i}' cx='{x + dx}' cy='{ROAD + 20}' r='{r}' fill='#c0392b'/>"
                        for i, (dx, r) in enumerate([(-4, 2.4), (3, 2), (0, 2.8), (6, 1.8)]))
        rise = (f"<rect x='{x - 6}' y='{SOIL}' width='12' height='{MAIN - SOIL}' fill='url(#riseG)'/>")
        puddle = f"<ellipse class='puddle' cx='{x + 6}' cy='{ROAD + 22}' rx='22' ry='3.5' fill='#c0392b' opacity='.55'/>"
        return shaft + rise + cover + puddle + drops

    # ground, road, soil
    soil = (f"<rect x='0' y='{SOIL}' width='{W}' height='{H - SOIL}' fill='url(#soilG)'/>"
            + "".join(f"<ellipse cx='{rnd.randint(0, W)}' cy='{rnd.randint(SOIL + 8, H - 4)}' rx='{rnd.uniform(1.5, 4):.1f}' ry='{rnd.uniform(1, 2.5):.1f}' fill='#a8957a' opacity='.55'/>" for _ in range(140))
            + "".join(f"<path d='M0 {y} Q360 {y + 6} 720 {y} T1440 {y}' stroke='#c4b394' stroke-width='1' fill='none' opacity='.7'/>" for y in (232, 300)))
    road = (f"<rect x='0' y='{G}' width='{W}' height='{ROAD - G}' fill='#c3ccd8'/>"                 # sidewalk
            f"<rect x='0' y='{ROAD}' width='{W}' height='{SOIL - ROAD}' fill='#3a4656'/>"
            f"<rect x='0' y='{ROAD}' width='{W}' height='2' fill='#8a96a8'/>"
            f"<line x1='0' y1='{ROAD + 13}' x2='{W}' y2='{ROAD + 13}' stroke='#f2c14e' stroke-width='1.6' stroke-dasharray='18 14'/>"
            f"<rect x='0' y='{SOIL - 3}' width='{W}' height='3' fill='#2a3441'/>")
    # bayou under a bridge on the right
    bayou = (f"<path d='M{BAYOU} {SOIL} C{BAYOU + 20} {SOIL + 46} {BAYOU + 60} {SOIL + 70} {BAYOU + 110} {SOIL + 72} L{W} {SOIL + 72} L{W} {SOIL} Z' fill='#cfe7f6'/>"
             f"<path d='M{BAYOU + 6} {SOIL + 18} C{BAYOU + 26} {SOIL + 52} {BAYOU + 62} {SOIL + 68} {BAYOU + 110} {SOIL + 68} L{W} {SOIL + 68} L{W} {SOIL + 18} Z' fill='#5aa9dc'/>"
             f"<path class='ripple' d='M{BAYOU + 14} {SOIL + 26} L{W} {SOIL + 26} M{BAYOU + 28} {SOIL + 40} L{W} {SOIL + 40} M{BAYOU + 50} {SOIL + 54} L{W} {SOIL + 54}' stroke='#d9eefb' stroke-width='1.4' stroke-dasharray='10 16' fill='none'/>"
             + "".join(f"<rect x='{x}' y='{SOIL}' width='8' height='70' fill='#9aa3b0'/>" for x in (BAYOU + 60, BAYOU + 150))
             + f"<text x='{BAYOU + 120}' y='{SOIL + 13}' class='lab'>bayou</text>")
    # storm drain: curb inlet, pipe, outfall into the bayou
    inlet = 980
    storm = (f"<rect x='{inlet - 10}' y='{ROAD - 1}' width='20' height='4' fill='#1f2833'/>"
             f"<rect x='{inlet - 5}' y='{SOIL}' width='10' height='{STORM - SOIL}' fill='#8fb9dd'/>"
             f"<rect x='{inlet - 5}' y='{STORM - 6}' width='{BAYOU + 14 - inlet + 5}' height='12' rx='6' fill='#8fb9dd'/>"
             f"<rect x='{inlet - 3}' y='{STORM - 4}' width='{BAYOU + 14 - inlet + 1}' height='8' rx='4' fill='#3c7fb8'/>"
             f"<path class='flow redflow' d='M{inlet} {STORM} L{BAYOU + 16} {STORM}' stroke='#e4796c' stroke-width='3' stroke-dasharray='6 10' fill='none'/>"
             f"<text x='{inlet + 20}' y='{STORM - 10}' class='lab'>storm drain</text>"
             f"<path class='spill' d='M{BAYOU + 16} {STORM} q10 2 14 14' stroke='#c0392b' stroke-width='2.4' fill='none' stroke-linecap='round'/>")
    # gutter run from the overflowing manhole to the inlet
    spot = 640
    gutter = f"<path class='flow redflow' d='M{spot + 20} {ROAD + 4} L{inlet - 8} {ROAD + 4}' stroke='#c0392b' stroke-width='2.4' stroke-dasharray='8 8' fill='none' stroke-linecap='round'/>"
    # sanitary main with a rebuilt (green) section, flowing to the lift station
    main = (f"<rect x='-10' y='{MAIN}' width='{LS + 10}' height='{MAIN_H}' rx='{MAIN_H / 2}' fill='#8a96a8'/>"
            f"<rect x='300' y='{MAIN}' width='260' height='{MAIN_H}' fill='#1d7f49'/>"
            f"<rect x='-10' y='{MAIN + 5}' width='{LS + 10}' height='{MAIN_H - 10}' rx='6' fill='#5a4d3a'/>"
            f"<path class='flow' d='M-10 {MAIN + MAIN_H / 2} L{LS} {MAIN + MAIN_H / 2}' stroke='#9c8a68' stroke-width='3' stroke-dasharray='14 12' fill='none'/>"
            + "".join(f"<rect x='{x}' y='{MAIN - 2}' width='5' height='{MAIN_H + 4}' rx='1' fill='#6d7787'/>" for x in range(40, LS, 120))
            + f"<text x='24' y='{MAIN + MAIN_H + 16}' class='lab'>sanitary sewer main</text>"
            f"<text x='330' y='{MAIN + MAIN_H + 16}' class='lab' fill='#1d7f49'>rebuilt pipe</text>")
    # houses on the left with the private lines that join the main
    homes = [(28, 46, '#16386a', '#e3e9f1'), (104, 52, '#1b8fd2', '#f4f6f9'), (186, 44, '#0d2a52', '#e8eef5')]
    laterals = "".join(f"<path d='M{x + w * .8:.0f} {G} L{x + w * .8:.0f} {SOIL + 18} L{x + w * .8 + 60:.0f} {MAIN + 4}' stroke='#a6adb8' stroke-width='5' fill='none' stroke-linejoin='round'/>"
                       for x, w, *_ in homes)
    houses = "".join(house(*h) for h in homes)
    # lift station: small building above, wet well below, force main on to the plant
    lift = (f"<rect x='{LS}' y='{G - 30}' width='64' height='30' fill='#e3e9f1'/><rect x='{LS - 3}' y='{G - 34}' width='70' height='5' fill='#16386a'/>"
            f"<rect x='{LS + 26}' y='{G - 16}' width='12' height='16' fill='#16386a'/>"
            f"<text x='{LS + 32}' y='{G - 40}' class='lab' text-anchor='middle'>lift station</text>"
            f"<rect x='{LS - 6}' y='{SOIL}' width='76' height='{F - SOIL - 8}' fill='#a6adb8'/>"
            f"<rect x='{LS}' y='{SOIL}' width='64' height='{F - SOIL - 14}' fill='#6d7480'/>"
            f"<rect x='{LS}' y='{MAIN + 4}' width='64' height='{F - MAIN - 18}' fill='#5a4d3a'/>"
            f"<path class='surface' d='M{LS} {MAIN + 4} q8 -3 16 0 t16 0 t16 0 t16 0' stroke='#9c8a68' stroke-width='2' fill='none'/>"
            f"<g class='pump' style='transform-origin:{LS + 32}px {F - 30}px'><circle cx='{LS + 32}' cy='{F - 30}' r='9' fill='#16386a'/>"
            f"<path d='M{LS + 32} {F - 37} L{LS + 32} {F - 23} M{LS + 25} {F - 30} L{LS + 39} {F - 30}' stroke='#c3ccd8' stroke-width='2'/></g>"
            f"<rect x='{LS + 64}' y='{F - 36}' width='{W - LS - 64}' height='10' rx='5' fill='#8a96a8'/>"
            f"<path class='flow' d='M{LS + 64} {F - 31} L{W} {F - 31}' stroke='#9c8a68' stroke-width='2.4' stroke-dasharray='10 10' fill='none'/>"
            f"<text x='{W - 12}' y='{F - 42}' class='lab' text-anchor='end'>to the treatment plant</text>")
    # traffic: two lanes, opposite directions
    east = [("#ffffff", 44, 0, 23), ("#1b8fd2", 46, -9, 23), ("#e8a33d", 88, -15, 23)]
    west = [("#0d2a52", 44, 0, 19), ("#c3ccd8", 42, -7, 19), ("#d4695a", 46, -13, 19)]
    cars = ("".join(f"<g class='car east' style='animation-duration:{d}s;animation-delay:{delay}s'><g transform='translate(0 {ROAD + 25})'>{car(c, L, bus=L > 60)}</g></g>"
                    for c, L, delay, d in east)
            + "".join(f"<g class='car west' style='animation-duration:{d}s;animation-delay:{delay}s'><g transform='translate(0 {ROAD + 12}) scale(-1 1)'>{car(c, L)}</g></g>"
                      for c, L, delay, d in west))
    clouds = "".join(f"<g class='cloud' style='animation-duration:{d}s;animation-delay:{dl}s' fill='#ffffff' opacity='.85'>"
                     f"<ellipse cx='0' cy='{y}' rx='38' ry='9'/><ellipse cx='-14' cy='{y - 6}' rx='16' ry='9'/><ellipse cx='10' cy='{y - 8}' rx='18' ry='11'/></g>"
                     for y, d, dl in ((34, 140, -30), (62, 190, -120), (22, 160, -80)))
    style = ("<style>"
             ".lab{font:500 11px var(--mono,ui-monospace,monospace);fill:#3d5068}"
             ".car{animation:east linear infinite}.car.west{animation-name:west}"
             "@keyframes east{from{transform:translateX(-140px)}to{transform:translateX(1580px)}}"
             "@keyframes west{from{transform:translateX(1580px)}to{transform:translateX(-140px)}}"
             ".cloud{animation:drift linear infinite}@keyframes drift{from{transform:translateX(-80px)}to{transform:translateX(1520px)}}"
             ".flow{animation:flow 1.6s linear infinite}.redflow{animation-duration:1.1s}@keyframes flow{to{stroke-dashoffset:-26}}"
             ".ripple{animation:flow 3s linear infinite}"
             ".drop{animation:bubble 1.8s ease-out infinite}.d1{animation-delay:-.45s}.d2{animation-delay:-.9s}.d3{animation-delay:-1.35s}"
             "@keyframes bubble{0%{transform:translateY(0);opacity:0}15%{opacity:1}100%{transform:translateY(-14px);opacity:0}}"
             ".puddle{animation:pool 3.6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}@keyframes pool{50%{transform:scaleX(1.18)}}"
             ".pump{animation:spin 2.4s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}"
             ".surface{animation:flow 2.4s linear infinite;stroke-dasharray:4 4}"
             "@media (prefers-reduced-motion:reduce){.car,.cloud,.flow,.ripple,.drop,.puddle,.pump,.surface{animation:none}.drop{opacity:.8}}"
             "</style>")
    defs = ("<defs>"
            "<linearGradient id='soilG' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#ddd0b8'/><stop offset='1' stop-color='#bba886'/></linearGradient>"
            f"<linearGradient id='riseG' x1='0' y1='1' x2='0' y2='0'><stop offset='0' stop-color='#5a4d3a'/><stop offset='1' stop-color='#c0392b'/></linearGradient>"
            "</defs>")
    return (f"<svg class='skyline' viewBox='0 0 {W} {H}' preserveAspectRatio='xMidYMax slice' aria-hidden='true' focusable='false'>"
            + style + defs + clouds
            + layer("#d3e4f3", 760, 520, 46, 70, 26, 58, 4)
            + layer("#a9cbe9", 760, 300, 28, 112, 22, 46, 10, tops=True)
            + layer("#1b8fd2", 760, 150, 10, 140, 20, 38, 18, x0=250, x1=BAYOU - 120, tops=True)
            + soil + bayou + laterals + houses
            + "".join(tree(x, s) for x, s in ((262, 1), (420, .9), (560, 1.1), (860, 1), (1080, .9)))
            + lift + road + storm + main
            + manhole(330) + manhole(spot, overflow=True) + manhole(900)
            + gutter + cars
            + f"<text x='{spot}' y='{ROAD - 12}' class='lab' text-anchor='middle' fill='#c0392b'>overflow</text>"
            + "</svg>")

follow = []
for pid in sorted({x["project_id"] for x in placebo}):
    p = next(x for x in projects if x["project_id"] == pid)
    group = {n for n in p["ls_names"].split(";") if n}
    here = [r for r in rows if r["area"] in group]
    n_m, g_m = Counter(r["date"][:7] for r in here), Counter()
    for r in here:
        if r["zero_flag"] != "1" and r["gallons"]:
            g_m[r["date"][:7]] += float(r["gallons"])
    other = Counter(r["date"][:7] for r in rows if r["area"] and r["area"] not in group)
    v, line, _ = verdict(pid)
    follow.append({"id": pid, "name": project_name(ledger_by[pid]) if pid in ledger_by else "; ".join(sorted(group)),
                   "d": month_i[p["completion_date"][:7]], "n": [n_m[m] for m in TMONTHS],
                   "g": [round(g_m[m]) for m in TMONTHS], "e": [other[m] for m in TMONTHS],
                   "z": sum(r["zero_flag"] == "1" for r in here), "test": f"Random-group test: {v} {line}"})

top_wait = max(int(a["overflows"]) for a in waiting)
waiting_html = ("<p><span class='chip wait'>Project in design, no approved deadline</span></p>"
    "<p class='sub' style='font-size:14px'>Overflows since April 2021 inside each capacity area the FY2026 annual report lists this way.</p>"
    "<ul class='waitlist'>" + "".join(
        f"<li><b>Area {escape(a['area'])}</b><span class='bt' title='{a['overflows_last_12_months']} in the last 12 months'>"
        f"<i style='width:{100 * int(a['overflows']) / top_wait:.0f}%'></i></span><span class='n'>{a['overflows']}</span></li>"
        for a in sorted(waiting, key=lambda a: -int(a["overflows"])))
    + f"</ul><p class='fine'>The report says the plan was submitted on March 31, 2023 and is being discussed with EPA. "
    f"<a class='src' href='{annual_url}#page=24'>p.24</a> · <a href='#areas'>All capacity areas</a></p>")

def quarter(m):
    return f"{m[:4]} Q{(int(m[5:7]) - 1) // 3 + 1}"
QUARTERS = list(dict.fromkeys(quarter(m) for m in TMONTHS))
if sum(quarter(m) == QUARTERS[-1] for m in TMONTHS) < 3:
    QUARTERS.pop()  # a partial quarter would look like a drop
on_map = defaultdict(set)
for r in read("station_map.csv"):
    if r["name_on_map"]:
        on_map[r["project_id"]].add(r["name_on_map"])
area_q = Counter((r["area"], quarter(r["date"][:7])) for r in rows if r["area"])

def spark(values, mark=None):
    W, H, top = 132, 32, max(max(values), 1)
    pts = [(i * (W - 6) / (len(values) - 1) + 3, H - 4 - v * (H - 10) / top) for i, v in enumerate(values)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    m = ""
    if mark is not None:
        m = f"<line x1='{pts[mark][0]:.1f}' x2='{pts[mark][0]:.1f}' y1='2' y2='{H - 2}' stroke='#1d7f49' stroke-width='1.5' stroke-dasharray='3 2'/>"
    busiest = max(range(len(values)), key=lambda i: values[i])
    label = (f"Overflows per quarter, {QUARTERS[0]} to {QUARTERS[-1]}: {sum(values)} in all, "
             f"most in {QUARTERS[busiest]} ({values[busiest]}), {values[-1]} in {QUARTERS[-1]}")
    return (f"<svg class='spark' width='{W}' height='{H}' viewBox='0 0 {W} {H}' role='img' aria-label='{label}'>{m}"
            f"<polyline points='{line}' fill='none' stroke='#0d2a52' stroke-width='1.5' stroke-linejoin='round'/>"
            f"<circle cx='{pts[-1][0]:.1f}' cy='{pts[-1][1]:.1f}' r='2.5' fill='#c63a2b'/></svg>")

ls_rows = []
for p in ledger:
    pid = p["project_id"]
    year = p["latest_listed_date"][:4]
    if not pid.startswith("LS") or (p["status"] == "Complete" and not (year.isdigit() and year >= "2024")):
        continue
    names = on_map.get(pid, set())
    if names:
        vals = [sum(area_q[(a, q)] for a in names) for q in QUARTERS]
        full = len(p["latest_listed_date"]) == 10 and p["status"] == "Complete"
        mark = QUARTERS.index(quarter(p["latest_listed_date"][:7])) if full and quarter(p["latest_listed_date"][:7]) in QUARTERS else None
        trend = spark(vals, mark)
    else:
        trend = "<small>stations not on the city map</small>"
    e = evidence.get(pid)
    last12 = e["overflows_last_12_months"] if e and e["overflows_last_12_months"] != "" else "not mapped"
    after = p["months_after_deadline"]
    after = f"<span class='chip bad'>+{after} month{'' if after == '1' else 's'}</span>" if after not in ("", "0") else ("0" if after == "0" else "<small>none listed</small>")
    src = annual.get(p["latest_source_file"])
    src = f"<a class='src' href='{escape(src)}#page={p['latest_page']}'>p.{p['latest_page']}</a>" if src else ""
    ls_rows.append(f"<tr><td><b>{pid}</b><br><small>{escape(project_name(p))}</small></td><td>{status_chip(p['status'])}</td>"
                   f"<td class='num'>{escape(p['latest_listed_date'])}</td><td>{after}</td><td>{trend}</td><td class='num'>{last12}</td><td>{src}</td></tr>")
ls_ledger = ("<div class='card' style='padding:8px 8px 16px'><div class='table-scroll'><table class='ledger'><tr><th>Project and stations</th><th>Status</th><th>Listed date</th>"
             f"<th>After first deadline</th><th>Overflows by quarter</th><th>Last 12 months</th><th>Source</th></tr>{''.join(ls_rows)}</table></div>"
             f"<div class='seeall' style='padding:0 12px'><span class='fine' style='margin:0'>Dashed green line: the quarter the project was listed complete. Red dot: the latest full quarter.</span>"
             f"<a class='btn btn-ghost btn-sm' href='ledger.html'>All {len(ledger)} projects</a></div></div>")

for key, value in {
    "@SKYLINE@": skyline_svg(), "@FOLLOW@": js({"p": follow}), "@WAITING@": waiting_html, "@LSLEDGER@": ls_ledger,
    "@AREAS@": areas_html, "@CDGEO@": js(area_geo),
    "@WATCH@": watch_html,
    "@LEDGER@": ledger_summary,
    "@TOTAL@": f"{total:,}", "@ZPCT@": f"{zero / total:.1%}",
    "@YEARS@": table(["Year (2021 from April, 2026 to October)", "Overflows", "Volume not calculated", "Share"], year_rows),
    "@CARDS@": "".join(cards), "@BYCOUNT@": ranked("rank_by_count"), "@BYGAL@": ranked("rank_by_gallons"),
    "@WHY@": markdown("docs/importance.md", skip=("Who else works on this", "What we add")),  # both covered in the "Only here" section
    "@PLACED@": f"{placed:,}", "@REPO@": REPO, "@CITY@": CITY,
    "@ADDR@": js(addresses),
    "@GEO@": js({"type": "FeatureCollection", "features": features}), "@URLS@": js(urls),
    "@NREPORTS@": str(len(urls)), "@NOTKEPT@": f"{(went_all[1] + went_all[2]) / total:.0%}",
    "@LATE@": str(len(late)), "@NLEDGER@": str(len(ledger)),
    "@TOTALSOK@": f"{len(urls) - len(total_problems)} of {len(urls)}", "@SPOTOK@": f"{spot_ok} of {len(spot)}",
    "@LEDGERROWS@": str(n_ledger_rows),
    "@CDSTATUS@": js({a["area"]: a["status_fy2026"] for a in areas}), "@PTS@": js(pts), "@PADDR@": js(paddr),
    "@PCAUSE@": js(pcause), "@SRC@": js(src_files), "@MONTHS@": js(TMONTHS), "@AREAPROJ@": js(area_proj),
    "@TOP@": js(top_places), "@WATCHPTS@": js(watch_pts), "@SUGGEST@": js(suggest),
    "@UNPLACED@": str(total - with_point),
    "@NANNUAL@": str(len(annual)), "@WATCHLINE@": watch_line, "@SLIP@": slip_svg(late), "@SLOPE@": slope_svg(rank),
}.items():
    page = page.replace(key, value)
os.makedirs("docs", exist_ok=True)
open("docs/index.html", "w", encoding="utf-8").write(shell(page, "index", full=True))
print(len(features), "areas,", len(page) // 1024, "KB")

# one page per compared project, and a printable brief
STYLE = ("<meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
         "<style>main.page svg{width:100%;height:auto}.crumb{font-size:14px;color:var(--muted);margin:0 0 12px}"
         "main.page p.big,main.page>p{max-width:76ch}</style>")

def write(path, html, active):
    open(path, "w", encoding="utf-8").write(shell("<!doctype html>" + html, active))

def link(e):
    url = urls.get(e["source_file"])
    return f"<a href='{escape(url)}#page={e['page']}'>report p.{e['page']}</a>" if url else escape(f"{e['source_file']} p.{e['page']}")

MONTHS = [f"{y}-{m:02d}" for y in range(2021, 2027) for m in range(1, 13) if "2021-04" <= f"{y}-{m:02d}" <= "2026-10"]

def chart(events, done):
    counts = Counter(e["date"][:7] for e in events)
    top_n, w = max(counts.values()), 800 / len(MONTHS)
    bars = "".join(f"<rect x='{i * w:.1f}' y='{150 - counts[m] * 140 / top_n:.1f}' width='{w - 2:.1f}' "
                   f"height='{counts[m] * 140 / top_n:.1f}' rx='1' fill='{'#c63a2b' if m > done[:7] else '#9fb0c4'}'>"
                   f"<title>{m}: {counts[m]}</title></rect>" for i, m in enumerate(MONTHS))
    x = (MONTHS.index(done[:7]) + 0.5) * w
    years = "".join(f"<text x='{MONTHS.index(f'{y}-01') * w:.1f}' y='168' font-size='12' fill='#5f6e83' font-family='IBM Plex Mono,monospace'>{y}</text>" for y in range(2022, 2027))
    return (f"<svg viewBox='0 0 800 175' role='img' aria-label='Overflows per month'>{bars}{years}"
            f"<line x1='{x:.1f}' x2='{x:.1f}' y1='0' y2='150' stroke='#1d7f49' stroke-width='2' stroke-dasharray='5 4'/>"
            f"<text x='0' y='12' font-size='12' fill='#5f6e83'>Tallest bar: {top_n}</text></svg>")


def move_date(events, group, done):
    """Slider: shift the completion month and recount 12 whole months each side, here and in all other areas."""
    here = Counter(e["date"][:7] for e in events)
    other = Counter(r["date"][:7] for r in rows if r["area"] and r["area"] not in group)
    data = js({"m": MONTHS, "a": [here[m] for m in MONTHS], "e": [other[m] for m in MONTHS], "d": MONTHS.index(done[:7])})
    return ("<h2>Move the date</h2><p>The city's completion date is unconfirmed. Drag it to see whether the change holds. "
            "Each side counts 12 whole calendar months, not counting the completion month. A change that appears at only one date deserves suspicion.</p>"
            "<p><input type='range' id='shift' min='-12' max='12' value='0' style='width:100%;max-width:520px' aria-label='Months to shift the completion date'> "
            "<output id='shiftl' style='font-weight:600'></output></p><div id='shiftr' aria-live='polite' style='font-size:17px'></div>"
            "<script>const S=" + data + ";const sum=(a,i,j)=>a.slice(Math.max(i,0),j).reduce((x,y)=>x+y,0);"
            "const pct=(b,a)=>b?(a>=b?'+':'')+Math.round(100*(a-b)/b)+'%':'n/a';"
            "function up(){const s=+document.getElementById('shift').value,d=S.d+s;"
            "document.getElementById('shiftl').textContent=(s===0?'Date as listed: ':(s>0?s+' months later: ':-s+' months earlier: '))+S.m[Math.min(Math.max(d,0),S.m.length-1)];"
            "const r=document.getElementById('shiftr');if(d-12<0||d+13>S.m.length){r.innerHTML='Not enough months of records on one side for this date.';return}"
            "const b=sum(S.a,d-12,d),a=sum(S.a,d+1,d+13),eb=sum(S.e,d-12,d),ea=sum(S.e,d+1,d+13);"
            "r.innerHTML=`<b>These areas: ${b} before, ${a} after (${pct(b,a)}).</b> All other areas: ${eb.toLocaleString()} before, ${ea.toLocaleString()} after (${pct(eb,ea)}).`}"
            "document.getElementById('shift').addEventListener('input',up);up()</script>")

for p in projects:
    pid, group = p["project_id"], {n for n in p["ls_names"].split(";") if n}
    events = sorted((r for r in rows if r["area"] in group), key=lambda r: r["date"], reverse=True)
    if not events:
        continue
    body = (f"<title>{pid} overflows</title>{STYLE}<p class='crumb'><a href='index.html#projects'>Completed projects</a> / {pid}</p>"
            f"<h1>{pid}: reported complete {p['completion_date']}</h1><p>Stations: {escape('; '.join(sorted(group)))}.</p>"
            + check(pid) + "<h2>Overflows per month</h2><p>The dashed green line marks the reported completion. Red bars are later months. "
            "A change does not show that the project caused it.</p>" + chart(events, p["completion_date"])
            + move_date(events, group, p["completion_date"])
            + "<h2>Every overflow in these areas</h2>"
            + "<div class='table-scroll'><table><tr><th>Date</th><th>Address</th><th>Cause</th><th>Gallons</th><th>Source</th></tr>"
            + "".join(f"<tr><td>{e['date']}</td><td>{escape(e['address'])}</td><td>{escape(e['cause'])}</td>"
                      f"<td>{'not calculated' if e['zero_flag'] == '1' else escape(e['gallons'])}</td><td>{link(e)}</td></tr>" for e in events)
            + "</table></div>")
    write(f"docs/project-{pid}.html", body, "project")

summary = []
for p in projects:
    got = [x for x in placebo if x["project_id"] == p["project_id"]]
    if not got:
        summary.append((p["project_id"], p["completion_date"], "not compared: stations not on city map", "", ""))
        continue
    x = got[-1]
    share = float(x["share_of_random_groups_as_extreme"])
    summary.append((p["project_id"], p["completion_date"], f"{x['before']} to {x['after']}",
                    f"{round(int(x['window_days']) / 30.44)} months each side", "under 0.1%" if share < 0.001 else f"{share:.0%}"))
# Strictly one letter page on print: tight margins, 8.5-9.5pt type, nothing split across the page.
BRIEF_PRINT = ("<style>@media print{@page{size:letter;margin:.3in}"
               "html,body{font-size:9pt;line-height:1.22;max-width:none;margin:0;padding:0}"
               "h1{font-size:12.5pt;margin:0 0 3pt}h2{font-size:9.5pt;margin:5pt 0 2pt;break-after:avoid;page-break-after:avoid}"
               "p,li{margin:1.5pt 0}ul{margin:1.5pt 0;padding-left:13pt}"
               "table{font-size:8.5pt;margin:2pt 0}td,th{padding:.5pt 4pt}"
               "h1,h2,p,ul,li,table,tr{break-inside:avoid;page-break-inside:avoid}}</style>")
brief = (f"<title>Houston overflow follow-through: summary</title>{STYLE}{BRIEF_PRINT}"
         "<h1>Houston sewage overflows: follow-through summary</h1>"
         f"<p>{total:,} overflows in the city's monthly reports, April 2021 to October 2026. {zero / total:.1%} have no calculated volume.</p>"
         "<h2>The promise ledger</h2>"
         + f"<p>{len(ledger)} numbered projects in six city annual reports. {len(late)} are listed as completed after the deadline first shown for them, allowing for extensions we found. This is not a finding of violation.</p>"
         + table(["Project", "Deadline first listed", "Listed complete", "Months after"],
                 [(p["project_id"], p["deadline_first_listed"], p["latest_listed_date"], p["months_after_deadline"]) for p in late])
         + "<p>LS-22 (six stations) is listed for 2026 and was still shown as in progress on June 30, 2026.</p>"
         "<h2>Completed projects: overflows before and after</h2>"
         + table(["Project", "Reported complete", "Overflows before and after", "Window", "Random groups as extreme"], summary)
         + "<p>A small share means the change is unusual compared with other stations. It does not show what caused it. None of the overflows around the LS-06 stations was attributed to a pump, lift station or power problem, so these counts do not test whether that work succeeded.</p>"
         "<h2>Questions to ask the city</h2><ul>"
         "<li>Is LS-22 on track to finish in 2026?</li>"
         "<li>What explains the rise in pipe and blockage overflows around the LS-06 stations after February 2025?</li>"
         "<li>What checks confirm that a completed project reduced overflows?</li>"
         "<li>Why has the share of overflows with no calculated volume risen since 2021?</li></ul>"
         "<h2>Limits</h2><ul><li>Some listed stations are not on the city boundary map.</li>"
         f"<li>{sum(not r['area'] for r in rows):,} overflows could not be placed in a station area.</li>"
         "<li>Counts are reported overflows. Reporting practice may change.</li></ul>"
         f"<p>Data and code: <a href='{REPO}'>{REPO}</a> · <a href='methods.html'>Methods and limits</a></p>")
write("docs/brief.html", brief, "brief")
print("project pages and brief written")

write("docs/ledger.html", ledger_page.replace("{STYLE}", STYLE), "ledger")
print("ledger page written")

# methods and limits page, and a Spanish version of the brief. Numbers come from the CSVs.

def ul(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"

locations = Counter(r["match_status"] for r in read("data/locations.csv"))
n_polygons = len(json.load(open("data/boundaries.geojson"))["features"])
tested = sorted({x["project_id"] for x in placebo})
not_mapped = [p["project_id"] for p in projects if not p["ls_names"]]
clinton = {r["year"]: r for r in read("data/clinton_check.csv") if r["radius_km"] == "1.0"} if os.path.exists("data/clinton_check.csv") else {}
DD = f"{REPO}/blob/main/docs/data_dictionary.md"

methods = (f"<html lang='en'><title>Methods and limits</title>{STYLE}<p class='eyebrow'>How this was built</p>"
    "<h1>Methods and limits</h1>"
    "<p>How the dataset and every result on this site were built, how we checked them, and what they cannot show. "
    f"All code and data are public: <a href='{REPO}'>{REPO}</a>. Run <code>python run_all.py</code> to rebuild everything from the city's files.</p>"

    "<h2>Sources</h2>" + ul([
        f"<a href='{CITY}'>Houston Public Works consent decree page</a>: {len(urls)} monthly overflow reports (April 2021 to October 2026) and "
        f"{len(annual)} annual reports (FY2021 to FY2026). Links are read from the page, because file names are not consistent.",
        f"City of Houston GIS: Lift Station Boundaries layer ({n_polygons} service areas) and consent decree capacity area outlines.",
        "US Census Bureau batch geocoder, for street addresses.",
        "NOAA daily rainfall at Bush Intercontinental and Hobby airports.",
    ]) +

    "<h2>Steps</h2>" + ul([
        "<b>Overflows.</b> Each monthly PDF table is read with pdfplumber. Columns are found by position from the start date, so reports with and "
        "without a permit column read the same way. Every row keeps its source file and page.",
        f"<b>Validation.</b> For each report we compare our row count with the total the report states, check that dates fall in the report month, "
        f"and that volumes are numbers. Mismatches are logged in <code>data/validation.csv</code>, not fixed silently. "
        f"Row counts match the stated total in {len(urls) - len(total_problems)} of {len(urls)} reports. "
        + (f"{len(other_issues)} other issue{'s' if len(other_issues) != 1 else ''} logged: "
           + "; ".join(escape(f"{r['source_file']}: {r['check'].replace('_', ' ')} ({r['detail']})") for r in other_issues) + "."
           if other_issues else "No other issues were logged."),
        f"<b>Zero volumes.</b> {zero:,} of {total:,} overflows ({zero / total:.1%}) report 0 gallons. The reports say this means an overflow was seen "
        "but was not active, so volume could not be calculated. We report how often this happens and never estimate the missing volume.",
        f"<b>Where it went.</b> The city's Flow Location field, as printed, grouped into storm sewer ({went_all[1]:,}), bayou, ditch or "
        f"within 5 ft of one ({went_all[2]:,}), and contained on site ({went_all[0]:,}). \"Storm Sewer - contained\" counts as contained on site.",
        f"<b>Locations.</b> Addresses are geocoded with the Census batch geocoder, then retried with cleaned spellings and without a city. "
        f"Of {sum(locations.values()):,} distinct addresses, {locations['match'] + locations.get('match_cleaned', 0):,} matched, "
        f"{locations.get('match_no_city', 0):,} matched without a city and {locations['miss']:,} did not match. "
        f"{with_point:,} of {total:,} overflows have a point, and {placed:,} fall inside a lift station service area.",
        "<b>Service areas.</b> Each point is assigned to the city service area polygon that contains it. On December 12, 2026 we checked that no "
        "overflow point falls inside two polygons.",
        f"<b>Promise ledger.</b> Every numbered project in the six annual reports, one row per project per report ({n_ledger_rows} rows), "
        "with the date or year each report listed. Deadlines are compared with the first deadline shown, allowing for extensions we found on file. "
        "An automated check confirmed that every row's text appears on its cited page.",
        "<b>Matching projects to the map.</b> <code>station_map.csv</code> is our hand-written list of how each station in the annual reports "
        f"is spelled on the city map. Projects with stations we could not find are not compared ({', '.join(not_mapped)}).",
        f"<b>Before and after.</b> For each completed project with an exact date, we count overflows in its stations' service areas over equal "
        f"windows before and after the listed completion date: up to 24 months, and at least 12 months, each side. Days are split into wet and dry: "
        f"a wet day had at least {WET_INCHES} inches of rain, averaged over the two airports, over that day and the two days before. "
        "The same counts for all other service areas are shown beside each project.",
        f"<b>Random-group test.</b> For each project we drew 5,000 random groups of other stations whose overflows before were within 15% of the "
        f"project's, and asked how often their change was at least as large. {len(tested)} projects were tested, so one unusual result can arise "
        "by chance. The draw uses a fixed seed, so reruns give the same result.",
        "<b>Rankings.</b> Addresses ranked by number of overflows and by reported gallons, to show how much the gallon ranking leaves out.",
        f"<b>Where it may happen again.</b> Addresses are scored by past overflows, recent ones weighted more. The weighting was chosen on "
        f"{repeat_mod.TUNE:%B %Y} to {repeat_mod.TEST - timedelta(1):%B %Y} and tested on {repeat_mod.TEST:%B %Y} to "
        f"{repeat_mod.END - timedelta(1):%B %Y}, which played no part in the choice.",
        "<b>Capacity areas.</b> Overflows counted inside the city's consent decree capacity area outlines. Status text is copied from pages 24 and 25 "
        "of the FY2026 annual report.",
    ]) +

    "<h2>How we checked it</h2>" + ul([
        f"Report totals: our row count matches the total stated in {len(urls) - len(total_problems)} of {len(urls)} monthly reports.",
        f"Spot check: {spot_ok} of {len(spot)} randomly chosen rows matched the text of their PDF page (<code>data/spot_check.csv</code>).",
        f"Ledger: all {n_ledger_rows} rows matched the text of their cited annual report page.",
        "Written numbers: <code>check_numbers.py</code> recomputes every number written by hand in the technical notes, importance case and demo script and fails if any differ.",
    ]) +

    ("<h2>Cross-check with earlier work</h2>"
     "<p>The CEA Engineers review for Bayou City Waterkeeper (May 2026) says a lift station improvement off Clinton Drive appears to have addressed "
     "high-volume overflows near Woodland Park. The park lies in the CLINTON DRIVE #2 service area (LS-18, listed complete in 2021). Our records "
     "start in April 2021, so there is no before period and we cannot test the claim. Within 1 km of the park, wet-weather overflows of at least "
     "1,000 calculated gallons numbered "
     + ", ".join(f"{clinton[y]['high_volume_wet_weather']} in {y}" + (f" ({clinton[y]['months']})" if clinton[y]["months"] != "Jan-Dec" else "")
                 for y in sorted(clinton))
     + ". Most overflows there since 2024 have no calculated volume, so these counts are likely too low.</p>" if clinton else "") +

    "<h2>What this cannot show</h2>" + ul([
        "That a project caused a rise or fall in overflows. Other work, weather and reporting practice can change between windows.",
        "Whether station work succeeded. Few overflows are blamed on pumps, lift stations or power, so most changes in an area come from causes "
        "station work may not target.",
        "How many gallons were spilled when the record says 0.",
        "Whether the city complied with the consent decree. That is for EPA and the court.",
        "Health effects, or anything about race or income. For that, see "
        "<a href='https://bayoucitywaterkeeper.org/justice-in-the-sewers-hub/'>Bayou City Waterkeeper's map</a>.",
        "Completion dates are the dates the annual reports list. We have not confirmed when work finished.",
        f"{total - placed:,} overflows could not be placed in a service area. They count in city totals but not in any area.",
    ]) +

    "<h2>What the city does not publish</h2>"
    "<p>A project-by-project test would be much stronger with these public fields:</p>" + ul([
        "The service area each project is meant to protect.",
        "Exact completion dates for every project, not only a year.",
        "Coordinates for each overflow, not only a street address.",
        "A measured or estimated volume when an overflow is no longer active.",
        "The city's own check of whether a completed project reduced overflows.",
    ]) +

    "<h2>Credit</h2>"
    "<p>Bayou City Waterkeeper and the CEA Engineers review came first. This work adds a downloadable dataset with source pages and a "
    f"project-by-project comparison. Field definitions: <a href='{DD}'>data dictionary</a>. Code drafted with Claude (Anthropic).</p></html>")
write("docs/methods.html", methods, "methods")

print("methods page written")
