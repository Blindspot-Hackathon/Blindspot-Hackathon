"""Draw the README graphics from the data and write README.md. Every number on them is computed here.

The graphics use the website's colors and typefaces. Text is drawn as outlines from the fonts in assets/fonts,
because GitHub does not let an image load a web font.
"""
import json
import re
from collections import Counter
from html import escape
from pathlib import Path

import pandas as pd
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

from flowcode import went

A = Path("assets")
SITE = "https://blindspot-hackathon.vercel.app/"
NAVY, BLUE, BLUE_INK, SKY, BG, TEXT, TEXT2, MUTED = "#0d2a52", "#1b8fd2", "#0f6aa6", "#eaf2f9", "#f5f7fa", "#0f1d33", "#44546b", "#5f6e83"
RED, GREEN, AMBER, LINE = "#c63a2b", "#1d7f49", "#b86413", "#d9e0ea"

base = json.load(open("docs/check_data.json"))
tool = json.load(open("docs/toolkit_data.json"))
ledger = pd.read_csv("data/ledger.csv")
monthly = pd.read_csv("data/overflows.csv", parse_dates=["date"])

points = base["points"]
total = len(points)
private = sum(1 for p in points if not p[3])
per_day = total / 1826
late = ledger[(ledger.status == "Complete") & (ledger.months_after_deadline > 0)].sort_values(
    "months_after_deadline", ascending=False)
zero = int(monthly.zero_flag.sum())
reached = sum(1 for raw in monthly.raw if went(raw) in (1, 2))

FONTS = {"display": "archivo-700", "sans": "public-sans-400", "bold": "public-sans-600", "mono": "ibm-plex-mono-500"}
fonts = {k: TTFont(A / "fonts" / f"{v}.woff") for k, v in FONTS.items()}
glyphs = {k: f.getGlyphSet() for k, f in fonts.items()}


class Canvas:
    def __init__(self, w, h, label, fill=BG, border=True):
        self.w, self.h, self.label, self.defs, self.body = w, h, label, {}, []
        stroke = f" stroke='{LINE}'" if border else ""
        self.body.append(f"<rect x='.5' y='.5' width='{w - 1}' height='{h - 1}' rx='16' fill='{fill}'{stroke}/>")

    def add(self, markup):
        self.body.append(markup)

    def width(self, s, size, font="sans", spacing=0):
        f, cmap = fonts[font], fonts[font].getBestCmap()
        scale = size / f["head"].unitsPerEm
        return sum(f["hmtx"][cmap.get(ord(c), ".notdef")][0] * scale + spacing for c in s)

    def text(self, x, y, s, size=14, fill=TEXT, font="sans", anchor="start", spacing=0):
        f, cmap = fonts[font], fonts[font].getBestCmap()
        scale = size / f["head"].unitsPerEm
        if anchor != "start":
            x -= self.width(s, size, font, spacing) / (1 if anchor == "end" else 2)
        out = []
        for c in s:
            name = cmap.get(ord(c))
            if name is None:
                raise SystemExit(f"{FONTS[font]} has no glyph for {c!r}")
            key = f"{font[0]}{f.getGlyphID(name)}"
            if key not in self.defs:
                pen = SVGPathPen(glyphs[font])
                glyphs[font][name].draw(pen)
                self.defs[key] = pen.getCommands()
            if self.defs[key]:
                out.append(f"<use href='#{key}' transform='translate({x:.1f} {y}) scale({scale:.4f} {-scale:.4f})'/>")
            x += f["hmtx"][name][0] * scale + spacing
        self.add(f"<g fill='{fill}'>{''.join(out)}</g>")

    def save(self, name):
        style = ("<style>@keyframes rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}"
                 "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
                 ".r{animation:rise .8s cubic-bezier(.2,.7,.2,1) both}.g{animation:grow 1.2s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:left}"
                 "@media (prefers-reduced-motion:reduce){.r,.g{animation:none}}</style>")
        defs = "".join(f"<path id='{k}' d='{d}'/>" for k, d in self.defs.items() if d)
        (A / name).write_text(
            f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {self.w} {self.h}' width='{self.w}' role='img' "
            f"aria-label='{escape(self.label, quote=True)}'>{style}<defs>{defs}</defs>{''.join(self.body)}</svg>", encoding="utf-8")


