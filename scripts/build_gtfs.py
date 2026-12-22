#!/usr/bin/env python3
"""Build the GTFS-style files in data/gtfs/ from the reviewed timetable transcriptions.

Inputs (all in data/source/):
  lines.json            list of lines, colours
  lines/<id>.json       one transcription per timetable PDF (stops, tables, footnotes)
  calendar.json         feed window, public holidays, school terms
  busway/               the BusWay lines that serve Aveiro, taken from BusWay's public data by import_busway.py;
                        added by lib_busway.py as a second operator (optional)
  feed/                 what the site takes from the official GTFS export shared by the Câmara
                        (stop codes and positions, route lines, times at stops with no printed time);
                        written by import_feed.py, optional
  stop_positions.json   OpenStreetMap / approximate stop positions (written by place_stops.py); the fallback
  shapes.json           each direction's path traced on OpenStreetMap (written by place_stops.py); the fallback

Which source decides what:
  times, day types, validity   the timetable PDFs, always
  which stops, in which order  the PDFs; where the official export names another stop of the same
                               pair (A/B) at a position, the export's stop is used and the report says so
  stop positions, route lines  the official export; OpenStreetMap where the export has nothing

Cell syntax in the tables:  "07:45"  a time;  "-"  no call;  a lower-case letter after a time is a
footnote (e = school days, j = until 30 June, q = school Wed/Fri, t = school Mon/Tue/Thu);
a trailing "?" marks a cell that could not be read with certainty.

Standard library only.   Usage: python3 scripts/build_gtfs.py [--no-feed] [--no-busway]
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
from lib_feed import Overlay
import lib_busway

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


def app_version():
    """The release number of the site (version.json at the top of the repository)."""
    path = os.path.join(ROOT, 'version.json')
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    return {'version': '', 'date': ''}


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


def served(direction, row_idx, cells):
    """The stops one trip calls at, in travel order. -> list of (stop index, printed cell or None).

    None means the timetable prints no time there (the stop lies between two printed rows).
    A dash in a printed row means the trip does not call there, so that stop is left out."""
    names = [s['name'] for s in direction['stops']]
    timed = [(row_idx[r], c) for r, c in enumerate(cells) if c]
    if not timed:
        return []
    dashed = {row_idx[r] for r, c in enumerate(cells) if not c}
    served_names = {names[i] for i, c in timed}
    skip = set()
    for rule in direction.get('not_served', []):
        # {"when_trip_serves": name?, "when_trip_lacks": name?, "stops": [names]}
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
        out.append((i0, c0))
        for k in range(i0 + 1, i1):
            if k in skip or k in dashed or direction['stops'][k].get('timed_only'):
                continue
            out.append((k, None))
    out.append(timed[-1])
    return out


def fill_times(calls, dist_at, feed):
    """Times for every call of one trip. -> list of (stop index, minutes, how, uncertain?).

    how: 'pdf'  printed in the timetable (never changed);
         'feed' no printed time: the official export's time, used only when every export time between two
                printed times fits between them, in order;
         'est'  no printed time and nothing usable in the export: in proportion to distance along the route
                between the nearest known times, rounded down to the minute."""
    n = len(calls)
    val, how = [None] * n, [None] * n
    known = [(k, c['t']) for k, (pos, c) in enumerate(calls) if c]
    for k, t in known:
        val[k], how[k] = t, 'pdf'
    for (k0, t0), (k1, t1) in zip(known, known[1:]):
        if k1 - k0 < 2:
            continue
        got = []
        for k in range(k0 + 1, k1):
            v = (feed or {}).get(str(calls[k][0]))
            if v is not None:
                got.append((k, int(v)))
        fits = all(t0 <= v <= t1 for _, v in got) and all(a[1] <= b[1] for a, b in zip(got, got[1:]))
        if not fits:
            got = []
        for k, v in got:
            val[k], how[k] = v, 'feed'
        anchors = [(k0, t0)] + got + [(k1, t1)]
        for (a, ta), (b, tb) in zip(anchors, anchors[1:]):
            mids = list(range(a + 1, b))
            if not mids:
                continue
            da, db = dist_at.get(calls[a][0]), dist_at.get(calls[b][0])
            have = da is not None and db is not None and db > da and all(dist_at.get(calls[k][0]) is not None for k in mids)
            last = ta
            for m, k in enumerate(mids):
                frac = (dist_at[calls[k][0]] - da) / (db - da) if have else (m + 1) / (len(mids) + 1)
                frac = min(1.0, max(0.0, frac))
                t = int(math.floor(ta + frac * (tb - ta)))
                t = max(last, min(t, tb))
                last = t
                val[k], how[k] = t, 'est'
    return [(calls[k][0], val[k], how[k], bool(calls[k][1] and calls[k][1]['uncertain'])) for k in range(n)]


def haversine(a, b):
    r = 6371008.8
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def resolve_stops(sources, overlay):
    """For every line direction, what each stop of the transcription is on the site.

    -> {"line:dir": [ {pdf, name, id, code, zone} per stop ]}
    name is the PDF's name unless the official export names another stop at that position (see import_feed.py)."""
    out = {}
    for entry, src in sources:
        for direction in src['directions']:
            key = '%s:%s' % (entry['id'], direction['direction_id'])
            row = []
            for i, s in enumerate(direction['stops']):
                code, adopted, variant, how = overlay.position(key, i)
                name = adopted or s['name']
                sid = slug(name) + ('-%d' % (variant + 1) if variant else '')
                row.append({'pdf': s['name'], 'name': name, 'id': sid, 'code': code, 'how': how, 'zone': s.get('zone', '')})
            out[key] = row
    return out


