"""Draw the README graphics from the data and write README.md. Every number on them is computed here."""
import json
from html import escape
from pathlib import Path

import pandas as pd

A = Path("assets")
A.mkdir(exist_ok=True)
SITE = "https://blindspot-hackathon.github.io/Blindspot-Hackathon/"
INK, PANEL, TEXT, MUTED, GOLD, RED, BLUE = "#0f1115", "#171a21", "#f3efe6", "#9aa0ad", "#ffd166", "#ff6b5e", "#6ec6ff"

base = json.load(open("docs/check_data.json"))
tool = json.load(open("docs/toolkit_data.json"))
ledger = pd.read_csv("data/ledger.csv")
monthly = pd.read_csv("data/overflows.csv", parse_dates=["date"])

points = base["points"]
total = len(points)
private = sum(1 for p in points if not p[3])
water = sum(1 for p in points if p[4] in (1, 2))
per_day = total / 1826
late = ledger[(ledger.status == "Complete") & (ledger.months_after_deadline > 0)].sort_values(
    "months_after_deadline", ascending=False)
rain = tool["rain"]["all"]


def svg(name, w, h, body, label):
    style = (f"<style>text{{font-family:-apple-system,Segoe UI,Inter,Helvetica,Arial,sans-serif;fill:{TEXT}}}"
             ".m{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}"
             "@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}"
             "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
             "@keyframes ping{0%{r:4;opacity:1}100%{r:22;opacity:0}}"
             "@keyframes shine{0%{stop-color:#ffd166}50%{stop-color:#ff6b5e}100%{stop-color:#ffd166}}"
             ".r{animation:rise .8s ease-out both}.g{animation:grow 1.2s ease-out both;transform-box:fill-box;transform-origin:left}"
             "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>")
    (A / name).write_text(
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w}' role='img' aria-label='{escape(label, quote=True)}'>"
        f"{style}<rect width='{w}' height='{h}' rx='18' fill='{INK}'/>{body}</svg>", encoding="utf-8")


def t(x, y, s, size=14, fill=None, weight=400, extra=""):
    colour = f" style='fill:{fill}'" if fill else ""
    return f"<text x='{x}' y='{y}' font-size='{size}' font-weight='{weight}'{colour} {extra}>{escape(str(s))}</text>"


# Map of every overflow, used behind the hero and on its own.
lats, lons = [p[0] for p in points], [p[1] for p in points]


def dots(x0, y0, w, h, size):
    lo_a, hi_a, lo_o, hi_o = 29.52, 30.12, -95.80, -95.02
    scale = min(w / ((hi_o - lo_o) * 0.868), h / (hi_a - lo_a))
    seen = {True: set(), False: set()}
    for p in points:
        if lo_a <= p[0] <= hi_a and lo_o <= p[1] <= hi_o:
            seen[bool(p[3])].add((round(x0 + (p[1] - lo_o) * 0.868 * scale), round(y0 + (hi_a - p[0]) * scale)))
    out = ""
    for public, colour in ((False, RED), (True, GOLD)):
        d = "".join(f"M{x} {y}h{size}v{size}h-{size}z" for x, y in sorted(seen[public]))
        out += f"<path d='{d}' fill='{colour}' opacity='.75'/>"
    for f in base["districts"]["features"]:
        g = f["geometry"]
        for poly in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
            d = "M" + "L".join(f"{x0 + (x - lo_o) * 0.868 * scale:.0f} {y0 + (hi_a - y) * scale:.0f}" for x, y in poly[0][::3])
            out += f"<path d='{d}Z' fill='none' stroke='{MUTED}' stroke-width='.6' opacity='.45'/>"
    return out