# Logo on a white plate, so the navy lettering also shows on GitHub's dark theme.
logo = Image.open("docs/assets/htxsewer.png").convert("RGBA")
plate = Image.new("RGBA", (logo.width + 56, logo.height + 32), (0, 0, 0, 0))
ImageDraw.Draw(plate).rounded_rectangle([0, 0, plate.width - 1, plate.height - 1], radius=18, fill="white")
plate.alpha_composite(logo, (28, 16))
plate.save(A / "logo.png")

# Hero: the website's headline over its own animated street scene, taken from the built front page.
front = Path("docs/index.html").read_text(encoding="utf-8")
scene = next(m for m in re.findall(r"<svg\b.*?</svg>", front, re.S) if "sanitary sewer main" in m)
scene = re.sub(r"<svg\b[^>]*viewBox=(['\"])([\d. ]+)\1[^>]*>", lambda m: f"<svg x='1' y='236' width='1198' height='320' viewBox='{m.group(2)}' preserveAspectRatio='xMidYMin slice'>", scene, count=1)
c = Canvas(1200, 557, "Did the fixes actually fix it? Houston sanitary sewer overflows, April 2021 to October 2026.", fill=SKY)
c.add("<g class='r'>")
c.text(600, 50, "Houston sanitary sewer overflows · April 2021 to October 2026", 15, BLUE_INK, "mono", "middle")
c.add("</g><g class='r' style='animation-delay:.15s'>")
c.text(600, 126, "Did the fixes actually fix it?", 62, NAVY, "display", "middle", -0.6)
c.add("</g><g class='r' style='animation-delay:.3s'>")
c.text(600, 172, "Houston made a promise to a federal court. After the headlines, we followed it,", 19, TEXT2, "sans", "middle")
c.text(600, 200, "record by record, from the city's own reports to your street.", 19, TEXT2, "sans", "middle")
c.add("</g>" + scene)
c.save("hero.svg")

# The four figures from the top of the website.
cards = [(f"{len(monthly):,}", RED, "overflows in the city's", "monthly reports"),
         (f"{zero / len(monthly):.1%}", NAVY, "have no calculated volume.", "The city writes 0 gallons."),
         (f"{reached / len(monthly):.0%}", BLUE_INK, "reached a storm sewer, bayou", "or ditch, or came within 5 ft"),
         (f"{len(late)} of {ledger.project_id.nunique()}", AMBER, "projects listed finished after", "their first listed deadline")]
c = Canvas(1200, 160, ". ".join(f"{a} {b} {d}" for a, _, b, d in cards), fill=BG, border=False)
for i, (big, colour, one, two) in enumerate(cards):
    x = 1 + i * 302
    c.add(f"<g class='r' style='animation-delay:{i * .12}s'><rect x='{x}' y='4' width='290' height='150' rx='14' fill='#fff' stroke='{LINE}'/>"
          f"<rect x='{x + 22}' y='24' width='34' height='4' rx='2' fill='{colour}'/>")
    c.text(x + 22, 78, big, 42, colour, "display")
    c.text(x + 22, 110, one, 16, TEXT)
    c.text(x + 22, 134, two, 16, MUTED)
    c.add("</g>")
c.save("stats.svg")

story = [("2019", "The settlement", "Justice Department, EPA and", "Texas announce it.", MUTED),
         ("2021", "The headlines", "A federal judge approves it:", "15 years, about $2 billion.", BLUE),
         ("2021 to 2026", "After the headlines", f"{total:,} overflows in the", "city's own map records.", RED),
         ("Today", "Follow-through", "Check a street, read the", "promise, act on it.", GREEN)]
