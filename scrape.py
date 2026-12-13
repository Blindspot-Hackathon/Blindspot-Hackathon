"""Download every monthly SSO report linked from the city's consent decree page."""
import csv, re, sys, time
from pathlib import Path
from urllib.parse import urljoin, unquote
import requests
from bs4 import BeautifulSoup

PAGE = "https://www.houstonpublicworks.org/wastewater-cd"
OUT = Path("data/raw")
HEADERS = {"User-Agent": "Mozilla/5.0 (student research project)"}

def file_name(url):
    name = unquote(url.rstrip("/").split("/")[-1])
    return name if name.lower().endswith(".pdf") else name + ".pdf"

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(PAGE, headers=HEADERS, timeout=60)
    r.raise_for_status()
    links = {}
    for a in BeautifulSoup(r.text, "html.parser").find_all("a", href=True):
        url = urljoin(r.url, a["href"])
        label = a.get_text(" ", strip=True) + " " + unquote(url)
        if re.search(r"monthly[ _-]*sso", label, re.I):
            links[url] = a.get_text(" ", strip=True)
    print(f"{len(links)} report links found (the plan expects 67)")
    if not links:
        sys.exit("No report links found. The city page may have changed or be down. Leaving sources.csv as it was.")
    Path("data").mkdir(exist_ok=True)
    with open("data/sources.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_file", "url"])
        w.writerows((file_name(u), u) for u in links)
    failed = []
    for url, text in links.items():
        name = file_name(url)
        dest = OUT / name
        if dest.exists():
            continue
        try:
            res = requests.get(url, headers=HEADERS, timeout=120)
            res.raise_for_status()
            if not res.content.startswith(b"%PDF"):
                raise ValueError("response is not a PDF")
            tmp = dest.with_suffix(".part")      # write whole file, then rename, so a cut-off download is never kept
            tmp.write_bytes(res.content)
            tmp.replace(dest)
            print("ok ", name)
        except Exception as e:
            failed.append((text, url, str(e)))
        time.sleep(0.5)
    for f in failed:
        print("FAILED", *f, file=sys.stderr)
    if failed:
        sys.exit(f"{len(failed)} report(s) failed to download. Stopping so a partial set is not published.")

if __name__ == "__main__":
    main()
