# Houston sewer follow-through audit

    pip install -r requirements.txt
    python scrape.py                 # downloads PDFs to data/raw
    python parse.py data/raw         # writes data/overflows.csv and data/validation.csv
    python audit.py                  # zero-volume audit and rankings
    python geocode.py                # data/locations.csv
    python rainfall.py               # data/rainfall.csv
    python boundaries.py             # data/boundaries.geojson
    python analyze.py                # data/joined.csv and data/before_after.csv

`analyze.py` also needs `data/boundaries.geojson` (city Lift Station Boundaries layer) and
`ls_name` filled in for each row of `projects.csv`.

Source: Houston Public Works monthly SSO reports.
A volume of 0 is reported as "not calculated", following the city's footnote.

AI disclosure: code drafted with Claude (Anthropic). Update this list with any other tools used.

## First results (April 2021 to October 2026)

- 67 monthly reports parsed into 7,810 overflows. Parsed counts match every stated report total that could be read (the October 2026 total is not read automatically).
- 4,891 overflows (62.6%) have a reported volume of 0, which the city describes as not calculated.
- That share was 46% in April to December 2021 and 73% in January to October 2026. We do not know why.
- Not yet checked: a manual spot check of rows against the PDFs.
