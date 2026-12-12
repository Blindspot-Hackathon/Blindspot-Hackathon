"""Build docs/index.html from the CSVs in data/. Run after analyze.py."""
import csv, json, os, re
from collections import Counter, defaultdict
from datetime import date, timedelta
from html import escape

CITY = "https://www.houstonpublicworks.org/wastewater-cd"
REPO = "https://github.com/miheerparasnis-max/Blindspot-Hackathon"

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
    return f"<table><tr>{h}</tr>{b}</table>"

def markdown(path):
    """Headings, bullets, paragraphs and links only: enough for docs/importance.md."""
    def inline(t):
        return re.sub(r"(https?://[^\s)<]+)", r'<a href="\1">\1</a>', escape(t, quote=False))
    out, in_list = [], False
    for line in open(path, encoding="utf-8").read().splitlines():
        bullet = line.startswith("- ")
        if in_list and not bullet:
            out.append("</ul>")
        if bullet and not in_list:
            out.append("<ul>")
        in_list = bullet
        if bullet:
            out.append(f"<li>{inline(line[2:])}</li>")
        elif line.startswith("#"):
            out.append(f"<h2>{inline(line.lstrip('# '))}</h2>")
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

def check(pid):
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
    return station_note(pid) + (f"<p><b>{verdict}</b> {often} of random groups of other stations {word} at least this much. "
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
addresses = [[a, len(v), [[e["date"], e["source_file"], e["page"]] for e in sorted(v, key=lambda e: e["date"], reverse=True)[:3]]]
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

page = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Houston sewage overflows: did the fixes follow through?</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:900px;margin:auto;padding:16px;color:#1b1b1b}
#map{height:520px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:4px 8px;text-align:left}
.big{font-size:18px}.stat{font-size:40px;font-weight:700}@media print{#map{display:none}h3{break-after:avoid}tr{break-inside:avoid}}@media(max-width:700px){table{display:block;overflow-x:auto;font-size:13px}}</style></head><body>
<h1>Houston sewage overflows: did the fixes follow through?</h1>
<p>Every overflow in the city's monthly consent decree reports, April 2021 to October 2026.</p>
<p><a href="check.html"><b>Check my block</b></a> · <a href="city.html">Every census tract</a> · <a href="ledger.html">Promise ledger</a> · <a href="brief.html">One-page printable summary</a></p>
<p><span class="stat">@TOTAL@</span> overflows. <span class="stat">@ZPCT@</span> have no calculated volume.</p>
<p>The city reports 0 gallons when it saw evidence of an overflow but none was active, so volume could not be calculated. A 0 is not a measurement of zero.</p>
@YEARS@
@WHY@
<h2>The promise ledger</h2>
@LEDGER@
<h2>Map</h2><p>Darker areas had more overflows. Blue outlines are stations in a completed project. Click an area.</p><div id="map"></div>
<h2>Search an address or street</h2>
<input id="q" type="search" placeholder="For example: CAPITOL" style="font:inherit;padding:8px;width:100%;box-sizing:border-box">
<div id="hits"></div>
<h2>Side view: overflows near completed projects</h2>
<p>Dates are those in the city's "Completion Timeframe" column, marked complete. We have not confirmed that they are the days work finished.</p>
<p><b>A change after a project does not show that the project caused it.</b> Other work, weather and reporting practice may differ between windows.</p>
@CARDS@
<h2>How the comparison was tested</h2>
<p>For each project we drew 5,000 random groups of other stations with a similar number of overflows beforehand and compared their change over the same dates. Several projects were tested, so one unusual result could arise by chance. This does not show cause.</p>
<h2>Ranking by gallons hides repeat overflows</h2>
<p>Gallons only include overflows where a volume was calculated.</p>
<h3>Most overflows</h3>@BYCOUNT@<h3>Most reported gallons</h3>@BYGAL@
<h2>Capacity areas still waiting</h2>
@AREAS@
<h2>Where it may happen again</h2>
@WATCH@
<h2>Data, sources and limits</h2>
<ul><li><a href="@REPO@/blob/main/data/overflows.csv">Download the dataset</a>. Each row names its source PDF and page.</li>
<li>Source: <a href="@CITY@">Houston Public Works monthly SSO reports and annual report</a>; city Lift Station Boundaries map; US Census geocoder; NOAA daily rainfall.</li>
<li>@PLACED@ of @TOTAL@ overflows were placed inside a lift station boundary. The rest are counted in totals but not in any area.</li>
<li>Bayou City Waterkeeper has <a href="https://bayoucitywaterkeeper.org/justice-in-the-sewers-hub/">mapped Houston overflows</a> against income and race.</li>
<li>Our data does not measure health effects, and we make no claim about legal compliance.</li></ul>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script>
const GEO=@GEO@, URLS=@URLS@, CITY="@CITY@";
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const map=L.map("map").setView([29.76,-95.37],10);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{attribution:"&copy; OpenStreetMap contributors"}).addTo(map);
const color=n=>n>100?"#67000d":n>50?"#cb181d":n>20?"#fb6a4a":n>5?"#fcae91":"#fee5d9";
L.geoJSON(GEO,{style:f=>({fillColor:color(f.properties.n),fillOpacity:.65,color:f.properties.project?"#0645ad":"#777",weight:f.properties.project?3:.5}),
onEachFeature:(f,l)=>{const p=f.properties;l.bindPopup(`<b>${esc(p.name)}</b>${p.project?" ("+esc(p.project)+")":""}<br>${p.n} overflows, ${p.zero} with no calculated volume<br><br>Latest:<br>`+
p.recent.map(([d,a,g,file,pg])=>`${esc(d)} ${esc(a)}, ${Number(g)?esc(Number(g))+" gal":"not calculated"} (<a target="_blank" href="${esc(URLS[file]?URLS[file]+"#page="+pg:CITY)}">report p.${esc(pg)}</a>)`).join("<br>"),{maxWidth:420})}}).addTo(map);
L.geoJSON(@CDGEO@,{style:{color:"#e66100",weight:3,fill:false},interactive:false}).addTo(map);
const ADDR=@ADDR@;
document.getElementById("q").addEventListener("input",e=>{const q=e.target.value.trim().toUpperCase(),out=document.getElementById("hits");
if(q.length<3){out.textContent="";return}
const found=ADDR.filter(a=>a[0].includes(q));
out.innerHTML=`<p>${found.length} matching addresses${found.length>25?", showing 25":""}.</p>`+found.slice(0,25).map(([a,n,recent])=>`<p><b>${esc(a)}</b>: ${n} overflows. Latest: `+
recent.map(([d,file,pg])=>`<a target="_blank" href="${esc(URLS[file]?URLS[file]+"#page="+pg:CITY)}">${esc(d)}</a>`).join(", ")+"</p>").join("")});
</script></body></html>"""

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
                     f"<td>{escape(p['status'])}</td><td>{escape(p['date_history'])}</td><td>{p['months_after_deadline']}</td>"
                     f"<td>{near}</td><td>{sources}</td></tr>")
ledger_page = (f"<title>Promise ledger</title>{{STYLE}}<p><a href='index.html'>Back to the map</a></p><h1>Promise ledger</h1>"
    f"<p>{len(ledger)} numbered consent decree projects from the FY2021 to FY2026 annual reports. {len(open_now)} are not listed as complete. "
    "Date history shows the date or year each report listed. Overflow counts cover November 2025 to October 2026 and are shown only for lift station projects. "
    "An overflow in a station service area is not necessarily something its project could prevent.</p>"
    "<table><tr><th>Project</th><th>Status</th><th>Date history</th><th>Months after deadline</th><th>Overflows in the service areas, last 12 months</th><th>Sources</th></tr>"
    + "".join(body_rows) + "</table>")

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
    f"{sum(int(a['wet_weather']) for a in waiting)} of them attributed to wet weather</b>. Outlined in orange on the map. "
    "Overflows are placed by street address, so ones near an edge may be missed. Area 6 has no outline on the city layer.</p>"
    + table(["Area", "Status in FY2026 report", "Overflows since April 2021", "Wet weather", "Last 12 months"],
            [(a["area"], a["status_fy2026"], a["overflows"], a["wet_weather"], a["overflows_last_12_months"]) for a in areas]))
area_geo = json.load(open("data/cd_areas.geojson"))

for key, value in {
    "@AREAS@": areas_html, "@CDGEO@": js(area_geo),
    "@WATCH@": watch_html,
    "@LEDGER@": ledger_summary,
    "@TOTAL@": f"{total:,}", "@ZPCT@": f"{zero / total:.1%}",
    "@YEARS@": table(["Year (2021 from April, 2026 to October)", "Overflows", "Volume not calculated", "Share"], year_rows),
    "@CARDS@": "".join(cards), "@BYCOUNT@": ranked("rank_by_count"), "@BYGAL@": ranked("rank_by_gallons"),
    "@WHY@": markdown("docs/importance.md"),
    "@PLACED@": f"{sum(bool(r['area']) for r in rows):,}", "@REPO@": REPO, "@CITY@": CITY,
    "@ADDR@": js(addresses),
    "@GEO@": js({"type": "FeatureCollection", "features": features}), "@URLS@": js(urls),
}.items():
    page = page.replace(key, value)
os.makedirs("docs", exist_ok=True)
open("docs/index.html", "w", encoding="utf-8").write(page)
print(len(features), "areas,", len(page) // 1024, "KB")

# one page per compared project, and a printable brief
STYLE = ("<meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
         "<style>body{font:15px/1.45 system-ui,sans-serif;max-width:860px;margin:auto;padding:16px;color:#1b1b1b}"
         "table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:3px 8px;text-align:left}"
         "svg{width:100%;height:auto}@media print{body{font-size:12px;padding:0}a{color:#000}}@media(max-width:700px){table{display:block;overflow-x:auto;font-size:13px}}body{overflow-wrap:anywhere}</style>")

def link(e):
    url = urls.get(e["source_file"])
    return f"<a href='{escape(url)}#page={e['page']}'>report p.{e['page']}</a>" if url else escape(f"{e['source_file']} p.{e['page']}")

MONTHS = [f"{y}-{m:02d}" for y in range(2021, 2027) for m in range(1, 13) if "2021-04" <= f"{y}-{m:02d}" <= "2026-10"]

def chart(events, done):
    counts = Counter(e["date"][:7] for e in events)
    top_n, w = max(counts.values()), 800 / len(MONTHS)
    bars = "".join(f"<rect x='{i * w:.1f}' y='{150 - counts[m] * 140 / top_n:.1f}' width='{w - 2:.1f}' "
                   f"height='{counts[m] * 140 / top_n:.1f}' fill='{'#cb181d' if m > done[:7] else '#777'}'>"
                   f"<title>{m}: {counts[m]}</title></rect>" for i, m in enumerate(MONTHS))
    x = (MONTHS.index(done[:7]) + 0.5) * w
    years = "".join(f"<text x='{MONTHS.index(f'{y}-01') * w:.1f}' y='168' font-size='12'>{y}</text>" for y in range(2022, 2027))
    return (f"<svg viewBox='0 0 800 175' role='img' aria-label='Overflows per month'>{bars}{years}"
            f"<line x1='{x:.1f}' x2='{x:.1f}' y1='0' y2='150' stroke='#0645ad' stroke-width='2' stroke-dasharray='5 4'/>"
            f"<text x='0' y='12' font-size='12'>Tallest bar: {top_n}</text></svg>")

for p in projects:
    pid, group = p["project_id"], {n for n in p["ls_names"].split(";") if n}
    events = sorted((r for r in rows if r["area"] in group), key=lambda r: r["date"], reverse=True)
    if not events:
        continue
    body = (f"<title>{pid} overflows</title>{STYLE}<p><a href='index.html'>Back to the map</a></p>"
            f"<h1>{pid}: reported complete {p['completion_date']}</h1><p>Stations: {escape('; '.join(sorted(group)))}.</p>"
            + check(pid) + "<h2>Overflows per month</h2><p>The dashed line marks the reported completion. Red bars are later months. "
            "A change does not show that the project caused it.</p>" + chart(events, p["completion_date"])
            + "<h2>Every overflow in these areas</h2>"
            + "<table><tr><th>Date</th><th>Address</th><th>Cause</th><th>Gallons</th><th>Source</th></tr>"
            + "".join(f"<tr><td>{e['date']}</td><td>{escape(e['address'])}</td><td>{escape(e['cause'])}</td>"
                      f"<td>{'not calculated' if e['zero_flag'] == '1' else escape(e['gallons'])}</td><td>{link(e)}</td></tr>" for e in events)
            + "</table>")
    open(f"docs/project-{pid}.html", "w", encoding="utf-8").write("<!doctype html>" + body)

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
brief = (f"<title>Houston overflow follow-through: summary</title>{STYLE}"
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
         f"<p>Data and code: <a href='{REPO}'>{REPO}</a></p>")
open("docs/brief.html", "w", encoding="utf-8").write("<!doctype html>" + brief)
print("project pages and brief written")

open("docs/ledger.html", "w", encoding="utf-8").write("<!doctype html>" + ledger_page.replace("{STYLE}", STYLE))
print("ledger page written")
