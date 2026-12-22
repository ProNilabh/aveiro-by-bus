#!/usr/bin/env python3
"""Turn the GTFS files in data/gtfs/ into the compact JSON the website loads.

  data/network.json      lines, stops, day types (services) and footnotes
  data/lines/<id>.json   one file per line: stop order, the route between stops, every trip's times
  data/places.json       campus buildings and key places with their nearest stops
  data/fares.json        the two operators' fare tables (copied from data/source/fares.json)

network.json also carries the fare zones: each stop's zone (from the timetables), the stops whose zone the
official sources disagree on (data/source/zones.json) and the dotted line drawn between Zone 1 and Zone 2
(worked out by lib_zones.py; not an official boundary).

It reads only the GTFS files plus optional extras from data/source/ (timetable edition and
"valid from" text, footnote wording, place list, where the official export came from) and
version.json (the release number shown on the About page).

Standard library only.   Usage: python3 scripts/build_site_data.py
"""
import csv
import datetime as dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib_names import slug, split_side
from lib_calendar import GROUPS, NOTES
from lib_feed import Overlay
import lib_busway
import lib_zones

ROOT = os.path.dirname(HERE)
GTFS = os.path.join(ROOT, 'data', 'gtfs')
SRC = os.path.join(ROOT, 'data', 'source')
OUT = os.path.join(ROOT, 'data')

WALK_FACTOR = 1.3          # straight-line distance -> walking distance
WALK_SPEED = 80.0          # metres per minute