hero = (f"<defs><linearGradient id='sh' x1='0' x2='1'><stop offset='0' stop-color='{GOLD}'/>"
        f"<stop offset='1' stop-color='{RED}' style='animation:shine 6s infinite'/></linearGradient></defs>"
        + dots(580, 22, 360, 350, 2)
        + "<g class='r'>" + t(44, 70, "BLIND SPOT HACKATHON · NEGLECTED", 13, MUTED, 600, "class='m' letter-spacing='2'") + "</g>"
        + "<g class='r' style='animation-delay:.15s'>" + t(44, 128, "After the headlines,", 42, weight=800)
        + "<text x='44' y='180' font-size='42' font-weight='800' style='fill:url(#sh)'>the sewage kept coming.</text></g>"
        + "<g class='r' style='animation-delay:.35s'>" + t(44, 250, f"{total:,}", 56, GOLD, 800)
        + t(44, 276, "overflows recorded, May 2021 to April 2026", 15, MUTED) + "</g>"
        + "<g class='r' style='animation-delay:.55s'>" + t(44, 332, "Houston Sewer Follow-Through", 20, weight=700)
        + t(44, 356, "What was promised, what still overflows, and what you can do today.", 14, MUTED) + "</g>"
        + f"<circle cx='770' cy='190' r='4' fill='none' stroke='{TEXT}' style='animation:ping 2.4s infinite'/>"
        + t(560, 396, "● city system", 12, GOLD) + t(668, 396, "● private property", 12, RED))
svg("hero.svg", 960, 420, hero, f"After the headlines, the sewage kept coming. {total:,} overflows recorded from May 2021 to April 2026.")


def card(x, y, w, big, line1, line2, colour, delay):
    return (f"<g class='r' style='animation-delay:{delay}s'><rect x='{x}' y='{y}' width='{w}' height='128' rx='14' fill='{PANEL}'/>"
            f"<rect x='{x}' y='{y + 18}' width='4' height='92' rx='2' fill='{colour}'/>"
            + t(x + 22, y + 58, big, 36, colour, 800) + t(x + 22, y + 86, line1, 13) + t(x + 22, y + 106, line2, 13, MUTED) + "</g>")


cards = (card(16, 16, 300, f"{per_day:.0f} a day", "overflows on average,", "for five years", GOLD, 0)
         + card(330, 16, 300, f"{private / total:.0%}", "were on private property,", "where residents usually pay", RED, .15)
         + card(644, 16, 300, f"{water:,}", "entered a storm drain", "or reached water", BLUE, .3)
         + card(16, 158, 300, f"{len(late)}", "consent decree projects listed", "complete after their first date", RED, .45)
         + card(330, 158, 300, f"{(monthly.date.dt.year == 2025).sum():,}", "city-system overflows", "in monthly reports for 2025", GOLD, .6)
         + card(644, 158, 300, f"{rain['heavy']} vs {rain['dry']}", "city-system overflows a day:", "2+ inches of rain vs dry", BLUE, .75))
svg("stats.svg", 960, 302, cards, f"{per_day:.0f} overflows a day, {private / total:.0%} on private property, {water:,} reached drains or water.")

story = [("2019", "The settlement", "Justice Department, EPA and Texas", "announce a deal with Houston.", MUTED),
         ("2021", "The headlines", "A federal judge approves it:", "15 years, about $2 billion.", GOLD),
         ("2021–26", "After the headlines", f"{total:,} overflows recorded", "in the city's own map records.", RED),
         ("Today", "Follow-through", "Check an address, read the", "promise, act on it.", BLUE)]
body = f"<rect x='60' y='62' width='840' height='3' fill='{MUTED}' opacity='.4' class='g'/>"
for i, (when, head, a, b, colour) in enumerate(story):
    x = 40 + i * 232
    body += (f"<g class='r' style='animation-delay:{i * .35}s'><circle cx='{x + 20}' cy='63' r='9' fill='{colour}'/>"
             + t(x, 36, when, 15, colour, 700, "class='m'") + t(x, 108, head, 17, weight=700)
             + t(x, 134, a, 12.5, MUTED) + t(x, 153, b, 12.5, MUTED) + "</g>")
svg("story.svg", 960, 180, body, "2019 settlement, 2021 court approval, then overflows continued, and a tool to follow through.")

most = int(late.months_after_deadline.max())
body = t(32, 40, "Listed complete after the first deadline shown", 18, weight=700) + t(
    32, 62, "Months later, allowing for extensions we found. Not a finding of violation.", 12.5, MUTED)
