"""Summarise every census tract and super neighborhood in Houston and draw docs/city.html.

A tract is listed if its centre is inside the full-purpose city limits or it has at least 10 city records,
so tracts with nothing recorded appear too. Run fetch_city.py first.
"""
import csv, gzip, json, os
from collections import defaultdict
import requests
from areas import contains

TRACT_URL = ("https://geohwp.houstontx.gov/arcgis/rest/services/03_BaseData_External/Census/MapServer/2/query")
SINCE, UNTIL = "2021-05-01", "2026-04-30"   # five years, the latest the city layer covers

def read(name):
    return list(csv.DictReader(gzip.open(f"data/city/{name}.csv.gz", "rt", encoding="utf-8")))

def number(v):
    try:
        return float(v)
    except ValueError:
        return 0.0

def key(v):
    return str(int(float(v))) if v else ""

def count(records, field):
    out = defaultdict(lambda: defaultdict(int))
    for name, rows in records.items():
        for r in rows:
            k = key(r["TRACTGEOID"]) if field == "TRACTGEOID" else r[field].strip()
            if not k:
                continue
            recent = SINCE <= r["START_DATE"] <= UNTIL
            if name == "overflows":
                side = {"Public System": "public", "Private System": "private"}.get(r["SYSTEM"])
                if side:
                    out[k][f"{side}_overflows_all"] += 1
                    out[k][f"{side}_overflows_5y"] += recent
                    if recent and r["WETWEATHER"].lower().startswith("y"):
                        out[k]["wet_weather_overflows_5y"] += 1
            else:
                out[k][f"{name}_5y"] += recent
    return out

COLUMNS = ["public_overflows_all", "private_overflows_all", "public_overflows_5y", "private_overflows_5y",
           "wet_weather_overflows_5y", "stoppages_5y", "odor_5y"]