class OsmPath:
    """A direction's path traced on OpenStreetMap (data/source/shapes.json): the fallback for route lines."""

    def __init__(self, shp, pdf_names):
        self.pts = [tuple(p) for p in shp['points']] if shp else []
        self.cum = [0.0]
        for a, b in zip(self.pts, self.pts[1:]):
            self.cum.append(self.cum[-1] + haversine(a, b))
        self.dist = {}
        if shp:
            # the path's stops are listed in travel order (a name can occur twice on loops)
            seq, ptr = shp['stops'], 0
            for i, n in enumerate(pdf_names):
                if ptr < len(seq) and seq[ptr][0] == n:
                    self.dist[i] = seq[ptr][1]
                    ptr += 1

    def refit(self, coords):
        """Stops can have moved since the path was traced (official positions): find each one on the path again,
        in travel order, and keep the traced distance when the stop is not near the path."""
        if len(self.pts) < 2:
            return
        kx = math.cos(math.radians(self.pts[0][0]))
        prev = 0.0
        for i in sorted(coords):
            c = coords[i]
            listed = self.dist.get(i)
            if c is None:
                if listed is not None:
                    prev = max(prev, listed)
                continue
            best = None
            for k in range(len(self.pts) - 1):
                if self.cum[k + 1] < prev:
                    continue
                if listed is not None and self.cum[k] > listed + 400:
                    break                                   # do not jump to a later pass of a loop
                (y1, x1), (y2, x2) = self.pts[k], self.pts[k + 1]
                dx, dy = (x2 - x1) * kx, y2 - y1
                l2 = dx * dx + dy * dy
                t = ((c[1] - x1) * kx * dx + (c[0] - y1) * dy) / l2 if l2 else 0.0
                t = max(0.0, min(1.0, t))
                along = self.cum[k] + t * (self.cum[k + 1] - self.cum[k])
                if along < prev:
                    continue
                off = haversine(c, (y1 + t * (y2 - y1), x1 + t * (x2 - x1)))
                if best is None or off < best[0]:
                    best = (off, along)
            if best and best[0] <= 60 and (listed is not None or best[0] <= 25):
                self.dist[i] = best[1]
            if self.dist.get(i) is not None:
                prev = max(prev, self.dist[i])

    def _at(self, d):
        d = max(0.0, min(d, self.cum[-1]))
        for k in range(len(self.pts) - 1):
            if self.cum[k + 1] >= d:
                seg = self.cum[k + 1] - self.cum[k]
                f = (d - self.cum[k]) / seg if seg else 0.0
                a, b = self.pts[k], self.pts[k + 1]
                return (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]))
        return self.pts[-1]

    def piece(self, i, j):
        """The path between stops i and j (stop indices), or None when it does not know both."""
        if len(self.pts) < 2 or i not in self.dist or j not in self.dist or self.dist[j] <= self.dist[i]:
            return None
        d0, d1 = self.dist[i], self.dist[j]
        mid = [self.pts[k] for k in range(len(self.pts)) if d0 < self.cum[k] < d1]
        return [self._at(d0)] + mid + [self._at(d1)]


