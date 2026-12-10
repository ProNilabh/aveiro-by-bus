#!/usr/bin/env python3
"""Compare the timetable transcriptions with an official GTFS export and keep what the site takes from it.

    python3 -I scripts/import_feed.py FOLDER          FOLDER = the unzipped export (stops.txt, trips.txt, ...)

The export shared by the Câmara Municipal de Aveiro (made by AVEIRO TRANSDEV in August 2026) covers
18 August to 2 September 2026 only, so it cannot replace the timetables. What it gives the site:

  1. which official stop each line calls at (stop code), and where that stop is;
  2. the route actually driven between two stops;
  3. a time at the stops for which the PDF prints none, on the trips that exist in both;
  4. a check of every printed time on those trips.

How it works: every trip of the transcriptions that runs on a day type the export has (a non-school
weekday, a Saturday) is paired with the export trip that shares the most printed times. Stop by stop,
the pair says which official stop the transcription's stop is. Lines whose timetable has changed since
the export (few or no pairs) are compared by stop order only, and get no times from it. A line the export
has on an earlier route (Line 11) gets a route line only for the stretches between two stops that are the
same official stops and directly follow each other in the export as well.

Nothing is written to data/source/lines/: the PDFs stay the record of what is printed. The result goes
to data/source/feed/ (see lib_feed.py) and scripts/build.py applies it.   Standard library only.
"""
import csv
import datetime as dt
import difflib
import json
import math
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib_names import load_official, split_side, norm_key, slug
from lib_geo import to_xy, to_lonlat, dist_xy, project_on_segment, simplify, haversine_m
from lib_feed import Overlay, FEED_DIR, write
import build_gtfs as B

ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', 'source')

# export route_short_name -> line id on the site
ROUTE_MAP = {'L01': '1', 'L02': '2', 'L03': '3', 'L04': '4', 'L05': '5', 'L06': '6', 'L07': '7', 'L08': '8', 'L10': '10', 'L11': '11',
             'L12': '12', 'L15 A': 'azul', 'L15 B': 'verde', '00': 'ferry'}
# the export has school-holiday days only: which of the site's services run on such a day
DAY_KIND = {('WD', ''): 'weekday', ('WD', 'ne'): 'weekday', ('WD', 'nj'): 'weekday', ('WE', ''): 'weekend'}

# Stops the export knows under an older name (timetable name -> name in the export). The position is used,
# flagged as "to be confirmed", and the timetable's name is kept.
#   Av. 5 de Outubro A: Line 11's edition of September 2026 prints "Av. 5 de Outubro A" and "B"; the export
#   (August 2026) has one stop "Av. 5 de Outubro", which lies on Line 11's path towards the terminal, between
#   Av. Santa Joana A and Forca - Túnel A, so it is the A side.
OLDER_NAMES = {'Av. 5 de Outubro A': 'Av. 5 de Outubro'}

SAME_STOP_M = 25.0          # two official codes closer than this with one name are one stop for the site
NEAR_SHAPE_M = 30.0         # a stop is "on" a route line within this distance
CHECK_M = 50.0              # report OpenStreetMap positions further than this from the official one


def ws(s):
    return ' '.join((s or '').split())


def minutes(hms):
    h, m = hms.split(':')[:2]
    return int(h) * 60 + int(m)