c = Canvas(1200, 196, "2019 settlement, 2021 court approval, then overflows continued, and a tool to follow through.", fill="#fff")
c.add(f"<rect x='56' y='70' width='1088' height='3' rx='1.5' fill='{LINE}' class='g'/>")
for i, (when, head, one, two, colour) in enumerate(story):
    x = 46 + i * 290
    c.add(f"<g class='r' style='animation-delay:{i * .3}s'><circle cx='{x + 10}' cy='71' r='9' fill='{colour}' stroke='#fff' stroke-width='3'/>")
    c.text(x, 46, when, 15, colour, "mono")
    c.text(x, 112, head, 21, NAVY, "display")
    c.text(x, 144, one, 15, TEXT2)
    c.text(x, 166, two, 15, TEXT2)
    c.add("</g>")
c.save("story.svg")

most = int(late.months_after_deadline.max())
c = Canvas(1200, 116 + 36 * len(late), f"{len(late)} projects listed complete after their first listed deadline.", fill="#fff")
c.text(36, 48, "Listed complete after the first deadline shown", 24, NAVY, "display")
c.text(36, 76, "Months later, allowing for extensions we found. Not a finding of violation.", 15, MUTED)
for i, r in enumerate(late.itertuples()):
    y = 96 + i * 36
    width = 560 * r.months_after_deadline / most
    name = " ".join(r.name.replace(" | ", " ").split())
    while c.width(name, 14) > 360:
        name = name.rstrip("…").rsplit(" ", 1)[0].rstrip(" ,") + "…"
    c.text(36, y + 17, r.project_id, 14, BLUE_INK, "mono")
    c.text(106, y + 17, name, 14, TEXT2)
    c.add(f"<rect x='486' y='{y}' width='{width:.0f}' height='24' rx='6' fill='{RED}' class='g' style='animation-delay:{i * .1}s'/>")
    c.text(496 + width, y + 17, f"{int(r.months_after_deadline)} month{'' if r.months_after_deadline == 1 else 's'}", 14, TEXT, "bold")
c.save("promises.svg")

top = sorted(tool["districts"].items(), key=lambda kv: -kv[1]["total"])
c = Canvas(1200, 116 + 30 * len(top), "Overflows by council district, split between the city system and private property.", fill="#fff")
c.text(36, 48, "Every council district", 24, NAVY, "display")
c.text(36, 76, "Overflows, May 2021 to April 2026, city map records", 15, MUTED)
for x, colour, label in ((800, NAVY, "city system"), (960, BLUE, "private property")):
    c.add(f"<rect x='{x}' y='38' width='12' height='12' rx='3' fill='{colour}'/>")
    c.text(x + 20, 49, label, 14, TEXT2)
for i, (k, d) in enumerate(top):
    y = 96 + i * 30
    full = 900 * d["total"] / top[0][1]["total"]
    pub = full * d["public"] / d["total"]
    c.text(36, y + 15, f"District {k}", 14, TEXT, "bold")
    c.add(f"<g class='g' style='animation-delay:{i * .07}s'><rect x='140' y='{y}' width='{full:.0f}' height='20' rx='5' fill='{BLUE}'/>"
          f"<rect x='140' y='{y}' width='{pub:.0f}' height='20' rx='5' fill='{NAVY}'/></g>")
    c.text(150 + full, y + 15, f"{d['total']:,}", 14, TEXT2)
c.save("districts.svg")

def thin(line, tol=0.0012):
    """Douglas-Peucker, so GitHub's map loads quickly."""
    if len(line) < 3:
        return line
    (x1, y1), (x2, y2) = line[0], line[-1]
    norm = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
    gaps = [abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / norm if norm else ((x - x1) ** 2 + (y - y1) ** 2) ** .5
            for x, y in line]
    i = max(range(len(line)), key=gaps.__getitem__)
    return thin(line[:i + 1], tol)[:-1] + thin(line[i:], tol) if gaps[i] > tol else [line[0], line[-1]]