def build(overlay=None, quiet=False):
    """Read the sources and work everything out. -> dict of tables (lists of rows) plus problems."""
    cal = Calendar()
    sources = load_sources()
    overlay = overlay or Overlay(use=False)
    path = os.path.join(SRC, 'stop_positions.json')
    positions = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    path = os.path.join(SRC, 'shapes.json')
    osm_shapes = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    manual_path = os.path.join(SRC, 'manual_positions.json')
    manual = json.load(open(manual_path, encoding='utf-8')).get('stops', {}) if os.path.exists(manual_path) else {}
    problems = []
    resolved = resolve_stops(sources, overlay)

    # ---- stops: one record per site stop id
    stops = {}
    for entry, src in sources:
        for direction in src['directions']:
            key = '%s:%s' % (entry['id'], direction['direction_id'])
            for r in resolved[key]:
                st = stops.setdefault(r['id'], {'name': r['name'], 'pdf_names': set(), 'codes': {}, 'zones': set(), 'lines': [], 'alias': False})
                st['alias'] = st['alias'] or r['how'] == 'alias'
                if st['name'] != r['name']:
                    problems.append('stop id %s is used for two names: %r and %r' % (r['id'], st['name'], r['name']))
                st['pdf_names'].add(r['pdf'])
                if r['code']:
                    st['codes'][r['code']] = st['codes'].get(r['code'], 0) + 1
                st['zones'].add(r['zone'])
                if entry['id'] not in st['lines']:
                    st['lines'].append(entry['id'])
    for sid, st in stops.items():
        name = st['name']
        st['code'] = max(st['codes'], key=lambda c: (st['codes'][c], c)) if st['codes'] else ''
        if len(st['codes']) > 1:
            problems.append('stop %r has more than one official code in the import: %s (using %s)' % (name, sorted(st['codes']), st['code']))
        p = None
        if name in manual:                                   # set by hand with tools/place-stops.html: this wins
            lat, lon = manual[name]
            p = {'lat': lat, 'lon': lon, 'src': 'manual', 'note': ''}
        elif overlay.stop(st['code']):
            export_name, lat, lon = overlay.stop(st['code'])
            # 'feed:alias': the export has this stop under an older name, so the position is still to be confirmed
            p = {'lat': lat, 'lon': lon, 'src': 'feed:alias' if st['alias'] else 'feed', 'note': ('export stop "%s"' % export_name) if st['alias'] else ''}
        else:
            q = positions.get(name)
            if q is None and len(st['pdf_names']) == 1:
                q = positions.get(next(iter(st['pdf_names'])))
            if q:
                if q['source'] == 'approx':
                    p = {'lat': q['lat'], 'lon': q['lon'], 'src': 'approx:' + q.get('rule', ''), 'note': q.get('detail', '')}
                elif q['source'] == 'osm' and q.get('match') == 'order':
                    # an OpenStreetMap stop point identified by order, not by name
                    p = {'lat': q['lat'], 'lon': q['lon'], 'src': 'osm:order', 'note': q.get('detail', '')}
                else:
                    p = {'lat': q['lat'], 'lon': q['lon'], 'src': q['source'], 'note': q.get('osm_id', '')}
        st['pos'] = p
        if not p:
            problems.append('stop %r has no position' % name)

    def coord(sid):
        p = stops[sid]['pos']
        return (p['lat'], p['lon']) if p else None

    # ---- trips
    routes, trips, shape_rows = [], [], []
    used_services = {}
    for order, (entry, src) in enumerate(sources):
        rid = entry['id']
        rtype = 4 if src.get('mode') == 'ferry' else 3
        routes.append([rid, 'AVEIROBUS', entry['short_name'], src['name'], rtype, entry['color'], entry.get('text_color', 'FFFFFF'), order + 1,
                       'https://www.aveirobus.pt/'])
        for direction in src['directions']:
            did = direction['direction_id']
            key = '%s:%s' % (rid, did)
            res = resolved[key]
            osm = OsmPath(osm_shapes.get(key), [s['name'] for s in direction['stops']])
            osm.refit({i: coord(r['id']) for i, r in enumerate(res)})
            segs = overlay.segments.get(key, {})
            patterns = {}

            def pattern(positions_served):
                """The path of the trips that call at exactly these stops: points with distance, and the distance at each stop."""
                if positions_served in patterns:
                    return patterns[positions_served]
                pts, dist_at, acc, how = [], {positions_served[0]: 0.0}, 0.0, set()
                for i, j in zip(positions_served, positions_served[1:]):
                    piece = segs.get('%d-%d' % (i, j))
                    src_kind = 'feed'
                    if not piece:
                        piece, src_kind = osm.piece(i, j), 'osm'
                    if not piece:
                        a, b = coord(res[i]['id']), coord(res[j]['id'])
                        piece, src_kind = ([a, b] if a and b else []), 'straight'
                    how.add(src_kind if piece else 'none')
                    for k, p in enumerate(piece):
                        p = (float(p[0]), float(p[1]))
                        if pts:
                            step = haversine(pts[-1][:2], p)
                            if k == 0 and step < 0.5:
                                continue                      # the piece starts where the last one ended
                            acc += step
                        pts.append((p[0], p[1], acc))
                    dist_at[j] = acc
                pat = {'id': '%s-%s-%d' % (rid, did, len(patterns) + 1), 'pts': pts, 'dist_at': dist_at, 'how': how}
                patterns[positions_served] = pat
                return pat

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
                    # One printed column can be two trips (school days / other days). The export has only the
                    # school-holiday one; where both call at the same stops between the same printed times,
                    # the other one shows the same minutes.
                    column_times = {}
                    for note, _ in vs:
                        for pos, v in (overlay.times.get('%s-%s-%s-%02d' % (rid, did, service_id(group, note), cnum)) or {}).items():
                            column_times.setdefault(pos, v)
                    for note, cells in vs:
                        sid = service_id(group, note)
                        calls = served(direction, ridx, cells)
                        if len(calls) < 2:
                            continue
                        used_services[sid] = (group, note)
                        tid = '%s-%s-%s-%02d' % (rid, did, sid, cnum)
                        pat = pattern(tuple(pos for pos, _ in calls))
                        own = dict(column_times)
                        own.update(overlay.times.get(tid) or {})
                        rows = fill_times(calls, pat['dist_at'], own)
                        trips.append({
                            'rid': rid, 'did': did, 'sid': sid, 'group': group, 'note': note, 'cnum': cnum, 'tid': tid, 'key': key,
                            'headsign': res[rows[-1][0]]['name'], 'shape': pat['id'] if len(pat['pts']) > 1 else '',
                            'connects': table.get('column_marks', {}).get(str(cnum - 1), ''),
                            # stop_sequence is the stop's position in the line's full stop list, so the
                            # printed order can be rebuilt from the GTFS files alone
                            'calls': [{'pos': pos, 'stop': res[pos]['id'], 't': t, 'how': how, 'unc': unc, 'dist': pat['dist_at'].get(pos)} for pos, t, how, unc in rows],
                            'continues': [], 'block': '',
                        })
            for pat in patterns.values():
                if len(pat['pts']) > 1:
                    for n, (lat, lon, acc) in enumerate(pat['pts']):
                        shape_rows.append([pat['id'], round(lat, 6), round(lon, 6), n + 1, round(acc, 1)])
                if 'none' in pat['how'] or 'straight' in pat['how']:
                    problems.append('line %s: part of the path of %s has no traced route (straight line or gap)' % (key, pat['id']))

    link_continuations(trips, cal, problems)
    special = apply_special_days(trips, cal, {entry['id']: src.get('mode', 'bus') for entry, src in sources},
                                 {sid: st['name'] for sid, st in stops.items()}, problems)

    # ---- stop rows
    serving = {}
    for t in trips:
        for c in t['calls']:
            serving.setdefault(c['stop'], [])
            if t['rid'] not in serving[c['stop']]:
                serving[c['stop']].append(t['rid'])
    by_name = {}
    for sid, st in stops.items():
        by_name.setdefault(st['name'], []).append(sid)
    corrected = {}
    zpath = os.path.join(SRC, 'zones.json')
    if os.path.exists(zpath):
        for c in json.load(open(zpath, encoding='utf-8')).get('corrected', []):
            for nm in c['stops']:
                corrected[nm] = c
    short = {entry['id']: entry['short_name'] for entry, _ in sources}
    stop_rows = []
    for sid in sorted(stops):
        st = stops[sid]
        name = st['name']
        zones = sorted(z for z in st['zones'] if z)
        if len(zones) > 1:
            problems.append('stop %r has more than one zone in the timetables: %s' % (name, zones))
        printed = ''
        if name in corrected:                                # the site's owner decided to follow the network map here (zones.json)
            c = corrected.pop(name)
            if zones != [c['timetable']]:
                problems.append('data/source/zones.json corrects the zone of %r from %s, but the timetables give %s' % (name, c['timetable'], zones))
            else:
                printed, zones = c['timetable'], [c['zone']]
        base, side = split_side(name)
        # two different stops that carry the same official name are told apart by the lines that call there
        desc = ''
        if len(by_name[name]) > 1:
            ls = serving.get(sid) or st['lines']
            desc = ('Linha ' if len(ls) == 1 else 'Linhas ') + ', '.join(short[l] for l in ls)
        p = st['pos']
        if p:
            stop_rows.append([sid, st['code'], name, desc, round(p['lat'], 6), round(p['lon'], 6), '/'.join(zones), 0, side, p['src'], p['note'], printed])
        else:
            stop_rows.append([sid, st['code'], name, desc, '', '', '/'.join(zones), 0, side, 'missing', '', printed])
    for name in corrected:
        problems.append('data/source/zones.json corrects the zone of %r, which is not a stop' % name)

    # ---- calendar
    cal_rows, cal_dates, cal_attr = [], [], []
    ymd = lambda x: x.strftime('%Y%m%d')
    for sid, (group, note, without) in special['services'].items():
        used_services[sid] = (group, note)
    for sid in sorted(used_services):
        group, note = used_services[sid]
        dates = cal.dates(group, note) - set(special['services'].get(sid, ('', '', ()))[2])
        flags, added, removed = encode_gtfs(dates, cal.start, cal.end)
        cal_rows.append([sid] + flags + [ymd(cal.start), ymd(cal.end)])
        for x in added:
            cal_dates.append([sid, ymd(x), 1])
        for x in removed:
            cal_dates.append([sid, ymd(x), 2])
        cal_attr.append([sid, group, note])

    trip_rows = [[t['rid'], t['sid'], t['tid'], t['headsign'], t['did'], t['block'], t['shape'], '%s:%d' % (t['group'], t['cnum']), t['connects'],
                  ' '.join('%s@%d' % (b, pos + 1) for b, pos in t['continues'])] for t in trips]
    st_rows = []
    for t in trips:
        for c in t['calls']:
            st_rows.append([t['tid'], fmt(c['t']), fmt(c['t']), c['stop'], c['pos'] + 1, 1 if c['how'] == 'pdf' else 0,
                            '' if c['dist'] is None else round(c['dist'], 1), c['how'], 1 if c['unc'] else ''])
    return {
        'cal': cal, 'sources': sources, 'overlay': overlay, 'resolved': resolved, 'stops': stops, 'trips': trips, 'problems': problems,
        'routes': routes, 'stop_rows': stop_rows, 'trip_rows': trip_rows, 'stop_time_rows': st_rows, 'shape_rows': shape_rows,
        'calendar': cal_rows, 'calendar_dates': cal_dates, 'calendar_attributes': cal_attr, 'special': special,
    }


