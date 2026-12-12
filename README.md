# Houston sewer follow-through audit

    pip install -r requirements.txt
    python run_all.py             # downloads the city's files and rebuilds everything
    python run_all.py --offline   # rebuilds results and pages from the committed CSVs

`build_site.py` fills `index_template.html` with the data and writes the pages in `docs/`, including `methods.html` (how it was built and checked) and `resumen.html` (Spanish summary). `shell.py` adds the shared header, footer and styles (`docs/assets/htx.css`) to every page; the header's links come from `sitenav.py`.

`ledger.py` reads the annual reports into the promise ledger. `station_map.csv` is our hand-written list of how each station in those reports is spelled on the city map. `stations.py` joins the two and writes `projects.csv` and `data/evidence.csv`.

Source: Houston Public Works monthly SSO reports.
A volume of 0 is reported as "not calculated", following the city's footnote.

AI disclosure: code drafted with Claude (Anthropic). Update this list with any other tools used.

## Promise ledger

66 numbered projects from the FY2021 to FY2026 annual reports, with date history, status and source pages (`data/ledger.csv`, `docs/ledger.html`). All 272 source rows matched the text of their cited pages (automated check).

Seven are listed as completed after the deadline first shown for them, allowing for extensions we found: LS-16 (16 months), LS-05 and LS-06 (12), LS-08, LS-09 and LS-20 (6), LS-19 (1). This is what the reports list, not a finding of violation. LS-22 is listed for 2026 and was shown as in progress on June 30, 2026.

## Overflow results (April 2021 to October 2026)

- 67 monthly reports give 7,810 overflows. Counts match the total stated in every report (67 of 67).
- 4,891 (62.6%) have a reported volume of 0, which means not calculated. The share was 46% in April to December 2021 and 73% in January to October 2026. It also rose within the largest cause categories except structural blockage, which was mixed. We do not know why.
- 7,392 overflows (94.6%) were placed inside a lift station service area.
- A random sample of 50 rows matched the PDF page text (automated check, `data/spot_check.csv`).

| Project | Stations matched | Before to after | All other areas | Random groups as extreme |
|---|---|---|---|---|
| LS-06 | 3 of 3 | 56 to 109 | 2,581 to 2,236 | under 0.1% |
| LS-09 | 5 of 5 | 44 to 39 | 2,775 to 3,074 | 35% |
| LS-10 | 4 of 4 | 21 to 28 | 2,522 to 3,196 | 49% |
| LS-16 | 4 of 6 | 31 to 19 | 2,296 to 1,783 | 34% |
| LS-19 | 6 of 6 | 23 to 13 | see `data/before_after.csv` | 21% |
| LS-20 | 5 of 5 | 22 to 8 | see `data/before_after.csv` | 4% |

Only LS-06 stands out in both the 12-month and longer windows. LS-20 is borderline: its 12-month share was 25%, and six projects were tested. Nothing here shows cause.

**This is not a test of the station work.** None of the LS-06 overflows in either window was attributed to a pump, lift station or power problem. Across all 7,810 overflows, 239 name a station, pump or power problem (including treatment plants). The listed completion dates are unconfirmed. LS-05, LS-08, CP-09 and CP-10 are not compared because their stations were not found on the city map.

## Cross-check: Clinton Drive near Woodland Park

The CEA Engineers review for Bayou City Waterkeeper (May 2026) says a lift station improvement off Clinton Drive "appears to have addressed the root cause of high-volume overflows near Woodland Park". It gives no station name, date or data. Woodland Park lies inside the CLINTON DRIVE #2 service area (LS-18: electrical and backup power work, listed complete in 2021). Our records start in April 2021, so there is no before period and we cannot test the claim.

Within 1 km of the park, overflows attributed to wet weather with at least 1,000 calculated gallons numbered 2 in April to December 2021, 0 in 2022, 3 in 2023, 0 in 2024, 0 in 2025 and 2 in January to October 2026. All overflows within 1 km went from 2 in 2022 to 20 in 2024, mostly blockages and pipe failures. Most overflows there since 2024 have no calculated volume, so counts of high-volume overflows will be too low. The 1 km radius and 1,000-gallon threshold are our choices; `data/clinton_check.csv` also gives 0.5 km and 1.5 km (`crosscheck.py`).

## Capacity areas still waiting