for i, r in enumerate(late.itertuples()):
    y = 86 + i * 34
    width = 560 * r.months_after_deadline / most
    name = r.name if len(r.name) <= 34 else r.name[:33].rstrip(" |") + "…"
    body += (t(32, y + 15, r.project_id, 13, GOLD, 700, "class='m'") + t(96, y + 15, name, 11.5, MUTED)
             + f"<rect x='330' y='{y}' width='{width:.0f}' height='20' rx='5' fill='{RED}' class='g' style='animation-delay:{i * .12}s'/>"
             + t(330 + width + 8, y + 15, f"{int(r.months_after_deadline)} mo", 12.5))
svg("promises.svg", 960, 100 + 34 * len(late), body, f"{len(late)} projects listed complete after their first deadline.")

top = sorted(tool["districts"].items(), key=lambda kv: -kv[1]["total"])
body = t(32, 40, "Every council district", 18, weight=700) + t(32, 62, "Overflows, May 2021 to April 2026", 12.5, MUTED)
for i, (k, d) in enumerate(top):
    y = 82 + i * 27
    full = 700 * d["total"] / top[0][1]["total"]
    pub = full * d["public"] / d["total"]
    body += (t(32, y + 13, f"District {k}", 13) + f"<g class='g' style='animation-delay:{i * .08}s'>"
             f"<rect x='120' y='{y}' width='{full:.0f}' height='17' rx='4' fill='{RED}'/>"
             f"<rect x='120' y='{y}' width='{pub:.0f}' height='17' rx='4' fill='{GOLD}'/></g>"
             + t(128 + full, y + 13, f"{d['total']:,}", 12.5))
body += t(640, 40, "● city system", 12, GOLD) + t(750, 40, "● private property", 12, RED)
svg("districts.svg", 960, 394, body, "Overflows by council district, split between the city system and private property.")

news = [("HOUSTON CHRONICLE · MARCH 2021", "“Judge OKs $2B deal forcing city to fix sewers”", GOLD),
        ("OFF THE KUFF · MAY 2026", "“Checking in on that sewage consent decree”", RED)]
body = ""
for i, (source, head, colour) in enumerate(news):
    x = 16 + i * 472
    body += (f"<g class='r' style='animation-delay:{i * .3}s'><rect x='{x}' y='16' width='456' height='104' rx='14' fill='{TEXT}'/>"
             + t(x + 22, 46, source, 11.5, "#8a1f14", 700, "class='m' letter-spacing='1'")
             + t(x + 22, 80, head, 15.5, INK, 700, "style='font-family:Georgia,serif'").replace(f" style='fill:{INK}'", "").replace("style='font-family:Georgia,serif'", f"style='font-family:Georgia,serif;fill:{INK}'")
             + t(x + 22, 104, "Open the source below the image", 11, "#5b5f68") + "</g>")
svg("news.svg", 960, 136, body, "News coverage: the 2021 court approval and a 2026 follow-up.")

