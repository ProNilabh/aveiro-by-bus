#!/usr/bin/env python3
"""Check the generated data against the timetable transcriptions and a set of sanity rules.

    python3 scripts/validate.py                 # checks data/gtfs, data/*.json against data/source
    python3 scripts/validate.py --pdf-dir DIR   # also re-reads the text PDFs (Line 11, Azul, Verde, ferry) with pdftotext

Checks:
  1. times never go backwards along a trip
  2. each table produces exactly as many trips as the PDF has columns
  3. every stop name is in the official list (an A/B side missing from the list is reported, not fatal)
  4. every stop has coordinates, or is flagged as approximate / missing
  5. no time is past 26:00
  6. each line's stop sequence, and every printed time, matches the transcription of the PDF
     (a stop whose name was taken from the official export instead of the PDF diagram is listed)
  7. calendar: holidays match the computed national + municipal holidays; services have dates
  8. the website JSON agrees with the GTFS files; alerts.json names real lines and stops
  9. what was taken from the official export: stop codes exist, its times sit between the printed
     times around them, every trip has a route line, linked trips (same bus carrying on) agree
 10. the release number is the same in version.json, the data, sw.js and README.md
 11. every drawn route reaches the stops it calls at (a stop more than 25 m from its route is listed)
 12. special days (calendar.json): on each one the GTFS files run exactly what the notice says
 13. every language has every interface text, with the same {placeholders} as the English one
 14. fare zones: every Aveirobus stop has one; every place where a line changes zone is listed in data/source/zones.json
     with what the network map shows there; the dotted line between the zones keeps every stop on its own side
 15. BusWay: every trip of data/source/busway/ is in the GTFS files with the same stops and times, once for each
     day type it runs on; on every day of the data the same trips run as BusWay's own calendar says (public holidays
     the data does not cover follow the booklet's rule); shared stops are close to the Aveirobus stop they became
 16. fares: data/source/fares.json has the expected shape, every product has a label in every language, and
     data/fares.json is what the build made from it
 17. data/sales.json (where to buy) has the expected shape and its day names have a text

Checks 2, 3, 6, 9, 12 and 14 are about Aveirobus (the timetable transcriptions and its notices); BusWay has check 15.

Exit code 0 = no errors (warnings are listed). Standard library only.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib_names import load_official, split_side, slug, strip_accents
from lib_calendar import Calendar, expected_holidays, GROUPS
from lib_feed import Overlay
from lib_geo import stops_off_route
import lib_zones
import lib_busway
import build_gtfs as B

ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', 'source')
GTFS = os.path.join(ROOT, 'data', 'gtfs')

errors, warnings, passed = [], [], []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def ok(msg):
    passed.append(msg)


def read(name):
    with open(os.path.join(GTFS, name), newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def mins(hms):
    h, m = hms.split(':')[:2]
    return int(h) * 60 + int(m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pdf-dir', help='folder with the aveirobus_media_N.pdf files (optional extra check)')
    args = ap.parse_args()

    official = set(load_official(os.path.join(SRC, 'official_stop_names.txt')))
    official_bases = {split_side(n)[0] for n in official}
    sources = B.load_sources()
    overlay = Overlay()
    resolved = B.resolve_stops(sources, overlay)
    stops = read('stops.txt')
    trips = read('trips.txt')
    stop_times = read('stop_times.txt')
    routes = read('routes.txt')
    calendar = read('calendar.txt')
    cal_dates = read('calendar_dates.txt')
    stop_by_id = {s['stop_id']: s for s in stops}
    # two operators: the checks made against the Aveirobus timetables and notices look at Aveirobus only
    own_routes = {r['route_id'] for r in routes if (r.get('agency_id') or 'AVEIROBUS') == 'AVEIROBUS'}
    own_stops = [s for s in stops if s.get('position_source') != 'busway']
    own_trips = [t for t in trips if t['route_id'] in own_routes]
    st_by_trip = defaultdict(list)
    for st in stop_times:
        st_by_trip[st['trip_id']].append(st)
    for v in st_by_trip.values():
        v.sort(key=lambda x: int(x['stop_sequence']))
    trips_by_route = defaultdict(list)
    for t in trips:
        trips_by_route[t['route_id']].append(t)

    # 1 + 5
    bad_order = bad_late = 0
    for tid, sts in st_by_trip.items():
        prev = None
        for st in sts:
            t = mins(st['departure_time'])
            if st['arrival_time'] != st['departure_time']:
                err('trip %s: arrival and departure differ at %s' % (tid, st['stop_id']))
            if prev is not None and t < prev:
                bad_order += 1
                err('trip %s: time goes backwards at %s (%s after %02d:%02d)' % (tid, st['stop_id'], st['departure_time'], prev // 60, prev % 60))
            if t > 26 * 60:
                bad_late += 1
                err('trip %s: time past 26:00 at %s (%s)' % (tid, st['stop_id'], st['departure_time']))
            prev = t
        if len(sts) < 2:
            err('trip %s has fewer than 2 stops' % tid)
    if not bad_order:
        ok('1. times never go backwards (%d trips, %d stop times)' % (len(st_by_trip), len(stop_times)))
    if not bad_late:
        ok('5. no time is past 26:00 (latest %s)' % max((st['departure_time'] for st in stop_times), default='-'))

    # 3
    missing_side = []
    bad_names = 0
    for s in own_stops:
        n = s['stop_name']
        if n in official:
            continue
        base, side = split_side(n)
        if side and base in official_bases:
            missing_side.append(n)
        else:
            bad_names += 1
            err('stop name not in the official list: %r' % n)
        if slug(n) != s['stop_id'] and not (s.get('stop_desc') and re.match(r'^%s-\d+$' % re.escape(slug(n)), s['stop_id'])):
            err('stop id %r does not match its name %r' % (s['stop_id'], n))
    if not bad_names:
        ok('3. every Aveirobus stop name is in the official list (%d stops)' % len(own_stops))
    for n in missing_side:
        warn('3. %r: the official list has this stop without this A/B side; the side comes from the timetable' % n)

    # 4
    no_pos = 0
    for s in stops:
        has = s['stop_lat'] != '' and s['stop_lon'] != ''
        src = s.get('position_source', '')
        if not has and src != 'missing':
            no_pos += 1
            err('stop %r has no coordinates and is not flagged' % s['stop_name'])
        if has:
            lat, lon = float(s['stop_lat']), float(s['stop_lon'])
            if src == 'busway':
                if not (40.05 < lat < 40.95 and -8.95 < lon < -8.25):
                    err('BusWay stop %r is outside the region its lines run in (%s, %s)' % (s['stop_name'], lat, lon))
            elif not (40.50 < lat < 40.76 and -8.80 < lon < -8.45):
                err('stop %r is outside the Aveiro area (%s, %s)' % (s['stop_name'], lat, lon))
        if src.startswith('approx'):
            warn('4. approximate position (%s): %s' % (src.split(':', 1)[-1], s['stop_name']))
        elif src == 'feed:alias':
            warn('4. position taken from the official export under an older stop name (to confirm): %s, %s' % (s['stop_name'], s.get('position_note', '')))
        elif src == 'osm:order':
            warn('4. position from an OpenStreetMap stop point found by order, not by name (to confirm): %s' % s['stop_name'])
        elif src == 'missing':
            warn('4. NO position yet: %s' % s['stop_name'])
    if not no_pos:
        n_osm = sum(1 for s in stops if s.get('position_source') == 'osm')
        n_man = sum(1 for s in stops if s.get('position_source') == 'manual')
        ok('4. every stop has coordinates or is flagged (%d from BusWay\'s data, %d from the official export, %d from OpenStreetMap by name, %d from OpenStreetMap by order, %d set by hand, %d approximate, %d missing)' % (
            sum(1 for s in stops if s.get('position_source') == 'busway'), sum(1 for s in stops if s.get('position_source', '').startswith('feed')),
            n_osm, sum(1 for s in stops if s.get('position_source') == 'osm:order'), n_man,
            sum(1 for s in stops if s.get('position_source', '').startswith('approx')), sum(1 for s in stops if s.get('position_source') == 'missing')))

    # 2 + 6
    adopted = []
    col_errors = seq_errors = time_errors = 0
    n_tables = n_cells = 0
    for entry, src in sources:
        rid = entry['id']
        if rid not in {r['route_id'] for r in routes}:
            err('line %s is in data/source but not in routes.txt' % rid)
            continue
        for direction in src['directions']:
            did = str(direction['direction_id'])
            # the name of each stop on the site: the PDF's, unless the official export names another stop of the pair there
            res = resolved['%s:%s' % (rid, did)]
            names = [r['name'] for r in res]
            for i, r in enumerate(res):
                if r['name'] != r['pdf']:
                    adopted.append('line %s dir %s, stop %d: the PDF diagram prints %r, the official export has %r' % (rid, did, i + 1, r['pdf'], r['name']))
            dtrips = [t for t in trips_by_route[rid] if t['direction_id'] == did]
            # stop sequence: the GTFS order (by stop_sequence = position in the line) must reproduce the transcription
            seen = {}
            for t in dtrips:
                for st in st_by_trip[t['trip_id']]:
                    k = int(st['stop_sequence'])
                    nm = stop_by_id[st['stop_id']]['stop_name']
                    if seen.setdefault(k, nm) != nm:
                        seq_errors += 1
                        err('line %s dir %s: position %d is both %r and %r' % (rid, did, k, seen[k], nm))
            for k, nm in seen.items():
                if k < 1 or k > len(names) or names[k - 1] != nm:
                    seq_errors += 1
                    err('line %s dir %s: stop %d in GTFS is %r but the timetable has %r' % (rid, did, k, nm, names[k - 1] if 0 < k <= len(names) else '?'))
            unserved = [n for i, n in enumerate(names) if (i + 1) not in seen]
            for n in unserved:
                warn('6. line %s dir %s: %r is in the stop diagram but no trip calls there' % (rid, did, n))
            for table in direction['tables']:
                n_tables += 1
                group = table['service']
                cols = B.table_columns(table)
                ridx = B.row_indices(direction, table)
                got_cols = defaultdict(list)
                for t in dtrips:
                    g, c = t['timetable_column'].split(':')
                    if g == group:
                        got_cols[int(c)].append(t)
                expect = [c for c in range(1, table['columns'] + 1) if any(cell for cell in cols[c - 1])]
                if sorted(got_cols) != expect:
                    col_errors += 1
                    err('line %s dir %s %s: PDF has %d columns with times, GTFS has trips for columns %s' % (rid, did, table['day_type'], len(expect), sorted(got_cols)))
                # every printed time
                for cnum in expect:
                    col = cols[cnum - 1]
                    printed = {ridx[r]: cell['t'] for r, cell in enumerate(col) if cell}
                    n_cells += len(printed)
                    union = {}
                    for t in got_cols.get(cnum, []):
                        for st in st_by_trip[t['trip_id']]:
                            if st.get('timepoint') == '1':
                                union[int(st['stop_sequence']) - 1] = mins(st['departure_time'])
                    if union != printed:
                        time_errors += 1
                        diff = {k: (printed.get(k), union.get(k)) for k in set(printed) | set(union) if printed.get(k) != union.get(k)}
                        err('line %s dir %s %s column %d: printed times and GTFS differ at stop positions %s' % (rid, did, table['day_type'], cnum, diff))
    if not col_errors:
        ok('2. trip counts match the PDF columns (%d tables)' % n_tables)
    if not seq_errors:
        ok('6a. every line\'s stop sequence matches the transcription (%d stop names taken from the official export instead of the PDF diagram)' % len(adopted))
    for a in adopted:
        warn('6. ' + a)
    if not time_errors:
        ok('6b. every printed time is in the GTFS files unchanged (%d cells)' % n_cells)

    # uncertain cells
    unc = [st for st in stop_times if st.get('uncertain')]
    for st in unc:
        warn('uncertain cell: trip %s at %s (%s)' % (st['trip_id'], stop_by_id[st['stop_id']]['stop_name'], st['departure_time'][:5]))
    ok('uncertain cells: %d' % len(unc))

    # 7 calendar
    cal = Calendar()
    years = sorted({cal.start.year, cal.end.year})
    exp = set()
    for y in range(years[0], years[-1] + 1):
        exp |= expected_holidays(y)
    listed = set(cal.holidays)
    in_window = lambda x: cal.start <= x <= cal.end
    miss = sorted(x for x in exp if in_window(x) and x not in listed)
    extra = sorted(x for x in listed if in_window(x) and x not in exp)
    if miss or extra:
        err('calendar.json holidays differ from the computed list: missing %s, unexpected %s' % ([str(x) for x in miss], [str(x) for x in extra]))
    else:
        ok('7. holidays in the feed window match the computed national + Aveiro municipal holidays (%d dates)' % sum(1 for x in listed if in_window(x)))
    used = {t['service_id'] for t in trips}
    have = {c['service_id'] for c in calendar}
    for sid in sorted(used - have):
        err('service %s is used by trips but missing from calendar.txt' % sid)
    for c in calendar:
        days = sum(int(c[d]) for d in ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'))
        adds = sum(1 for cd in cal_dates if cd['service_id'] == c['service_id'] and cd['exception_type'] == '1')
        if not days and not adds:
            warn('7. service %s never runs inside the feed window' % c['service_id'])

    # 8 website JSON
    try:
        net = json.load(open(os.path.join(ROOT, 'data', 'network.json'), encoding='utf-8'))
        n_json = 0
        for line in net['lines']:
            data = json.load(open(os.path.join(ROOT, 'data', 'lines', line['id'] + '.json'), encoding='utf-8'))
            for d in data['dirs']:
                n_json += len(d['trips'])
                for trip in d['trips']:
                    ts = [x for x in trip['t'] if x is not None]
                    if ts != sorted(ts):
                        err('website data: line %s has a trip with times out of order' % line['id'])
                    if len(trip['t']) != len(d['stops']):
                        err('website data: line %s trip length does not match its stop list' % line['id'])
        from collections import Counter
        for line in net['lines']:
            data = json.load(open(os.path.join(ROOT, 'data', 'lines', line['id'] + '.json'), encoding='utf-8'))
            in_json = Counter((trip['s'], tuple((d['stops'][i], x) for i, x in enumerate(trip['t']) if x is not None)) for d in data['dirs'] for trip in d['trips'])
            in_gtfs = Counter((t['service_id'], tuple((st['stop_id'], mins(st['departure_time'])) for st in st_by_trip[t['trip_id']])) for t in trips_by_route[line['id']])
            if in_json != in_gtfs:
                err('website data: line %s does not carry exactly the trips of the GTFS files (%d differ): run scripts/build_site_data.py' % (line['id'], sum(((in_json - in_gtfs) + (in_gtfs - in_json)).values())))
        if n_json != len(trips):
            err('website data has %d trips, GTFS has %d: run scripts/build_site_data.py' % (n_json, len(trips)))
        elif set(net['stops']) != set(stop_by_id):
            err('website data and GTFS have different stops: run scripts/build_site_data.py')
        else:
            ok('8a. website JSON agrees with the GTFS files, stop by stop and minute by minute (%d trips, %d stops)' % (n_json, len(net['stops'])))
        alerts = json.load(open(os.path.join(ROOT, 'data', 'alerts.json'), encoding='utf-8')).get('alerts', [])
        names = {s['stop_name'] for s in stops}
        line_ids = {r['route_id'] for r in routes}
        bad = 0
        for a in alerts:
            for l in a.get('lines', []) + list(a.get('stops_not_served', {})):
                if l not in line_ids:
                    bad += 1
                    warn('8. alert %s names line %r, which is not on the site (yet)' % (a.get('id'), l))
            for n in a.get('stops', []) + [x for v in a.get('stops_not_served', {}).values() for x in v]:
                if n not in names:
                    bad += 1
                    err('alert %s names an unknown stop %r' % (a.get('id'), n))
            for k in ('title', 'text'):
                if not (a.get(k, {}).get('en') and a.get(k, {}).get('pt')):
                    err('alert %s needs %s in both en and pt' % (a.get('id'), k))
            for k in ('from', 'until'):
                if a.get(k):
                    try:
                        dt.date.fromisoformat(a[k])
                    except ValueError:
                        err('alert %s: %s must be YYYY-MM-DD' % (a.get('id'), k))
        if not bad:
            ok('8b. alerts.json: %d alert(s), all lines and stops exist' % len(alerts))
    except FileNotFoundError as e:
        err('website data missing: %s' % e)

    own_ids = {t['trip_id'] for t in own_trips}
    check_export(overlay, own_stops, own_trips, {tid: rows for tid, rows in st_by_trip.items() if tid in own_ids})
    check_sales()
    check_version()

    # ---- 11. drawn routes and stop positions agree
    off = stops_off_route(stops, trips, [r for rows in st_by_trip.values() for r in rows], read('shapes.txt'))
    other = defaultdict(set)
    for rid, did, name, metres in off:
        if rid in own_routes:
            warn('11. line %s direction %s: the drawn route does not reach %s; its point for that stop is %d m from the stop' % (rid, did, name, metres))
        else:
            other[(name, metres)].add(rid)
    for (name, metres), rids in sorted(other.items(), key=lambda kv: -kv[0][1]):          # BusWay: one line for each stop, not for each line
        warn('11. BusWay: %s is %d m from the route line of %s' % (name, metres, ', '.join(sorted(rids))))
    if not off:
        ok('11. every drawn route reaches the stops it calls at, within 25 m')

    # ---- 12. special days, checked from the GTFS files alone
    import datetime as _dt
    wk = ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')
    def runs(sid, day):
        ymd = day.strftime('%Y%m%d')
        for cd in cal_dates:
            if cd['service_id'] == sid and cd['date'] == ymd:
                return cd['exception_type'] == '1'
        c = next((c for c in calendar if c['service_id'] == sid), None)
        return bool(c) and c['start_date'] <= ymd <= c['end_date'] and c[wk[day.weekday()]] == '1'
    ferry = {r['route_id'] for r in read('routes.txt') if r['route_type'] == '4'}
    hmin = lambda x: int(x[:2]) * 60 + int(x[3:5])
    n_days = bad = 0
    for notice in cal.raw.get('special_days', []):
        for rule in notice['rules']:
            for ds in rule['dates']:
                day = _dt.date.fromisoformat(ds)
                n_days += 1
                today = [t for t in own_trips if runs(t['service_id'], day)]          # the notices are Aveirobus's
                start = lambda t: hmin(st_by_trip[t['trip_id']][0]['departure_time'])
                if 'bus' in rule.get('no_service', []):
                    left = [t['trip_id'] for t in today if t['route_id'] not in ferry]
                    if left:
                        bad += 1
                        err('12. %s: the notice says no buses run, but %d bus trips do (%s ...)' % (ds, len(left), left[0]))
                for w_ in rule.get('only_between', []):
                    a, b_ = hmin(w_["from"]), hmin(w_["to"])
                    out = [t['trip_id'] for t in today if t['route_id'] in w_['lines'] and not a <= start(t) <= b_]
                    inside = [t for t in today if t['route_id'] in w_['lines']]
                    if out or not inside:
                        bad += 1
                        err('12. %s: lines %s should run only between %s and %s (%d trips outside, %d inside)' % (ds, w_['lines'], w_['from'], w_['to'], len(out), len(inside)))
                for ld in rule.get('last_departures', []):
                    mine = [t for t in today if t['route_id'] == ld['line'] and int(t['direction_id']) == ld['direction']]
                    last = max(mine, key=start) if mine else None
                    hit = last and any(stop_by_id[r['stop_id']]['stop_name'] == ld['stop'] and r['departure_time'][:5] == ld['time'] for r in st_by_trip[last['trip_id']])
                    if not hit:
                        bad += 1
                        err('12. %s: line %s direction %s: the last trip of the day is not the %s from %s named in the notice' % (ds, ld['line'], ld['direction'], ld['time'], ld['stop']))
    if n_days and not bad:
        ok('12. special days: on %d days the GTFS files run exactly what the notices say' % n_days)

    # ---- 13. interface texts
    check_languages()

    # ---- 14. fare zones
    check_zones()

    # ---- 15. BusWay
    check_busway(stops, trips, st_by_trip, calendar, cal_dates, cal)

    # ---- 16. fares
    check_access()
    check_fares()

    # optional: re-read the text PDFs
    check_image_readings(sources)
    if args.pdf_dir:
        check_text_pdfs(args.pdf_dir, sources)

    print('PASSED')
    for p in passed:
        print('  ok  ' + p)
    if warnings:
        print('WARNINGS (%d)' % len(warnings))
        for w in warnings:
            print('  ..  ' + w)
    if errors:
        print('ERRORS (%d)' % len(errors))
        for e in errors:
            print('  !!  ' + e)
        return 1
    print('No errors.')
    return 0


def check_export(overlay, stops, trips, st_by_trip):
    """9. What the build took from the official GTFS export."""
    bad = 0
    if not overlay.present:
        warn('9. data/source/feed/ is missing: the build used OpenStreetMap positions and estimated times only')
        return
    for s in stops:
        code = s.get('stop_code', '')
        if s.get('position_source', '').startswith('feed'):
            ex = overlay.stop(code)
            if not ex:
                bad += 1
                err('stop %r: its official code %r is not in data/source/feed/stops.json' % (s['stop_name'], code))
            elif abs(ex[1] - float(s['stop_lat'])) > 1e-5 or abs(ex[2] - float(s['stop_lon'])) > 1e-5:
                bad += 1
                err('stop %r: its position is not the official one for code %s' % (s['stop_name'], code))
    codes = [s['stop_code'] for s in stops if s.get('stop_code')]
    dup = {c for c in codes if codes.count(c) > 1}
    for c in sorted(dup):
        bad += 1
        err('official stop code %s is used by more than one stop: %s' % (c, [s['stop_name'] for s in stops if s.get('stop_code') == c]))
    n_feed = n_est = 0
    by_id = {t['trip_id']: t for t in trips}
    for tid, sts in st_by_trip.items():
        last_pdf = None
        for k, st in enumerate(sts):
            src = st.get('time_source', '')
            if src == 'feed':
                n_feed += 1
            elif src == 'est':
                n_est += 1
            if (src == 'pdf') != (st.get('timepoint') == '1'):
                bad += 1
                err('trip %s at %s: timepoint and time_source disagree' % (tid, st['stop_id']))
        if sts[0].get('time_source') != 'pdf' or sts[-1].get('time_source') != 'pdf':
            bad += 1
            err('trip %s does not start and end on a printed time' % tid)
        ds = [float(st['shape_dist_traveled']) for st in sts if st.get('shape_dist_traveled', '') != '']
        if any(a > b + 0.05 for a, b in zip(ds, ds[1:])):
            bad += 1
            err('trip %s: distance along its route line goes backwards' % tid)
        if not by_id[tid].get('shape_id'):
            warn('9. trip %s has no route line' % tid)
    # trips that are the same bus carrying on: the shared stops must show the same minute in both
    n_link = 0
    for t in trips:
        for part in (t.get('continues_as') or '').split():
            n_link += 1
            other, seq = part.split('@')
            if other not in st_by_trip:
                bad += 1
                err('trip %s continues as %s, which does not exist' % (t['trip_id'], other))
                continue
            mine = [(st['stop_id'], st['departure_time']) for st in st_by_trip[t['trip_id']] if int(st['stop_sequence']) >= int(seq)]
            theirs = [(st['stop_id'], st['departure_time']) for st in st_by_trip[other]]
            if not any(theirs[k:k + len(mine)] == mine for k in range(0, 3)):
                bad += 1
                err('trip %s continues as %s, but the shared stops or their times differ' % (t['trip_id'], other))
    if not bad:
        ok('9. official export: %d stop positions and codes, %d times at stops without a printed time (%d more are estimated), %d trips carry on as another trip (%d links), all consistent' % (
            sum(1 for s in stops if s.get('position_source', '').startswith('feed')), n_feed, n_est, sum(1 for t in trips if t.get('continues_as')), n_link))


def check_languages():
    """13. js/i18n.js (English, Portuguese) and js/lang/*.js: same keys, same {placeholders}."""
    import glob
    line = re.compile(r"""^\s*'([A-Za-z0-9_.\- ()çãéíáõúÇ/]+)':\s*(['"])(.*)\2,\s*$""")
    twice = []
    def texts(lines, lg):
        out = {}
        for l in lines:
            m = line.match(l)
            if m:
                if m.group(1) in out:
                    twice.append((lg, m.group(1)))      # JavaScript keeps the last one without a word
                out[m.group(1)] = m.group(3)
        return out
    src = open(os.path.join(ROOT, 'js', 'i18n.js'), encoding='utf-8').read().split('\n')
    a, b = src.index('  en: {'), src.index('  pt: {')
    langs = {'en': texts(src[a:b], 'en'), 'pt': texts(src[b:], 'pt')}
    for f in sorted(glob.glob(os.path.join(ROOT, 'js', 'lang', '*.js'))):
        langs[os.path.basename(f)[:-3]] = texts(open(f, encoding='utf-8').read().split('\n'), os.path.basename(f)[:-3])
    holes = lambda x: sorted(re.findall(r'\{\w+\}', x))
    en, bad = langs['en'], 0
    for lg, k in twice:
        bad += 1; err('13. language %s has the text %s twice: only the second one is used' % (lg, k))
    for lg, d in sorted(langs.items()):
        missing = sorted(k for k in en if k not in d)
        extra = sorted(k for k in d if k not in en and not re.match(r'(g|n|hol)\.', k))
        differ = sorted(k for k in en if k in d and holes(d[k]) != holes(en[k]))
        for k in missing:
            bad += 1; err('13. language %s has no text for %s' % (lg, k))
        for k in extra:
            bad += 1; err('13. language %s has a text the English list does not have: %s' % (lg, k))
        for k in differ:
            bad += 1; err('13. language %s, %s: the {placeholders} differ from the English text' % (lg, k))
    listed = set(re.findall(r"\{ id: '(\w+)'", '\n'.join(src)))
    if listed != set(langs):
        bad += 1; err('13. the languages listed in js/i18n.js (%s) are not the ones that have texts (%s)' % (sorted(listed), sorted(langs)))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    for lg in langs:
        if lg not in ('en', 'pt') and ('js/lang/%s.js' % lg) not in sw:
            bad += 1; err('13. js/lang/%s.js is not in the offline file list of sw.js' % lg)
    # texts that the data asks for: day types and footnotes (Portuguese and English come with the data), BusWay's seasons, fare products
    try:
        net = json.load(open(os.path.join(ROOT, 'data', 'network.json'), encoding='utf-8'))
        need_other, need_all = set(), set()
        for g in net.get('day_groups', {}):
            need_other.add('g.' + g)
        for n, note in net.get('notes', {}).items():
            if note.get('bw'):
                if note['bw'] != 'A':
                    need_all |= {'bw.s.' + note['bw'], 'bw.s.' + note['bw'] + '.s'}
            else:
                need_other |= {'n.' + n, 'n.' + n + '.s'}
        fares_path = os.path.join(ROOT, 'data', 'fares.json')
        if os.path.exists(fares_path):
            F = json.load(open(fares_path, encoding='utf-8'))
            for op in F.values():
                for item in op.get('tickets', []) + op.get('passes', []) + (op.get('combined') or {}).get('tickets', []):
                    need_all.add('fare.' + item['id'])
        for lg, d in sorted(langs.items()):
            for k in sorted(need_all | (need_other if lg not in ('en', 'pt') else set())):
                if k not in d:
                    bad += 1; err('13. language %s has no text for %s, which the data needs' % (lg, k))
                elif k.startswith('fare.') and holes(d[k]):
                    bad += 1; err('13. language %s, %s: the name of a fare product has a {placeholder} that nothing fills in' % (lg, k))
    except FileNotFoundError:
        pass
    if not bad:
        ok('13. %d languages (%s), %d interface texts each, same placeholders; every day type, footnote and fare product in the data has its text' % (len(langs), ', '.join(sorted(langs)), len(en)))


def check_zones():
    """14. Fare zones: each stop's zone, the record of where lines change zone, and the dotted line between the zones."""
    path = os.path.join(SRC, 'zones.json')
    if not os.path.exists(path):
        warn('14. data/source/zones.json is missing: the map shows no zone line')
        return
    notes = json.load(open(path, encoding='utf-8'))
    net = json.load(open(os.path.join(ROOT, 'data', 'network.json'), encoding='utf-8'))
    S, G = net['stops'], net['groups']
    bad = 0
    own_lines = {l['id'] for l in net['lines'] if l.get('ag', 'AVEIROBUS') == 'AVEIROBUS'}
    for sid, s in S.items():
        mine = any(l in own_lines for l in s['l'])
        if mine and s.get('z') not in ('Z1', 'Z2', 'ZF'):
            bad += 1; err('14. stop %s has no fare zone (or an unknown one: %r)' % (s['n'], s.get('z')))
        if not mine and s.get('z'):
            bad += 1; err('14. stop %s has a fare zone (%s) but no Aveirobus line calls there' % (s['n'], s['z']))
    # every change of zone between two consecutive stops of a line, by stop group, both directions together
    seen = {}
    for line in net['lines']:
        if line['id'] not in own_lines:
            continue                                   # zones are Aveirobus's: BusWay has none
        data = json.load(open(os.path.join(ROOT, 'data', 'lines', line['id'] + '.json'), encoding='utf-8'))
        for d in data['dirs']:
            for a, b in zip(d['stops'], d['stops'][1:]):
                za, zb = S[a]['z'], S[b]['z']
                if {za, zb} == {'Z1', 'Z2'}:
                    two, one = (a, b) if za == 'Z2' else (b, a)
                    seen[(line['id'], G[S[two]['g']]['n'], G[S[one]['g']]['n'])] = True
    listed = {(c['line'], c['zone2'], c['zone1']): c for c in notes.get('crossings', [])}
    for k in sorted(seen):
        if k not in listed:
            bad += 1; err('14. line %s changes zone between %s (Zone 2) and %s (Zone 1): add it to the crossings in data/source/zones.json, with what the network map shows there' % k)
    for k, c in sorted(listed.items()):
        if k not in seen:
            bad += 1; err('14. data/source/zones.json lists line %s changing zone between %s and %s, but the timetables do not' % k)
        if c.get('network_map') not in ('same', 'differs'):
            bad += 1; err('14. data/source/zones.json, line %s: network_map must be "same" or "differs"' % c['line'])
    # stops whose zone the sources disagree on
    unclear = {n: u for u in notes.get('unclear', []) for n in u['stops']}
    marked = {s['n'] for s in S.values() if 'zq' in s}
    if marked != set(unclear):
        bad += 1; err('14. the stops marked "zone not clear" in network.json are not the ones in data/source/zones.json: run scripts/build_site_data.py')
    # stops whose zone the site takes from the network map instead of the timetable
    corrected = {n: c for c in notes.get('corrected', []) for n in c['stops']}
    got = {s['n']: (s['z'], s['zt']) for s in S.values() if 'zt' in s}
    want = {n: (c['zone'], c['timetable']) for n, c in corrected.items()}
    if got != want:
        bad += 1; err('14. the stops whose zone follows the network map are not the ones "corrected" in data/source/zones.json: run scripts/build.py')
    src_zone = {}
    for _, src in B.load_sources():
        for d in src['directions']:
            for st in d['stops']:
                src_zone.setdefault(st['name'], set()).add(st.get('zone', ''))
    for n, c in corrected.items():
        printed = set()
        for nm, zs in src_zone.items():
            if nm == n or split_side(nm)[0] == split_side(n)[0]:
                printed |= zs
        if printed and printed != {c['timetable']}:
            bad += 1; err('14. data/source/zones.json says the timetable prints %s for %s, but the transcription has %s' % (c['timetable'], n, sorted(printed)))
    # the dotted line
    z = net.get('zones') or {}
    edge = [[tuple(p) for p in line] for line in z.get('edge', [])]
    certain = [(sid, s['z'], s.get('lat'), s.get('lon')) for sid, s in S.items() if 'zq' not in s and 'lat' in s and s['z']]
    cfg = notes.get('edge', {})
    fresh, _ = lib_zones.zone_edge(certain, max_m=float(cfg.get('max_m', lib_zones.MAX_M)), round_m=float(cfg.get('round_m', lib_zones.ROUND_M)))
    fresh = [[(round(la, 5), round(lo, 5)) for la, lo in line] for line in fresh]
    if fresh != edge:
        bad += 1; err('14. the zone line in network.json is not the one the stops give: run scripts/build_site_data.py')
    res = lib_zones.check_edge(certain, edge, max_m=float(cfg.get('max_m', lib_zones.MAX_M)))
    for a, b, n in res['unseparated']:
        bad += 1; err('14. the zone line does not pass between %s (Zone 1) and %s (Zone 2)' % (S[a]['n'], S[b]['n']))
    if res['farthest'] > float(cfg.get('max_m', lib_zones.MAX_M)) + 1:
        bad += 1; err('14. the zone line runs %d m from the nearest stop, more than the %d m allowed' % (res['farthest'], cfg.get('max_m', lib_zones.MAX_M)))
    if res['worst_gap'] > 2 * float(cfg.get('round_m', lib_zones.ROUND_M)) + 1:
        bad += 1; err('14. the zone line is %d m off the halfway line somewhere' % res['worst_gap'])
    if not bad:
        n1 = sum(1 for s in S.values() if s['z'] == 'Z1')
        n2 = sum(1 for s in S.values() if s['z'] == 'Z2')
        nf = sum(1 for s in S.values() if s['z'] == 'ZF')
        differ = sum(1 for c in listed.values() if c.get('network_map') == 'differs')
        ok('14. fare zones: %d stops in Zone 1, %d in Zone 2, %d on the ferry (%d BusWay-only stops have none); %d places where a line changes zone, %d of them drawn elsewhere on the network map; %d stops follow the network map instead of the timetable, %d are marked "not clear"; '
           'the zone line (%.1f km) separates all %d pairs of stops in different zones less than %d m apart, comes no closer than %d m to a stop and is at most %d m off the halfway line'
           % (n1, n2, nf, sum(1 for s in S.values() if not s['z']), len(listed), differ, len(got), len(marked), z.get('length_m', 0) / 1000.0, res['pairs'], lib_zones.PAIR_M, res['nearest_stop'][1] if res['nearest_stop'] else 0, res['worst_gap']))


def check_busway(stops, trips, st_by_trip, calendar, cal_dates, cal):
    """15. BusWay: the GTFS files carry BusWay's own data unchanged, and run it on the days its calendar says."""
    from collections import Counter
    if not lib_busway.present():
        warn('15. data/source/busway/ is missing: the site has no BusWay lines')
        return
    log_path = os.path.join(SRC, 'busway_log.json')
    if not os.path.exists(log_path):
        err('15. data/source/busway_log.json is missing: run scripts/build.py')
        return
    bw = lib_busway.load()
    log = json.load(open(log_path, encoding='utf-8'))
    same = {r['bw']: r['stop'] for r in log['same']}
    site_id = lambda b: same.get(b) or 'bw' + b
    stop_by_id = {s['stop_id']: s for s in stops}
    bad = 0
    # a) stops: BusWay's own stops keep its name and position; a shared stop is close to the Aveirobus stop it became
    for bid, b in bw['stops'].items():
        s = stop_by_id.get(site_id(bid))
        if s is None:
            bad += 1; err('15. BusWay stop %s (%s) is not in stops.txt' % (bid, b['name'])); continue
        d = lib_busway.metres((b['lat'], b['lon']), (float(s['stop_lat']), float(s['stop_lon'])))
        if bid in same:
            if d > lib_busway.NAME_M + 1:
                bad += 1; err('15. BusWay stop %s (%s) was made the same stop as %s, %d m away' % (bid, b['name'], s['stop_name'], d))
            if s.get('alt_code') != bid:
                bad += 1; err('15. stop %s does not carry the BusWay number %s' % (s['stop_name'], bid))
        elif s['stop_name'] != b['name'] or d > 1 or s.get('stop_code') != bid or s.get('zone_id'):
            bad += 1; err('15. BusWay stop %s (%s) is not in stops.txt as BusWay has it' % (bid, b['name']))
    if len(set(same.values())) != len(same):
        bad += 1; err('15. two BusWay stops were made the same Aveirobus stop')
    # other names filed by hand (busway_stops.json, also_called): the stop exists, is the one named, and the site carries the names
    try:
        net_stops = json.load(open(os.path.join(ROOT, 'data', 'network.json'), encoding='utf-8'))['stops']
    except FileNotFoundError:
        net_stops = None
    for x in lib_busway.overrides().get('also_called', []):
        b = bw['stops'].get(x['stop'])
        if b is None:
            bad += 1; err('15. busway_stops.json gives other names to BusWay stop %s, which is not in the data any more' % x['stop']); continue
        if x.get('name') and x['name'] != b['name']:
            bad += 1; err('15. busway_stops.json gives other names to BusWay stop %s as "%s", but BusWay now calls it "%s"' % (x['stop'], x['name'], b['name']))
        if not x.get('names') or not x.get('why'):
            bad += 1; err('15. busway_stops.json, also_called, stop %s: `names` and `why` (where the name is printed) are both needed' % x['stop'])
        if net_stops is not None and net_stops.get(site_id(x['stop']), {}).get('ak') != x.get('names'):
            bad += 1; err('15. the site data does not carry the other names of BusWay stop %s: run scripts/build.py' % x['stop'])
    # b) trips: every trip of the data, once for each day type its service runs on, with the same stops and minutes
    wk = ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')
    window = (cal.start.strftime('%Y%m%d'), cal.end.strftime('%Y%m%d'))
    single = lambda sid: bool(re.match(r'^F\d{8}$', sid)) and bw['calendar'][sid]['start'] == bw['calendar'][sid]['end']
    dropped = {sid for sid in bw['calendar'] if single(sid) and bw['calendar'][sid]['end'] < window[0]}
    classes = (('WD', range(0, 5)), ('SAT', (5,)), ('SUN', (6,)))
    want = Counter()
    for line in bw['lines']:
        for t in line['trips']:
            if t['s'] in dropped:
                continue
            p = line['patterns'][t['p']]
            key = tuple((site_id(b), m) for b, m in zip(p['stops'], t['t']))
            for cls, days in classes:
                if any(bw['calendar'][t['s']]['days'][d] for d in days):
                    want[('bw' + line['id'], 'BW.%s.%s' % (t['s'], cls), key)] += 1
    bw_routes = {'bw' + line['id'] for line in bw['lines']}
    got = Counter()
    for t in trips:
        if t['route_id'] in bw_routes:
            got[(t['route_id'], re.sub(r'_S\d+$', '', t['service_id']), tuple((st['stop_id'], mins(st['departure_time'])) for st in st_by_trip[t['trip_id']]))] += 1
    if want != got:
        bad += 1
        err('15. the BusWay trips in the GTFS files are not the trips of data/source/busway/ (%d missing, %d that should not be there): run scripts/build.py'
            % (sum((want - got).values()), sum((got - want).values())))
    # c) days: on every day of the site's data, the trips that run are the ones BusWay's own calendar runs that day
    rule_days = set(log['calendar']['holiday_rule_days'])
    by_sid = {c['service_id']: c for c in calendar}
    exc = {}
    for cd in cal_dates:
        exc[(cd['service_id'], cd['date'])] = cd['exception_type']
    def site_runs(sid, ymd, wd):
        e = exc.get((sid, ymd))
        if e:
            return e == '1'
        c = by_sid[sid]
        return c['start_date'] <= ymd <= c['end_date'] and c[wk[wd]] == '1'
    def source_runs(sid, ymd, wd):
        c = bw['calendar'][sid]
        if sid.startswith('PE') and any(p['start'].replace('-', '') <= ymd <= p['end'].replace('-', '') for p in cal.raw.get('busway_school_periods', [])):
            return bool(c['days'][6 if ymd in rule_days else wd])      # a school term from BusWay's notice, after the data's last date
        if ymd in rule_days:                                  # a public holiday the data has no entry for: Sundays and public holidays
            return bool(c['days'][6]) and c['start'] <= ymd <= c['end'] and not single(sid)
        return c['start'] <= ymd <= c['end'] and bool(c['days'][wd]) and ymd not in c['removed']
    n_days = day_bad = 0
    day = cal.start
    bw_trips = [(t, tuple((st['stop_id'], mins(st['departure_time'])) for st in st_by_trip[t['trip_id']])) for t in trips if t['route_id'] in bw_routes]
    src_trips = [('bw' + line['id'], t['s'], tuple((site_id(b), m) for b, m in zip(line['patterns'][t['p']]['stops'], t['t']))) for line in bw['lines'] for t in line['trips']]
    notice_days = {ds.replace('-', ''): rule for n in cal.raw.get('busway_special_days', []) for rule in n['rules'] for ds in rule['dates']}
    for ymd, rule in sorted(notice_days.items()):            # days changed by a notice from BusWay: exactly the departures it names
        mine = {}
        for t, key in bw_trips:
            if site_runs(t['service_id'], ymd, dt.datetime.strptime(ymd, '%Y%m%d').weekday()):
                mine.setdefault((t['route_id'][2:], int(t['direction_id'])), []).append((key[0][1], key))
        if 'only' in rule:
            want_day = {(o['line'], o['direction']): sorted(mins(x) for x in o['times']) for o in rule['only']}
            if {k: sorted(x[0] for x in v) for k, v in mine.items()} != want_day:
                bad += 1; err('15. on %s the BusWay departures are not the ones in its notice' % ymd)
        else:
            last = {(o['line'], o['direction']): mins(o['time']) for o in rule['last_departures']}
            for k, v in mine.items():
                top = max(x[0] for x in v)
                if top != last[k] if k in last else top > mins(rule['others_until']):
                    bad += 1; err('15. on %s the last BusWay trip of line %s direction %s starts at %02d:%02d, not as in the notice' % (ymd, k[0], k[1], top // 60, top % 60))
            # and nothing before the last departure is missing: the source trips of the named day type, up to that time
            for line in bw['lines']:
                wd_ = 5 if rule.get('except', {}).get(line['id'], rule['timetable']) == 'SAT' else 6
                for did in (0, 1):
                    k = (line['id'], did)
                    src = sum(1 for t in line['trips'] if line['patterns'][t['p']]['dir'] == did and not single(t['s']) and bw['calendar'][t['s']]['days'][wd_]
                              and bw['calendar'][t['s']]['start'] <= ymd <= bw['calendar'][t['s']]['end'] and t['t'][0] <= last.get(k, mins(rule['others_until'])))
                    if src != len(mine.get(k, [])):
                        bad += 1; err('15. on %s line %s direction %s runs %d trips, its data and notice give %d' % (ymd, line['id'], did, len(mine.get(k, [])), src))
    while day <= cal.end:
        ymd, wd = day.strftime('%Y%m%d'), day.weekday()
        if ymd in notice_days:
            day += dt.timedelta(days=1)
            continue
        a = Counter((rid, key) for rid, sid, key in src_trips if source_runs(sid, ymd, wd))
        b = Counter((t['route_id'], key) for t, key in bw_trips if site_runs(t['service_id'], ymd, wd))
        n_days += 1
        if a != b:
            day_bad += 1
            if day_bad <= 5:
                err('15. on %s the GTFS files run %d BusWay trips, BusWay\'s calendar %d' % (day.isoformat(), sum(b.values()), sum(a.values())))
        day += dt.timedelta(days=1)
    bad += day_bad
    # d) the rule for public holidays rests on what the data itself does: its one-day holiday timetables equal its Sunday ones
    hol = {x.strftime('%Y%m%d') for x, h in cal.holidays.items() if 'unicipal' not in h['pt']}
    proof = differ = 0
    for sid, c in bw['calendar'].items():
        if not single(sid) or c['start'] not in hol:
            continue
        for line in bw['lines']:
            key = lambda t: (line['patterns'][t['p']]['dir'], tuple(line['patterns'][t['p']]['stops']), tuple(t['t']))
            one = Counter(key(t) for t in line['trips'] if t['s'] == sid)
            sun = Counter(key(t) for t in line['trips'] if not single(t['s']) and bw['calendar'][t['s']]['days'][6]
                          and bw['calendar'][t['s']]['start'] <= c['start'] <= bw['calendar'][t['s']]['end'])
            if one == sun:
                proof += 1
            else:
                differ += 1
                warn('15. BusWay line %s on %s: its one-day timetable is not its Sunday timetable (the public-holiday rule rests on these being equal)' % (line['id'], c['start']))
    uncovered = sorted(d for d in hol if window[0] <= d <= window[1] and d in rule_days)
    for d in uncovered:
        warn('15. BusWay\'s data has no entry for the public holiday %s-%s-%s: the site runs its Sunday and public-holiday timetable that day (the rule of its booklet)' % (d[:4], d[4:6], d[6:]))
    school = log['calendar'].get('school_to', '')
    if school and school < window[1]:
        warn('15. BusWay: it is known which school-period trips run only until %s-%s-%s: download the current file and run scripts/import_busway.py before then' % (school[:4], school[4:6], school[6:]))
    if not bad:
        ok('15. BusWay: %d trips of its data are in the GTFS files unchanged, as %d day-type trips (%d one-day services before the site\'s data starts are left out); on each of %d days the same trips run as in its own calendar, and on %d days the ones in its holiday notice; '
           '%d of its %d stops are Aveirobus stops (none more than %d m apart), %d are its own; its holiday timetables equal its Sunday ones on %d line-days out of %d'
           % (sum(1 for line in bw['lines'] for t in line['trips'] if t['s'] not in dropped), sum(got.values()), len(dropped), n_days, len(notice_days),
              len(same), len(bw['stops']), max([int(r['m']) for r in log['same']] or [0]) + 1, len(bw['stops']) - len(same), proof, proof + differ))


def check_access():
    """17. Wheelchair access: the site and the GTFS files say "accessible" exactly for the operators that a named source confirmed."""
    A = json.load(open(os.path.join(SRC, 'accessibility.json'), encoding='utf-8'))
    net = json.load(open(os.path.join(ROOT, 'data', 'network.json'), encoding='utf-8'))
    agency = {r['route_id']: r['agency_id'] for r in read('routes.txt')}
    bad = 0
    for aid, a in net['agencies'].items():
        x = A.get(aid, {})
        if x.get('wheelchair') not in ('yes', 'unknown') or not x.get('source') or not x.get('date'):
            bad += 1; err('17. accessibility.json: %s needs wheelchair (yes or unknown), source and date' % aid)
        if (x.get('wheelchair') == 'yes') != bool(a.get('wheel')):
            bad += 1; err('17. %s: the site data and accessibility.json disagree on wheelchair access' % aid)
    wrong = [r['trip_id'] for r in read('trips.txt') if (r['wheelchair_accessible'] == '1') != (A.get(agency[r['route_id']], {}).get('wheelchair') == 'yes')]
    if wrong:
        bad += 1; err('17. %d trips have the wrong wheelchair_accessible value, first %s' % (len(wrong), wrong[0]))
    if not bad:
        ok('17. wheelchair access: %s' % ', '.join('%s %s' % (k, 'confirmed ' + a['wheel'] if a.get('wheel') else 'not confirmed') for k, a in net['agencies'].items()))


def check_fares():
    """16. Fares: the hand-copied tables have the expected shape, and the site's copy is the one the build makes."""
    path = os.path.join(SRC, 'fares.json')
    if not os.path.exists(path):
        warn('16. data/source/fares.json is missing: the site shows no fares')
        return
    F = json.load(open(path, encoding='utf-8'))
    bad, n = 0, 0
    ids = []
    def price(x, where, three=False):
        nonlocal bad
        vals = x if isinstance(x, list) else [x]
        if three and isinstance(x, list) and len(x) != 3:
            bad += 1; err('16. %s: three prices are expected (bus, ferry, both)' % where)
        for v in vals:
            if v is not None and not (isinstance(v, int) and 0 <= v <= 20000):
                bad += 1; err('16. %s: %r is not a price in cents' % (where, v))
    for op in ('aveirobus', 'busway'):
        o = F.get(op)
        if not o:
            bad += 1; err('16. data/source/fares.json has no %r' % op); continue
        try:
            dt.date.fromisoformat(o['doc']['in_force'])
            dt.date.fromisoformat(o['doc']['checked'])
        except (KeyError, ValueError):
            bad += 1; err('16. %s: doc.in_force and doc.checked must be dates (YYYY-MM-DD)' % op)
        for item in o.get('tickets', []) + o.get('passes', []) + (o.get('combined') or {}).get('tickets', []) + o.get('both', []):
            n += 1
            ids.append(item.get('id'))
            if not item.get('pt'):
                bad += 1; err('16. %s has no official name (pt)' % item.get('id'))
            if 'p' in item:
                price(item['p'], item['id'], three=(op == 'aveirobus' and isinstance(item['p'], list)))
            elif 'off' not in item:
                bad += 1; err('16. %s has neither a price nor a discount' % item.get('id'))
            for k in ('card', 'step'):
                if k in item:
                    price(item[k], item['id'] + ' ' + k)
        for k, v in (o.get('cards') or {}).items():
            price(v, op + ' card ' + k)
    if len(ids) != len(set(ids)):
        bad += 1; err('16. data/source/fares.json: a product id is used twice')
    needed = ['ab.driver', 'ab.ret.z1', 'ab.ret.z2', 'ab.ret.red', 'ab.ten.z1', 'ab.ten.z2', 'ab.pass.senior', 'bw.driver', 'bw.half', 'bw.ten', 'bw.prepaid', 'bw.day', 'bw.combo', 'bw.combo.ret',
              'bw.combo.ret.red', 'bw.pass.net', 'bw.pass.social', 'bw.pass.sub23']
    for k in needed:
        if k not in ids:
            bad += 1; err('16. data/source/fares.json: the product %r, which the trip fare box uses, is missing' % k)
    site = os.path.join(ROOT, 'data', 'fares.json')
    if not os.path.exists(site):
        bad += 1; err('16. data/fares.json is missing: run scripts/build.py')
    else:
        S = json.load(open(site, encoding='utf-8'))
        strip = lambda x: ({k: strip(v) for k, v in x.items() if not k.startswith('_') and k not in ('file', 'checked', 'model')} if isinstance(x, dict)
                           else [strip(v) for v in x] if isinstance(x, list) else x)
        if S != {'AVEIROBUS': strip(F['aveirobus']), 'BUSWAY': strip(F['busway'])}:
            bad += 1; err('16. data/fares.json is not what data/source/fares.json gives: run scripts/build.py')
    if not bad:
        ok('16. fares: %d products copied from the Aveirobus table (in force from %s) and the BusWay table (in force from %s); the site carries them unchanged'
           % (n, F['aveirobus']['doc']['in_force'], F['busway']['doc']['in_force']))


def check_sales():
    """18. Where to buy: the hand-copied hours and shops have the expected shape."""
    path = os.path.join(ROOT, 'data', 'sales.json')
    if not os.path.exists(path):
        err('18. data/sales.json is missing: the page Where to buy stays empty')
        return
    D = json.load(open(path, encoding='utf-8'))
    texts = open(os.path.join(ROOT, 'js', 'i18n.js'), encoding='utf-8').read()
    bad = 0
    span = re.compile(r'^([01]\d|2[0-3]):[0-5]\d–([01]\d|2[0-3]):[0-5]\d$')
    for b in D['terminal']['hours']:
        for day, hours in b['rows']:
            if "'buy.d.%s'" % day not in texts:
                bad += 1; err('18. data/sales.json: %r has no text buy.d.%s' % (day, day))
            if hours is not None and hours != '24 h' and not all(span.match(x) and x[:5] < x[6:] for x in hours.split(', ')):
                bad += 1; err('18. data/sales.json: %r is not a list of opening hours' % hours)
    for s in D['terminal']['special']:
        for d in s['dates']:
            dt.date.fromisoformat(d)
        if s['hours'] is not None and not span.match(s['hours']):
            bad += 1; err('18. data/sales.json: %r is not a list of opening hours' % s['hours'])
    for s in D['agents'] + D['shops']:
        if len(s) != 3 or not all(isinstance(x, str) and x.strip() for x in s):
            bad += 1; err('18. data/sales.json: a shop needs a name, a street and a place: %r' % (s,))
    if len({tuple(s) for s in D['shops']}) != len(D['shops']):
        bad += 1; err('18. data/sales.json: a shop is listed twice')
    if not bad:
        ok('18. where to buy: opening hours of %d desks, %d agents and %d shops, read on %s' % (len(D['terminal']['hours']), len(D['agents']), len(D['shops']), D['checked']))


def check_version():
    """10. One release number everywhere (semantic versioning: MAJOR.MINOR.PATCH)."""
    path = os.path.join(ROOT, 'version.json')
    if not os.path.exists(path):
        err('version.json is missing')
        return
    v = json.load(open(path, encoding='utf-8'))
    ver, date = v.get('version', ''), v.get('date', '')
    if not re.match(r'^\d+\.\d+\.\d+$', ver):
        err('version.json: %r is not MAJOR.MINOR.PATCH' % ver)
        return
    try:
        dt.date.fromisoformat(date)
    except ValueError:
        err('version.json: date %r is not YYYY-MM-DD' % date)
        return
    bad = 0
    feed = read('feed_info.txt')[0]
    if feed.get('feed_version') != ver:
        bad += 1
        err('feed_info.txt has version %r, version.json has %r: run scripts/build.py' % (feed.get('feed_version'), ver))
    try:
        net = json.load(open(os.path.join(ROOT, 'data', 'network.json'), encoding='utf-8'))
        if (net.get('app') or {}).get('version') != ver or (net.get('app') or {}).get('date') != date:
            bad += 1
            err('data/network.json has version %r, version.json has %r: run scripts/build.py' % ((net.get('app') or {}).get('version'), ver))
    except FileNotFoundError:
        pass
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    m = re.search(r"const CACHE = '([^']+)'", sw)
    if not m or not m.group(1).endswith('-' + ver):
        bad += 1
        err('sw.js: the cache name %r does not end in the release number %s' % (m.group(1) if m else None, ver))
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
    d = dt.date.fromisoformat(date)
    head = '## Patch notes — v%s (%d %s %d)' % (ver, d.day, months[d.month - 1], d.year)
    if head not in readme:
        bad += 1
        err('README.md: the heading %r is missing (the latest patch notes must be for the release in version.json)' % head)
    older = re.findall(r'^### v(\d+\.\d+\.\d+) ', readme, re.M)
    key = lambda x: tuple(int(p) for p in x.split('.'))
    if older != sorted(older, key=key, reverse=True) or any(key(o) >= key(ver) for o in older):
        bad += 1
        err('README.md: previous patch notes must be older than v%s and listed newest first (found %s)' % (ver, older))
    if not bad:
        ok('10. release %s (%s) is the same in version.json, the data, sw.js and README.md; %d earlier release(s) in the patch notes' % (ver, date, len(older)))


TIME = re.compile(r'^\d{1,2}[:.]\d{2}$')


def check_text_pdfs(pdf_dir, sources):
    """Independent re-read of the text-based PDFs: every row of times must equal the transcription."""
    if not shutil.which('pdftotext'):
        warn('pdftotext not found: skipped the PDF re-read')
        return
    for entry, src in sources:
        pdf = src.get('pdf', {})
        if pdf.get('format') != 'text':
            continue
        path = None
        for fn in os.listdir(pdf_dir):
            if fn.endswith(pdf['file']):
                path = os.path.join(pdf_dir, fn)
        if not path:
            warn('PDF %s not found in %s' % (pdf['file'], pdf_dir))
            continue
        text = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True).stdout
        rows, heads = [], []
        head = ''
        for line in text.splitlines():
            toks = line.split()
            times = [t for t in toks if TIME.match(t)]
            if len(times) >= 3:
                rows.append(times)
                heads.append(head)
            elif DAY_HEADING.search(line):
                head = ' '.join(toks)
        # The PDF may print the tables in another order than the transcription keeps them (the ferry sheet
        # groups by day type, then direction), so every table is looked up as a block of consecutive rows.
        used = [False] * len(rows)
        bad = 0
        total = 0
        for d in src['directions']:
            for table in d['tables']:
                block = [[re.sub(r'[a-z?]', '', c) for c in cells.split() if c != '-'] for name, cells in table['rows']]
                total += len(block)
                hit = None
                for i in range(len(rows) - len(block) + 1):
                    if not any(used[i:i + len(block)]) and rows[i:i + len(block)] == block:
                        if hit is None or squash(table['day_type']) in squash(heads[i]):
                            hit = i
                            if squash(table['day_type']) in squash(heads[i]):
                                break
                if hit is None:
                    bad += 1
                    err('PDF re-read, line %s dir %s %s: this table is not in the PDF text layer as transcribed' % (entry['id'], d['direction_id'], table['day_type']))
                    continue
                for i in range(hit, hit + len(block)):
                    used[i] = True
                if squash(table['day_type']) not in squash(heads[hit]):
                    bad += 1
                    err('PDF re-read, line %s dir %s: the table is under the heading %r in the PDF, the transcription says %r' % (
                        entry['id'], d['direction_id'], heads[hit], table['day_type']))
        left = used.count(False)
        if left:
            bad += 1
            err('PDF re-read, line %s: %d row(s) of times in the PDF are not in the transcription' % (entry['id'], left))
        if not bad:
            ok('PDF re-read: line %s matches the PDF text layer (%d rows, day-type headings included)' % (entry['id'], total))


def check_image_readings(sources):
    """The image-only timetables: every transcribed cell must equal the saved machine reading of the page."""
    path = os.path.join(SRC, 'ocr_readings.json')
    if not os.path.exists(path):
        warn('data/source/ocr_readings.json not found: the image timetables were not compared with the machine readings')
        return
    doc = json.load(open(path, encoding='utf-8'))['lines']
    for entry, src in sources:
        if src.get('pdf', {}).get('format') != 'image':
            continue
        rec = doc.get(entry['id'])
        if not rec:
            err('image readings: line %s is missing from ocr_readings.json' % entry['id'])
            continue
        tabs = [(d['direction_id'], t) for d in src['directions'] for t in d['tables']]
        if len(tabs) != len(rec['tables']):
            err('image readings: line %s has %d tables, the readings file has %d' % (entry['id'], len(tabs), len(rec['tables'])))
            continue
        cells = diff = bad = 0
        for (did, table), got in zip(tabs, rec['tables']):
            for (name, row), grow in zip(table['rows'], got['rows']):
                mine = [re.sub(r'[a-z?]', '', c) for c in row.split()]
                if len(mine) != len(grow):
                    bad += 1
                    err('image readings: line %s dir %s %s, row %r: %d cells, readings file has %d' % (entry['id'], did, table['day_type'], name, len(mine), len(grow)))
                    continue
                for c, g in zip(mine, grow):
                    glyph, ocr = (g, g) if isinstance(g, str) else g
                    cells += 1
                    if glyph != ocr:
                        diff += 1
                    if c != glyph:
                        bad += 1
                        err('image readings: line %s dir %s %s, row %r: transcription %s, glyph reader %s, OCR %s' % (entry['id'], did, table['day_type'], name, c, glyph, ocr))
        if not bad:
            ok('image readings: line %s equals the glyph reading of the page (%d cells; OCR differs on %d)' % (entry['id'], cells, diff))


DAY_HEADING = re.compile(r'DIAS\s+ÚTEIS|SÁBADOS?|DOMINGOS?|FIM[- ]DE[- ]SEMANA|FERIADOS|WORKING DAYS', re.I)


def squash(text):
    return re.sub(r'[^a-z0-9]', '', strip_accents(text).lower())


if __name__ == '__main__':
    sys.exit(main())
