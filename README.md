# Houston sewer follow-through audit

    pip install -r requirements.txt
    python scrape.py                 # downloads PDFs to data/raw
    python parse.py data/raw         # writes data/overflows.csv and data/validation.csv
    python audit.py                  # zero-volume audit and rankings
    python geocode.py                # data/locations.csv
    python rainfall.py               # data/rainfall.csv
    python boundaries.py             # data/boundaries.geojson
    python analyze.py                # data/joined.csv and data/before_after.csv
    python build_site.py             # docs/index.html, the web page

`projects.csv` lists each completed project's stations, taken from the FY2026 annual report.

Source: Houston Public Works monthly SSO reports.
A volume of 0 is reported as "not calculated", following the city's footnote.

AI disclosure: code drafted with Claude (Anthropic). Update this list with any other tools used.

## First results (April 2021 to October 2026)

- 67 monthly reports parsed into 7,810 overflows. Parsed counts match every stated report total that could be read (the October 2026 total is not read automatically).
- 4,891 overflows (62.6%) have a reported volume of 0, which the city describes as not calculated.
- That share was 46% in April to December 2021 and 73% in January to October 2026. We do not know why.
- Not yet checked: a manual spot check of rows against the PDFs.

## Before and after (equal windows, overflow counts)

| Project | Stations matched | In these areas | All other areas |
|---|---|---|---|
| LS-06 | 3 | 56 to 109 | 2,581 to 2,236 |
| LS-16 | 4 of 6 | 30 to 18 | 2,297 to 1,784 |
| LS-19 | 6 | 22 to 9 | 2,582 to 2,450 |

These changes do not show that any project caused them. CP-09 and CP-10 are not compared because their stations are not on the city boundary map.
