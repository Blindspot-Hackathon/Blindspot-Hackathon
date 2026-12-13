"""Reproducible sensitivity checks; exploratory scenarios, not confidence intervals."""
import csv, json, math, re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
import analyze
import repeat


def rows(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def normalize(address):
    # Expand only common street-type words; do not guess unit numbers or street names.
    words = {'STREET': 'ST', 'ROAD': 'RD', 'AVENUE': 'AVE', 'BOULEVARD': 'BLVD',
             'DRIVE': 'DR', 'LANE': 'LN', 'COURT': 'CT', 'CIRCLE': 'CIR',
             'HIGHWAY': 'HWY', 'PARKWAY': 'PKWY'}
    tokens = re.sub(r'[,\.]+', ' ', address.upper()).split()
    return ' '.join(words.get(t, t) for t in tokens)


def forecasts(records):
    result = []
    for variant, key in [('as_written', lambda s: ' '.join(s.upper().split())), ('normalized', normalize)]:
        events = defaultdict(list)
        for r in records:
            events[key(r['address'])].append(date.fromisoformat(r['date']))
        for year in (2024, 2025, 2026):
            # Use an earlier 12-month tuning period; no test-period outcomes select the model.
            tune, cut, end = date(year-2, 11, 1), date(year-1, 11, 1), date(year, 11, 1)
            best = max(repeat.HALF_LIVES, key=lambda h: repeat.evaluate(events, tune, cut, h)['hits_in_top'])
            result.append({'variant': variant, 'test_start': cut.isoformat(), 'test_end_exclusive': end.isoformat(),
                           'tuning_start': tune.isoformat(), 'half_life_days': best, **repeat.evaluate(events, cut, end, best)})
    return result


def main():
    records = rows('data/overflows.csv')
    joined = rows('data/joined.csv')
    projects = [p for p in rows('projects.csv') if p['ls_names']]
    daily = defaultdict(list)
    for r in rows('data/rainfall.csv'):
        if r['PRCP'].strip():
            daily[date.fromisoformat(r['DATE'])].append(float(r['PRCP']))
    mean = {d: sum(v)/len(v) for d, v in daily.items()}
    totals = {d: sum(mean[d-timedelta(days=k)] for k in range(3)) for d in mean
              if all(d-timedelta(days=k) in mean for k in range(3))}
    out = {'forecast': forecasts(records), 'rainfall': [], 'location': [], 'volume': []}
    geoms = {}
    for f in json.load(open('data/boundaries.geojson'))['features']:
        if f.get('geometry'):
            name = f['properties'].get('LS_NAME') or f['properties'].get('LS_name')
            geoms[name] = f['geometry']
    bounds = {}
    for name, geom in geoms.items():
        polys = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']
        points = [point for poly in polys for ring in poly for point in ring]
        bounds[name] = (min(pt[0] for pt in points), min(pt[1] for pt in points),
                        max(pt[0] for pt in points), max(pt[1] for pt in points))
    for p in projects:
        done = date.fromisoformat(p['completion_date'])
        group = set(p['ls_names'].split(';'))
        span = min(730, (done-date(2021,4,1)).days, (date(2026,10,31)-done).days)
        if span < 365 or not group <= geoms.keys():
            continue
        windows = [(done-timedelta(days=span), done), (done+timedelta(days=1), done+timedelta(days=span+1))]
        for label, (start, end) in zip(('before', 'after'), windows):
            relevant = [r for r in joined if start <= date.fromisoformat(r['date']) < end]
            local = [r for r in relevant if r['area'] in group]
            for threshold in (0.25, 0.5, 1.0):
                for kind in ('wet', 'dry'):
                    days = [start+timedelta(days=i) for i in range((end-start).days)]
                    eligible = [d for d in days if d in totals and ((totals[d] >= threshold) == (kind == 'wet'))]
                    eligible_set = set(eligible)
                    event_count = sum(date.fromisoformat(r['date']) in eligible_set for r in local)
                    out['rainfall'].append({'project': p['project_id'], 'period': label, 'threshold_inches': threshold,
                                            'type': kind, 'days': len(eligible), 'overflows': event_count,
                                            'per_day': round(event_count/len(eligible), 4) if eligible else None})
            out['volume'].append({'project': p['project_id'], 'period': label, 'events': len(local),
                                  'calculated': sum(r['zero_flag'] == '0' for r in local)})
            # Shift all geocoded points in four directions by ~100 m. This is a scenario,
            # not a claim about the accuracy or distribution of the underlying geocodes.
            scenarios = []
            for dx, dy in ((0,0),(100,0),(-100,0),(0,100),(0,-100)):
                count = 0
                for r in relevant:
                    if not r['lat'] or not r['lon']:
                        continue
                    lat, lon = float(r['lat']), float(r['lon'])
                    x = lon + dx/(111320*math.cos(math.radians(lat)))
                    y = lat + dy/111320
                    # Check only project areas; overlapping polygons are counted once.
                    if any(bounds[n][0] <= x <= bounds[n][2] and bounds[n][1] <= y <= bounds[n][3] and analyze.contains(geoms[n], x, y) for n in group):
                        count += 1
                scenarios.append(count)
            out['location'].append({'project': p['project_id'], 'period': label, 'baseline': scenarios[0],
                                    'shift_100m_min': min(scenarios[1:]), 'shift_100m_max': max(scenarios[1:]),
                                    'unmapped_all_areas': sum(not r['area'] for r in relevant)})
    Path('data/sensitivity.json').write_text(json.dumps(out, indent=2)+'\n')
    print('Wrote data/sensitivity.json')

if __name__ == '__main__':
    main()
