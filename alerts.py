"""Atom feeds: newly published public overflows by council district, and consent decree follow-up flags.

New overflows come from the city's monthly reports, which are more current than the city map layer.
Feed entry ids are stable, so a feed reader shows each record once.
"""
import json
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd

OUT = Path("docs/feeds")
SITE = "https://blindspot-hackathon.github.io/Blindspot-Hackathon/"
WINDOW_DAYS = 90
# The latest fiscal year covered by the annual reports the ledger was read from ends on this day.
REPORT_AS_OF = date(2026, 6, 30)


def in_ring(x, y, ring):
    inside = False
    for (a, b), (c, d) in zip(ring, ring[-1:] + ring[:-1]):
        if (b > y) != (d > y) and x < (c - a) * (y - b) / (d - b) + a:
            inside = not inside
    return inside


def clean_name(name):
    """Project names are split across PDF cell lines."""
    return " ".join(name.replace(" | ", " ").replace("D iversion", "Diversion").replace("d iversion", "diversion").split())


def district_of(lon, lat, features):
    for f in features:
        g = f["geometry"]
        for poly in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
            if in_ring(lon, lat, poly[0]) and not any(in_ring(lon, lat, h) for h in poly[1:]):
                return f["properties"]["DISTRICT"]


def atom(path, title, updated, entries):
    body = "".join(
        f"<entry><id>{escape(i)}</id><title>{escape(t)}</title><updated>{u}T00:00:00Z</updated>"
        f"<link href=\"{escape(SITE)}act.html\"/><summary>{escape(s)}</summary></entry>"
        for i, t, u, s in entries)
    path.write_text(f"<?xml version=\"1.0\" encoding=\"utf-8\"?><feed xmlns=\"http://www.w3.org/2005/Atom\">"
                    f"<id>{SITE}{path.name}</id><title>{escape(title)}</title><updated>{updated}T00:00:00Z</updated>"
                    f"<author><name>Houston overflow follow-through</name></author>{body}</feed>\n", encoding="utf-8")


def overflow_feeds():
    o = pd.read_csv("data/overflows.csv").merge(pd.read_csv("data/locations.csv"), on="address", how="left")
    o["d"] = pd.to_datetime(o.date, errors="coerce")
    end = o.d.max()
    o = o[o.d > end - timedelta(days=WINDOW_DAYS)].dropna(subset=["lat", "lon"])
    features = json.load(open("data/water/council_districts.geojson"))["features"]
    o["district"] = [district_of(r.lon, r.lat, features) for r in o.itertuples()]
    updated = end.strftime("%Y-%m-%d")
    for f in features:
        k = f["properties"]["DISTRICT"]
        mine = o[o.district == k].sort_values(["d", "sso_id"], ascending=False)
        atom(OUT / f"district-{k}.xml", f"Public sewage overflows, Council District {k}", updated,
             [(f"urn:houston-sso:{r.sso_id}:{r.d:%Y-%m-%d}", f"{r.d:%b %d, %Y}: overflow at {r.address}",
               f"{r.d:%Y-%m-%d}", f"Recorded cause: {r.cause}. Source: {r.source_file}, page {r.page}.")
              for r in mine.itertuples()])
    return len(o), updated


def promise_flags():
    items = []
    for r in pd.read_csv("data/ledger.csv").itertuples():
        late = pd.notna(r.months_after_deadline) and r.months_after_deadline > 0
        if r.status == "Complete" and late:
            title = (f"{r.project_id} {clean_name(r.name)}: listed complete {int(r.months_after_deadline)} month{'' if r.months_after_deadline == 1 else 's'} after "
                     f"its first listed deadline, allowing for extensions we found. Ask what explains the gap.")
        elif r.status == "In Progress" and str(r.latest_listed_date)[:4].isdigit() \
                and int(str(r.latest_listed_date)[:4]) <= REPORT_AS_OF.year:
            year = int(str(r.latest_listed_date)[:4])
            ask = f"Ask whether it will finish by December 31, {year}." if year == REPORT_AS_OF.year \
                else "Ask for the current date."
            title = (f"{r.project_id} {clean_name(r.name)}: listed for {year} and in progress at "
                     f"{REPORT_AS_OF:%B %d, %Y}. {ask}")
        else:
            continue
        items.append({"id": r.project_id, "title": title, "source": r.latest_source_file, "page": int(r.latest_page)})
    (OUT / "promises.json").write_text(json.dumps({"asOf": REPORT_AS_OF.isoformat(), "items": items}))
    atom(OUT / "promises.xml", "Consent decree projects to follow up", REPORT_AS_OF.isoformat(),
         [(f"urn:houston-promise:{i['id']}:{REPORT_AS_OF}", i["title"], REPORT_AS_OF.isoformat(),
           f"Source: {i['source']}, page {i['page']}. A flag is a question to ask, not a finding of violation.")
          for i in items])
    return items


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    n, end = overflow_feeds()
    items = promise_flags()
    print(f"{n} overflows in the {WINDOW_DAYS} days to {end}; {len(items)} promise flags")
    for i in items:
        print(" ", i["title"])
