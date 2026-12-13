"""Run the whole pipeline. Use --offline to rebuild results from the CSVs already in data/."""
import subprocess, sys

ONLINE = [["scrape.py"], ["parse.py", "data/raw"], ["geocode.py"], ["geocode_retry.py"], ["geocode_city.py"], ["rainfall.py"], ["boundaries.py"], ["fetch_annual.py"], ["ledger.py"], ["fetch_city.py"], ["fetch_water.py"], ["fetch_civic.py"], ["fetch_coverage.py"], ["fetch_projects.py"]]
OFFLINE = [["audit.py"], ["analyze.py"], ["repeat.py"], ["areas.py"], ["stations.py"], ["crosscheck.py"], ["analyze.py"], ["placebo.py"], ["sensitivity.py"], ["build_site.py"], ["crosscheck_city.py"], ["build_city.py"], ["build_check.py"], ["build_act.py"], ["alerts.py"], ["build_private.py"], ["build_toolkit.py"], ["build_readme.py"]]

steps = OFFLINE if "--offline" in sys.argv else ONLINE + OFFLINE
for step in steps:
    print("==", *step, flush=True)
    subprocess.run([sys.executable, *step], check=True)