shades = ["#eaf2f9", "#b9dbf0", "#6db8e4", "#1b8fd2", "#0f6aa6", "#0d2a52"]
counts = {k: d["total"] for k, d in tool["districts"].items()}
features = []
for f in json.load(open("data/water/council_districts.geojson"))["features"]:
    k, g = f["properties"]["DISTRICT"], f["geometry"]
    d = tool["districts"].get(k)
    if not d:
        continue
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    out = []
    for poly in polys:
        rings = []
        for ring in poly:
            mid = len(ring) // 2
            r = [[round(x, 4), round(y, 4)] for x, y, *_ in thin([p[:2] for p in ring[:mid + 1]])[:-1] + thin([p[:2] for p in ring[mid:]])]
            if len(r) >= 4:
                rings.append(r)
        if rings:
            out.append(rings)
    shade = shades[min(5, int(6 * (d["total"] - min(counts.values())) / (max(counts.values()) - min(counts.values()) + 1)))]
    features.append({"type": "Feature", "geometry": {"type": "MultiPolygon", "coordinates": out}, "properties": {
        "title": f"District {k}", "overflows": d["total"], "city system": d["public"],
        "private property": d["total"] - d["public"], "case sheet": f"{SITE}case-{k}.html",
        "fill": shade, "fill-opacity": 0.65, "stroke": "#0d2a52", "stroke-width": 1}})
geo = json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":"))
projects = base["projects"]

tests = Path("tests/engine.test.mjs").read_text().count('\ntest("')
rows = ledger.project_id.nunique()


def badge(label, value, colour, link):
    enc = lambda s: s.replace("-", "--").replace("_", "__").replace(" ", "_").replace("&", "%26")
    return f"[![{label}](https://img.shields.io/badge/{enc(label)}-{enc(value)}-{colour}?style=for-the-badge&labelColor=0d2a52)]({link})"


