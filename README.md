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
