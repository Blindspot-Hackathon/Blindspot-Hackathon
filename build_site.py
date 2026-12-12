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

STATION = ("PUMP/LIFT STATION", "POWER OUTAGE")   # causes a station project could plausibly change
MIN_EVENTS = 10   # fewer than this, both windows together, is not compared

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
    b = sum(n for c, n in before.items() if c.startswith(STATION))
    a = sum(n for c, n in after.items() if c.startswith(STATION))
    verdict = ("Too few to compare." if a + b < MIN_EVENTS else
               "Small counts: read with care.")
    names = sorted(set(before) | set(after), key=lambda c: -(before[c] + after[c]))
    return (f"<p><b>Station or power causes: {b} before, {a} after. {verdict}</b></p>"
            + table(["Reported cause", "Before", "After"], [(c.capitalize(), before[c], after[c]) for c in names]))

rows = read("data/joined.csv")
urls = {r["source_file"]: r["url"] for r in read("data/sources.csv")} if os.path.exists("data/sources.csv") else {}
projects = read("projects.csv")
ba = read("data/before_after.csv")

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
        f"{add('after', 'overflows_elsewhere')} after.</p>"
        f"<p>Each window is {mine[0]['months']} months. A wet day had at least 0.5 inches over it and the two days before.</p>"
        + causes(set(p["ls_names"].split(";")), date.fromisoformat(p["completion_date"]),
                 sum(int(b["days"]) for b in mine if b["period"] == "before"))
        + table(["Period", "Days", "Count of days", "In these areas", "Elsewhere"],
                [(b["period"], b["day_type"], b["days"], b["overflows_in_area"], b["overflows_elsewhere"]) for b in mine]))

page = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Houston sewage overflows: did the fixes follow through?</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:900px;margin:auto;padding:16px;color:#1b1b1b}
#map{height:520px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:4px 8px;text-align:left}
.big{font-size:18px}.stat{font-size:40px;font-weight:700}@media print{#map{display:none}h3{break-after:avoid}tr{break-inside:avoid}}</style></head><body>
<h1>Houston sewage overflows: did the fixes follow through?</h1>
<p>Every overflow in the city's monthly consent decree reports, April 2021 to October 2026.</p>
<p><span class="stat">@TOTAL@</span> overflows. <span class="stat">@ZPCT@</span> have no calculated volume.</p>
<p>The city reports 0 gallons when it saw evidence of an overflow but none was active, so volume could not be calculated. A 0 is not a measurement of zero.</p>
@YEARS@
@WHY@
<h2>Map</h2><p>Darker areas had more overflows. Blue outlines are stations in a completed project. Click an area.</p><div id="map"></div>
<h2>Completed projects, before and after</h2>
<p><b>A change after a project does not show that the project caused it.</b> Other work, weather and reporting practice may differ between windows.</p>
@CARDS@
<h2>Ranking by gallons hides repeat overflows</h2>
<p>Gallons only include overflows where a volume was calculated.</p>
<h3>Most overflows</h3>@BYCOUNT@<h3>Most reported gallons</h3>@BYGAL@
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
</script></body></html>"""

def js(value):
    return json.dumps(value, separators=(",", ":")).replace("</", "<\\/")

for key, value in {
    "@TOTAL@": f"{total:,}", "@ZPCT@": f"{zero / total:.1%}",
    "@YEARS@": table(["Year (2021 from April, 2026 to October)", "Overflows", "Volume not calculated", "Share"], year_rows),
    "@CARDS@": "".join(cards), "@BYCOUNT@": ranked("rank_by_count"), "@BYGAL@": ranked("rank_by_gallons"),
    "@WHY@": markdown("docs/importance.md"),
    "@PLACED@": f"{sum(bool(r['area']) for r in rows):,}", "@REPO@": REPO, "@CITY@": CITY,
    "@GEO@": js({"type": "FeatureCollection", "features": features}), "@URLS@": js(urls),
}.items():
    page = page.replace(key, value)
os.makedirs("docs", exist_ok=True)
open("docs/index.html", "w", encoding="utf-8").write(page)
print(len(features), "areas,", len(page) // 1024, "KB")