def apply_special_days(trips, cal, mode, stop_name, problems):
    """Days on which a notice changes the service (calendar.json, "special_days").

    A trip that does not run on such a day is moved to a service of its own kind without that day
    (WD becomes WD_S1, and so on), so the GTFS files stay exact. The trip's id does not change.
    -> {'services': {new id: (group, note, dates taken out)}, 'log': [...] for the report}"""
    import datetime as dt
    out = {'services': {}, 'log': []}
    drop = {}                                   # trip id -> set of dates
    by_id = {t['tid']: t for t in trips}
    first = lambda t: t['calls'][0]['t']
    clock = lambda s: int(s[:2]) * 60 + int(s[3:])
    for notice in cal.raw.get('special_days', []):
        for rule in notice['rules']:
            for ds in rule['dates']:
                day = dt.date.fromisoformat(ds)
                running = [t for t in trips if day in cal.dates(t['group'], t['note'])]
                entry = {'notice': notice['id'], 'source': notice['source'], 'date': ds, 'cancelled': [], 'last': [], 'kept': {}}
                gone = set()
                for t in running:
                    if mode.get(t['rid'], 'bus') in rule.get('no_service', []):
                        gone.add(t['tid'])
                for w in rule.get('only_between', []):
                    for t in running:
                        if t['rid'] in w['lines'] and not (clock(w['from']) <= first(t) <= clock(w['to'])):
                            gone.add(t['tid'])
                named = set()
                for ld in rule.get('last_departures', []):
                    named.add((ld['line'], ld['direction']))
                    mine = [t for t in running if t['rid'] == ld['line'] and int(t['did']) == ld['direction']]
                    hit = [t for t in mine if any(stop_name[c['stop']] == ld['stop'] and c['t'] == clock(ld['time']) for c in t['calls'])]
                    if len(hit) != 1:
                        problems.append('special day %s: line %s direction %s has %d trips leaving %s at %s (the notice names exactly one); nothing was cancelled there'
                                        % (ds, ld['line'], ld['direction'], len(hit), ld['stop'], ld['time']))
                        continue
                    last = hit[0]
                    later = [t for t in mine if first(t) > first(last)]
                    gone |= {t['tid'] for t in later}
                    entry['last'].append({'line': ld['line'], 'direction': ld['direction'], 'stop': ld['stop'], 'time': ld['time'],
                                          'printed_as': ld.get('printed_as', ''), 'trip': last['tid'],
                                          'printed': any(stop_name[c['stop']] == ld['stop'] and c['t'] == clock(ld['time']) and c['how'] == 'pdf' for c in last['calls']),
                                          'not_running': [[t['tid'], fmt(first(t))[:5], stop_name[t['calls'][0]['stop']]] for t in sorted(later, key=first)]})
                if rule.get('last_departures'):
                    for key in sorted({(t['rid'], int(t['did'])) for t in running} - named):
                        problems.append('special day %s: line %s direction %s runs that day but the notice does not name it; left as in the timetable' % (ds, key[0], key[1]))
                for tid in gone:
                    drop.setdefault(tid, set()).add(day)
                entry['cancelled'] = sorted(gone)
                for t in running:
                    if t['tid'] not in gone:
                        entry['kept'][t['rid']] = entry['kept'].get(t['rid'], 0) + 1
                entry['running_before'] = len(running)
                out['log'].append(entry)
    sets = {}
    for tid in sorted(drop):
        t = by_id[tid]
        key = (t['sid'], tuple(sorted(drop[tid])))
        if key not in sets:
            n = 1 + sum(1 for k in sets if k[0] == t['sid'])
            sets[key] = '%s_S%d' % (t['sid'], n)
            out['services'][sets[key]] = (t['group'], t['note'], key[1])
        t['sid'] = sets[key]
    return out