def read(name):
    path = os.path.join(GTFS, name)
    if not os.path.exists(path):
        return []
    with open(path, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def minutes(hms):
    h, m = hms.split(':')[:2]
    return int(h) * 60 + int(m)


def haversine(lat1, lon1, lat2, lon2):
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def walk_minutes(metres_straight):
    return int(math.ceil(metres_straight * WALK_FACTOR / WALK_SPEED))


def merge_sequences(seqs):
    """Fallback for feeds whose stop_sequence is not a shared index: build one order containing every trip's order."""
    seqs = sorted(seqs, key=len, reverse=True)
    base = list(seqs[0])
    for s in seqs[1:]:
        pos = 0
        for stop in s:
            if stop in base[pos:]:
                pos = base.index(stop, pos) + 1
            else:
                base.insert(pos, stop)
                pos += 1
    return base


def dump(path, obj):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    return os.path.getsize(path)


def main():
    routes = read('routes.txt')
    stops = read('stops.txt')
    trips = read('trips.txt')
    stop_times = read('stop_times.txt')
    calendar = read('calendar.txt')
    cal_dates = read('calendar_dates.txt')
    cal_attr = {r['service_id']: r for r in read('calendar_attributes.txt')}
    shapes = read('shapes.txt')
    feed = (read('feed_info.txt') or [{}])[0]
    agency = (read('agency.txt') or [{}])[0]

    src_lines = {}
    reg_path = os.path.join(SRC, 'lines.json')
    if os.path.exists(reg_path):
        for entry in json.load(open(reg_path, encoding='utf-8')):
            p = os.path.join(SRC, 'lines', entry['id'] + '.json')
            if os.path.exists(p):
                src_lines[entry['id']] = json.load(open(p, encoding='utf-8'))

    # ---- stops
    stop_out, groups = {}, {}
    also = {x['stop']: x for x in lib_busway.overrides().get('also_called', [])}      # other names, by BusWay stop number
    for s in sorted(stops, key=lambda s: 1 if s.get('stop_group') else 0):       # Aveirobus stops first: they name the pairs
        sid = s['stop_id']
        name = s['stop_name']
        base, side = split_side(name)
        side = s.get('platform_code') or side
        # Two different stops can carry the same official name (Patela A on Line 6 and on Line 7).
        # stop_desc tells them apart, and is shown after the name: "Patela A (Linha 7)".
        desc = s.get('stop_desc', '')
        if desc:
            name = '%s (%s)' % (name, desc)
            base = '%s (%s)' % (base, desc)
        gid = slug(base)
        if s.get('stop_group'):
            # a stop of another operator's list: lib_busway.py has already said which pair it belongs to
            gid, base, side = s['stop_group'], s.get('group_name') or base, s.get('platform_code', '')
        has = s.get('stop_lat') not in (None, '') and s.get('stop_lon') not in (None, '')
        psrc = s.get('position_source', '')
        entry = {'n': name, 'g': gid, 'z': s.get('zone_id', ''), 'l': []}
        if side:
            entry['s'] = side
        if psrc == 'busway':
            entry['bc'] = s['stop_code']         # BusWay's own number for this stop
            if s.get('locality'):
                entry['d'] = s['locality']       # street or municipality, as BusWay's data gives it
        else:
            if s.get('stop_code'):
                entry['c'] = s['stop_code']      # the operator's own code for this stop
            if s.get('alt_code'):
                entry['bc'] = s['alt_code']      # BusWay calls at this stop too, under this number ...
            if s.get('alt_name'):
                entry['bn'] = s['alt_name']      # ... and under this name, where it differs
            if s.get('zone_timetable'):
                entry['zt'] = s['zone_timetable']    # the zone the line timetable prints, where the site follows the network map instead
        if entry.get('bc') in also:
            entry['ak'] = list(also[entry['bc']]['names'])          # shown under the name, and searched
            if also[entry['bc']].get('find'):
                entry['af'] = list(also[entry['bc']]['find'])       # searched only
        if has:
            entry['lat'] = round(float(s['stop_lat']), 6)
            entry['lon'] = round(float(s['stop_lon']), 6)
        if psrc.startswith('approx') or psrc in ('osm:order', 'feed:alias') or not has:
            entry['ap'] = 'missing' if not has else (psrc.split(':', 1)[1] if ':' in psrc else 'approx')
        stop_out[sid] = entry
        g = groups.setdefault(gid, {'n': base, 'stops': []})
        g['stops'].append(sid)
    for gid, g in groups.items():
        pts = [(stop_out[s]['lat'], stop_out[s]['lon']) for s in g['stops'] if 'lat' in stop_out[s]]
        if pts:
            g['lat'] = round(sum(p[0] for p in pts) / len(pts), 6)
            g['lon'] = round(sum(p[1] for p in pts) / len(pts), 6)
        g['stops'].sort(key=lambda s: stop_out[s].get('s', ''))

    # ---- services
    services = {}
    for c in calendar:
        sid = c['service_id']
        attr = cal_attr.get(sid, {})
        services[sid] = {'days': [int(c[d]) for d in ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')],
                         'start': c['start_date'], 'end': c['end_date'], 'add': [], 'rem': [],
                         'group': attr.get('service_group') or sid, 'note': attr.get('service_note', '')}
    for cd in cal_dates:
        sid = cd['service_id']
        if sid not in services:
            services[sid] = {'days': [0] * 7, 'start': cd['date'], 'end': cd['date'], 'add': [], 'rem': [],
                             'group': cal_attr.get(sid, {}).get('service_group') or sid, 'note': cal_attr.get(sid, {}).get('service_note', '')}
        services[sid]['add' if cd['exception_type'] == '1' else 'rem'].append(cd['date'])
    all_groups = dict(GROUPS)
    all_groups.update(lib_busway.GROUPS)
    used_groups = sorted({s['group'] for s in services.values()}, key=lambda g: (all_groups.get(g, {}).get('order', 9), g))
    day_groups = {}
    for g in used_groups:
        meta = all_groups.get(g, {})
        day_groups[g] = {'pt': meta.get('pt', g), 'en': meta.get('en', g), 'order': meta.get('order', 9)}
        if meta.get('agency'):
            day_groups[g]['ag'] = meta['agency']
    used_notes = sorted({s['note'] for s in services.values() if s['note']})
    notes = {n: NOTES[n] for n in used_notes if n in NOTES}
    for n in used_notes:
        if n not in notes and lib_busway.note_entry(n):
            notes[n] = lib_busway.note_entry(n)      # BusWay's season codes and "Tuesdays only"

    # ---- trips per line
    st_by_trip = {}
    for st in stop_times:
        st_by_trip.setdefault(st['trip_id'], []).append(st)
    shape_pts = {}
    for sh in shapes:
        shape_pts.setdefault(sh['shape_id'], []).append((int(sh['shape_pt_sequence']), round(float(sh['shape_pt_lat']), 5), round(float(sh['shape_pt_lon']), 5),
                                                         float(sh['shape_dist_traveled']) if sh.get('shape_dist_traveled', '') != '' else None))
    for v in shape_pts.values():
        v.sort()
    trip_ref = {}                              # trip id -> (line, direction index, trip index) in the JSON
    pending = []                               # (trip dict, stop index, [continuation trip ids])

    os.makedirs(os.path.join(OUT, 'lines'), exist_ok=True)
    lines_out = []
    sizes = {}
    for r in sorted(routes, key=lambda r: int(r.get('route_sort_order') or 0)):
        rid = r['route_id']
        rtrips = [t for t in trips if t['route_id'] == rid]
        dirs = sorted({t.get('direction_id') or '0' for t in rtrips})
        src = src_lines.get(rid, {})
        dir_out, dir_meta = [], []
        line_groups = []
        for did in dirs:
            dtrips = [t for t in rtrips if (t.get('direction_id') or '0') == did]
            # canonical stop order
            pairs = {}
            consistent = True
            for t in dtrips:
                for st in st_by_trip.get(t['trip_id'], []):
                    k = int(st['stop_sequence'])
                    if pairs.setdefault(k, st['stop_id']) != st['stop_id']:
                        consistent = False
            if consistent:
                order = [pairs[k] for k in sorted(pairs)]
                index_of = {k: i for i, k in enumerate(sorted(pairs))}
            else:
                seqs = [[st['stop_id'] for st in sorted(st_by_trip.get(t['trip_id'], []), key=lambda x: int(x['stop_sequence']))] for t in dtrips]
                order = merge_sequences(seqs)
                index_of = None
            timed = [0] * len(order)
            tout = []
            segs = {}
            for t in dtrips:
                sts = sorted(st_by_trip.get(t['trip_id'], []), key=lambda x: int(x['stop_sequence']))
                arr = [None] * len(order)
                unc = []
                pos = 0
                idx = []
                for st in sts:
                    if index_of is not None:
                        i = index_of[int(st['stop_sequence'])]
                    else:
                        i = order.index(st['stop_id'], pos)
                        pos = i + 1
                    idx.append(i)
                    arr[i] = minutes(st['departure_time'] or st['arrival_time'])
                    if st.get('timepoint', '1') != '0':
                        timed[i] = 1
                    if st.get('uncertain'):
                        unc.append(i)
                # the route between each two consecutive calls, cut from the trip's shape by distance (kept once per pair)
                pts = shape_pts.get(t.get('shape_id') or '', [])
                for (a, ia), (b2, ib) in zip(zip(sts, idx), zip(sts[1:], idx[1:])):
                    key = '%d-%d' % (ia, ib)
                    if key in segs or not pts or a.get('shape_dist_traveled', '') == '' or b2.get('shape_dist_traveled', '') == '':
                        continue
                    da, db = float(a['shape_dist_traveled']), float(b2['shape_dist_traveled'])
                    piece = []
                    for _, la, lo, d in pts:
                        if d is not None and da - 0.06 <= d <= db + 0.06 and (not piece or piece[-1] != [la, lo]):
                            piece.append([la, lo])
                    if len(piece) > 1:
                        segs[key] = piece
                trip = {'s': t['service_id'], 't': arr}
                col = t.get('timetable_column')
                if col:
                    trip['c'] = col
                if t.get('connects_with'):
                    trip['k'] = t['connects_with']      # the PDF marks this departure as connecting with that line
                if unc:
                    trip['u'] = unc
                if t.get('continues_as'):
                    # "tripid@stop_sequence ...": from that stop on, this trip is the same bus as the start of another trip
                    parts = [p.split('@') for p in t['continues_as'].split()]
                    first = min(int(p[1]) for p in parts)
                    pending.append((trip, index_of[first] if index_of is not None else order.index(next(s['stop_id'] for s in sts if int(s['stop_sequence']) == first)), [p[0] for p in parts]))
                tout.append((min(x for x in arr if x is not None), t['trip_id'], trip))
                g = services.get(t['service_id'], {}).get('group', t['service_id'])
                if g not in line_groups:
                    line_groups.append(g)
            tout.sort(key=lambda x: (x[0], x[1]))
            for k, x in enumerate(tout):
                trip_ref[x[1]] = (rid, len(dir_out), k)
            heads = {}
            for t in dtrips:
                heads[t.get('trip_headsign', '')] = heads.get(t.get('trip_headsign', ''), 0) + 1
            headsign = max(heads, key=heads.get) if heads else ''
            sdir = next((d for d in src.get('directions', []) if str(d['direction_id']) == str(did)), None)
            if sdir:
                headsign = sdir.get('headsign', headsign)
            first = order[0] if order else None
            if (r.get('agency_id') or 'AVEIROBUS') != 'AVEIROBUS' and tout:
                # a line whose trips end in several places: the direction is named after the two ends of its longest trip
                # (each trip still shows where it ends itself)
                longest = max(tout, key=lambda x: (sum(1 for v in x[2]['t'] if v is not None), heads.get(x[1], 0)))[2]['t']
                served = [i for i, v in enumerate(longest) if v is not None]
                first = order[served[0]]
                headsign = groups[stop_out[order[served[-1]]]['g']]['n']
            dir_out.append({'id': int(did), 'stops': order, 'timed': timed, 'segs': segs, 'trips': [x[2] for x in tout]})
            dir_meta.append({'id': int(did), 'headsign': headsign, 'from': stop_out[first]['n'] if first else '', 'stops': order})
            for sid in order:
                if rid not in stop_out[sid]['l']:
                    stop_out[sid]['l'].append(rid)
        line_groups.sort(key=lambda g: (day_groups.get(g, {}).get('order', 9), g))
        # x = [stop index, [direction index, trip index], ...]: from that stop on, the trip is the same bus as the start of those trips
        for trip, first, tids in pending:
            refs = [list(trip_ref[tid][1:]) for tid in tids if tid in trip_ref and trip_ref[tid][0] == rid]
            if refs:
                trip['x'] = [first] + refs
        pending = []
        sizes[rid] = dump(os.path.join(OUT, 'lines', rid + '.json'), {'id': rid, 'dirs': dir_out})
        pdf = src.get('pdf', {})
        lines_out.append({
            'id': rid, 'ag': r.get('agency_id') or 'AVEIROBUS', 'short': r['route_short_name'], 'name': r['route_long_name'],
            'mode': 'ferry' if r['route_type'] == '4' else 'bus',
            'color': '#' + (r.get('route_color') or '333333'), 'text': '#' + (r.get('route_text_color') or 'FFFFFF'),
            'valid_from': pdf.get('valid_from', ''), 'validity': pdf.get('validity_text', ''), 'title': pdf.get('title', ''),
            'dirs': dir_meta, 'groups': line_groups, 'info': src.get('info', []),
        })

    hol = {}
    cal_path = os.path.join(SRC, 'calendar.json')
    if os.path.exists(cal_path):
        cal = json.load(open(cal_path, encoding='utf-8'))
        for h in cal['holidays']:
            hol[h['date']] = {'pt': h['pt'], 'en': h['en']}

    zones = build_zones(stop_out)

    # ---- operators, in the order the site lists them: Aveirobus first
    agencies = {}
    for a in read('agency.txt'):
        agencies[a['agency_id']] = {'name': a['agency_name'], 'url': a['agency_url']}
    if 'AVEIROBUS' in agencies:
        agencies['AVEIROBUS']['live'] = 1                 # live buses (GTFS-Realtime) exist for Aveirobus only
    access = json.load(open(os.path.join(SRC, 'accessibility.json'), encoding='utf-8'))
    for aid in agencies:                                      # wheelchair access, only where an official source confirms it
        if access.get(aid, {}).get('wheelchair') == 'yes':
            agencies[aid]['wheel'] = access[aid]['date']
    log_path = os.path.join(SRC, 'busway_log.json')
    if lib_busway.AGENCY in agencies and os.path.exists(log_path):
        log = json.load(open(log_path, encoding='utf-8'))
        cfg = json.load(open(os.path.join(SRC, 'busway_lines.json'), encoding='utf-8'))
        agencies[lib_busway.AGENCY].update({
            'data': {'version': log['feed']['feed']['version'], 'imported': log['feed']['imported'], 'source': log['feed']['source']},
            'school_to': log['calendar']['school_to'],             # the last day for which the data says which school-period trips run
            'holiday_rule': log['calendar']['holiday_rule_days'],  # public holidays on which the site applies the booklet's rule
            'booklet': cfg.get('booklet', {}).get('in_force', ''),
        })

    app = {'version': '', 'date': ''}
    vpath = os.path.join(ROOT, 'version.json')
    if os.path.exists(vpath):
        app = json.load(open(vpath, encoding='utf-8'))
    about = Overlay().about                     # where the official export came from (empty when it is not used)
    export = {k: about.get(k, '') for k in ('publisher', 'start', 'end', 'provided_by')} if about else None
    network = {
        'generated': dt.date.today().isoformat(),
        'app': {'version': app.get('version', ''), 'date': app.get('date', '')},
        'export': export,
        'feed': {'start': feed.get('feed_start_date', ''), 'end': feed.get('feed_end_date', ''), 'version': feed.get('feed_version', '')},
        'agency': {'name': agency.get('agency_name', ''), 'url': agency.get('agency_url', ''), 'phone': agency.get('agency_phone', '')},
        'agencies': agencies,
        'walk': {'factor': WALK_FACTOR, 'speed': WALK_SPEED},
        'lines': lines_out, 'stops': stop_out, 'groups': groups,
        'services': services, 'day_groups': day_groups, 'notes': notes, 'holidays': hol,
        'zones': zones,
    }
    sizes['network'] = dump(os.path.join(OUT, 'network.json'), network)

    # ---- places
    places_src = os.path.join(SRC, 'places.json')
    places_out = []
    manual_path = os.path.join(SRC, 'manual_positions.json')
    manual_places = json.load(open(manual_path, encoding='utf-8')).get('places', {}) if os.path.exists(manual_path) else {}
    if os.path.exists(places_src):
        for p in json.load(open(places_src, encoding='utf-8'))['places']:
            p = dict(p)
            if p['id'] in manual_places:                 # set by hand with tools/place-stops.html: this wins
                p['lat'], p['lon'] = manual_places[p['id']]
                p.pop('ap', None)
            item = {k: p[k] for k in ('id', 'kind', 'name_pt', 'name_en') if k in p}
            for k in ('ref', 'note_pt', 'note_en', 'ap', 'names', 'aka'):
                if p.get(k):
                    item[k] = p[k]
            if p.get('lat') is not None:
                item['lat'], item['lon'] = round(p['lat'], 6), round(p['lon'], 6)
                near = []
                for gid, g in groups.items():
                    if 'lat' not in g:
                        continue
                    best = min(haversine(p['lat'], p['lon'], stop_out[s]['lat'], stop_out[s]['lon']) for s in g['stops'] if 'lat' in stop_out[s])
                    near.append((best, gid))
                near.sort()
                # the two nearest stops of the city network, as before BusWay was added; a stop only BusWay uses is listed
                # as well when it is nearer than the second of them (so nothing nearer is hidden, and nothing is pushed out)
                city = [x for x in near if any(stop_out[s]['z'] for s in groups[x[1]]['stops'])][:2]
                keep = sorted(set(city) | {x for x in near[:2] if city and x[0] < city[-1][0]}) if city else near[:2]
                item['near'] = [{'g': gid, 'm': int(round(d)), 'min': walk_minutes(d)} for d, gid in keep[:3]]
            places_out.append(item)
    sizes['places'] = dump(os.path.join(OUT, 'places.json'), {'generated': dt.date.today().isoformat(), 'places': places_out})

    # ---- fares: the hand-copied official tables, without the notes meant for whoever maintains the file
    fares_src = os.path.join(SRC, 'fares.json')
    if os.path.exists(fares_src):
        def clean(x):
            if isinstance(x, dict):
                return {k: clean(v) for k, v in x.items() if not k.startswith('_') and k not in ('file', 'checked', 'model')}
            if isinstance(x, list):
                return [clean(v) for v in x]
            return x
        raw = json.load(open(fares_src, encoding='utf-8'))
        sizes['fares'] = dump(os.path.join(OUT, 'fares.json'), {'AVEIROBUS': clean(raw['aveirobus']), 'BUSWAY': clean(raw['busway'])})

    alerts_path = os.path.join(OUT, 'alerts.json')
    if not os.path.exists(alerts_path):
        with open(alerts_path, 'w', encoding='utf-8') as f:
            json.dump({'alerts': []}, f, indent=1)

    print('site data: %d lines, %d stops in %d groups, %d services, %d places' % (len(lines_out), len(stop_out), len(groups), len(services), len(places_out)))
    if zones:
        print('  fare zones: %d stops with a zone the sources disagree on; zone line %d piece(s), %.1f km' % (
            sum(1 for s in stop_out.values() if 'zq' in s), len(zones['edge']), zones['length_m'] / 1000.0))
    print('  sizes (bytes): ' + ', '.join('%s %d' % kv for kv in sizes.items()))
    return 0


def load_zone_notes():
    path = os.path.join(SRC, 'zones.json')
    return json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}


def build_zones(stop_out):
    """Mark the stops whose zone the official sources disagree on, and work out the dotted line between Zone 1 and Zone 2.

    A marked stop gets 'zq': the zone the other source gives. It keeps its timetable zone in 'z' and is left out of the line.
    Returns the 'zones' entry of network.json, or None without data/source/zones.json.
    """
    notes = load_zone_notes()
    if not notes:
        return None
    by_name = {s['n']: sid for sid, s in stop_out.items()}
    for u in notes.get('unclear', []):
        for name in u['stops']:
            sid = by_name.get(name)
            if sid is None:
                raise SystemExit('data/source/zones.json: no stop called %r' % name)
            if stop_out[sid]['z'] != u['timetable']:
                raise SystemExit('data/source/zones.json: %r is %s in the timetables, not %s' % (name, stop_out[sid]['z'], u['timetable']))
            stop_out[sid]['zq'] = u['network_map']
    cfg = notes.get('edge', {})
    certain = [(sid, s['z'], s.get('lat'), s.get('lon')) for sid, s in stop_out.items() if 'zq' not in s and 'lat' in s and s['z']]
    lines, info = lib_zones.zone_edge(certain, max_m=float(cfg.get('max_m', lib_zones.MAX_M)), round_m=float(cfg.get('round_m', lib_zones.ROUND_M)))
    return {
        'edge': [[[round(la, 5), round(lo, 5)] for la, lo in line] for line in lines],
        'map': notes.get('network_map', {}).get('month', ''),
        'max_m': info['max_m'], 'length_m': info['length_m'],
    }


if __name__ == '__main__':
    sys.exit(main())
