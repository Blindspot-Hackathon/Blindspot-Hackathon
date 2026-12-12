<div align="center">

<img src="assets/hero.svg" width="100%" alt="After the headlines, the sewage kept coming">

[![Live site](https://img.shields.io/badge/live_site-open-ffd166?style=for-the-badge)](https://blindspot-hackathon.github.io/Blindspot-Hackathon/)
[![Take action](https://img.shields.io/badge/take_action-email_your_council-ff6b5e?style=for-the-badge)](https://blindspot-hackathon.github.io/Blindspot-Hackathon/act.html)
[![Toolkit](https://img.shields.io/badge/toolkit-flyers_%26_letters-6ec6ff?style=for-the-badge)](https://blindspot-hackathon.github.io/Blindspot-Hackathon/toolkit.html)

![Tests](https://img.shields.io/badge/tests-11_passing-2ea44f) ![Python](https://img.shields.io/badge/Python-pandas_·_pdfplumber-3776ab) ![Web](https://img.shields.io/badge/web-no_framework_·_no_server-f7df1e) ![Data](https://img.shields.io/badge/data-public_records-lightgrey)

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
| [<img src="assets/shot-act.png" alt="Take action page">](https://blindspot-hackathon.github.io/Blindspot-Hackathon/act.html) | [<img src="assets/shot-check.png" alt="Check my block page">](https://blindspot-hackathon.github.io/Blindspot-Hackathon/check.html) |
| **Take action.** Counts near your address, the promised work there, and an email to your council member and legislators, in English or Spanish. | **Check my block.** Overflows within a quarter mile, where they went, and the nearest bacteria monitoring site. |
| [<img src="assets/shot-toolkit.png" alt="Toolkit page">](https://blindspot-hackathon.github.io/Blindspot-Hackathon/toolkit.html) | [<img src="assets/shot-case.png" alt="Council case sheet">](https://blindspot-hackathon.github.io/Blindspot-Hackathon/case-B.html) |
| **Toolkit.** Door flyers for 88 neighborhoods with QR codes, a damage notice letter, a public comment, a 311 reminder and a rain check. | **Case sheets.** One printable page set per council district: repeat addresses, station projects, questions to ask. |

Also: [citywide map](https://blindspot-hackathon.github.io/Blindspot-Hackathon/city.html) · [promise ledger](https://blindspot-hackathon.github.io/Blindspot-Hackathon/ledger.html) (66 projects) · [private sewer line brief](https://blindspot-hackathon.github.io/Blindspot-Hackathon/private.html) · [one-page council brief](https://blindspot-hackathon.github.io/Blindspot-Hackathon/brief.html) · [resumen en español](https://blindspot-hackathon.github.io/Blindspot-Hackathon/resumen.html) · feeds of new records by district.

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