def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def main():
    records = {n: read(n) for n in ("overflows", "stoppages", "odor")}
    limits = [f["geometry"] for f in json.load(open("data/city/city_limits.geojson"))["features"]
              if f["properties"]["SERVICE_TY"] == "FULL"]
    tracts = {key(t["CEN_GEOID"]): t for t in read("tracts")}
    counts = count(records, "TRACTGEOID")
    inside = {g for g, t in tracts.items()
              if any(contains(s, number(t["LONGITUDE"]), number(t["LATITUDE"])) for s in limits)}
    served = {g for g, c in counts.items() if sum(c[k] for k in ("public_overflows_all", "private_overflows_all", "stoppages_5y")) >= 10}
    keep = sorted(inside | (served & set(tracts)))

    ej = defaultdict(lambda: [0.0, 0.0])   # population, low-income population
    for r in read("blockgroup_ej"):
        g = r["BLOCKGROUP"][:11]
        pop = number(r["TOT_POP"])
        ej[g][0] += pop
        ej[g][1] += pop * number(r["LOWINCPCT"])

    pipes = defaultdict(list)   # tract: (feet, install year or None)
    for r in read("pipes"):
        pipes[key(r["TRACTGEOID"])].append((number(r["Shape.STLength()"]),
                                            int(r["INSTALLED"][:4]) if r["INSTALLED"][:4].isdigit() else None))

    rows = []
    for g in keep:
        pop = int(number(tracts[g]["CPOP_2020"]))
        c = counts.get(g, {})
        row = {"tract": g, "centre_in_city": int(g in inside), "population_2020": pop,
               "low_income_share": round(ej[g][1] / ej[g][0], 3) if ej[g][0] else "",
               **{k: c.get(k, 0) for k in COLUMNS}}
        row["public_overflows_5y_per_1000"] = round(row["public_overflows_5y"] * 1000 / pop, 2) if pop >= 500 else ""
        miles = sum(f for f, _ in pipes[g]) / 5280
        dated = sum(f for f, y in pipes[g] if y)
        row["public_gravity_main_miles"] = round(miles, 2)
        row["pipe_share_installed_before_1970"] = round(sum(f for f, y in pipes[g] if y and y < 1970) / dated, 3) if dated else ""
        row["public_overflows_5y_per_10_miles"] = round(row["public_overflows_5y"] * 10 / miles, 2) if miles >= 1 else ""
        rows.append(row)
    write("data/tract_summary.csv", rows)

    hoods = count(records, "SUPERNEIGH")
    write("data/neighborhood_summary.csv",
          [{"super_neighborhood": n, **{k: hoods[n].get(k, 0) for k in COLUMNS}} for n in sorted(hoods)])

    path = "data/city/tract_shapes.geojson"
    if not os.path.exists(path):
        features = []
        for i in range(0, len(keep), 200):
            r = requests.post(TRACT_URL, timeout=120, data={
                "where": "CEN_GEOID IN (%s)" % ",".join(f"'{g}'" for g in keep[i:i + 200]),
                "outFields": "CEN_GEOID", "outSR": 4326, "geometryPrecision": 5,
                "maxAllowableOffset": 0.0002, "f": "geojson"})
            r.raise_for_status()
            features += r.json()["features"]
        json.dump({"type": "FeatureCollection", "features": features}, open(path, "w"), separators=(",", ":"))
    shapes = json.load(open(path))
    by_tract = {r["tract"]: r for r in rows}
    for f in shapes["features"]:
        f["properties"] = by_tract[key(f["properties"]["CEN_GEOID"])]
    page = PAGE.replace("@GEO@", json.dumps(shapes, separators=(",", ":"))).replace("@N@", f"{len(rows):,}")
    from shell import apply
    open("docs/city.html", "w", encoding="utf-8").write(apply(page, "city"))
    zero = sum(not (r["public_overflows_all"] or r["private_overflows_all"]) for r in rows)
    print(len(rows), "tracts,", len(inside), "with centre in city,", zero, "with no overflow record,",
          len(shapes["features"]), "shapes,", len(hoods), "neighborhoods")

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Every Houston tract: sewer records</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<style>#map{height:640px}.pick{display:grid;gap:4px;font-weight:600;color:var(--navy);max-width:360px;margin:16px 0}
.ramp{display:flex;gap:2px;align-items:center;font:12px var(--mono);color:var(--muted);margin:8px 0}.ramp i{width:28px;height:10px;border-radius:2px}</style>
</head><body><p class="eyebrow">City sewer records, May 2021 to April 2026</p><h1>Sewer records for every Houston census tract</h1>
<p>@N@ tracts: every one centred inside the city, plus others with at least 10 city sewer records. City records, May 2021 to April 2026. Click a tract.</p>
<label class="pick" for="f">Colour tracts by <select id="f"><option value="public_overflows_5y">Public sewer overflows</option>
<option value="private_overflows_5y">Private-property overflows</option><option value="stoppages_5y">Sewer stoppages</option>
<option value="odor_5y">Sewer odor requests</option><option value="wet_weather_overflows_5y">Wet weather overflows</option></select></label>
<p class="ramp" aria-hidden="true"><i style="background:#ccc"></i>&nbsp;none&nbsp;&nbsp;<i style="background:#fbeeec"></i><i style="background:#f4d3cd"></i><i style="background:#e8a297"></i><i style="background:#d4695a"></i><i style="background:#a8301f"></i>&nbsp;fewer to more</p>
<div id="map" role="region" aria-label="Map of census tracts. Click a tract for its counts."></div>
<p>Grey tracts have none recorded. That is not proof of no problem: some areas are served by utility districts or
septic systems that these city records do not cover.</p>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script>
const GEO=@GEO@;
const map=L.map("map").setView([29.77,-95.39],10);
L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",{attribution:"Tiles &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors"}).addTo(map);
let field="public_overflows_5y",cuts=[];
function step(v){return cuts.filter(c=>v>c).length}
function color(v){if(!v)return"#ccc";return["#fbeeec","#f4d3cd","#e8a297","#d4695a","#a8301f"][step(v)]}
function style(f){return{fillColor:color(f.properties[field]),fillOpacity:.7,color:"#666",weight:.4}}
function breaks(){const v=GEO.features.map(f=>f.properties[field]).filter(x=>x>0).sort((a,b)=>a-b);cuts=[.2,.4,.6,.8].map(q=>v[Math.floor(q*v.length)])}
breaks();
const layer=L.geoJSON(GEO,{style,onEachFeature:(f,l)=>l.bindPopup(()=>{const p=f.properties;return `<b>Tract ${p.tract}</b><br>Population (2020): ${p.population_2020}<br>`+
`Public overflows: ${p.public_overflows_5y}<br>Private-property overflows: ${p.private_overflows_5y}<br>Stoppages: ${p.stoppages_5y}<br>Odor requests: ${p.odor_5y}<br>Public overflows since 2000: ${p.public_overflows_all}`})}).addTo(map);
htx3d(map,()=>{const lab=document.getElementById("f").selectedOptions[0].text;
return{title:"Every Houston tract in 3D",caption:"Taller and darker: more "+lab.toLowerCase()+", May 2021 to April 2026. Each step is a fifth of tracts, same as the 2D colors.",
height:l=>{const v=l.feature&&l.feature.properties[field];return v?(step(v)+1)/5:0}}});
document.getElementById("f").addEventListener("change",e=>{field=e.target.value;breaks();layer.setStyle(style)});
</script></body></html>"""

if __name__ == "__main__":
    main()
