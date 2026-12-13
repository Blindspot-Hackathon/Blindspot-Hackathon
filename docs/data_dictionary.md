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

## data/ledger.csv (one row per numbered project)

- project_id, name, status: as printed in the latest annual report that lists it. " | " marks a line break in the report.
- deadline_first_listed: calendar year in the "CD Deadline" column of the FY2021 and FY2022 reports.
- latest_listed_date: the latest completion date or year listed. It may differ from the day work finished.
- months_after_deadline: months from the deadline, after any extension we found, to that date.
- extension_on_file: extension we found in the annual reports. Blank does not prove none exists.
- date_history: each change in the listed date, by report year.
- latest_source_file, latest_page, deadline_source_file, deadline_page: where to check.

data/ledger_rows.csv holds every table row the ledger was built from. data/annual_sources.csv gives each report's address.

## data/evidence.csv (lift station projects)

- stations_on_map, stations_not_found: how many of the project's stations were matched to the city map.
- overflows_since_april_2021, overflows_last_12_months: overflows inside those service areas.
- station_or_power, blockage, pipe_failure, wet_weather, other: the last 12 months split by the reported cause. An overflow counts as station or power if the cause or structure names a pump, lift, power, mechanical or electrical problem.

## data/repeat_test.csv and data/watchlist.csv

- hits_in_top: addresses in the top 100 with another overflow in the test year. base_rate: the same share across all known addresses.
- watchlist: the current top 100, with total and last-12-month counts.

## data/areas.csv and data/cd_areas.geojson

- Area outlines from the city Consent Decree Areas map layer.
- overflows, wet_weather: overflows whose geocoded address falls inside, all and those with a wet weather cause.
- status_fy2026: copied by hand from pages 24 and 25 of the FY2026 annual report.

## data/city/ (from the city map server)

- START_DATE, ADDRESS, LONGITUDE, LATITUDE: date and place. Address is blank where removed for privacy.
- SYSTEM: Public System or Private System.
- CAUSE, CAUSECLASS, WETWEATHER, STRUCTTYPE, PIPE_DIAM, DURATION (minutes, as recorded), GPM, TOT_VOL_L (matches the gallons in the monthly reports despite its name).
- SERVICE_AR, LS_NAME, WATERSHED, FLOODPLAIN, COUNCIL, SUPERNEIGH, TRACTGEOID: areas the city assigned to each record.
- tracts.csv.gz: 2020 census counts. blockgroup_ej.csv.gz: census block group measures including low-income share.

## data/tract_summary.csv and data/neighborhood_summary.csv

- *_all: all dates in the layer. *_5y: May 2021 to April 2026.
- low_income_share: population-weighted from block groups. public_overflows_5y_per_1000: blank under 500 residents.
- public_gravity_main_miles, pipe_share_installed_before_1970, public_overflows_5y_per_10_miles: from data/city/pipes.csv.gz. The last is blank under 1 mile of pipe.

## data/water/

- `ecoli_results.csv`: station, sample date, E. coli result (MPN per 100 mL), unit as reported, organization. Harris County, 2021 onward. Holding-time rows are removed.
- `ecoli_stations.csv`: station, name, latitude, longitude.
- `council_districts.geojson`: Houston council district outlines from the city's official map service (simplified).

## data/civic/ (from fetch_civic.py unless noted)

- `council.csv`: seat, name, phone, email from the city council page.
- `house_districts.geojson`, `senate_districts.geojson`: 2026 Texas legislative districts from the Census TIGERweb service.
- `sitting_members.csv`: current state legislators and emails from Open States.
- `members_elect.csv`: 2026 election winners, entered by hand from Wikipedia on 12 December 2026.
- `schools.csv`: public school locations from NCES.
- `help.json`: claim, safety, reporting and repair program facts with source links, checked 12 December 2026.

## data/city/sewer_projects.json

Sewer capital projects the city's public map lists in design or construction with a finish date in 2026 or later. Fields: `id` (city CIP number), `name` (scope), `stage`, `end` (listed year), `lines` (latitude and longitude). From GeoHWP, 04_BaseData_Operations/CIP. Dates may move and smaller repairs are not included.