readme = f"""<div align="center">

<a href="{SITE}"><img src="assets/logo.png" width="360" alt="HTXSewer"></a>

**Sewer follow-through for Houston.** Built for the Blind Spot Hackathon, theme *Neglected*.

{badge("live site", "open HTXSewer", "1b8fd2", SITE)}
{badge("check", "your block", "c63a2b", SITE + "check.html")}
{badge("take", "action", "1d7f49", SITE + "act.html")}
{badge("print", "toolkit", "b86413", SITE + "toolkit.html")}

<a href="{SITE}"><img src="assets/hero.svg" width="100%" alt="Did the fixes actually fix it?"></a>

<img src="assets/stats.svg" width="100%" alt="Key figures">

</div>

## The problem

- Houston's city map records hold **{total:,} sewage overflows** from May 2021 through April 2026. That is about {per_day:.0f} a day.
- **{private / total:.0%} were on private property**, where residents usually carry the repair cost.
- A federal court approved a 15-year, roughly $2 billion fix in 2021. The news moved on. The overflows did not stop.
- What happened since is spread across monthly PDFs, annual reports and map layers that few residents will ever open.

<img src="assets/story.svg" width="100%" alt="Timeline from the settlement to today">

In the news: [Houston Chronicle, March 2021](https://www.pressreader.com/usa/houston-chronicle/20210325/281522228865934) · [May 2026 follow-up](https://www.offthekuff.com/wp/?p=123194) · [EPA announcement](https://www.epa.gov/newsreleases/houston-texas-agrees-implement-comprehensive-measures-aimed-eliminating-sanitary-sewer) · [the full importance case](docs/importance.md)

## Try it in one minute

<details>
<summary><b>1. Check a street</b></summary>

Open [Check my block at this spot]({SITE}check.html#29.7350,-95.4080), or type any Houston address. Read the counts, the causes, the listed city work and the ready letter.
</details>

<details>
<summary><b>2. Write to the people responsible</b></summary>

Open [Take action]({SITE}act.html#29.7350,-95.4080). It picks the representatives for that spot and drafts the email in English or Spanish.
</details>

<details>
<summary><b>3. Hold a promise to account</b></summary>

Open the [promise ledger]({SITE}ledger.html). Each row names the report and page it came from.
</details>

<details>
<summary><b>4. Take it to a meeting or a door</b></summary>

Open a [council case sheet]({SITE}case-B.html) or print a neighborhood flyer from the [toolkit]({SITE}toolkit.html).
</details>

## See it

| | |
|---|---|
| [<img src="assets/shot-home.png" alt="Overview page">]({SITE}) | [<img src="assets/shot-check.png" alt="Check my block">]({SITE}check.html#29.7350,-95.4080) |
| **Overview.** Every overflow on one map, and each finished project set beside what happened afterwards. | **Check my block.** Overflows within a quarter mile, where they went, their causes, city sewer work listed nearby and the nearest bacteria monitoring site. |
| [<img src="assets/shot-city.png" alt="Citywide 3D map">]({SITE}city.html) | [<img src="assets/shot-act.png" alt="Take action">]({SITE}act.html#29.7350,-95.4080) |
| **Citywide map.** Every census tract, in 2D or 3D. | **Take action.** An email to your council member and legislators, already written, in English or Spanish. |
| [<img src="assets/shot-toolkit.png" alt="Toolkit">]({SITE}toolkit.html) | [<img src="assets/shot-case.png" alt="Council case sheet">]({SITE}case-B.html) |
| **Toolkit.** Door flyers for {len(tool['hoods'])} neighborhoods with QR codes, a damage notice letter, a public comment, a 311 reminder and a rain check. | **Case sheets.** One per council district: repeat addresses, station projects and questions to ask. |

Also: [promise ledger]({SITE}ledger.html) ({rows} projects) · [private sewer line brief]({SITE}private.html) · [one-page council brief]({SITE}brief.html) · [methods]({SITE}methods.html) · feeds of new records by district.

## What was promised

<img src="assets/promises.svg" width="100%" alt="Projects listed complete after their first listed deadline">

## Where it happens

<img src="assets/districts.svg" width="100%" alt="Overflows by council district">

**Explore it here.** Drag, zoom and click a district. Darker means more overflows.

```geojson
{geo}
```

Outside city service, the site names the certified sewer provider or utility district shown on public maps, where there is one, and the county commissioner.

## Who else works on this, and what we add

| Who | What they publish | What we add |
|---|---|---|
| [Houston Public Works](https://www.houstonpublicworks.org/wastewater-cd) | Monthly overflow reports and annual project reports, as PDFs | One dataset, each row naming its PDF and page |
| City of Houston map server | An overflow layer back to 2000 and a capital project layer, built for map users | Plain-language lookup by address, block and district, with nearby work listed |
| [Houston 311](https://www.houstontx.gov/311/) | Takes reports of sewage and tracks requests | What happened around that address before, and who to write next |
| [Bayou City Waterkeeper](https://bayoucitywaterkeeper.org/justice-in-the-sewers-hub/) | Years of monitoring, maps of overflows against income and race, an engineering review | Each project followed to a place and tested against what happened there |

In our searches we did not find a free tool that goes from your address, to the promise, to action. That is not proof none exists.

## Judging guide

One section for each thing the rubric asks. Click to open.

<details>
<summary><b>Gate: would the world be meaningfully better?</b></summary>

- Raw sewage in homes, yards and bayous is a public health and property problem ([EPA](https://www.epa.gov/npdes/sanitary-sewer-overflows-ssos)).
- If widely used, residents could see the record for their own street, report it, ask for dated work and organize around repeat locations.
- The tool does not fix pipes. It shortens the path from a record to a request.
</details>

<details>
<summary><b>Importance</b></summary>

- **{total:,}** overflows in city map records in five years, about {per_day:.0f} a day.
- **{private:,}** of them on private property.
- A court-approved program of roughly $2 billion depends on follow-through over 15 years.
- [Full case with sources](docs/importance.md)
</details>

<details>
<summary><b>Neglectedness: who else, and what we searched</b></summary>

- We looked at Houston Public Works reports, the city map server, Houston 311, Bayou City Waterkeeper and news coverage.
- Waterkeeper does serious monitoring and analysis. We build on the same problem and do not claim to be first to map it.
- We did not find a free tool that goes from an address, to the promise, to action. That is not proof none exists.
- The headlines came in 2021. The follow-up sits in PDFs.
</details>

<details>
<summary><b>Build: what works today</b></summary>

- A live site with address lookup, 2D and 3D maps, a promise ledger, letters, flyers, case sheets and feeds.
- {len(monthly):,} overflows parsed from monthly report PDFs, {rows} projects from annual reports and {len(projects)} city sewer projects in design or construction.
- A daily job checks for new monthly reports. {tests} automated tests run on the page logic.
</details>

<details>
<summary><b>Honesty: what it cannot say</b></summary>

- It cannot show that a project caused a change, or that any date is a violation.
- It cannot measure illness, and it does not estimate volumes the city did not calculate.
- Some stations and addresses could not be placed on the map, and the pages say so.
- No residents or council offices have tested it yet. Spanish has not had a native review.
</details>

<details>
<summary><b>The key phrase: After the headlines</b></summary>

The settlement was news. The years of work it promised are not. HTXSewer picks up where the coverage stopped and follows each promise to a place.
</details>

<details>
<summary><b>Why a weekend was enough, and what comes next</b></summary>

- The records are already public, and the site is static, so the work was joining, checking and explaining them.
- Next: test with residents on repeat blocks, get one council office to use a case sheet, complete a Spanish review and ask the city to publish private-property records monthly.
</details>

<details>
<summary><b>Disclosures</b></summary>

- Code, graphics and text were drafted with Claude (Anthropic).
- The public [commit history](https://github.com/Blindspot-Hackathon/Blindspot-Hackathon/commits/main) starts on 12 December 2026.
- Third-party data and libraries are named on the pages that use them.
</details>

## How it works

```mermaid
%%{{init: {{'theme':'base','themeVariables':{{'primaryColor':'#eaf2f9','primaryBorderColor':'#1b8fd2','primaryTextColor':'#0d2a52','lineColor':'#5f6e83'}}}}}}%%
flowchart LR
  A[Monthly SSO report PDFs] --> P[Parse and check report totals]
  B[Annual consent decree reports] --> L[Promise ledger]
  C[City map layers] --> G[Place the records]
  D[TCEQ · USGS · NOAA · NCES · Census] --> G
  P --> G
  L --> J[Join projects to station areas]
  G --> J
  J --> S[(Static JSON and feeds)]
  S --> E[One engine shared by pages and tests]
  E --> W[Check · Act · Toolkit · Case sheets]
  R[Daily GitHub Action] --> P
```

- **Checked against the source.** Parsed monthly totals are compared with the total each report states, and ledger rows with the text of their cited pages.
- **Tested twice.** Page counts are recomputed independently in pandas and compared in `tests/` ({tests} tests).
- **Honest comparisons.** Before and after changes are set against random station groups, not read as proof of cause.
- **No server, no accounts.** What you type in a letter stays in your browser. An address search goes to OpenStreetMap. The Spanish switch on pages other than Take Action uses Google Translate.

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
- Spanish text has not been checked by a native speaker. Nothing here is legal advice.

[Technical notes and results](docs/technical.md) · [Data dictionary](docs/data_dictionary.md) · [Why this matters](docs/importance.md)

**AI disclosure:** code, graphics and text drafted with Claude (Anthropic).
"""
Path("README.md").write_text(readme, encoding="utf-8")
print("README.md and", len(list(A.glob("*.svg"))), "graphics written")
