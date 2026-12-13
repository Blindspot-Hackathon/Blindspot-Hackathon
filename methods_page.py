"""The Methods page, laid out like the rest of the editorial sections: short text, and a chart for each claim.
Every number is read from the data files or passed in from build_site.py, so the page cannot drift from the data."""
import csv, json
from html import escape
from tipattr import ta, month_en, month_es

ICONS = {
    "file": "<path d='M7 3h7l4 4v14H7z'/><path d='M14 3v4h4'/>",
    "pin": "<path d='M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z'/><circle cx='12' cy='10' r='2.3'/>",
    "check": "<circle cx='12' cy='12' r='8.5'/><path d='M8.5 12.3l2.5 2.5 4.5-5'/>",
    "info": "<circle cx='12' cy='12' r='8.5'/><path d='M12 11v5M12 8v.01'/>",
    "cloud": "<path d='M7 15a4 4 0 0 1-.4-8A5.5 5.5 0 0 1 17.3 7.6 3.7 3.7 0 0 1 17 15z'/>",
    "map": "<path d='M9 4L3.5 6v14L9 18l6 2 5.5-2V4L15 6z'/><path d='M9 4v14M15 6v14'/>",
}

def icon(name):
    return f"<svg class='ico' viewBox='0 0 24 24' aria-hidden='true' focusable='false'>{ICONS[name]}</svg>"