def link_continuations(trips, cal, problems):
    """Find trips that are the same bus carrying on (terminal loops printed in both directions' tables).

    The PDFs print a terminal loop at the end of the outward table and again at the start of the return
    table. Trip A "continues as" trip B when the last calls of A are the same stops, in the same order,
    as calls at the start of B, and every time printed for both is the same minute. The stops in that
    overlap are then shown once on the site (as B, which goes on), and both trips share a block_id."""
    by_route = {}
    for t in trips:
        by_route.setdefault(t['rid'], []).append(t)
    parent = {t['tid']: t['tid'] for t in trips}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for rid, rt in by_route.items():
        for a in rt:
            ca = a['calls']
            da = cal.dates(a['group'], a['note'])
            best = []
            for b in rt:
                if b is a or b['did'] == a['did']:
                    continue
                cb = b['calls']
                hit = None
                for off in range(0, min(3, len(cb) - 1)):          # B may start a stop or two before the overlap (its own terminus time)
                    first = cb[off]['stop']
                    for start in range(len(ca) - 2, -1, -1):
                        if ca[start]['stop'] != first:
                            continue
                        n = len(ca) - start
                        if n < 2 or off + n >= len(cb):
                            continue                                 # at least two shared calls, and B must go on after them
                        same = all(ca[start + k]['stop'] == cb[off + k]['stop'] for k in range(n))
                        if not same:
                            continue
                        both = [(ca[start + k]['t'], cb[off + k]['t']) for k in range(n) if ca[start + k]['how'] == 'pdf' and cb[off + k]['how'] == 'pdf']
                        if not both or any(x != y for x, y in both):
                            continue
                        if hit is None or n > hit[0]:
                            hit = (n, start, off)
                    if hit:
                        break
                if not hit:
                    continue
                common = da & cal.dates(b['group'], b['note'])
                if not common:
                    continue
                best.append((hit[0], len(common), b, hit[1], hit[2]))
            if not best:
                continue
            n_max = max(x[0] for x in best)
            best = sorted((x for x in best if x[0] == n_max), key=lambda x: (-x[1], x[2]['tid']))
            n, _, b0, start, off = best[0]
            # the same bus: where the PDF prints no time, both trips show the same minute
            cb = b0['calls']
            trial = [dict(c) for c in ca]
            for k in range(n):
                if trial[start + k]['how'] != 'pdf':
                    trial[start + k]['t'] = cb[off + k]['t']
                    trial[start + k]['how'] = cb[off + k]['how'] if cb[off + k]['how'] != 'pdf' else trial[start + k]['how']
            if all(x['t'] <= y['t'] for x, y in zip(trial, trial[1:])):
                for k in range(len(ca)):
                    ca[k]['t'], ca[k]['how'] = trial[k]['t'], trial[k]['how']
            else:
                problems.append('trip %s: could not take the times of %s in the shared loop (order would break)' % (a['tid'], b0['tid']))
            for _, _, b, st, of in best:
                # every trip listed must show exactly the same stops and minutes in the shared part
                if st != start or any(ca[start + k]['stop'] != b['calls'][of + k]['stop'] or ca[start + k]['t'] != b['calls'][of + k]['t'] for k in range(n)):
                    if b is not b0:
                        problems.append('trip %s: %s shares its last stops but not their times, so it is not linked' % (a['tid'], b['tid']))
                    continue
                a['continues'].append((b['tid'], ca[start]['pos']))
                db = cal.dates(b['group'], b['note'])
                if da <= db or db <= da:
                    parent[find(a['tid'])] = find(b['tid'])
    groups = {}
    for t in trips:
        groups.setdefault(find(t['tid']), []).append(t)
    for root, members in groups.items():
        if len(members) > 1:
            bid = 'blk-' + min(m['tid'] for m in members)
            for m in members:
                m['block'] = bid