def hm(m):
    return '%02d:%02d' % (m // 60, m % 60)


def same_base(a, b):
    """True when two stop names are the same stop apart from the A/B letter or an abbreviation."""
    return norm_key(split_side(a)[0]) == norm_key(split_side(b)[0])


# ------------------------------------------------------------------------------------------------ the export
class Feed:
    def __init__(self, folder):
        self.folder = folder

        def read(name):
            path = os.path.join(folder, name)
            if not os.path.exists(path):
                return []
            with open(path, newline='', encoding='utf-8-sig') as f:
                return [{(k or '').strip(): (v or '') for k, v in row.items()} for row in csv.DictReader(f)]

        self.info = (read('feed_info.txt') or [{}])[0]
        self.agency = (read('agency.txt') or [{}])[0]
        self.stops = {}
        for r in read('stops.txt'):
            self.stops[r['stop_id']] = {'id': r['stop_id'], 'name': ws(r['stop_name']), 'lat': float(r['stop_lat']), 'lon': float(r['stop_lon']),
                                        'xy': to_xy(float(r['stop_lon']), float(r['stop_lat']))}
        self.routes = {r['route_id']: ws(r['route_short_name']) or r['route_id'] for r in read('routes.txt')}
        self.trips = {}
        for r in read('trips.txt'):
            self.trips[r['trip_id']] = {'id': r['trip_id'], 'route': r['route_id'], 'service': r['service_id'], 'dir': r.get('direction_id', ''),
                                        'shape': r.get('shape_id', ''), 'calls': []}
        for r in read('stop_times.txt'):
            t = self.trips.get(r['trip_id'])
            if t is not None:
                t['calls'].append((int(r['stop_sequence']), r['stop_id'], minutes(r['departure_time'] or r['arrival_time'])))
        for t in self.trips.values():
            t['calls'].sort()
            t['calls'] = [(sid, tm) for _, sid, tm in t['calls']]
        shp = defaultdict(list)
        for r in read('shapes.txt'):
            shp[r['shape_id']].append((int(r['shape_pt_sequence']), float(r['shape_pt_lat']), float(r['shape_pt_lon'])))
        self.shapes = {k: [(la, lo) for _, la, lo in sorted(v)] for k, v in shp.items()}
        # service -> dates
        self.dates = defaultdict(set)
        wd = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
        for r in read('calendar.txt'):
            a, b = dt.datetime.strptime(r['start_date'], '%Y%m%d').date(), dt.datetime.strptime(r['end_date'], '%Y%m%d').date()
            x = a
            while x <= b:
                if r.get(wd[x.weekday()]) == '1':
                    self.dates[r['service_id']].add(x)
                x += dt.timedelta(days=1)
        for r in read('calendar_dates.txt'):
            x = dt.datetime.strptime(r['date'], '%Y%m%d').date()
            if r['exception_type'] == '1':
                self.dates[r['service_id']].add(x)
            else:
                self.dates[r['service_id']].discard(x)
        self.served = Counter()
        for t in self.trips.values():
            for sid, _ in t['calls']:
                self.served[sid] += 1
        self.by_name = defaultdict(list)
        for s in self.stops.values():
            self.by_name[s['name']].append(s['id'])

    def trips_on(self, route, date):
        return [t for t in self.trips.values() if t['route'] == route and date in self.dates[t['service']]]

    def sample_dates(self, route):
        """One weekday and one Saturday on which this route runs (the day with the most trips; the earliest of those)."""
        per = Counter()
        for t in self.trips.values():
            if t['route'] == route:
                for x in self.dates[t['service']]:
                    per[x] += 1
        out = {}
        wk = [x for x in per if x.weekday() < 5]
        we = [x for x in per if x.weekday() == 5] or [x for x in per if x.weekday() == 6]
        if wk:
            out['weekday'] = min(wk, key=lambda x: (-per[x], x))
        if we:
            out['weekend'] = min(we, key=lambda x: (-per[x], x))
        return out, per

    def patterns(self, route):
        """Distinct stop sequences of a route: [{stops: (ids), shape, trips, dir}]"""
        seen = {}
        for t in self.trips.values():
            if t['route'] != route:
                continue
            key = (tuple(s for s, _ in t['calls']), t['dir'])
            p = seen.setdefault(key, {'stops': key[0], 'dir': t['dir'], 'shape': t['shape'], 'trips': 0})
            p['trips'] += 1
        return list(seen.values())


# ------------------------------------------------------------------------------------------------ geometry
def project_stops(shape_xy, stops_xy):
    """Where each stop of a pattern lies along its route line, in travel order.
    -> list of (segment index, t on segment, (x, y), offset in metres) or None when the line is too short."""
    if len(shape_xy) < 2:
        return None
    out = []
    k0, t0 = 0, 0.0
    for p in stops_xy:
        best = None
        entered = False
        for k in range(k0, len(shape_xy) - 1):
            t, q, d = project_on_segment(p, shape_xy[k], shape_xy[k + 1])
            if k == k0 and t < t0:
                t = t0
                q = (shape_xy[k][0] + t * (shape_xy[k + 1][0] - shape_xy[k][0]), shape_xy[k][1] + t * (shape_xy[k + 1][1] - shape_xy[k][1]))
                d = dist_xy(p, q)
            if d <= NEAR_SHAPE_M:
                entered = True
                if best is None or d < best[3]:
                    best = (k, t, q, d)
            elif entered and d > 2 * NEAR_SHAPE_M:
                break                                   # the line has left the stop: keep the first pass, not a later one
        if best is None:                                # never close: take the nearest point ahead
            for k in range(k0, len(shape_xy) - 1):
                t, q, d = project_on_segment(p, shape_xy[k], shape_xy[k + 1])
                if k == k0 and t < t0:
                    continue
                if best is None or d < best[3]:
                    best = (k, t, q, d)
        if best is None:
            best = (k0, t0, shape_xy[k0], dist_xy(p, shape_xy[k0]))
        out.append(best)
        k0, t0 = best[0], best[1]
    return out


def cut(shape_xy, a, b):
    """The part of a route line between two projected stops."""
    pts = [a[2]]
    for k in range(a[0] + 1, b[0] + 1):
        pts.append(shape_xy[k])
    pts.append(b[2])
    out = [pts[0]]
    for p in pts[1:]:
        if dist_xy(p, out[-1]) > 0.3:
            out.append(p)
    return out


def length_xy(pts):
    return sum(dist_xy(a, b) for a, b in zip(pts, pts[1:]))


# ------------------------------------------------------------------------------------------------ matching
def align(mine, theirs):
    """Pair two stop-name sequences. -> (pairs [(i, j)], only_mine [i], only_theirs [(after i, j)])
    Names that differ only by the A/B letter or an abbreviation pair up when they stand at the same place."""
    sm = difflib.SequenceMatcher(None, mine, theirs, autojunk=False)
    pairs, only_m, only_t = [], [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            pairs += [(i1 + k, j1 + k) for k in range(i2 - i1)]
        elif tag == 'replace' and (i2 - i1) == (j2 - j1) and all(same_base(mine[i1 + k], theirs[j1 + k]) for k in range(i2 - i1)):
            pairs += [(i1 + k, j1 + k) for k in range(i2 - i1)]
        else:
            # a replace of unequal length: pair what can be paired in order, report the rest
            used_j = set()
            for i in range(i1, i2):
                hit = next((j for j in range(j1, j2) if j not in used_j and same_base(mine[i], theirs[j])), None)
                if hit is None:
                    only_m.append(i)
                else:
                    used_j.add(hit)
                    pairs.append((i, hit))
            only_t += [(i1 - 1, j) for j in range(j1, j2) if j not in used_j]
    pairs.sort()
    return pairs, only_m, only_t


def main():
    if len(sys.argv) < 2 or not os.path.isdir(sys.argv[1]):
        print(__doc__)
        return 2
    feed = Feed(sys.argv[1])
    official = set(load_official(os.path.join(SRC, 'official_stop_names.txt')))
    b = B.build(Overlay(use=False))                      # the timetables as transcribed, nothing from any export
    sources, resolved, trips = b['sources'], b['resolved'], b['trips']
    line_order = [e['id'] for e, _ in sources]
    line_short = {e['id']: e['short_name'] for e, _ in sources}
    old_pos = {r[0]: r for r in b['stop_rows']}          # site stop id -> row (name at 2, lat 4, lon 5, source 9)
    route_of = {}
    for rid, short in feed.routes.items():
        if short in ROUTE_MAP:
            route_of[ROUTE_MAP[short]] = rid
    log = {'routes_without_line': sorted(s for s in feed.routes.values() if s not in ROUTE_MAP), 'lines_without_route': [l for l in line_order if l not in route_of]}

    names_of = {key: [r['pdf'] for r in row] for key, row in resolved.items()}
    by_line = defaultdict(list)
    for t in trips:
        by_line[t['rid']].append(t)
    feed_name = lambda sid: feed.stops[sid]['name']

    # ---------------------------------------------------------------- 1. pair trips
    votes = defaultdict(Counter)                # (key, pos) -> Counter(code)
    vote_kind = {}
    pair_of = {}                                # site trip id -> export trip
    carried = defaultdict(list)                 # site trip id -> [(positions, export trip)] parts carried by another export trip
    line_log = {}
    feed_only_calls = Counter()                 # (key, after pos, feed stop name) -> trips
    site_only_calls = Counter()                 # (key, pos) -> trips
    for lid in line_order:
        rid = route_of.get(lid)
        rec = {'route': feed.routes.get(rid, ''), 'compared': 0, 'paired': 0, 'printed': 0, 'same': 0, 'adjoining': 0, 'absent': [],
               'site_only_trips': [], 'export_only_trips': [], 'dates': {}}
        line_log[lid] = rec
        if not rid:
            continue
        dates, per = feed.sample_dates(rid)
        rec['dates'] = {k: v.isoformat() for k, v in dates.items()}
        rec['days_in_export'] = len(per)
        ok_pairs = []
        for kind, date in dates.items():
            mine = [t for t in by_line[lid] if DAY_KIND.get((t['group'], t['note'])) == kind]
            theirs = feed.trips_on(rid, date)
            ev = {f['id']: {(feed_name(s), tm) for s, tm in f['calls']} for f in theirs}
            cand = []
            for m in mine:
                key = m['key']
                printed = [(names_of[key][c['pos']], c['t']) for c in m['calls'] if c['how'] == 'pdf']
                for f in theirs:
                    sc = sum(1 for e in printed if e in ev[f['id']])
                    if sc:
                        cand.append((sc, -abs(m['calls'][0]['t'] - f['calls'][0][1]), m['tid'], f['id']))
            cand.sort(reverse=True)
            um, uf = set(), set()
            by_tid = {m['tid']: m for m in mine}
            for sc, _, mt, ft in cand:
                if mt in um or ft in uf:
                    continue
                m = by_tid[mt]
                n_printed = sum(1 for c in m['calls'] if c['how'] == 'pdf')
                if sc * 2 < n_printed:
                    continue                             # fewer than half of the printed times agree: not the same trip
                um.add(mt)
                uf.add(ft)
                ok_pairs.append((m, feed.trips[ft], kind, date))
            rec['compared'] += len(mine)
            rec['site_only_trips'] += sorted(set(by_tid) - um)
            rec['export_only_trips'] += sorted('%s %s %s -> %s %s' % (kind, hm(f['calls'][0][1]), feed_name(f['calls'][0][0]), hm(f['calls'][-1][1]), feed_name(f['calls'][-1][0]))
                                               for f in theirs if f['id'] not in uf)
        rec['paired'] = len(ok_pairs)
        rec['same_edition'] = bool(rec['compared']) and rec['paired'] >= 0.9 * rec['compared']
        if not rec['same_edition']:
            continue                                     # the timetable has changed since the export: stop order only (below)
        for m, f, kind, date in ok_pairs:
            pair_of[m['tid']] = f
            key = m['key']
            mine_names = [names_of[key][c['pos']] for c in m['calls']]
            their_names = [feed_name(s) for s, _ in f['calls']]
            pairs, only_m, only_t = align(mine_names, their_names)
            for i, j in pairs:
                votes[(key, m['calls'][i]['pos'])][f['calls'][j][0]] += 1
                vote_kind[(key, m['calls'][i]['pos'])] = 'trip'
            for after, j in only_t:
                feed_only_calls[(key, m['calls'][after]['pos'] if after >= 0 else -1, their_names[j])] += 1
            # stops of mine that this export trip does not have: are they carried by another export trip (a terminal loop)?
            runs, run = [], []
            for i in only_m:
                if run and i == run[-1] + 1:
                    run.append(i)
                else:
                    if run:
                        runs.append(run)
                    run = [i]
            if run:
                runs.append(run)
            others = [g for g in feed.trips_on(f['route'], date) if g['id'] != f['id']]
            for run in runs:
                seg_names = [mine_names[i] for i in run]
                printed = [(mine_names[i], m['calls'][i]['t']) for i in run if m['calls'][i]['how'] == 'pdf']
                best = None
                for g in others:
                    gev = {(feed_name(s), tm) for s, tm in g['calls']}
                    sc = sum(1 for e in printed if e in gev)
                    if sc and (best is None or sc > best[0]):
                        best = (sc, g)
                if best and (best[0] * 2 >= len(printed)):
                    g = best[1]
                    gp, gm, _ = align(seg_names, [feed_name(s) for s, _ in g['calls']])
                    for i, j in gp:
                        votes[(key, m['calls'][run[i]]['pos'])][g['calls'][j][0]] += 1
                        vote_kind[(key, m['calls'][run[i]]['pos'])] = 'trip'
                    carried[m['tid']].append(([run[i] for i, _ in gp], {run[i]: j for i, j in gp}, g))
                    for i in gm:
                        site_only_calls[(key, m['calls'][run[i]]['pos'])] += 1
                else:
                    for i in run:
                        site_only_calls[(key, m['calls'][i]['pos'])] += 1

    # ---------------------------------------------------------------- 2. lines compared by stop order only
    pattern_lines = {}
    for lid in line_order:
        rid = route_of.get(lid)
        if not rid or line_log[lid].get('same_edition'):
            continue
        pats = feed.patterns(rid)
        for key in [k for k in resolved if k.split(':')[0] == lid]:
            mine_names = names_of[key]
            best = None
            for p in pats:
                their = [feed_name(s) for s in p['stops']]
                pairs, only_m, only_t = align(mine_names, their)
                exact = sum(1 for i, j in pairs if mine_names[i] == their[j])
                if best is None or exact > best[0]:
                    best = (exact, pairs, their, p)
            if not best:
                continue
            exact, pairs, their, p = best
            share = exact / float(len(mine_names))
            pattern_lines[key] = {'same_names': exact, 'stops': len(mine_names), 'export_stops': len(their), 'share': round(share, 3)}
            for i, j in pairs:
                if mine_names[i] == their[j]:            # by order alone, only identical names count
                    votes[(key, i)][p['stops'][j]] += 1
                    vote_kind[(key, i)] = 'order'

    # ---------------------------------------------------------------- 3. decide every stop position
    name_votes = defaultdict(Counter)           # pdf name -> Counter(code) from positions already decided by trips
    for (key, pos), c in votes.items():
        for code, n in c.items():
            name_votes[names_of[key][pos]][code] += n
    decided = {}                                # (key, pos) -> {'code', 'name', 'how'}
    ambiguous, adopted = [], []
    for key, row in resolved.items():
        for pos, r in enumerate(row):
            pdf = r['pdf']
            c = votes.get((key, pos))
            code, how = None, None
            if c:
                top = c.most_common()
                same_named = [x for x in top if feed_name(x[0]) == pdf]
                if len(top) > 1:
                    pick = same_named[0][0] if same_named else top[0][0]
                    ambiguous.append({'line': key, 'stop': pdf, 'export': ['%s (%s) on %d trips' % (feed_name(x[0]), x[0], x[1]) for x in top], 'used': feed_name(pick)})
                    code = pick
                else:
                    code = top[0][0]
                how = vote_kind[(key, pos)]
            else:
                # no trip to go by: the export's stop of exactly this name, when there is only one candidate
                ids = feed.by_name.get(pdf, [])
                if len(ids) > 1:
                    known = [x for x in ids if name_votes[pdf][x]]
                    served_ids = [x for x in ids if feed.served[x]]
                    ids = known if len(known) == 1 else (served_ids if len(served_ids) == 1 else ids)
                if len(ids) == 1:
                    code, how = ids[0], 'name'
                elif not ids and len(feed.by_name.get(OLDER_NAMES.get(pdf, ''), [])) == 1:
                    code, how = feed.by_name[OLDER_NAMES[pdf]][0], 'alias'
            name = pdf
            if code and how != 'alias':
                fn = feed_name(code)
                if fn != pdf and fn in official and same_base(fn, pdf):
                    name = fn
                    adopted.append({'line': key, 'position': pos + 1, 'pdf': pdf, 'export': fn, 'code': code, 'trips': sum(votes[(key, pos)].values())})
            decided[(key, pos)] = {'code': code, 'name': name, 'how': how}

    # ---------------------------------------------------------------- 4. one name, several official stops?
    by_final = defaultdict(lambda: defaultdict(list))
    for (key, pos), d in decided.items():
        if d['code']:
            by_final[d['name']][d['code']].append((key, pos))
    variant_of = {}                             # (name, code) -> variant index ; and canonical code
    canon = {}
    splits, merged_codes = [], []
    for name, codes in by_final.items():
        if len(codes) == 1:
            code = next(iter(codes))
            variant_of[(name, code)] = 0
            canon[(name, code)] = code
            continue
        # group codes that are the same place
        order = sorted(codes, key=lambda c: (min(line_order.index(k.split(':')[0]) for k, _ in codes[c]), -len(codes[c]), c))
        groups = []
        for c in order:
            for g in groups:
                if dist_xy(feed.stops[c]['xy'], feed.stops[g[0]]['xy']) <= SAME_STOP_M:
                    g.append(c)
                    break
            else:
                groups.append([c])
        for gi, g in enumerate(groups):
            lead = max(g, key=lambda c: (len(codes[c]), feed.served[c], c))
            for c in g:
                variant_of[(name, c)] = gi
                canon[(name, c)] = lead
            if len(g) > 1:
                merged_codes.append({'stop': name, 'codes': sorted(g), 'used': lead})
        if len(groups) > 1:
            splits.append({'stop': name, 'stops': [{'code': max(g, key=lambda c: (len(codes[c]), c)), 'lines': sorted({line_short[k.split(':')[0]] for c in g for k, _ in codes[c]}),
                                                    'lat': feed.stops[g[0]]['lat'], 'lon': feed.stops[g[0]]['lon']} for g in groups],
                           'apart_m': round(dist_xy(feed.stops[groups[0][0]]['xy'], feed.stops[groups[1][0]]['xy']))})
    positions, used_codes = {}, set()
    for key, row in resolved.items():
        out = []
        for pos, r in enumerate(row):
            d = decided[(key, pos)]
            if d['code']:
                code = canon[(d['name'], d['code'])]
                d['code'] = code
                used_codes.add(code)
                out.append([code, d['name'] if d['name'] != r['pdf'] else None, variant_of[(d['name'], d['code'])] if (d['name'], d['code']) in variant_of else 0, d['how']])
            else:
                out.append([None, None, 0, None])
        positions[key] = out
    # positions with no code whose name was split: say so
    unresolved = []
    for (key, pos), d in decided.items():
        if not d['code'] and d['name'] in by_final and len({variant_of[(d['name'], c)] for c in by_final[d['name']]}) > 1:
            unresolved.append({'line': key, 'stop': d['name']})

    # ---------------------------------------------------------------- 5. printed times and times in between
    times, time_stats = {}, Counter()
    absent = defaultdict(list)
    for lid in line_order:
        rec = line_log[lid]
        if not rec.get('same_edition'):
            continue
        rid = route_of[lid]
        ev_by_date = {}
        for t in by_line[lid]:
            f = pair_of.get(t['tid'])
            if not f:
                continue
            key = t['key']
            calls = t['calls']
            mine_names = [names_of[key][c['pos']] for c in calls]
            pairs, _, _ = align(mine_names, [feed_name(s) for s, _ in f['calls']])
            ftime = {i: f['calls'][j][1] for i, j in pairs}          # call index -> export time
            for idxs, jmap, g in carried.get(t['tid'], []):
                for i in idxs:
                    ftime.setdefault(i, g['calls'][jmap[i]][1])
            date = next(iter(sorted(feed.dates[f['service']])))
            if date not in ev_by_date:
                ev_by_date[date] = {(feed_name(s), tm) for g in feed.trips_on(rid, date) for s, tm in g['calls']}
            in_pair = {i for i, _ in pairs}
            for i, c in enumerate(calls):
                if c['how'] != 'pdf':
                    continue
                rec['printed'] += 1
                if i in in_pair and ftime.get(i) == c['t']:
                    rec['same'] += 1
                elif ftime.get(i) == c['t'] or (mine_names[i], c['t']) in ev_by_date[date]:
                    rec['adjoining'] += 1
                else:
                    absent[lid].append({'trip': t['tid'], 'column': '%s:%d' % (t['group'], t['cnum']), 'direction': t['did'], 'stop': mine_names[i], 'pdf': hm(c['t']),
                                        'export': hm(ftime[i]) if i in ftime else ''})
            # between two printed times that the export has at the same minute: take its times for the stops in between
            known = [i for i, c in enumerate(calls) if c['how'] == 'pdf']
            got = {}
            for i0, i1 in zip(known, known[1:]):
                if i1 - i0 < 2:
                    continue
                mids = list(range(i0 + 1, i1))
                time_stats['between'] += len(mids)
                if ftime.get(i0) != calls[i0]['t'] or ftime.get(i1) != calls[i1]['t']:
                    time_stats['kept: printed time differs from the export'] += len(mids)
                    continue
                vals = [(i, ftime[i]) for i in mids if i in ftime]
                if any(not (calls[i0]['t'] <= v <= calls[i1]['t']) for _, v in vals) or any(x[1] > y[1] for x, y in zip(vals, vals[1:])):
                    time_stats['kept: export times out of order'] += len(mids)
                    continue
                for i, v in vals:
                    got[str(calls[i]['pos'])] = v
                    time_stats['taken'] += 1
                    d = calls[i]['t'] - v
                    time_stats['estimate %+d' % d if abs(d) <= 3 else 'estimate off by more than 3'] += 1
                time_stats['kept: stop not in the export trip'] += len(mids) - len(vals)
            if got:
                times[t['tid']] = got
        rec['absent'] = absent[lid]

    # ---------------------------------------------------------------- 6. route lines between consecutive calls
    proj_cache = {}

    def pattern_geometry(p):
        k = (p['shape'], p['stops'])
        if k not in proj_cache:
            pts = feed.shapes.get(p['shape'], [])
            xy = [to_xy(lo, la) for la, lo in pts]
            pr = project_stops(xy, [feed.stops[s]['xy'] for s in p['stops']]) if len(xy) > 1 else None
            proj_cache[k] = (xy, pr)
        return proj_cache[k]

    segments, seg_stats, seg_missing = {}, Counter(), []
    earlier_route = {}                          # line -> stretches taken / not taken, for a line the export has on an earlier route
    offsets = []
    for lid in line_order:
        rid = route_of.get(lid)
        rec = line_log[lid]
        use = bool(rid) and (rec.get('same_edition') or all(pattern_lines.get(k, {}).get('share', 0) >= 0.9 for k in resolved if k.split(':')[0] == lid))
        # The export has this line with other stops (an earlier route). A stretch is still the same road when its two
        # stops are the same official stops and directly follow each other in the export too: only those are taken.
        partly = bool(rid) and not use
        rec['route_lines_from_export'] = bool(use)
        rec['route_lines_partly_from_export'] = partly
        if not (use or partly):
            continue
        pats = sorted(feed.patterns(rid), key=lambda p: -p['trips'])
        geo = [(p, pattern_geometry(p)) for p in pats]
        for p, (xy, pr) in geo:
            if pr:
                offsets += [x[3] for x in pr]
        on_route = {s for p in pats for s in p['stops']}

        def stand_in(code):
            """The code itself, or the stop of this route that is in the same place (another bay of the same terminal)."""
            if not code or code in on_route:
                return code
            near = [(dist_xy(feed.stops[code]['xy'], feed.stops[s]['xy']), s) for s in on_route]
            near = [x for x in near if x[0] <= SAME_STOP_M]
            return min(near)[1] if near else code

        for key in [k for k in resolved if k.split(':')[0] == lid]:
            want = set()
            for t in by_line[lid]:
                if t['key'] == key:
                    ps = [c['pos'] for c in t['calls']]
                    want |= set(zip(ps, ps[1:]))
            segs = {}
            for i, j in sorted(want):
                if partly:
                    ci, cj = positions[key][i][0], positions[key][j][0]
                    if positions[key][i][3] == 'alias' or positions[key][j][3] == 'alias':
                        ci = cj = None                      # a stop the export has under another name: not certain enough here
                else:
                    ci, cj = stand_in(positions[key][i][0]), stand_in(positions[key][j][0])
                best = None
                if ci and cj:
                    for p, (xy, pr) in geo:
                        if not pr:
                            continue
                        st = p['stops']
                        for a in [k for k, s in enumerate(st) if s == ci]:
                            nxt = next((k for k in range(a + 1, len(st)) if st[k] == cj), None)
                            if nxt is None:
                                continue
                            gap = nxt - a
                            if best is None or gap < best[0]:
                                best = (gap, xy, pr[a], pr[nxt])
                        if best and best[0] == 1:
                            break
                if partly:
                    took = bool(best) and best[0] == 1
                    earlier_route.setdefault(lid, {'from_export': 0, 'traced': 0, 'taken': []})
                    earlier_route[lid]['from_export' if took else 'traced'] += 1
                    if not took:
                        continue
                    earlier_route[lid]['taken'].append({'line': key, 'from': resolved[key][i]['pdf'], 'to': resolved[key][j]['pdf']})
                    piece = simplify(cut(best[1], best[2], best[3]), 1.0)
                    segs['%d-%d' % (i, j)] = [[round(to_lonlat(x, y)[1], 6), round(to_lonlat(x, y)[0], 6)] for x, y in piece]
                    continue
                if not best:
                    seg_stats['no route in the export'] += 1
                    seg_missing.append({'line': key, 'from': resolved[key][i]['pdf'], 'to': resolved[key][j]['pdf'], 'why': 'no official code' if not (ci and cj) else 'this pair is in no export trip'})
                    continue
                piece = cut(best[1], best[2], best[3])
                piece = simplify(piece, 1.0)
                segs['%d-%d' % (i, j)] = [[round(to_lonlat(x, y)[1], 6), round(to_lonlat(x, y)[0], 6)] for x, y in piece]
                seg_stats['from the export' + ('' if best[0] == 1 else ' (stops skipped in between)')] += 1
            if segs:
                segments[key] = segs

    # ---------------------------------------------------------------- 7. positions: official against what the site had
    stop_rows = {}
    moved = []
    for key, row in resolved.items():
        for pos, r in enumerate(row):
            d = decided[(key, pos)]
            if not d['code']:
                continue
            s = feed.stops[d['code']]
            sid = slug(r['pdf'])
            old = old_pos.get(sid)
            rec = stop_rows.setdefault((d['name'], d['code']), {'name': d['name'], 'code': d['code'], 'old_src': None, 'm': None, 'lines': set()})
            rec['lines'].add(line_short[key.split(':')[0]])
            if old and old[4] != '' and rec['m'] is None:
                rec['old_src'] = old[9]
                rec['m'] = round(haversine_m(float(old[5]), float(old[4]), s['lon'], s['lat']))
    for rec in stop_rows.values():
        rec['lines'] = sorted(rec['lines'])
        if rec['m'] is not None and rec['m'] > CHECK_M:
            moved.append(rec)
    moved.sort(key=lambda r: -r['m'])
    src_stats = defaultdict(list)
    for rec in stop_rows.values():
        if rec['m'] is not None:
            src_stats[(rec['old_src'] or '').split(':')[0]].append(rec['m'])
    no_code = sorted({(resolved[key][pos]['pdf'], key.split(':')[0]) for (key, pos), d in decided.items() if not d['code']})

    # ---------------------------------------------------------------- write
    how_count = Counter(d['how'] or 'none' for d in decided.values())
    about = {
        'publisher': feed.info.get('feed_publisher_name', ''), 'version': feed.info.get('feed_version', ''),
        'start': feed.info.get('feed_start_date', ''), 'end': feed.info.get('feed_end_date', ''),
        'provided_by': 'Câmara Municipal de Aveiro, Divisão de Mobilidade e Transportes', 'received': '2026-12-10',
        'imported': dt.date.today().isoformat(),
        'export': {'routes': len(feed.routes), 'stops': len(feed.stops), 'trips': len(feed.trips), 'service_days': len({x for v in feed.dates.values() for x in v})},
        'route_map': {line: feed.routes[r] for line, r in route_of.items()},
    }
    stops_out = {c: [feed.stops[c]['name'], feed.stops[c]['lat'], feed.stops[c]['lon']] for c in sorted(used_codes)}
    for lid in line_order:
        rec = line_log[lid]
        rec['absent'] = rec.get('absent', [])
    median = lambda v: sorted(v)[len(v) // 2] if v else None
    log.update({
        'lines': line_log, 'order_only': pattern_lines,
        'positions_decided': dict(how_count),
        'names_adopted': adopted, 'ambiguous': ambiguous, 'splits': splits, 'same_place_codes': merged_codes, 'unresolved_split': unresolved,
        'export_calls_missing_on_site': [{'line': k[0], 'after': resolved[k[0]][k[1]]['pdf'] if k[1] >= 0 else '(start)', 'stop': k[2], 'trips': n} for k, n in sorted(feed_only_calls.items())],
        'site_calls_missing_in_export': [{'line': k[0], 'stop': resolved[k[0]][k[1]]['pdf'], 'trips': n} for k, n in sorted(site_only_calls.items())],
        'times': dict(time_stats),
        'route_lines': dict(seg_stats), 'route_lines_missing': seg_missing, 'route_lines_earlier_route': earlier_route,
        'stop_offset_from_route_line_m': {'median': round(median(offsets), 1) if offsets else None, 'max': round(max(offsets), 1) if offsets else None, 'stops': len(offsets)},
        'position_check': {'stops_with_code': len(stop_rows), 'by_previous_source': {k: {'stops': len(v), 'median_m': median(v), 'over_50m': sum(1 for x in v if x > 50),
                                                                                         'over_100m': sum(1 for x in v if x > 100), 'max_m': max(v)} for k, v in src_stats.items()},
                           'further_than_50m': moved},
        'stops_without_code': [{'stop': n, 'line': line_short[l]} for n, l in no_code],
    })
    sizes = {}
    sizes['about'] = write(FEED_DIR, 'about', about, compact=False)
    sizes['stops'] = write(FEED_DIR, 'stops', stops_out)
    sizes['positions'] = write(FEED_DIR, 'positions', positions)
    sizes['times'] = write(FEED_DIR, 'times', times)
    sizes['segments'] = write(FEED_DIR, 'segments', segments)
    sizes['log'] = write(FEED_DIR, 'log', log, compact=False)

    # ---------------------------------------------------------------- say what happened
    print('export: %s %s, %s to %s: %d routes, %d stops, %d trips on %d days' % (about['publisher'], about['version'], about['start'], about['end'],
                                                                              len(feed.routes), len(feed.stops), len(feed.trips), about['export']['service_days']))
    print('%-6s %-6s %8s %7s %8s %6s %9s %7s  %s' % ('line', 'export', 'compared', 'paired', 'printed', 'same', 'adjoining', 'absent', 'note'))
    tot = Counter()
    for lid in line_order:
        r = line_log[lid]
        note = '' if r.get('same_edition') else ('not in the export' if lid not in route_of else 'timetable changed since the export: stop order only')
        print('%-6s %-6s %8d %7d %8d %6d %9d %7d  %s' % (lid, r['route'], r['compared'], r['paired'], r['printed'], r['same'], r['adjoining'], len(r['absent']), note))
        if r.get('same_edition'):
            for k in ('compared', 'paired', 'printed', 'same', 'adjoining'):
                tot[k] += r[k]
            tot['absent'] += len(r['absent'])
            for x in r['export_only_trips']:
                print('         export only: ' + x)
            for x in r['site_only_trips']:
                print('         site only: ' + x)
    print('%-6s %-6s %8d %7d %8d %6d %9d %7d' % ('all', '', tot['compared'], tot['paired'], tot['printed'], tot['same'], tot['adjoining'], tot['absent']))
    print('stop positions decided: %s | official codes used: %d | stops without a code: %d' % (dict(how_count), len(used_codes), len(no_code)))
    print('names adopted from the export: %d | ambiguous: %d | one name, two stops: %s | same-place codes: %d' % (len(adopted), len(ambiguous), [s['stop'] for s in splits], len(merged_codes)))
    print('times: %s' % dict(time_stats))
    print('route lines: %s' % dict(seg_stats))
    print('written to data/source/feed/: ' + ', '.join('%s %d B' % kv for kv in sizes.items()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
