# Houston sewer follow-through audit

    pip install -r requirements.txt
    python scrape.py                 # downloads PDFs to data/raw
    python parse.py data/raw         # writes data/overflows.csv and data/validation.csv
    python audit.py                  # zero-volume audit and rankings
    python geocode.py                # data/locations.csv
    python rainfall.py               # data/rainfall.csv
    python boundaries.py             # data/boundaries.geojson
    python analyze.py                # data/joined.csv and data/before_after.csv
    python placebo.py                # data/placebo.csv
    python build_site.py             # docs/index.html, the web page

`projects.csv` lists each completed project's stations, taken from the FY2026 annual report.

Source: Houston Public Works monthly SSO reports.
A volume of 0 is reported as "not calculated", following the city's footnote.

AI disclosure: code drafted with Claude (Anthropic). Update this list with any other tools used.

## Results (April 2021 to October 2026)

- 67 monthly reports give 7,810 overflows. Counts match every report total that could be read (66 of 67).
- 4,891 (62.6%) have a reported volume of 0, which means not calculated. The share was 46% in April to December 2021 and 73% in January to October 2026. It also rose within the largest cause categories except structural blockage, which was mixed. We do not know why.
- A random sample of 50 rows matched the PDF page text (automated check, `data/spot_check.csv`).

| Project | Stations matched | Before to after | All other areas | Random groups as extreme |
|---|---|---|---|---|
| LS-06 | 3 of 3 | 56 to 109 | 2,581 to 2,236 | under 0.1% |
| LS-16 | 4 of 6 | 30 to 18 | 2,297 to 1,784 | 31% |
| LS-19 | 6 of 6 | 22 to 9 | 2,582 to 2,450 | 9% |

LS-06 also rose over 12 months (30 to 66) and among overflows with a calculated volume (21 to 34).
LS-16 and LS-19 fell, but not by more than ordinary variation can explain. Nothing here shows cause.

**This is not a test of the station work.** None of the LS-06 overflows was attributed to a pump, lift station or power problem, and across all three projects only 2 were. Across all 7,810 overflows, 239 name a station, pump or power problem (including treatment plants). The reported completion dates are unconfirmed.
CP-09 and CP-10 are not compared because their stations are not on the city boundary map.
