"""Printable and shareable tools for residents, built from the same records as the rest of the site.

Writes docs/toolkit.html, docs/toolkit_data.json (door flyers, public comment numbers, rain figures)
and one council office case sheet per district, docs/case-A.html to docs/case-K.html.
"""
import json
from html import escape
from pathlib import Path

import pandas as pd
import qrcode

from alerts import SITE, district_of
from flowcode import flow
from shell import apply

START, END = "2021-05-01", "2026-05-01"
PERIOD = "May 2021 to April 2026"

city = pd.read_csv("data/city/overflows.csv.gz", low_memory=False)
city["d"] = pd.to_datetime(city.START_DATE, errors="coerce")
window = city[(city.d >= START) & (city.d < END)].copy()
window["public"] = window.SYSTEM == "Public System"
window["private"] = window.SYSTEM == "Private System"  # a few records say neither
window["water"] = [flow(x) in (1, 2) for x in window.FLOW_LOC]

reports = pd.read_csv("data/overflows.csv").merge(pd.read_csv("data/locations.csv"), on="address", how="left")
reports["d"] = pd.to_datetime(reports.date)
reports["key"] = reports.address.str.upper().str.split().str.join(" ")
council_shapes = json.load(open("data/water/council_districts.geojson"))["features"]
# the same official boundaries as the private-line page, not the city layer's older COUNCIL field
window["district"] = [district_of(x, y, council_shapes) if pd.notna(y) else None for x, y in zip(window.LONGITUDE, window.LATITUDE)]
reports["district"] = [district_of(r.lon, r.lat, council_shapes) if pd.notna(r.lat) else None for r in reports.itertuples()]


def qr(url):
    code = qrcode.QRCode(border=2, error_correction=qrcode.constants.ERROR_CORRECT_M)
    code.add_data(url)
    code.make(fit=True)
    return ["".join("1" if cell else "0" for cell in row) for row in code.get_matrix()]


def counts(g):
    return {"total": len(g), "public": int(g.public.sum()), "private": int(g.private.sum()), "water": int(g.water.sum())}


hoods = {}
for name, g in window.dropna(subset=["SUPERNEIGH"]).groupby("SUPERNEIGH"):
    where = f"{g.LATITUDE.median():.4f},{g.LONGITUDE.median():.4f}"
    hoods[name] = {**counts(g), "qr": qr(f"{SITE}act.html#{where}"), "qrEs": qr(f"{SITE}act.html?lang=es#{where}")}

# Heavy rain: citywide public-system overflows per day, by rain over that day and the day before.
rain = pd.read_csv("data/rainfall.csv", parse_dates=["DATE"]).groupby("DATE").PRCP.mean()
days = pd.date_range(START, "2026-04-30")
daily = city[city.SYSTEM == "Public System"].groupby(city.d.dt.normalize()).size().reindex(days, fill_value=0)
both = (rain.reindex(days) + rain.reindex(days).shift(1).fillna(0)).dropna()


def rain_row(a, b):
    n, two = daily.reindex(both[a:b].index), both[a:b]
    return {"heavyDays": int((two > 2).sum()), "heavy": round(float(n[two > 2].mean()), 1),
            "dryDays": int((two == 0).sum()), "dry": round(float(n[two == 0].mean()), 1)}


rain_stats = {"inches": 2, "all": rain_row(START, "2026-04-30"), "first": rain_row(START, "2023-10-31"),
              "second": rain_row("2023-11-01", "2026-04-30")}

members = pd.read_csv("data/civic/council.csv")
ledger = pd.read_csv("data/ledger.csv")
stations = json.load(open("docs/act_data.json"))["stations"]["features"]


def centre(feature):
    g = feature["geometry"]
    ring = g["coordinates"][0] if g["type"] == "Polygon" else max(g["coordinates"], key=lambda p: len(p[0]))[0]
    return sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)


districts = {}
for letter in "ABCDEFGHIJK":
    g = window[window.district == letter]
    mine = reports[reports.district == letter]
    by_address = mine.groupby("key").agg(n=("d", "size"), latest=("d", "max"))
    repeats = by_address[by_address.n >= 3].sort_values(["n", "latest"], ascending=False).head(15)
    year = mine[mine.d > reports.d.max() - pd.DateOffset(months=12)]
    projects = {}
    for f in stations:
        if district_of(*centre(f), council_shapes) == letter:
            for p in f["properties"]["projects"]:
                projects.setdefault(p["id"], {**p, "stations": []})["stations"].append(f["properties"]["name"])
    m = members[members.seat == letter].iloc[0]
    districts[letter] = {
        **counts(g), "member": m["name"], "email": m.email, "lastYear": len(year),
        "repeats": [[a, int(r.n), r.latest.strftime("%Y-%m-%d")] for a, r in repeats.iterrows()],
        "causes": [[c.split(" - ", 1)[-1], int(n)] for c, n in g.CAUSE.value_counts().head(5).items()],
        "hoods": [[h, int(n)] for h, n in g.SUPERNEIGH.value_counts().head(6).items()],
        "projects": sorted(projects.values(), key=lambda p: p["id"]),
    }

