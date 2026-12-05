#!/usr/bin/env python3
"""Build the GTFS-style files in data/gtfs/ from the reviewed timetable transcriptions.

Inputs (all in data/source/):
  lines.json            list of lines, colours
  lines/<id>.json       one transcription per timetable PDF (stops, tables, footnotes)
  calendar.json         feed window, public holidays, school terms
  stop_positions.json   where each stop is (written by place_stops.py, or by hand)
  shapes.json           each direction's path on the road (written by place_stops.py)

Cell syntax in the tables:  "07:45"  a time;  "-"  no call;  a lower-case letter after a time is a
footnote (e = school days, j = until 30 June, q = school Wed/Fri, t = school Mon/Tue/Thu);
a trailing "?" marks a cell that could not be read with certainty.

Standard library only.   Usage: python3 scripts/build_gtfs.py
"""
import csv
import datetime as dt
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib_names import slug, split_side
from lib_calendar import Calendar, GROUPS, NOTES, GROUP_NOTE, DAY_TYPES, service_id, encode_gtfs

ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', 'source')
OUT = os.path.join(ROOT, 'data', 'gtfs')

CELL = re.compile(r'^(\d{1,2})[:.](\d{2})([a-z]*)(\??)$')
AFTER_MIDNIGHT_BEFORE = 3 * 60 + 30     # a printed time earlier than 03:30 belongs to the previous service day
COMPLEMENT = {'e': 'ne', 'j': 'nj'}


def parse_cell(tok):
    if tok in ('-', '–', '—'):
        return None
    m = CELL.match(tok)
    if not m:
        raise ValueError('bad cell %r' % tok)
    h, mi = int(m.group(1)), int(m.group(2))
    if mi > 59 or h > 23:
        raise ValueError('bad time %r' % tok)
    return {'min': h * 60 + mi, 'notes': frozenset(m.group(3)), 'uncertain': bool(m.group(4)), 'raw': tok}