def add_busway(b):
    """Add the BusWay lines (data/source/busway/) to the tables. -> what lib_busway decided, for the log."""
    cal = b['cal']
    av_stops, group_of, members = {}, {}, {}
    for row in b['stop_rows']:
        sid, name, desc, lat, lon = row[0], row[2], row[3], row[4], row[5]
        pos = (float(lat), float(lon)) if lat != '' else None
        av_stops[sid] = {'name': name, 'pos': pos}
        base = split_side(name)[0] + (' (%s)' % desc if desc else '')        # the same pairing as build_site_data.py
        gid = slug(base)
        group_of[sid] = gid
        members.setdefault(gid, [base, []])[1].append(pos)
    groups = {}
    for gid, (base, pts) in members.items():
        pts = [q for q in pts if q]
        groups[gid] = (base, (sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)) if pts else None)
    seqs = [[c['stop'] for c in t['calls']] for t in b['trips']]
    national = {x: h for x, h in cal.holidays.items() if 'unicipal' not in h['pt']}     # BusWay is a regional operator: Aveiro's own holiday does not count
    bw = lib_busway.build(av_stops, seqs, group_of, groups, (cal.start, cal.end), national)
    clash = set(av_stops) & {r['stop_id'] for r in bw['stops']}
    if clash:
        b['problems'].append('BusWay stop ids clash with Aveirobus stop ids: %s' % sorted(clash))
    for row in b['stop_rows']:
        sh = bw['shared'].get(row[0])
        row.extend(['', '', '', sh['code'] if sh else '', sh['name'] if sh else ''])
    for r in bw['stops']:
        b['stop_rows'].append([r['stop_id'], r['stop_code'], r['stop_name'], '', r['lat'], r['lon'], '', 0, r['side'], 'busway', '', '',
                               r['group'], r['group_name'], r['locality'], '', ''])
    b['routes'].extend(bw['routes'])
    b['trip_rows'].extend(bw['trips'])
    b['stop_time_rows'].extend(bw['stop_times'])
    b['shape_rows'].extend(bw['shapes'])
    b['calendar'].extend(bw['calendar'])
    b['calendar_dates'].extend(bw['calendar_dates'])
    b['calendar_attributes'].extend(bw['calendar_attributes'])
    return bw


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
    overlay = Overlay(use='--no-feed' not in sys.argv[1:])
    b = build(overlay)
    cal = b['cal']
    bw = add_busway(b) if lib_busway.present() and '--no-busway' not in sys.argv[1:] else None
    if bw is None:
        for row in b['stop_rows']:
            row.extend(['', '', '', '', ''])
    ymd = lambda x: x.strftime('%Y%m%d')
    # wheelchair access (data/source/accessibility.json): 1 = confirmed, 0 = no information, as in the GTFS reference
    with open(os.path.join(SRC, 'accessibility.json'), encoding='utf-8') as f:
        access = json.load(f)
    agency_of = {r[0]: r[1] for r in b['routes']}
    for row in b['trip_rows']:
        row.append(1 if access.get(agency_of[row[0]], {}).get('wheelchair') == 'yes' else 0)
    n = {}
    n['agency'] = write_csv('agency.txt', ['agency_id', 'agency_name', 'agency_url', 'agency_timezone', 'agency_lang', 'agency_phone'],
                            [['AVEIROBUS', 'Aveirobus', 'https://www.aveirobus.pt/', 'Europe/Lisbon', 'pt', '+351 234 322 322']]
                            + ([[lib_busway.AGENCY, lib_busway.AGENCY_NAME, lib_busway.AGENCY_URL, 'Europe/Lisbon', 'pt', '']] if bw else []))
    n['routes'] = write_csv('routes.txt', ['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_type', 'route_color',
                                           'route_text_color', 'route_sort_order', 'route_url'], b['routes'])
    n['stops'] = write_csv('stops.txt', ['stop_id', 'stop_code', 'stop_name', 'stop_desc', 'stop_lat', 'stop_lon', 'zone_id', 'location_type',
                                         'platform_code', 'position_source', 'position_note', 'zone_timetable',
                                         'stop_group', 'group_name', 'locality', 'alt_code', 'alt_name'], b['stop_rows'])
    n['trips'] = write_csv('trips.txt', ['route_id', 'service_id', 'trip_id', 'trip_headsign', 'direction_id', 'block_id', 'shape_id',
                                         'timetable_column', 'connects_with', 'continues_as', 'wheelchair_accessible'], b['trip_rows'])
    n['stop_times'] = write_csv('stop_times.txt', ['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence', 'timepoint',
                                                   'shape_dist_traveled', 'time_source', 'uncertain'], b['stop_time_rows'])
    n['calendar'] = write_csv('calendar.txt', ['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday',
                                               'start_date', 'end_date'], b['calendar'])
    n['calendar_dates'] = write_csv('calendar_dates.txt', ['service_id', 'date', 'exception_type'], b['calendar_dates'])
    n['calendar_attributes'] = write_csv('calendar_attributes.txt', ['service_id', 'service_group', 'service_note'], b['calendar_attributes'])
    n['shapes'] = write_csv('shapes.txt', ['shape_id', 'shape_pt_lat', 'shape_pt_lon', 'shape_pt_sequence', 'shape_dist_traveled'], b['shape_rows'])
    version = app_version().get('version') or dt.date.today().strftime('%Y%m%d')
    n['feed_info'] = write_csv('feed_info.txt', ['feed_publisher_name', 'feed_publisher_url', 'feed_lang', 'feed_start_date', 'feed_end_date',
                                                 'feed_version', 'feed_contact_url'],
                               [['Aveiro by Bus (unofficial)', 'https://www.aveirobus.pt/', 'pt', ymd(cal.start), ymd(cal.end), version, '']])
    print('GTFS written to data/gtfs/: ' + ', '.join('%s %d' % kv for kv in n.items()))
    how = {}
    for r in b['stop_time_rows']:
        how[r[7]] = how.get(r[7], 0) + 1
    src = {}
    for r in b['stop_rows']:
        src[r[9].split(':')[0]] = src.get(r[9].split(':')[0], 0) + 1
    print('  times: %s | stop positions: %s | official export: %s' % (how, src, 'used' if overlay.present else 'not used'))
    for p in b['problems']:
        print('  ! ' + p)
    log_path = os.path.join(SRC, 'busway_log.json')
    if bw:
        with open(log_path, 'w', encoding='utf-8') as f:
            json.dump(bw['log'], f, ensure_ascii=False, indent=1)
            f.write('\n')
        c = bw['log']['calendar']
        print('  BusWay: %d lines, %d trips as %d day-type trips; %d of its %d stops are Aveirobus stops, %d are its own; public-holiday rule on %s'
              % (len(bw['bw']['lines']), sum(len(l['trips']) for l in bw['bw']['lines']), len(bw['trips']), len(bw['same']), len(bw['bw']['stops']),
                 len(bw['stops']), ', '.join(c['holiday_rule_days']) or 'no day'))
    elif os.path.exists(log_path):
        os.remove(log_path)
    # what the notices about special days changed, for the report
    sp = b['special']
    with open(os.path.join(SRC, 'special_days_log.json'), 'w', encoding='utf-8') as f:
        json.dump({'_about': 'Written by scripts/build_gtfs.py from "special_days" in calendar.json. Do not edit.',
                   'services': {sid: [g, n, [x.isoformat() for x in dates]] for sid, (g, n, dates) in sorted(sp['services'].items())},
                   'days': sp['log']}, f, ensure_ascii=False, indent=1)
        f.write('\n')
    if sp['log']:
        print('  special days: %s' % ', '.join('%s (%d of %d trips run)' % (e['date'], e['running_before'] - len(e['cancelled']), e['running_before']) for e in sp['log']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
