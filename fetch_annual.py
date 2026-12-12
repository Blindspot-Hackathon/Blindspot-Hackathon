"""Download the consent decree annual reports linked from the city's page to data/raw_annual/."""
import csv, re
from pathlib import Path
from urllib.parse import urljoin, unquote
import requests
from bs4 import BeautifulSoup
from scrape import PAGE, HEADERS, file_name

OUT = Path("data/raw_annual")

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(PAGE, headers=HEADERS, timeout=60)
    r.raise_for_status()
    links = {}
    for a in BeautifulSoup(r.text, "html.parser").find_all("a", href=True):
        url = urljoin(r.url, a["href"])
        label = a.get_text(" ", strip=True) + " " + unquote(url)
        if re.search(r"annual[ _-]*report|_fy20\d\d", label, re.I) and "sso" not in file_name(url).lower():
            links[url] = a.get_text(" ", strip=True)
    print(len(links), "annual report links found")
    with open("data/annual_sources.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_file", "url"])
        w.writerows((file_name(u), u) for u in links)
    for url, text in links.items():
        res = requests.get(url, headers=HEADERS, timeout=300)
        if res.ok and res.content.startswith(b"%PDF"):
            (OUT / file_name(url)).write_bytes(res.content)
            print("ok ", file_name(url), f"{len(res.content) / 1e6:.1f} MB |", text)
        else:
            print("FAILED", res.status_code, url)

if __name__ == "__main__":
    main()
