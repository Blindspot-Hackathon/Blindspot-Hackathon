"""Collect what the action tools need into docs/act_data.json, and write docs/act.html from act_template.html."""
import csv
import json
from pathlib import Path

import pandas as pd

from sitenav import nav

CIVIC = Path("data/civic")


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def surname(name):
    parts = [p for p in name.replace(".", "").split() if p not in ("Jr", "Sr", "II", "III")]
    return parts[-1].lower()


base = json.load(open("docs/check_data.json"))
city_end = pd.to_datetime(pd.read_csv("data/city/overflows.csv.gz", usecols=["START_DATE"]).START_DATE,
                          errors="coerce").max().strftime("%Y-%m-%d")

reports = pd.read_csv("data/overflows.csv").merge(pd.read_csv("data/locations.csv"), on="address", how="left")
reports["d"] = pd.to_datetime(reports.date, errors="coerce")
newer = reports[reports.d > city_end]
recent = [[round(r.lat, 4), round(r.lon, 4), r.d.strftime("%Y-%m-%d"), str(r.cause), str(r.address)]
          for r in newer.dropna(subset=["lat", "lon"]).sort_values("d").itertuples()]

sitting = {(r["chamber"], r["district"]): r for r in rows(CIVIC / "sitting_members.csv")}
members = {}
for r in rows(CIVIC / "members_elect.csv"):
    now = sitting.get((r["chamber"], r["district"]))
    same = now is not None and surname(now["name"]) == surname(r["name"])
    members.setdefault(r["chamber"], {})[r["district"]] = {
        "name": r["name"], "email": now["email"] if same else "",
        "sitting": "" if same or now is None else now["name"],
        "sittingEmail": "" if same or now is None else now["email"]}

data = {
    "cityEnd": city_end,
    "reportsEnd": reports.d.max().strftime("%Y-%m-%d"),
    "recent": recent,
    "recentUnplaced": int(len(newer) - len(recent)),
    "council": rows(CIVIC / "council.csv"),
    "members": members,
    "house": json.load(open(CIVIC / "house_districts.geojson")),
    "senate": json.load(open(CIVIC / "senate_districts.geojson")),
    "schools": [[r["name"], float(r["lat"]), float(r["lon"])] for r in rows(CIVIC / "schools.csv")],
    "help": json.load(open(CIVIC / "help.json")),
    # Outside full-service city limits, sewers are usually run by a municipal utility district (MUD), not Houston,
    # so 311 and City Council cannot act on them. These are the agencies to call instead.
    "outsideCity": {
        "note": "This spot is outside Houston's full-service city limits. Sewers here are usually run by a municipal "
                "utility district (MUD) or another city, so Houston 311 and City Council have no jurisdiction over them. "
                "Your water bill names the district that runs your sewers.",
        "contacts": [
            {"name": "Harris County Pollution Control Services", "phone": "713-920-2831", "url": ""},
            {"name": "TCEQ environmental complaints and spills", "phone": "800-832-8224",
             "url": "https://www.tceq.texas.gov/compliance/complaints/index.html"},
        ],
    },
}
Path("docs/act_data.json").write_text(json.dumps(data, separators=(",", ":")))
Path("docs/act.html").write_text(Path("act_template.html").read_text().replace("@SITENAV@", nav("act.html")))
print(f"city records to {city_end}; {len(recent)} newer report overflows placed, "
      f"{data['recentUnplaced']} not placed; reports to {data['reportsEnd']}")
