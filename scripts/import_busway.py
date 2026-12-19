#!/usr/bin/env python3
"""Take the BusWay lines that serve Aveiro out of BusWay's public timetable data (GTFS).

    python3 -I scripts/import_busway.py FOLDER

FOLDER is the unpacked GTFS_CIRA.zip from https://gtfs.itbusway.eu/GTFS_CIRA.zip (the address the
Câmara Municipal de Aveiro gave for this purpose). Keep the zip and the folder OUTSIDE the repository:
only what this script writes to data/source/busway/ is published.

What is kept, exactly as the operator has it: the lines listed in data/source/busway_lines.json, every
trip of those lines with its time at every stop, the stops they call at (name, street, position), the
days each service runs, and the route line of each trip. Nothing is worked out or filled in here, with
two technical exceptions that change no time and no stop: route lines are thinned (points that lie
within SIMPLIFY_M metres of the line between their neighbours are dropped), and the distance of each
stop along its route line is measured again on the thinned line.

Everything this script cannot take at face value stops it with a message (a time with seconds, an
arrival that differs from the departure, a trip with no route line, a service it has no dates for).

Standard library only. Run it with -I so that nothing in FOLDER can be picked up as Python code.
"""
import csv
import datetime as dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', 'source')
OUT = os.path.join(SRC, 'busway')
SIMPLIFY_M = 2.5          # a route-line point closer than this to the line between its neighbours is dropped
NEAR_M = 80               # a route line 'passes' a stop when it comes this close to it
SPACING_W = 0.3           # how much the operator's own distances between stops count when a line passes a stop twice
R_EARTH = 6371008.8
DAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']


def fail(msg):
    sys.exit('import_busway: ' + msg)


def read(folder, name, needed=True):
    path = os.path.join(folder, name)
    if not os.path.isfile(path):
        if needed:
            fail('%s is missing from %s' % (name, folder))
        return []
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def minutes(text, where):
    parts = text.strip().split(':')
    if len(parts) != 3 or parts[2] != '00':
        fail('time %r in %s is not a whole minute' % (text, where))
    return int(parts[0]) * 60 + int(parts[1])


def to_xy(lat, lon, lat0):
    r = math.pi / 180
    return (lon * r * math.cos(lat0 * r) * R_EARTH, lat * r * R_EARTH)


def metres(a, b):
    """Distance between two (lat, lon) points; the same formula as lib_busway.metres."""
    r = math.pi / 180
    x = (b[1] - a[1]) * r * math.cos((a[0] + b[0]) * r / 2)
    y = (b[0] - a[0]) * r
    return R_EARTH * math.hypot(x, y)


def simplify(points, tol):
    """Douglas-Peucker on [(x, y)] -> indices kept."""
    if len(points) < 3:
        return list(range(len(points)))
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = points[a]
        bx, by = points[b]
        dx, dy = bx - ax, by - ay
        den = dx * dx + dy * dy
        worst, at = 0.0, -1
        for i in range(a + 1, b):
            px, py = points[i]
            if den == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                k = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / den))
                d = math.hypot(px - ax - k * dx, py - ay - k * dy)
            if d > worst:
                worst, at = d, i
        if worst > tol and at > 0:
            keep[at] = True
            stack.append((a, at))
            stack.append((at, b))
    return [i for i, k in enumerate(keep) if k]


def candidates(points, cum, p):
    """Places where the line comes close to p: the nearest point of every stretch that passes within NEAR_M,
    or the single nearest point of the whole line when it never does. -> [(distance along, distance off)]"""
    out, run, best_all = [], None, (0.0, float('inf'))
    for i in range(len(points) - 1):
        ax, ay = points[i]
        bx, by = points[i + 1]
        dx, dy = bx - ax, by - ay
        den = dx * dx + dy * dy
        k = 0.0 if den == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / den))
        off = math.hypot(p[0] - ax - k * dx, p[1] - ay - k * dy)
        d = cum[i] + k * (cum[i + 1] - cum[i])
        if off < best_all[1]:
            best_all = (d, off)
        if off <= NEAR_M:
            if run is None or off < run[1]:
                run = (d, off)
        elif run is not None:
            out.append(run)
            run = None
    if run is not None:
        out.append(run)
    return out or [best_all]


def locate(points, cum, stops_xy, given):
    """Where each stop of a trip lies along its route line. The line can pass a stop more than once (loops,
    there-and-back stretches), so the places are chosen together: in order along the line, as close to the
    stops as possible, and with the same spacing as the distances the operator gives between stops."""
    cands = [candidates(points, cum, p) for p in stops_xy]
    cost = [[c[1] for c in cands[0]]]
    back = [[-1] * len(cands[0])]
    for k in range(1, len(cands)):
        step = given[k] - given[k - 1]
        row, brow = [], []
        for d, off in cands[k]:
            best, arg = float('inf'), -1
            for i, (pd, _) in enumerate(cands[k - 1]):
                if pd > d + 0.5:
                    continue
                c = cost[k - 1][i] + SPACING_W * abs((d - pd) - step)
                if c < best:
                    best, arg = c, i
            row.append(best + off)
            brow.append(arg)
        if all(b < 0 for b in brow):
            return None
        cost.append(row)
        back.append(brow)
    j = min(range(len(cost[-1])), key=lambda i: cost[-1][i])
    if cost[-1][j] == float('inf'):
        return None
    pick = [None] * len(cands)
    for k in range(len(cands) - 1, -1, -1):
        pick[k] = cands[k][j]
        j = back[k][j]
    return pick