The FY2026 report lists capacity Areas 1, 2, 3, 5, 6, 8 and 12 as having a project in design, with no approved deadline; the city says it submitted the plan on March 31, 2023 and is discussing it with EPA. `areas.py` counts 92 overflows inside the outlines of those areas (no outline for Area 6), 80 attributed to wet weather (`data/areas.csv`).

## Where it may happen again

`repeat.py` ranks addresses by past overflows, weighting recent ones more. The weighting was chosen on the year to October 2025 and tested on the following year, which played no part in the choice. 32 of the top 100 addresses had another overflow, against 5% of all 4,770 known addresses (`data/repeat_test.csv`). Plain counting of all past overflows scored 26. Addresses are matched as written, so one place spelled two ways counts twice.

## Citywide records (every census tract)

`fetch_city.py` downloads three datasets from the city's public map server into `data/city/`:

| File | Records | Dates |
|---|---|---|
| overflows.csv.gz | 66,385 (public and private-property) | January 2000 to April 2026 |
| stoppages.csv.gz | 235,365 | July 2009 to May 2026 |
| odor.csv.gz | 33,425 | December 2005 to April 2026 |

- All 7,170 overflows in our parsed monthly reports up to April 2026 appear in this layer with the same ID and date, and 7,168 with the same volume (`crosscheck_city.py`).
- The layer also holds private-property overflows, which the monthly reports we parsed do not.
- House addresses and manhole IDs are removed from private-property, stoppage and odor records, and their locations rounded to about 100 metres.
- `build_city.py` writes `data/tract_summary.csv`, `data/neighborhood_summary.csv` and `docs/city.html`.
- These are operational layers. We found no published documentation of their definitions, and record-keeping may have changed over 26 years, so do not read long-run changes as trends without checking.

`pipes.csv.gz` holds 143,272 public gravity sewer mains with install date, material, diameter, rehabilitation and census tract. `data/tract_summary.csv` adds pipe miles, the share of dated pipe installed before 1970, and overflows per 10 miles. Install dates are missing for about 15% of pipes, and lengths are taken to be in feet.

## Take action

`docs/act.html` turns the records into things a resident can do. All of it runs on one engine (`docs/engine.js`), so the page and the tests see the same numbers.

- **Email representatives.** Finds the council member, the at-large members, and the 2027 state representative and senator for a spot, then writes an editable message with the local counts. The resident sends it from their own account. The site sends nothing.
- **Sewage at home.** What to do now, safety steps from the CDC, who is generally responsible, the city's 90-day notice deadline with its limits, an evidence log kept in the browser, a follow-up message, and repair programs with their current status.
- **Follow new overflows.** Atom feeds by council district from the monthly reports (`docs/feeds/`), and a feed of consent decree projects that warrant a follow-up question. These are newly published records, not live warnings.

- **Promise in the letter.** When the spot is inside a lift station area named by a consent decree project, the draft cites that project, what the annual report lists, and the page.
- **Spanish.** `docs/act.html?lang=es`. The email defaults to English with a Spanish copy shown, or can be written in Spanish.
- **Private sewer line brief.** `docs/private.html` (from `build_private.py`): private-property overflows by district, the history of the repair fund request, and Austin's program.
- **Daily check.** `.github/workflows/refresh.yml` runs `refresh.py` and the tests, then commits new records and feeds. It stops if rows go missing. The front page is rebuilt by hand.

Tests: `node --test tests/engine.test.mjs` (needs Node 18 or later and pandas). They recompute counts from the source CSVs.

Limits:

- 2026 legislative winners were taken from Wikipedia on 12 December 2026. Confirm them against official results. New members have no published email yet.
- Representative lookup uses simplified district outlines. A home very close to a boundary should be checked with the official lookup.
- Council and legislative contacts, programs and claim rules change. `data/civic/help.json` records the date they were checked.
- The Spanish text has not been checked by a native speaker.
- Nothing here is legal advice.

## Check my block

`docs/check.html` shows overflows within a quarter mile of any spot (May 2021 to April 2026), whether they entered a storm drain or reached water, the nearest E. coli monitoring site, and a letter to the district council member. Rebuild with `python3 fetch_water.py && python3 build_check.py`.

- E. coli results come from TCEQ and USGS through the Water Quality Portal. A reading is not attributed to any overflow and is not a current condition.
- A typed address is sent to OpenStreetMap's search service.
