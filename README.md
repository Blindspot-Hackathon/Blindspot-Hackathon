# Houston sewer follow-through audit

    pip install -r requirements.txt
    python scrape.py                 # downloads PDFs to data/raw
    python parse.py data/raw         # writes data/overflows.csv and data/validation.csv
    python audit.py                  # zero-volume audit and rankings

Source: Houston Public Works monthly SSO reports.
A volume of 0 is reported as "not calculated", following the city's footnote.

AI disclosure: code drafted with Claude (Anthropic). Update this list with any other tools used.
