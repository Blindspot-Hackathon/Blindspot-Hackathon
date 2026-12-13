<div align="center">

<a href="https://blindspot-hackathon.vercel.app/"><img src="assets/logo.png" width="360" alt="HTXSewer"></a>

**Sewer follow-through for Houston.** Built for the Blind Spot Hackathon, theme *Neglected*.

[![live site](https://img.shields.io/badge/live_site-open_HTXSewer-1b8fd2?style=for-the-badge&labelColor=0d2a52)](https://blindspot-hackathon.vercel.app/)
[![check](https://img.shields.io/badge/check-your_block-c63a2b?style=for-the-badge&labelColor=0d2a52)](https://blindspot-hackathon.vercel.app/check.html)
[![take](https://img.shields.io/badge/take-action-1d7f49?style=for-the-badge&labelColor=0d2a52)](https://blindspot-hackathon.vercel.app/act.html)
[![print](https://img.shields.io/badge/print-toolkit-b86413?style=for-the-badge&labelColor=0d2a52)](https://blindspot-hackathon.vercel.app/toolkit.html)

<a href="https://blindspot-hackathon.vercel.app/"><img src="assets/hero.svg" width="100%" alt="Did the fixes actually fix it?"></a>

<img src="assets/stats.svg" width="100%" alt="Key figures">

</div>

## The problem

- Houston's city map records hold **18,646 sewage overflows** from May 2021 through April 2026. That is about 10 a day.
- **62% were on private property**, where residents usually carry the repair cost.
- A federal court approved a 15-year, roughly $2 billion fix in 2021. The news moved on. The overflows did not stop.
- What happened since is spread across monthly PDFs, annual reports and map layers that few residents will ever open.

<img src="assets/story.svg" width="100%" alt="Timeline from the settlement to today">

In the news: [Houston Chronicle, March 2021](https://www.pressreader.com/usa/houston-chronicle/20210325/281522228865934) · [May 2026 follow-up](https://www.offthekuff.com/wp/?p=123194) · [EPA announcement](https://www.epa.gov/newsreleases/houston-texas-agrees-implement-comprehensive-measures-aimed-eliminating-sanitary-sewer) · [the full importance case](docs/importance.md)

## See it

| | |
|---|---|
| [<img src="assets/shot-home.png" alt="Overview page">](https://blindspot-hackathon.vercel.app/) | [<img src="assets/shot-check.png" alt="Check my block">](https://blindspot-hackathon.vercel.app/check.html#29.7350,-95.4080) |
| **Overview.** Every overflow on one map, and each finished project set beside what happened afterwards. | **Check my block.** Overflows within a quarter mile, where they went, their causes and the nearest bacteria monitoring site. |
| [<img src="assets/shot-city.png" alt="Citywide 3D map">](https://blindspot-hackathon.vercel.app/city.html) | [<img src="assets/shot-act.png" alt="Take action">](https://blindspot-hackathon.vercel.app/act.html#29.7350,-95.4080) |
| **Citywide map.** Every census tract, in 2D or 3D. | **Take action.** An email to your council member and legislators, already written, in English or Spanish. |
| [<img src="assets/shot-toolkit.png" alt="Toolkit">](https://blindspot-hackathon.vercel.app/toolkit.html) | [<img src="assets/shot-case.png" alt="Council case sheet">](https://blindspot-hackathon.vercel.app/case-B.html) |
| **Toolkit.** Door flyers for 88 neighborhoods with QR codes, a damage notice letter, a public comment, a 311 reminder and a rain check. | **Case sheets.** One per council district: repeat addresses, station projects and questions to ask. |

Also: [promise ledger](https://blindspot-hackathon.vercel.app/ledger.html) (66 projects) · [private sewer line brief](https://blindspot-hackathon.vercel.app/private.html) · [one-page council brief](https://blindspot-hackathon.vercel.app/brief.html) · [methods](https://blindspot-hackathon.vercel.app/methods.html) · feeds of new records by district.

## What was promised

<img src="assets/promises.svg" width="100%" alt="Projects listed complete after their first listed deadline">

## Where it happens

<img src="assets/districts.svg" width="100%" alt="Overflows by council district">

Outside city service, the site names the certified sewer provider or utility district shown on public maps, where there is one, and the county commissioner.

## Who else works on this, and what we add

| Who | What they publish | What we add |
|---|---|---|
| [Houston Public Works](https://www.houstonpublicworks.org/wastewater-cd) | Monthly overflow reports and annual project reports, as PDFs | One dataset, each row naming its PDF and page |
| City of Houston map server | An operational overflow layer back to 2000 | Plain-language lookup by address, block and district |
| [Bayou City Waterkeeper](https://bayoucitywaterkeeper.org/justice-in-the-sewers-hub/) | Years of monitoring, maps of overflows against income and race, an engineering review | Each project followed to a place and tested against what happened there |

In our searches we did not find a free tool that goes from your address, to the promise, to action. That is not proof none exists.

## How it works

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#eaf2f9','primaryBorderColor':'#1b8fd2','primaryTextColor':'#0d2a52','lineColor':'#5f6e83'}}}%%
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
- **Tested twice.** Page counts are recomputed independently in pandas and compared in `tests/` (11 tests).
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
