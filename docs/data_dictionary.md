# Data dictionary

## data/overflows.csv (one row per overflow in the monthly reports)

| Column | Meaning |
|---|---|
| sso_id | City's overflow number |
| date, end_date | Start and end dates (YYYY-MM-DD) |
| address | Address as printed |
| gallons | Estimated volume as printed. 0 means it was not calculated |
| zero_flag | 1 when gallons is 0 |
| cause | Excursion cause as printed |
| source_file, page | Report PDF and page |
| tpdes | Treatment plant permit. Blank when the report has none (all 2021 reports) |
| structure_cause_raw | Structure type and cause |
| raw | All cells of the source row |

## Other files
- `joined.csv`: overflows with latitude, longitude and lift station area (blank when unmatched).
- `locations.csv`: Census geocoder result for each address.
- `validation.csv`: parser issues.
- `spot_check.csv`: automated comparison of 50 random rows with the text of their PDF pages. It is not a human review.
- `zero_by_month.csv`, `zero_by_cause.csv`, `zero_by_permit.csv`, `zero_by_service_area.csv`: share with no calculated volume.
- `rankings.csv`: top addresses by count and by gallons.
- `before_after.csv`: counts around each completed project.
- `placebo.csv`: random-group test for each project's before and after change.
- `sources.csv`: URL of each monthly report.
