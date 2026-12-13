"""One-page case for private sewer line repair help: docs/private.html. Every outside figure has a source link."""
import html
import json
from pathlib import Path

import pandas as pd

from alerts import district_of
from shell import apply

o = pd.read_csv("data/city/overflows.csv.gz", low_memory=False)
o["d"] = pd.to_datetime(o.START_DATE, errors="coerce")
o = o[(o.d >= "2021-05-01") & (o.d < "2026-05-01")].dropna(subset=["LATITUDE", "LONGITUDE"]).copy()
o["private"] = o.SYSTEM == "Private System"
features = json.load(open("data/water/council_districts.geojson"))["features"]
o["district"] = [district_of(x, y, features) for x, y in zip(o.LONGITUDE, o.LATITUDE)]


def table(frame, column, label, top=None):
    g = frame.dropna(subset=[column]).groupby(column).private.agg(["sum", "count"])
    if top:
        g = g.sort_values(["sum", "count"], ascending=False).head(top)
    rows = "".join(f"<tr><td>{html.escape(str(k))}</td><td>{int(r['sum']):,}</td><td>{int(r['count']):,}</td>"
                   f"<td>{r['sum'] / r['count']:.0%}</td></tr>" for k, r in g.iterrows())
    return f"<table><tr><th>{label}</th><th>On private property</th><th>All overflows</th><th>Private share</th></tr>{rows}</table>"


total, private = len(o), int(o.private.sum())
FUND = 20_000_000
LOW, HIGH = 2_913, 13_000
page = f"""<!doctype html>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Private sewer lines: the part of the problem left out</title>
<style>main.page{{max-width:860px}}table{{border-collapse:collapse;width:100%;margin:6px 0 14px}}
td,th{{border:1px solid #bbb;padding:3px 7px;text-align:right}}td:first-child,th:first-child{{text-align:left}}h1{{font-size:1.5em}}h2{{font-size:1.1em;margin:1.2em 0 .3em}}
@media print{{@page{{margin:12mm}}.noprint{{display:none}}body,body.htx{{font-size:10.5px}}body td,body th{{padding:1px 6px!important;line-height:1.3}}body h1{{font-size:1.35em}}body h2{{margin:.6em 0 .2em}}body p,body ul{{margin:.3em 0}}}}</style>
<p class="noprint"><button class="btn btn-ghost btn-sm" onclick="print()">Print</button></p>
<h1>Most recorded overflows are on private property</h1>
<p><b>{private:,} of {total:,}</b> overflows in the city's records from May 2021 through April 2026 ({private / total:.0%}) are marked as being on the private system.
The 2021 consent decree work is aimed at the public system. These are overflow records, not a count of homes: one address can appear more than once.</p>
<h2>The request</h2>
<p>Fund a pilot that repairs private sewer lines for income-eligible homeowners, collects real repair bids, and publishes how many homes were helped and whether they overflowed again.</p>
<h2>What has already happened</h2>
<ul>
<li>In 2024, local groups asked the city for a $20 million repair fund. A <a href="https://www.houstonchronicle.com/politics/houston/article/sewage-overflows-budget-public-works-19400002.php">Houston Chronicle report</a> said the city was unlikely to create it.</li>
<li>They asked again at City Council on April 15, 2025. A third-party <a href="https://citizenportal.ai/articles/6603162/Houston/Harris-County/Texas/Advocates-urge-20-million-fund-for-private-sewer-lateral-repairs-as-consent-decree-work-continues">meeting summary</a> records no formal action.</li>
<li>In 2026, Bayou City Waterkeeper <a href="https://bayoucitywaterkeeper.org/the-true-cost-of-delay-why-houstons-consent-decree-must-remain-a-top-priority/">was still asking</a>.</li>
<li>Austin already <a href="https://www.austintexas.gov/department/private-lateral-program">repairs private lines at no cost</a> for owners at or below 100% of area median family income.</li>
</ul>
<h2>What $20 million might cover</h2>
<p>Roughly {FUND // HIGH:,} to {FUND // LOW:,} repairs, before program costs. This is a rough range and not a Houston estimate. It uses a
<a href="https://www.angi.com/articles/how-much-does-installing-sewer-line-cost/tx/houston">price guide's Houston average</a> of ${LOW:,} and a
<a href="https://www.minneapolismn.gov/media/-www-content-assets/documents/Private-sewer-lateral-repairs-and-replacement.pdf">Minneapolis average replacement</a> of ${HIGH:,}.</p>
<h2>By council district</h2>{table(o, "district", "District")}
<h2>Super neighborhoods with the most private-property overflows</h2>{table(o, "SUPERNEIGH", "Super neighborhood", 10)}
<p>Source: City of Houston map server (geohwp.houstontx.gov). Counts are totals, not rates, so larger areas tend to rank higher. Private-property addresses are not published here.
These records do not show why a line failed or who was harmed.</p>
"""
Path("docs/private.html").write_text(apply(page, "private"), encoding="utf-8")
print(f"{private:,} of {total:,} private; districts {o.district.value_counts().shape[0]}")