def main():
    if len(sys.argv) != 2:
        fail('usage: python3 -I scripts/import_busway.py FOLDER')
    folder = sys.argv[1]
    cfg = json.load(open(os.path.join(SRC, 'busway_lines.json'), encoding='utf-8'))
    wanted = [str(x) for x in cfg['lines']]

    agency = read(folder, 'agency.txt')
    info = read(folder, 'feed_info.txt')
    if len(agency) != 1 or not info:
        fail('expected one agency and a feed_info.txt')
    routes = {r['route_id']: r for r in read(folder, 'routes.txt')}
    missing = [x for x in wanted if x not in routes]
    if missing:
        fail('lines not in routes.txt: %s' % ', '.join(missing))
    all_stops = {s['stop_id']: s for s in read(folder, 'stops.txt')}
    cal = {c['service_id']: c for c in read(folder, 'calendar.txt')}
    removed, added = {}, {}
    for r in read(folder, 'calendar_dates.txt', needed=False):
        (removed if r['exception_type'] == '2' else added).setdefault(r['service_id'], []).append(r['date'])

    trips = [t for t in read(folder, 'trips.txt') if t['route_id'] in wanted]
    by_id = {t['trip_id']: t for t in trips}
    if len(by_id) != len(trips):
        fail('trip ids are not unique')
    calls = {tid: [] for tid in by_id}
    with open(os.path.join(folder, 'stop_times.txt'), encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            if r['trip_id'] in calls:
                calls[r['trip_id']].append(r)
    need_shapes = {t['shape_id'] for t in trips}
    if '' in need_shapes:
        fail('a trip has no route line (shape_id)')
    raw_shapes = {s: [] for s in need_shapes}
    with open(os.path.join(folder, 'shapes.txt'), encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            if r['shape_id'] in raw_shapes:
                raw_shapes[r['shape_id']].append((int(r['shape_pt_sequence']), float(r['shape_pt_lat']), float(r['shape_pt_lon']),
                                                  float(r['shape_dist_traveled'] or 0)))

    lat0 = 40.64
    used_stops, used_services = set(), set()
    out_lines = {}
    counts = {'trips': 0, 'calls': 0, 'shape_points_in': 0, 'shape_points_out': 0}
    worst_off = (0.0, '')
    far = []
    for rid in wanted:
        route = routes[rid]
        patterns, keys, out_trips = [], {}, []
        for t in sorted((t for t in trips if t['route_id'] == rid), key=lambda t: t['trip_id']):
            rows = sorted(calls[t['trip_id']], key=lambda r: int(r['stop_sequence']))
            if len(rows) < 2:
                fail('trip %s has fewer than two stops' % t['trip_id'])
            for r in rows:
                if r['arrival_time'] != r['departure_time']:
                    fail('trip %s: arrival and departure differ at stop %s' % (t['trip_id'], r['stop_id']))
                if r['stop_id'] not in all_stops:
                    fail('trip %s calls at stop %s, which is not in stops.txt' % (t['trip_id'], r['stop_id']))
            times = [minutes(r['departure_time'], t['trip_id']) for r in rows]
            if any(b < a for a, b in zip(times, times[1:])):
                fail('trip %s: times go backwards' % t['trip_id'])
            seq = tuple(r['stop_id'] for r in rows)
            if t['service_id'] not in cal:
                fail('trip %s uses service %s, which has no dates in calendar.txt' % (t['trip_id'], t['service_id']))
            if t['direction_id'] not in ('0', '1'):
                fail('trip %s has direction %r' % (t['trip_id'], t['direction_id']))
            key = (t['direction_id'], t['shape_id'], seq)
            if key not in keys:
                shp = sorted(raw_shapes[t['shape_id']])
                if len(shp) < 2:
                    fail('route line %s of trip %s has fewer than two points' % (t['shape_id'], t['trip_id']))
                xy = [to_xy(p[1], p[2], lat0) for p in shp]
                kept = simplify(xy, SIMPLIFY_M)
                shape = [[round(shp[i][1], 6), round(shp[i][2], 6)] for i in kept]
                pts = [to_xy(la, lo, lat0) for la, lo in shape]
                cum = [0.0]                              # metres along the thinned line, measured the way lib_busway.py measures
                for a, b in zip(shape, shape[1:]):
                    cum.append(cum[-1] + metres(a, b))
                total_in = shp[-1][3] or 1.0
                # the operator gives each stop's distance along the line in km; the line's own distances are in metres
                given = [float(r['shape_dist_traveled'] or 0) * 1000.0 for r in rows]
                if given[-1] > total_in * 1.05 + 50:
                    fail('trip %s: stop distances do not fit route line %s' % (t['trip_id'], t['shape_id']))
                where = locate(pts, cum, [to_xy(float(all_stops[r['stop_id']]['stop_lat']), float(all_stops[r['stop_id']]['stop_lon']), lat0) for r in rows],
                               [g / total_in * cum[-1] for g in given])
                if where is None:
                    fail('trip %s: its stops cannot be placed in order along route line %s' % (t['trip_id'], t['shape_id']))
                at = [round(d, 1) for d, _ in where]
                for r, (d, off) in zip(rows, where):
                    if off > worst_off[0]:
                        worst_off = (off, '%s stop %s (%s)' % (t['shape_id'], r['stop_id'], all_stops[r['stop_id']]['stop_name']))
                    if off > 40:
                        far.append((round(off), rid, r['stop_id'], all_stops[r['stop_id']]['stop_name']))
                keys[key] = len(patterns)
                patterns.append({'dir': int(t['direction_id']), 'stops': list(seq), 'at': at,
                                 'shape': shape})
                counts['shape_points_in'] += len(shp)
                counts['shape_points_out'] += len(kept)
            out_trips.append({'p': keys[key], 's': t['service_id'], 'h': t['trip_headsign'].strip(), 't': times})
            used_stops.update(seq)
            used_services.add(t['service_id'])
            counts['trips'] += 1
            counts['calls'] += len(rows)
        out_trips.sort(key=lambda x: (patterns[x['p']]['dir'], x['t'][0], x['p'], x['s']))
        out_lines[rid] = {'id': rid, 'short': (route.get('route_short_name') or rid).strip(),
                          'name': (route.get('route_desc') or route.get('route_long_name') or '').strip(),
                          'short_name': (route.get('route_long_name') or '').strip(),
                          'patterns': patterns, 'trips': out_trips}

    stops = {}
    for sid in sorted(used_stops):
        s = all_stops[sid]
        stops[sid] = {'name': ' '.join(s['stop_name'].split()), 'desc': ' '.join((s.get('stop_desc') or '').split()),
                      'lat': round(float(s['stop_lat']), 6), 'lon': round(float(s['stop_lon']), 6)}
    services = {}
    for sid in sorted(used_services):
        c = cal[sid]
        services[sid] = {'days': [int(c[d]) for d in DAYS], 'start': c['start_date'], 'end': c['end_date'],
                         'removed': sorted(removed.get(sid, [])), 'added': sorted(added.get(sid, []))}

    os.makedirs(os.path.join(OUT, 'lines'), exist_ok=True)
    for name in os.listdir(os.path.join(OUT, 'lines')):
        os.remove(os.path.join(OUT, 'lines', name))

    def dump(rel, obj, compact=False):
        with open(os.path.join(OUT, rel), 'w', encoding='utf-8') as f:
            if compact:
                json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
            else:
                json.dump(obj, f, ensure_ascii=False, indent=1)
            f.write('\n')

    for rid, line in out_lines.items():
        dump('lines/%s.json' % rid, line, compact=True)
    with open(os.path.join(OUT, 'stops.json'), 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join(' %s: %s' % (json.dumps(k), json.dumps(v, ensure_ascii=False)) for k, v in stops.items()) + '\n}\n')
    with open(os.path.join(OUT, 'calendar.json'), 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join(' %s: %s' % (json.dumps(k), json.dumps(v, ensure_ascii=False)) for k, v in services.items()) + '\n}\n')
    a, fi = agency[0], info[0]
    dump('feed.json', {
        'source': cfg['source'],
        'agency': {'id': a['agency_id'], 'name': a['agency_name'].strip(), 'url': a['agency_url'].strip()},
        'feed': {'start': fi.get('feed_start_date', ''), 'end': fi.get('feed_end_date', ''), 'version': fi.get('feed_version', ''),
                 'publisher': (fi.get('feed_publisher_name') or '').strip()},
        'imported': dt.date.today().isoformat(),
        'lines': wanted,
        'counts': {'lines': len(out_lines), 'trips': counts['trips'], 'calls': counts['calls'], 'stops': len(stops),
                   'services': len(services), 'route_lines': sum(len(l['patterns']) for l in out_lines.values()),
                   'route_points_in_the_file': counts['shape_points_in'], 'route_points_kept': counts['shape_points_out']},
    })
    print('BusWay import: %d lines, %d trips, %d calls, %d stops, %d services' % (len(out_lines), counts['trips'], counts['calls'], len(stops), len(services)))
    print('route lines: %d, points %d -> %d (thinned to %.1f m)' % (sum(len(l['patterns']) for l in out_lines.values()),
                                                                     counts['shape_points_in'], counts['shape_points_out'], SIMPLIFY_M))
    print('farthest stop from its route line: %.0f m, %s' % worst_off)
    seen = sorted({(f[1], f[2], f[3], f[0]) for f in far})
    for rid, sid, name, off in seen:
        print('  line %s: stop %s (%s) is %d m from the route line' % (rid, sid, name, off))
    print('written to data/source/busway/ - now run python3 scripts/build.py')


if __name__ == '__main__':
    main()