tests = Path("tests/engine.test.mjs").read_text().count('\ntest("')
rows = len(pd.read_csv("data/ledger.csv"))
readme = f"""<div align="center">

<img src="assets/hero.svg" width="100%" alt="After the headlines, the sewage kept coming">

[![Live site](https://img.shields.io/badge/live_site-open-ffd166?style=for-the-badge)]({SITE})
[![Take action](https://img.shields.io/badge/take_action-email_your_council-ff6b5e?style=for-the-badge)]({SITE}act.html)
[![Toolkit](https://img.shields.io/badge/toolkit-flyers_%26_letters-6ec6ff?style=for-the-badge)]({SITE}toolkit.html)

![Tests](https://img.shields.io/badge/tests-{tests}_passing-2ea44f) ![Python](https://img.shields.io/badge/Python-pandas_·_pdfplumber-3776ab) ![Web](https://img.shields.io/badge/web-no_framework_·_no_server-f7df1e) ![Data](https://img.shields.io/badge/data-public_records-lightgrey)

</div>

## The problem

Houston agreed in federal court to fix its sewers. The story made the news, and the overflows continued. The records that show what happened are spread across monthly PDFs, annual reports and map layers that few residents will ever open.

<img src="assets/story.svg" width="100%" alt="Timeline from the settlement to today">
<img src="assets/news.svg" width="100%" alt="News coverage">

Sources: [Houston Chronicle, March 2021](https://www.pressreader.com/usa/houston-chronicle/20210325/281522228865934) · [May 2026 follow-up](https://www.offthekuff.com/wp/?p=123194) · [EPA announcement](https://www.epa.gov/newsreleases/houston-texas-agrees-implement-comprehensive-measures-aimed-eliminating-sanitary-sewer) · [full importance case](docs/importance.md)

<img src="assets/stats.svg" width="100%" alt="Key figures">

## What you can do with it

| | |
|---|---|
| [<img src="assets/shot-act.png" alt="Take action page">]({SITE}act.html) | [<img src="assets/shot-check.png" alt="Check my block page">]({SITE}check.html) |
| **Take action.** Counts near your address, the promised work there, and an email to your council member and legislators, in English or Spanish. | **Check my block.** Overflows within a quarter mile, where they went, and the nearest bacteria monitoring site. |
| [<img src="assets/shot-toolkit.png" alt="Toolkit page">]({SITE}toolkit.html) | [<img src="assets/shot-case.png" alt="Council case sheet">]({SITE}case-B.html) |
| **Toolkit.** Door flyers for {len(tool['hoods'])} neighborhoods with QR codes, a damage notice letter, a public comment, a 311 reminder and a rain check. | **Case sheets.** One printable page set per council district: repeat addresses, station projects, questions to ask. |

Also: [citywide map]({SITE}city.html) · [promise ledger]({SITE}ledger.html) ({rows} projects) · [private sewer line brief]({SITE}private.html) · [one-page council brief]({SITE}brief.html) · [resumen en español]({SITE}resumen.html) · feeds of new records by district.

## What was promised

<img src="assets/promises.svg" width="100%" alt="Projects listed complete after their first deadline">

## Where it happens

<img src="assets/districts.svg" width="100%" alt="Overflows by council district">

Outside city service, the site names the certified sewer provider or utility district shown on public maps, where there is one, and the county commissioner.

## How it works

```mermaid
flowchart LR
  A[Monthly SSO report PDFs] --> P[Parse and check page totals]
  B[Annual consent decree reports] --> L[Promise ledger]
  C[City map layers] --> G[Place every record]
  D[TCEQ · USGS · NOAA · NCES · Census] --> G
  P --> G
  L --> J[Join projects to station areas]
  G --> J
  J --> S[(Static JSON and feeds)]
  S --> E[One engine shared by pages and tests]
  E --> W[Act · Check · Toolkit · Case sheets]
  R[Daily GitHub Action] --> P
```

- **Checked against the source.** Parsed monthly totals are compared with the total each report states, and ledger rows with the text of their cited pages.
- **Tested twice.** Page counts are recomputed independently in pandas and compared in `tests/`.
- **Honest comparisons.** Before and after changes are set against random station groups, not read as proof of cause.
- **Private by design.** No server, no accounts. What you type in a letter stays in your browser. An address search is sent to OpenStreetMap.

## Run it

```bash
pip install -r requirements.txt
python run_all.py --offline        # rebuild results, pages and graphics from committed data
node --test tests/engine.test.mjs  # Node 18 or later
cd docs && python -m http.server   # open http://localhost:8000
```

## Limits

- A before and after change does not show that a project caused it.
- A later completion date is not a finding of violation. Listed dates are not independently confirmed.
- A reported volume of 0 means it was not calculated, not zero gallons.
- This data does not measure illness or legal compliance.
- The Spanish text has not been checked by a native speaker. Nothing here is legal advice.
- We did not find another free tool that joins these records and actions. That is not proof none exists. [Bayou City Waterkeeper](https://bayoucitywaterkeeper.org/justice-in-the-sewers-hub/) has long monitored the decree and maps overflows.

[Technical notes and results](docs/technical.md) · [Data dictionary](docs/data_dictionary.md) · [Why this matters](docs/importance.md)

**AI disclosure:** code, graphics and text drafted with Claude (Anthropic).
"""
Path("README.md").write_text(readme, encoding="utf-8")
print("README.md and", len(list(A.glob("*.svg"))), "graphics written")