def fmt(minutes):
    return '%02d:%02d:00' % (minutes // 60, minutes % 60)


def load_sources():
    reg = json.load(open(os.path.join(SRC, 'lines.json'), encoding='utf-8'))
    out = []
    for entry in reg:
        src = json.load(open(os.path.join(SRC, 'lines', entry['id'] + '.json'), encoding='utf-8'))
        out.append((entry, src))
    return out


def table_columns(table):
    """-> list of columns; each column is a list of parsed cells aligned with the table rows."""
    rows = [[parse_cell(t) for t in r[1].split()] for r in table['rows']]
    n = table['columns']
    for r, parsed in zip(table['rows'], rows):
        if len(parsed) != n:
            raise ValueError('row %r has %d cells, table says %d columns' % (r[0], len(parsed), n))
    cols = []
    for c in range(n):
        col = [rows[r][c] for r in range(len(rows))]
        # service-day roll-over: times never go backwards inside a trip
        prev = None
        off = 0
        for cell in col:
            if cell is None:
                continue
            t = cell['min']
            if t < AFTER_MIDNIGHT_BEFORE:
                t += 1440
            if prev is not None and t < prev - 720:
                t += 1440
            cell['t'] = t
            prev = t
        cols.append(col)
    return cols


def row_indices(direction, table):
    """Map each table row to its index in the direction's full stop sequence (rows are an ordered subsequence)."""
    names = [s['name'] for s in direction['stops']]
    idx, pos = [], 0
    for r in table['rows']:
        try:
            k = names.index(r[0], pos)
        except ValueError:
            raise ValueError('table row %r is not in the stop sequence (after position %d)' % (r[0], pos))
        idx.append(k)
        pos = k + 1
    return idx


def variants(col, group):
    """Split a column into trips by footnote. -> list of (note_code, [cells or None])."""
    notes = set()
    for c in col:
        if c:
            notes |= c['notes']
    live = [c for c in col if c]
    if not live:
        return []
    if not notes:
        return [(GROUP_NOTE.get(group, ''), col)]
    if len(notes) > 1:
        raise ValueError('column mixes footnotes %s' % sorted(notes))
    n = next(iter(notes))
    if all(c['notes'] == {n} for c in live):
        return [(n, col)]
    if n not in COMPLEMENT:
        raise ValueError('footnote %r only on some cells of a column: not supported' % n)
    plain = [c if (c and not c['notes']) else None for c in col]
    return [(n, col), (COMPLEMENT[n], plain)]


def interpolate(direction, row_idx, cells, dist):
    """Times for every served stop of one trip. -> list of (stop index, minutes, timed?, uncertain?)"""
    timed = [(row_idx[r], c) for r, c in enumerate(cells) if c]
    if not timed:
        return []
    # a dash in a printed row means this trip does not call there: never estimate a time for it
    dashed = {row_idx[r] for r, c in enumerate(cells) if not c}
    skip = set()
    for rule in direction.get('not_served', []):
        # {"when_trip_serves": name?, "when_trip_lacks": name?, "stops": [names]}
        names = [s['name'] for s in direction['stops']]
        served_names = {names[i] for i, c in timed}
        ok = True
        if rule.get('when_trip_serves') and rule['when_trip_serves'] not in served_names:
            ok = False
        if rule.get('when_trip_lacks') and rule['when_trip_lacks'] in served_names:
            ok = False
        if ok:
            for item in rule['stops']:
                # "Name" = every occurrence of that stop; "Name#2" = only its second occurrence in this direction
                nm, _, occ = item.partition('#')
                hits = [i for i, n in enumerate(names) if n == nm]
                if not hits:
                    raise ValueError('not_served rule names %r, which is not a stop of this direction' % nm)
                skip |= {hits[int(occ) - 1]} if occ else set(hits)
    out = []
    for (i0, c0), (i1, c1) in zip(timed, timed[1:]):
        out.append((i0, c0['t'], True, c0['uncertain']))
        mids = [k for k in range(i0 + 1, i1) if k not in skip and k not in dashed and not direction['stops'][k].get('timed_only')]
        if not mids:
            continue
        d0, d1 = dist.get(i0), dist.get(i1)
        have = d0 is not None and d1 is not None and d1 > d0 and all(dist.get(k) is not None for k in mids)
        last = c0['t']
        for n, k in enumerate(mids):
            frac = (dist[k] - d0) / (d1 - d0) if have else (n + 1) / (len(mids) + 1)
            frac = min(1.0, max(0.0, frac))
            t = int(math.floor(c0['t'] + frac * (c1['t'] - c0['t'])))
            t = max(last, min(t, c1['t']))
            last = t
            out.append((k, t, False, False))
    i, c = timed[-1]
    out.append((i, c['t'], True, c['uncertain']))
    return out


def write_csv(name, header, rows):
    path = os.path.join(OUT, name)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        for r in rows:
            w.writerow(['' if v is None else v for v in r])
    return len(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    cal = Calendar()
    sources = load_sources()
    positions = json.load(open(os.path.join(SRC, 'stop_positions.json'), encoding='utf-8')) if os.path.exists(os.path.join(SRC, 'stop_positions.json')) else {}
    shapes = json.load(open(os.path.join(SRC, 'shapes.json'), encoding='utf-8')) if os.path.exists(os.path.join(SRC, 'shapes.json')) else {}
    manual_path = os.path.join(SRC, 'manual_positions.json')
    manual = json.load(open(manual_path, encoding='utf-8')).get('stops', {}) if os.path.exists(manual_path) else {}

    routes, trips, stop_times, shape_rows = [], [], [], []
    stops = {}                       # name -> {zone set, lines}
    used_services = {}
    problems = []

    for order, (entry, src) in enumerate(sources):
        rid = entry['id']
        rtype = 4 if src.get('mode') == 'ferry' else 3
        routes.append([rid, 'AVEIROBUS', entry['short_name'], src['name'], rtype, entry['color'], entry.get('text_color', 'FFFFFF'), order + 1,
                       'https://www.aveirobus.pt/'])
        for direction in src['directions']:
            did = direction['direction_id']
            key = '%s:%s' % (rid, did)
            shp = shapes.get(key)
            names = [s['name'] for s in direction['stops']]
            for s in direction['stops']:
                st = stops.setdefault(s['name'], {'zones': set(), 'lines': set()})
                st['zones'].add(s.get('zone', ''))
                st['lines'].add(rid)
            dist = {}
            if shp:
                # stops are listed in travel order (a name can occur twice on loops)
                seq, ptr = shp['stops'], 0
                for i, n in enumerate(names):
                    if ptr < len(seq) and seq[ptr][0] == n:
                        dist[i] = seq[ptr][1]
                        ptr += 1
                shape_id = '%s-%s' % (rid, did)
                acc = 0.0
                prev = None
                for n, (lat, lon) in enumerate(shp['points']):
                    if prev is not None:
                        acc += haversine(prev, (lat, lon))
                    shape_rows.append([shape_id, lat, lon, n + 1, round(acc, 1)])
                    prev = (lat, lon)
            else:
                shape_id = ''
            for table in direction['tables']:
                group = table['service']
                if group not in GROUPS:
                    raise SystemExit('unknown day type %r in line %s' % (group, rid))
                try:
                    cols = table_columns(table)
                    ridx = row_indices(direction, table)
                except ValueError as e:
                    raise SystemExit('line %s direction %s table %s: %s' % (rid, did, table['day_type'], e))
                for cnum, col in enumerate(cols, 1):
                    try:
                        vs = variants(col, group)
                    except ValueError as e:
                        raise SystemExit('line %s direction %s table %s column %d: %s' % (rid, did, table['day_type'], cnum, e))
                    if not vs:
                        problems.append('line %s dir %s %s column %d is empty' % (rid, did, group, cnum))
                    for note, cells in vs:
                        sid = service_id(group, note)
                        used_services[sid] = (group, note)
                        st_rows = interpolate(direction, ridx, cells, dist)
                        if len(st_rows) < 2:
                            continue
                        tid = '%s-%s-%s-%02d' % (rid, did, sid, cnum)
                        last_name = names[st_rows[-1][0]]
                        headsign = last_name
                        connects = table.get('column_marks', {}).get(str(cnum - 1), '')
                        trips.append([rid, sid, tid, headsign, did, shape_id, '%s:%d' % (group, cnum), connects])
                        # stop_sequence is the stop's position in the line's full stop list, so the
                        # printed order can be rebuilt from the GTFS files alone
                        for i, t, timed, unc in st_rows:
                            stop_times.append([tid, fmt(t), fmt(t), slug(names[i]), i + 1, 1 if timed else 0,
                                               dist.get(i, ''), 1 if unc else ''])

    # ---- stops
    stop_rows = []
    for name in sorted(stops, key=lambda n: slug(n)):
        info = stops[name]
        zones = sorted(z for z in info['zones'] if z)
        if len(zones) > 1:
            problems.append('stop %r has more than one zone in the timetables: %s' % (name, zones))
        base, side = split_side(name)
        p = positions.get(name)
        if name in manual:
            lat, lon = manual[name]
            p = {'lat': lat, 'lon': lon, 'source': 'manual'}
        if p:
            if p['source'] == 'approx':
                src_txt, note = 'approx:' + p.get('rule', ''), p.get('detail', '')
            elif p['source'] == 'osm' and p.get('match') == 'order':
                src_txt, note = 'osm:order', p.get('detail', '')        # an OSM stop point, identified by order not by name
            else:
                src_txt, note = p['source'], p.get('osm_id', '')
            stop_rows.append([slug(name), name, p['lat'], p['lon'], '/'.join(zones), 0, side, src_txt, note])
        else:
            problems.append('stop %r has no position' % name)
            stop_rows.append([slug(name), name, '', '', '/'.join(zones), 0, side, 'missing', ''])

    # ---- calendar
    cal_rows, cal_dates, cal_attr = [], [], []
    ymd = lambda x: x.strftime('%Y%m%d')
    for sid in sorted(used_services):
        group, note = used_services[sid]
        dates = cal.dates(group, note)
        flags, added, removed = encode_gtfs(dates, cal.start, cal.end)
        cal_rows.append([sid] + flags + [ymd(cal.start), ymd(cal.end)])
        for x in added:
            cal_dates.append([sid, ymd(x), 1])
        for x in removed:
            cal_dates.append([sid, ymd(x), 2])
        cal_attr.append([sid, group, note])

    os.makedirs(OUT, exist_ok=True)
    n = {}
    n['agency'] = write_csv('agency.txt', ['agency_id', 'agency_name', 'agency_url', 'agency_timezone', 'agency_lang', 'agency_phone'],
                            [['AVEIROBUS', 'Aveirobus', 'https://www.aveirobus.pt/', 'Europe/Lisbon', 'pt', '+351 234 322 322']])
    n['routes'] = write_csv('routes.txt', ['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_type', 'route_color',
                                           'route_text_color', 'route_sort_order', 'route_url'], routes)
    n['stops'] = write_csv('stops.txt', ['stop_id', 'stop_name', 'stop_lat', 'stop_lon', 'zone_id', 'location_type', 'platform_code',
                                         'position_source', 'position_note'], stop_rows)
    n['trips'] = write_csv('trips.txt', ['route_id', 'service_id', 'trip_id', 'trip_headsign', 'direction_id', 'shape_id', 'timetable_column', 'connects_with'], trips)
    n['stop_times'] = write_csv('stop_times.txt', ['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence', 'timepoint',
                                                   'shape_dist_traveled', 'uncertain'], stop_times)
    n['calendar'] = write_csv('calendar.txt', ['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday',
                                               'start_date', 'end_date'], cal_rows)
    n['calendar_dates'] = write_csv('calendar_dates.txt', ['service_id', 'date', 'exception_type'], cal_dates)
    n['calendar_attributes'] = write_csv('calendar_attributes.txt', ['service_id', 'service_group', 'service_note'], cal_attr)
    n['shapes'] = write_csv('shapes.txt', ['shape_id', 'shape_pt_lat', 'shape_pt_lon', 'shape_pt_sequence', 'shape_dist_traveled'], shape_rows)
    version = dt.date.today().strftime('%Y%m%d')
    n['feed_info'] = write_csv('feed_info.txt', ['feed_publisher_name', 'feed_publisher_url', 'feed_lang', 'feed_start_date', 'feed_end_date',
                                                 'feed_version', 'feed_contact_url'],
                               [['Aveiro by Bus (unofficial)', 'https://www.aveirobus.pt/', 'pt', ymd(cal.start), ymd(cal.end), version, '']])
    print('GTFS written to data/gtfs/: ' + ', '.join('%s %d' % kv for kv in n.items()))
    for p in problems:
        print('  ! ' + p)
    return 0


def haversine(a, b):
    r = 6371008.8
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


if __name__ == '__main__':
    sys.exit(main())