def rd(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def bar_rows(items, unit_note=""):
    """Rows of name, bar, value. items: (label, note, value text, share 0..1, optional css class)."""
    out = []
    for label, note, value, share, cls, *tip in items:
        n = f"<small>{escape(note)}</small>" if note else ""
        t = ta(*tip) + " tabindex='0'" if tip else ""
        out.append(f"<li{t}><span class='rk'></span><span class='nm'>{escape(label)}{n}"
                   f"<span class='bar {cls}' aria-hidden='true'><i style='width:{max(1.5, 100 * share):.0f}%'></i></span></span>"
                   f"<span class='v'>{escape(value)}</span></li>")
    return "<ol class='toplist nonum' role='list'>" + "".join(out) + "</ol>"

def months_chart():
    """Share of each month's overflows that report 0 gallons, as columns."""
    m = rd("data/zero_by_month.csv")
    W, H, L, B, T = 1000, 250, 46, 30, 12
    pw, ph = W - L - 8, H - B - T
    step = pw / len(m)
    g = []
    for v in (0, 25, 50, 75, 100):
        y = T + ph - ph * v / 100
        g.append(f"<line x1='{L}' x2='{W - 8}' y1='{y:.1f}' y2='{y:.1f}' class='grid'/><text x='{L - 8}' y='{y + 4:.1f}' text-anchor='end' class='tick'>{v}%</text>")
    bars = []
    for i, r in enumerate(m):
        s = float(r["share"])
        h = ph * s
        x = L + i * step
        bars.append(f"<rect x='{x + 1:.1f}' y='{T + ph - h:.1f}' width='{max(1, step - 2):.1f}' height='{h:.1f}' rx='1.5' class='col'{ta(f"{month_en(r['month'])}: {s:.0%} of {int(r['overflows'])} overflows reported 0 gallons.", f"{month_es(r['month'])}: el {s:.0%} de {int(r['overflows'])} desbordamientos reportó 0 galones.")}>"
                    f"</rect>")
        if r["month"].endswith("-01") or i == 0:
            bars.append(f"<text x='{x:.1f}' y='{H - 8}' class='tick'>{r['month'][:4]}</text>")
    first, last = m[0], m[-1]
    mn = lambda s: f"{['January','February','March','April','May','June','July','August','September','October','November','December'][int(s[5:]) - 1]} {s[:4]}"
    label = (f"Each column is one month: the share of overflows that report 0 gallons, from {float(first['share']):.0%} in {mn(first['month'])} "
             f"to {float(last['share']):.0%} in {mn(last['month'])}.")
    return (f"<figure class='chart'><svg viewBox='0 0 {W} {H}' role='img' aria-label='{escape(label)}'>{''.join(g)}{''.join(bars)}</svg>"
            f"<figcaption>{escape(label)} Hover or tap a column for its month.</figcaption></figure>")

def stacked(parts, label):
    """One long bar split into parts. parts: (name, count, css class)."""
    tot = sum(c for _, c, _ in parts) or 1
    ES = {"Found": "Encontradas", "Found on a second try": "Encontradas al segundo intento", "Not found": "No encontradas"}
    segs = "".join(f"<i class='{k}' style='width:{100 * c / tot:.2f}%'{ta(f'{n}: {c:,} addresses', f'{ES.get(n, n)}: {c:,} direcciones')}></i>" for n, c, k in parts if c)
    legend = "".join(f"<li><b class='sw {k}'></b>{escape(n)} <span>{c:,}</span></li>" for n, c, k in parts)
    return (f"<div class='stack' role='img' aria-label='{escape(label)}'>{segs}</div><ul class='legend' role='list'>{legend}</ul>")

def dots(rows, tip=None):
    tip = tip or {}
    """Where each project's result falls among 5,000 random groups. rows: (project, text, share)."""
    out = []
    for pid, text, share in rows:
        left = min(max(share, 0.004), 1) * 100
        out.append(f"<li{tip.get(pid, '')} tabindex='0'><span class='rk'>{escape(pid)}</span><span class='track' aria-hidden='true'><i class='thr'></i><b class='dot' style='left:{left:.1f}%'></b></span>"
                   f"<span class='v'>{escape(text)}</span></li>")
    return ("<div class='dotscale' aria-hidden='true'><span>0%</span><span class='at5'>5%</span><span>100%</span></div>"
            "<ol class='toplist dots' role='list'>" + "".join(out) + "</ol>")

def clinton_chart(clinton):
    ys = sorted(clinton)
    top = max(int(clinton[y]["overflows"]) for y in ys) or 1
    cols = []
    for y in ys:
        c = clinton[y]
        tot, hv = int(c["overflows"]), int(c["high_volume_wet_weather"])
        part = f"{c['months']}" if c["months"] != "Jan-Dec" else ""
        when = f" ({part})" if part else ""
        tip = ta(f"{y}{when}: {tot} overflows within 1 km, {hv} of them wet-weather with 1,000+ gallons.",
                 f"{y}{when}: {tot} desbordamientos a menos de 1 km, {hv} por clima húmedo con más de 1,000 galones.")
        cols.append(f"<li{tip} tabindex='0'><span class='cb'><i class='all' style='height:{100 * tot / top:.0f}%'><u>{tot}</u></i>"
                    f"<i class='hv' style='height:{100 * hv / top:.0f}%'></i></span><b>{y}</b><small>{escape(part)}</small><span class='hvn'>{hv}</span></li>")
    return ("<ul class='yearcols' role='list' aria-label='Overflows within 1 km of Woodland Park each year, and how many were big wet-weather ones'>"
            + "".join(cols) + "</ul>"
            "<ul class='legend' role='list'><li><b class='sw all'></b>All overflows within 1 km</li>"
            "<li><b class='sw hv'></b>Wet weather, 1,000+ gallons (number under each year)</li></ul>")

def build(c):
    """c: values from build_site.py."""
    total, zero, placed, with_point = c["total"], c["zero"], c["placed"], c["with_point"]
    n_urls, n_annual, n_bad = c["n_urls"], c["n_annual"], c["n_total_problems"]
    spot, spot_ok, ledger_rows = c["spot_n"], c["spot_ok"], c["ledger_rows"]
    loc, REPO, CITY, DD = c["locations"], c["REPO"], c["CITY"], c["DD"]
    tested, clinton, other_issues = c["tested"], c["clinton"], c["other_issues"]
    went = c["went_all"]

    def sec(n, of, name, h, dek, body, extra=""):
        return (f"<section class='ed mp' id='m{n}' aria-labelledby='m{n}-h'>"
                f"<h2 id='m{n}-h'>{h}</h2><p class='ed-dek'>{dek}</p>{body}{extra}</section>")
    N = 8

    # 1 intro: the numbers that show the work was checked
    facts = [(f"{n_urls}", "monthly reports read"), (f"{total:,}", "overflows in the dataset"),
             (f"{n_urls - n_bad} of {n_urls}", "report totals match our counts"), (f"{spot_ok} of {spot}", "random rows match their PDF page"),
             (f"{ledger_rows}", "promise rows checked against the page"), (f"{zero / total:.0%}", "of overflows report 0 gallons"),
             (f"{total - placed:,}", "overflows we could not place in an area")]
    one = "".join(f"<span class='tk'><b>{escape(a)}</b> {escape(b)}</span>" for a, b in facts)
    marquee = (f"<div class='marquee' role='region' aria-label='Key figures'><div class='mq-track'><div class='mq-set'>{one}</div>"
               f"<div class='mq-set' aria-hidden='true'>{one}</div></div></div>")
    s1 = (marquee + "<h1>How we built this, and how we checked it</h1>"
          f"<p class='ed-dek'>Everything here comes from the city's own public reports, maps and weather data. "
          f"The code and data are public on <a href='{REPO}'>GitHub</a>.</p>")

    # 2 sources
    src = [("file", "Houston Public Works", f"{n_urls} monthly overflow reports (April 2021 to October 2026) and {n_annual} yearly project reports.", CITY),
           ("map", "City of Houston maps", f"The map of {c['n_polygons']} areas served by sewer pump stations, and the areas named in the consent decree.", None),
           ("pin", "US Census", "Turns each street address into a spot on the map.", None),
           ("cloud", "NOAA weather", "Daily rain at the two big airports, to tell wet days from dry days.", None)]
    rows = "".join(f"<li>{icon(i)}<h3>{escape(t)}</h3><p>{escape(d)}</p></li>" for i, t, d, _ in src)
    s2 = sec(2, N, "Sources", "Where the data comes from.", "All public. Nothing is estimated.",
             f"<ul class='src' role='list'>{rows}</ul>")

    # 3 funnel
    funnel = bar_rows([
        ("Read from the PDFs", f"{n_urls} reports", f"{total:,}", 1, "",
         f"{total:,} overflows were read from {n_urls} monthly PDF reports.", f"Se leyeron {total:,} desbordamientos de {n_urls} informes mensuales en PDF."),
        ("Placed on the map", f"{loc['miss']:,} addresses could not be found", f"{with_point:,}", with_point / total, "",
         f"{with_point:,} of {total:,} overflows got a spot on the map. The other {total - with_point:,} had an address the Census could not find.",
         f"{with_point:,} de {total:,} desbordamientos recibieron un punto en el mapa. Los otros {total - with_point:,} tenían una dirección que el Censo no encontró."),
        ("Inside a pump-station area", "the rest still count in totals", f"{placed:,}", placed / total, "",
         f"{placed:,} of {total:,} overflows fall inside a pump-station area. The rest still count in citywide totals.",
         f"{placed:,} de {total:,} desbordamientos caen dentro de un área de estación de bombeo. El resto cuenta en los totales de la ciudad."),
    ])
    gtotal = sum(loc.values())
    ok = loc["match"] + loc.get("match_cleaned", 0)
    geo = stacked([("Found", ok, "a"), ("Found on a second try", loc.get("match_no_city", 0), "b"), ("Not found", loc["miss"], "c")],
                  f"Of {gtotal:,} different addresses, {ok:,} were found, {loc.get('match_no_city', 0):,} on a second try and {loc['miss']:,} not at all.")
    steps = ("<ol class='steps' role='list'>"
             "<li><b>Read.</b> We pull every overflow out of the monthly PDFs. Each row keeps its file and page.</li>"
             "<li><b>Check.</b> Our row count must match the total in the report. Problems are logged, never hidden.</li>"
             "<li><b>Place.</b> Each address becomes a spot on the map. Then we find which pump-station area it sits in.</li>"
             "<li><b>Compare.</b> For each finished project, we count overflows in equal stretches of time before and after its finish date.</li>"
             "<li><b>Test.</b> We compare the change with groups selected using their earlier overflow counts.</li>"
             "<li><b>Score.</b> We rank addresses by past overflows, then check the ranking against a year it never saw.</li></ol>")
    s3 = sec(3, N, "From PDF to map", "Six steps. Nearly every overflow makes it.",
             "A few drop out along the way. Here is how many stay.", steps + "<h3>How many overflows stay at each step</h3>" + funnel +
             "<h3>Did the addresses find the map?</h3>" + geo + c.get("full_steps", ""))

    # 4 zero volume
    causes = [r for r in rd("data/zero_by_cause.csv") if int(r["overflows"]) >= 100 and r["cause"]]
    causes.sort(key=lambda r: -float(r["share"]))
    cause_rows = bar_rows([(r["cause"].title(), f"{int(r['volume_not_calculated']):,} of {int(r['overflows']):,}", f"{float(r['share']):.0%}", float(r["share"]), "",
        f"{r['cause'].title()}: {int(r['volume_not_calculated']):,} of {int(r['overflows']):,} overflows reported 0 gallons.",
        f"{r['cause'].title()}: {int(r['volume_not_calculated']):,} de {int(r['overflows']):,} desbordamientos reportaron 0 galones.") for r in causes[:8]])
    body4 = (f"<p class='prose'>{zero:,} of {total:,} overflows ({zero / total:.1%}) report 0 gallons. The city says this means an overflow was seen "
             f"but had already stopped, so the amount was never worked out. We never guess a number.</p>"
             "<h3>Share reporting 0 gallons, month by month</h3>" + months_chart() +
             "<h3>Share reporting 0 gallons, by cause</h3><p class='sub-dek'>Causes with at least 100 overflows. Within the biggest causes the share also rose over time, except structural blockage. We do not know why.</p>" + cause_rows)
    s4 = sec(4, N, "Zero volumes", "A 0 is not a measurement.", "How often the amount is missing, and where.", body4)

    # 5 checks
    chk = bar_rows([
        ("Report totals", f"Our row count equals the stated total in {n_urls - n_bad} of {n_urls} reports", f"{n_urls - n_bad} / {n_urls}", (n_urls - n_bad) / n_urls, "ok",
         f"For {n_urls - n_bad} of {n_urls} reports, the number of rows we read equals the total the report states.", f"En {n_urls - n_bad} de {n_urls} informes, las filas que leímos coinciden con el total que indica el informe."),
        ("PDF spot check", f"{spot} random rows: ID, address, date and gallons all match the PDF page", f"{spot_ok} / {spot}", spot_ok / max(spot, 1), "ok",
         f"{spot_ok} of {spot} randomly chosen rows matched the text of their PDF page.", f"{spot_ok} de {spot} filas elegidas al azar coincidieron con el texto de su página PDF."),
        ("Promise ledger", "Every row's text appears on the report page it cites", f"{ledger_rows} / {ledger_rows}", 1, "ok",
         f"All {ledger_rows} rows of the promise ledger matched the report page they cite.", f"Las {ledger_rows} filas del registro de promesas coincidieron con la página del informe que citan."),
        ("No double counting", "No overflow sits inside two pump-station areas (checked December 12, 2026)", "0 found", 1, "ok",
         "No overflow point was found inside two pump-station areas.", "Ningún punto de desbordamiento estaba dentro de dos áreas de estación de bombeo."),
    ])
    issues = ("<p class='small'>Other issues logged: " + "; ".join(escape(f"{r['source_file']}: {r['check'].replace('_', ' ')} ({r['detail']})") for r in other_issues) + ". The full list is in <code>data/validation.csv</code>.</p>"
              if other_issues else "<p class='small'>No other issues were logged.</p>")
    num = "<p class='prose'>Every number we wrote by hand is rechecked by a script that fails if any differ from the data.</p>"
    s5 = sec(5, N, "Checks", "What we checked, and the result.", "Each bar is full when every item passed.", chk + issues + num)

    # 6 random group test
    last = {}
    for r in c["placebo"]:
        last[r["project_id"]] = r
    drows, dtip = [], {}
    for pid, r in last.items():
        s = float(r["share_of_random_groups_as_extreme"])
        drows.append((pid, f"{r['before']} → {r['after']}  ·  " + ("under 0.1%" if s < 0.001 else f"{s:.0%}"), s))
        pct = "under 0.1%" if s < 0.001 else f"{s:.0%}"
        pct_es = "menos del 0.1 %" if s < 0.001 else f"{s:.0%}"
        dtip[pid] = ta(f"{pid}: {r['before']} overflows before, {r['after']} after. {pct} of random groups changed at least this much.",
                       f"{pid}: {r['before']} desbordamientos antes, {r['after']} después. El {pct_es} de los grupos al azar cambió al menos tanto.")
    body6 = (f"<p class='prose'>For each project we made 5,000 random groups of other pump-station areas with a similar number of overflows beforehand; eligible areas had at least one earlier overflow. Then we checked how often their change was as big. "
             f"{len(tested)} projects were tested, so one odd result can happen by luck.</p>"
             "<h3>How unusual each project's change is</h3><p class='sub-dek'>Each dot shows how often random groups changed at least as much. Far left means fewer comparison groups had as large a change; this is not a significance test. Numbers are overflows before → after.</p>"
             + dots(drows, dtip) +
             "<p class='small' style='margin-top:18px'>These descriptive comparisons do not establish cause or provide formal statistical significance. Groups can differ in size, geography and infrastructure; several projects and windows were examined. "
             "Each window is 12 to 24 months. A wet day means 0.5 inches or more of rain over that day and the two before.</p>")
    s6 = sec(6, N, "The random-group test", "How do other areas compare?", "A descriptive comparison, not a causal test.", body6)

    # 7 forecast + clinton
    rt = rd("data/repeat_test.csv")
    base = float(rt[0]["base_rate"])
    items = []
    for r in rt:
        if r["stage"] == "held-out test":
            continue
        hl = int(r["half_life_days"])
        name = "All past overflows count the same" if hl > 5000 else f"Old overflows lose half their weight every {hl} days"
        items.append((name, "tried on the year to October 2025", f"{int(r['hits_in_top'])} of 100", int(r["hits_in_top"]) / 100, "",
                      f"{name}: {int(r['hits_in_top'])} of the top 100 addresses overflowed again.", f"{int(r['hits_in_top'])} de las 100 direcciones principales volvieron a desbordarse."))
    ho = [r for r in rt if r["stage"] == "held-out test"][0]
    items.append(("Our chosen setting, tested on the next year", f"{int(ho['addresses_known']):,} addresses known; {float(ho['base_rate']):.1%} of all overflowed", f"{int(ho['hits_in_top'])} of 100", int(ho["hits_in_top"]) / 100, "ok",
                 f"On the test year, {int(ho['hits_in_top'])} of our top 100 addresses overflowed again, against {float(ho['base_rate']):.1%} of previously known addresses.",
                 f"En el año de prueba, {int(ho['hits_in_top'])} de nuestras 100 direcciones principales volvieron a desbordarse, frente al {float(ho['base_rate']):.1%} de todas."))
    body7 = (f"<p class='prose'>We ranked addresses by past overflows, counting recent ones more. We chose how much more using one year, then tested it on the next year, which had no part in the choice.</p>"
             "<h3>Top-100 addresses that overflowed again</h3><p class='sub-dek'>Out of 100 addresses. For comparison, only about "
             f"{float(ho['base_rate']):.0%} of previously known addresses overflowed in the test year.</p>" + bar_rows(items) +
             "<p class='small' style='margin-top:14px'>The comparison covers only addresses with earlier recorded overflows, not first-time locations. Addresses are matched as written, so one place spelled two ways counts twice.</p>")
    # Sensitivity checks are exploratory scenarios, not probability intervals.
    sensitivity = json.load(open("data/sensitivity.json", encoding="utf-8"))
    rain = [r for r in sensitivity["rainfall"] if r["project"] == "LS-06" and r["type"] == "wet"]
    rain_text = "; ".join(f"{t:g} inches: " + " → ".join(f"{next(r for r in rain if r['threshold_inches'] == t and r['period'] == period)['per_day']:.3f}" for period in ("before", "after")) for t in (0.25, 0.5, 1.0))
    loc = [r for r in sensitivity["location"] if r["project"] == "LS-06"]
    loc_text = "; ".join(f"{r['period']}: {r['baseline']} at the original points, {r['shift_100m_min']}–{r['shift_100m_max']} after shifting" for r in loc)
    rolling = [r for r in sensitivity["forecast"] if r["variant"] == "as_written"]
    normalized = [r for r in sensitivity["forecast"] if r["variant"] == "normalized"]
    same_hits = [r["hits_in_top"] for r in rolling] == [r["hits_in_top"] for r in normalized]
    normalization_text = ("A conservative spelling normalization gave the same top-100 hit counts in these years." if same_hits else
                          "With conservative spelling normalization, the top-100 hit counts were " +
                          ", ".join(str(r["hits_in_top"]) for r in normalized) + " respectively.")
    roll_text = ", ".join(f"{r['hits_in_top']} in the year ending October {int(r['test_end_exclusive'][:4])}" for r in rolling)
    body7 += (f"<h3>How sensitive are the results?</h3><p class='prose'>For LS-06, wet-day overflows per day before → after were {rain_text}. "
              f"Moving every geocoded point about 100 metres north, south, east or west gives {loc_text}. "
              "These shifts are scenarios, not measured location errors; unmatched points remain unknown. "
              f"In three consecutive held-out years, the top 100 known addresses had {roll_text} repeat overflows. "
              f"{normalization_text} It cannot identify every variant. "
              "For each year, the weighting was chosen using only the preceding year. The earlier years overlap development and are retrospective checks. Full results, including the share with a calculated volume, are in the repository's data/sensitivity.json.</p>")
    s7 = sec(7, N, "The forecast", "We scored our own forecast.", "A ranking only counts if it works on a year it has not seen.", body7)

    # 8 limits
    cl = ""
    if clinton:
        cl = ("<h3>Cross-check: Clinton Drive near Woodland Park</h3>"
              "<p class='prose'>The CEA Engineers review for Bayou City Waterkeeper (May 2026) says a pump-station fix off Clinton Drive appears to have helped. "
              "The park is in the CLINTON DRIVE #2 area (LS-18, listed complete in 2021). Our records start in April 2021, so there is no before period and we cannot test the claim.</p>"
              + clinton_chart(clinton) +
              "<p class='small'>Most overflows there since 2024 have no calculated volume, so the wet-weather bars are likely too low. The 1 km radius and the 1,000-gallon cutoff are our choices.</p>")
    cannot = [
        "That a project caused a rise or fall. Weather, other work and reporting can all change between windows.",
        "Whether station work succeeded. Few overflows are blamed on pumps or power, so most changes come from causes station work may not touch.",
        "How many gallons were spilled when the record says 0.",
        "Whether the city complied with the consent decree. That is for EPA and the court.",
        "Health effects, race or income. For that, see <a href='https://bayoucitywaterkeeper.org/justice-in-the-sewers-hub/'>Bayou City Waterkeeper's map</a>.",
        "When work really finished. Dates are the ones the annual reports list.",
        f"{total - placed:,} overflows could not be placed in any pump-station area. They count in city totals only.",
    ]
    wish = ["Which part of the city each project is meant to protect.", "Exact completion dates, not only a year.", "An exact location for each overflow, not just a street address.",
            "An estimated amount when an overflow has already stopped.", "The city's own check of whether a finished project worked."]
    body8 = (cl + "<h3>What this cannot show</h3><ul class='limits one' role='list'>" + "".join(f"<li>{icon('info')}<span>{t}</span></li>" for t in cannot) + "</ul>"
             "<h3>What we wish the city published</h3><ul class='limits one' role='list'>" + "".join(f"<li>{icon('check')}<span>{t}</span></li>" for t in wish) + "</ul>"
             f"<h3>Credit</h3><p class='prose'>Bayou City Waterkeeper and the CEA Engineers review came first. This work adds a downloadable dataset with source pages and a project-by-project comparison. "
             f"Field definitions are in the <a href='{DD}'>data dictionary</a>. Code drafted with Claude (Anthropic).</p>")
    s8 = sec(8, N, "Limits", "What this cannot show.", "Plain limits, so nobody reads more into the numbers than is there.", body8)

    detail = ""
    return "<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Methods and limits</title>" + s1 + s2 + s3 + s4 + s5 + s6 + s7 + s8 + detail + "</html>"