help_data = json.load(open("data/civic/help.json"))
data = {
    "period": PERIOD, "hoods": hoods, "rain": rain_stats, "claim": help_data["claim"],
    "districts": {k: {x: v[x] for x in ("total", "public", "private", "water", "member", "email", "lastYear")}
                  for k, v in districts.items()},
    "signup": {"url": "https://houstontx.gov/council/meetingsinfo.html", "phone": "832-393-1100",
               "email": "speakers@houstontx.gov", "checked": "2026-12-12"},
}
Path("docs/toolkit_data.json").write_text(json.dumps(data, separators=(",", ":")))

CASE_STYLE = (
    "<style>main.page{max-width:868px;font-size:13.5px;line-height:1.4}"
    "h1{font-size:1.5em;margin:.3em 0}h2{font-size:1.05em;margin:1.1em 0 .3em;border-bottom:2px solid #1a1a17}"
    "table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:3px 6px;text-align:left;vertical-align:top;overflow-wrap:anywhere}"
    ".big{display:flex;gap:10px;flex-wrap:wrap}.big div{border:1px solid #bbb;border-radius:6px;padding:8px 12px}"
    ".big b{display:block;font-size:1.6em}.note{color:#555;font-size:.88em}"
    "@media print{main.page{font-size:11px}.noprint{display:none}}</style>"
)
STATUS_ORDER = {"Complete": 1}

for letter, d in districts.items():
    repeats = "".join(f"<tr><td>{escape(a)}</td><td>{n}</td><td>{latest}</td></tr>" for a, n, latest in d["repeats"])
    projects = "".join(
        f"<tr><td><a href='{escape(p['url'])}'>{escape(p['id'])}</a></td><td>{escape(', '.join(p['stations']))}</td>"
        f"<td>{escape(str(p['status']))}</td><td>{escape(str(p['listed'] or 'Not listed'))}</td>"
        f"<td>{f'{int(p[chr(108)+chr(97)+chr(116)+chr(101)])} months' if p['late'] and p['late'] > 0 else ''}</td></tr>"
        for p in d["projects"])
    body = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>District {letter} sewage case sheet</title>{CASE_STYLE}
<p class="noprint"><button class="btn" onclick="print()">Print or save as PDF</button> Other districts: {' '.join(f"<a href='case-{k}.html'>{k}</a>" for k in districts)}</p>
<h1>Council District {letter}: sewage overflow case sheet</h1>
<p>Council member: {escape(d['member'])} ({escape(d['email'])}). Prepared from public city records by a student project, not by the city.</p>
<div class="big"><div><b>{d['total']:,}</b>overflows, {PERIOD}</div><div><b>{d['public']:,}</b>in the city system</div>
<div><b>{d['private']:,}</b>on private property</div><div><b>{d['water']:,}</b>entered a storm drain or reached water</div></div>
<h2>Addresses with repeat overflows</h2>
<p class="note">City-system overflows in the monthly reports, April 2021 to October 2026, three or more at one written address. {d['lastYear']:,} overflows in the district in the latest 12 months of reports.</p>
<table><tr><th>Address</th><th>Overflows</th><th>Latest</th></tr>{repeats or "<tr><td colspan=3>No address has three or more.</td></tr>"}</table>
<h2>Consent decree station projects in the district</h2>
<table><tr><th>Project</th><th>Station areas</th><th>Status in report</th><th>Listed date</th><th>After first deadline</th></tr>{projects or "<tr><td colspan=5>No numbered station project is centred in this district.</td></tr>"}</table>
<p class="note">Statuses and dates are as the annual reports list them and have not been independently confirmed. A later date is not a finding of violation.</p>
<h2>Most recorded causes</h2><table>{''.join(f"<tr><td>{escape(c)}</td><td>{n:,}</td></tr>" for c, n in d['causes'])}</table>
<h2>Neighborhoods with the most overflows</h2><table>{''.join(f"<tr><td>{escape(h.title())}</td><td>{n:,}</td></tr>" for h, n in d['hoods'])}</table>
<h2>Questions for Houston Public Works</h2>
<ol><li>What was done at the repeat addresses above, and what is planned?</li>
<li>For each project listed after its first deadline, what explains the difference?</li>
<li>Will the city publish the status of each project between annual reports?</li>
<li>What help is available for private sewer lines in this district?</li></ol>
"""
    Path(f"docs/case-{letter}.html").write_text(apply(body, "toolkit"), encoding="utf-8")

Path("docs/toolkit.html").write_text(apply(Path("toolkit_template.html").read_text().replace("@SITENAV@", ""), "toolkit"))
print(len(hoods), "neighborhood flyers,", len(districts), "case sheets; heavy rain", rain_stats["all"])
