"""BusWay in the build: reads data/source/busway/ (written by import_busway.py) and adds the BusWay lines
to the GTFS tables that build_gtfs.py writes.

What this module decides, and how:

  the same stop   Inside Aveiro, BusWay and Aveirobus buses use the same poles, but each operator has its own
                  list of stops, with its own codes and sometimes its own names. A BusWay stop becomes the same
                  stop as an Aveirobus one when the two lie within SAME_M metres of each other AND buses of both
                  operators leave it in the same direction (so the two sides of a road are never mixed up).
                  Each stop is used once. data/source/busway_stops.json can overrule any of this by hand.
  stop pairs      BusWay stops that are not an Aveirobus stop are paired (the two sides of a road) by name and
                  nearness, and join the Aveirobus pair of the same name when there is one close by.
  stop order      One order of stops per line and direction that contains the order of every trip.
  day types       BusWay's services become three day types (weekdays, Saturdays, Sundays and public holidays),
                  the columns of its own timetable booklet; a service that runs on several of them is entered
                  once under each. The season codes of the booklet (PE, FE, C, D, E, EA) become footnotes.
  public holidays BusWay's booklet runs "Domingos e Feriados" on public holidays, and its data does exactly that
                  for every holiday it covers. On a national public holiday the data does not cover, the same
                  rule is applied; the report lists those dates.

No time and no stop of a BusWay trip is changed. Standard library only.
"""
import datetime as dt
import difflib
import json
import math
import os
import re

from lib_names import slug, norm_key
from lib_names import split_side as names_split

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', 'source')
BW = os.path.join(SRC, 'busway')

AGENCY = 'BUSWAY'
AGENCY_NAME = 'BusWay'
AGENCY_URL = 'https://busway-cira.pt/'
COLOR, TEXT_COLOR = '3D4852', 'FFFFFF'      # BusWay publishes no line colours: one neutral colour for all its lines
SAME_M = 35.0            # two operators' stops closer than this can be the same stop
NAME_M = 70.0            # ... or closer than this when they also carry the same name and the same side letter
SURE_M = 12.0            # within SAME_M, a pair this close is the same stop even when the direction test says no
TURN_OK = 70.0           # degrees: buses leave "in the same direction" within this
GROUP_M = 300.0          # stops with the same name within this distance are one pair
JOIN_M = 150.0           # a BusWay stop joins an Aveirobus pair of the same name within this distance
R_EARTH = 6371008.8

CLASSES = [('WD', (0, 1, 2, 3, 4)), ('SAT', (5,)), ('SUN', (6,))]
GROUPS = {
    'BW_WD': {'pt': 'Dias úteis (exceto feriados)', 'en': 'Weekdays (except public holidays)', 'order': 11, 'agency': AGENCY},
    'BW_SAT': {'pt': 'Sábados', 'en': 'Saturdays', 'order': 12, 'agency': AGENCY},
    'BW_SUN': {'pt': 'Domingos e feriados', 'en': 'Sundays and public holidays', 'order': 13, 'agency': AGENCY},
}
# The season codes of BusWay's timetable booklet ("Legenda"), which its service names start with. A = all year.
SEASONS = {
    'A': None,
    'PE': {'pt': 'Período escolar', 'en': 'School period only', 'short_pt': 'Escolar', 'short_en': 'School period'},
    'FE': {'pt': 'Período não escolar', 'en': 'Outside the school period only', 'short_pt': 'Não escolar', 'short_en': 'School holidays'},
    'C': {'pt': 'De setembro a junho', 'en': 'September to June only', 'short_pt': 'Set–jun', 'short_en': 'Sep–Jun'},
    'D': {'pt': 'Apenas em julho e agosto', 'en': 'July and August only', 'short_pt': 'Jul–ago', 'short_en': 'Jul–Aug'},
    'E': {'pt': 'Apenas de junho a setembro', 'en': 'June to September only', 'short_pt': 'Jun–set', 'short_en': 'Jun–Sep'},
    'EA': {'pt': 'Exceto agosto', 'en': 'Not in August', 'short_pt': 'Exceto ago', 'short_en': 'Not Aug'},
    'F': {'pt': 'Horário especial de um dia', 'en': 'Special timetable for one day', 'short_pt': 'Dia especial', 'short_en': 'One day'},
}
WEEKDAY_PT = ['segundas', 'terças', 'quartas', 'quintas', 'sextas']
WEEKDAY_EN = ['Mondays', 'Tuesdays', 'Wednesdays', 'Thursdays', 'Fridays']
SIDE_RES = [re.compile(r'^(.*?)\s*-\s*([AB])$'), re.compile(r'^(.*?)\s+([AB])$'), re.compile(r'^(.*?)\s+([AB])\s*(\(.*\))$')]


def present():
    return os.path.exists(os.path.join(BW, 'feed.json'))


def load():
    feed = json.load(open(os.path.join(BW, 'feed.json'), encoding='utf-8'))
    lines = [json.load(open(os.path.join(BW, 'lines', '%s.json' % rid), encoding='utf-8')) for rid in feed['lines']]
    return {
        'feed': feed, 'lines': lines,
        'stops': json.load(open(os.path.join(BW, 'stops.json'), encoding='utf-8')),
        'calendar': json.load(open(os.path.join(BW, 'calendar.json'), encoding='utf-8')),
    }


def overrides():
    path = os.path.join(SRC, 'busway_stops.json')
    return json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}


def split_side(name):
    """'Rosita - A' -> ('Rosita', 'A'); 'Eucalipto B' -> ('Eucalipto', 'B'); 'Escola A (Albergaria)' -> ('Escola (Albergaria)', 'A')."""
    n = name.strip()
    for k, rx in enumerate(SIDE_RES):
        m = rx.match(n)
        if m:
            base = m.group(1).strip() + (' ' + m.group(3) if k == 2 else '')
            if base:
                return base, m.group(2)
    return n, ''


def name_key(name):
    return norm_key(split_side(name)[0], expand=True, drop_stopwords=True)


def metres(a, b):
    r = math.pi / 180
    x = (b[1] - a[1]) * r * math.cos((a[0] + b[0]) * r / 2)
    y = (b[0] - a[0]) * r
    return R_EARTH * math.hypot(x, y)


def bearing(a, b):
    r = math.pi / 180
    x = (b[1] - a[1]) * math.cos((a[0] + b[0]) * r / 2)
    y = b[0] - a[0]
    return math.degrees(math.atan2(x, y)) % 360


def turn(a, b):
    return abs((a - b + 180) % 360 - 180)


def headings(seqs, pos):
    """For each stop: the directions buses arrive from ('in') and leave in ('out'), from the stop orders. -> {stop: {'in': [...], 'out': [...]}}"""
    out = {}
    for seq in seqs:
        pts = [(s, pos.get(s)) for s in seq]
        for k, (s, p) in enumerate(pts):
            if p is None:
                continue
            h = out.setdefault(s, {'in': [], 'out': []})
            j = k - 1
            while j >= 0 and (pts[j][1] is None or metres(pts[j][1], p) < 15):
                j -= 1
            if j >= 0:
                h['in'].append(bearing(pts[j][1], p))
            j = k + 1
            while j < len(pts) and (pts[j][1] is None or metres(pts[j][1], p) < 15):
                j += 1
            if j < len(pts):
                h['out'].append(bearing(p, pts[j][1]))
    return out


def same_way(ha, hb):
    """Do buses use the two stops in the same direction? -> (True | False | None when it cannot be told, smallest difference in degrees)"""
    best = None
    for kind in ('in', 'out'):
        for x in (ha or {}).get(kind, []):
            for y in (hb or {}).get(kind, []):
                d = turn(x, y)
                best = d if best is None else min(best, d)
    if best is None:
        return None, None
    return best <= TURN_OK, best


def match_stops(bw, av_pos, av_names, av_seqs):
    """Which BusWay stops are Aveirobus stops. -> ({bw id: aveirobus stop id}, log rows)"""
    ov = overrides()
    forced = {str(k): v for k, v in (ov.get('same') or {}).items()}
    never = {str(x['stop'] if isinstance(x, dict) else x) for x in (ov.get('different') or [])}
    bw_pos = {sid: (s['lat'], s['lon']) for sid, s in bw['stops'].items()}
    bw_seqs = [p['stops'] for line in bw['lines'] for p in line['patterns']]
    hb, ha = headings(bw_seqs, bw_pos), headings(av_seqs, av_pos)
    cands = []
    for bid, bp in bw_pos.items():
        if bid in forced or bid in never:
            continue
        for aid, ap in av_pos.items():
            if ap is None or abs(ap[0] - bp[0]) > 0.001 or abs(ap[1] - bp[1]) > 0.001:
                continue
            d = metres(bp, ap)
            if d > NAME_M:
                continue
            ok, diff = same_way(hb.get(bid), ha.get(aid))
            if d > SAME_M:
                # farther apart: only with the same name, the same side letter and the same direction of travel
                if not ok or name_key(bw['stops'][bid]['name']) != norm_key(names_split(av_names[aid])[0], True, True) \
                        or split_side(bw['stops'][bid]['name'])[1] != names_split(av_names[aid])[1]:
                    continue
            elif ok is False and d > SURE_M:
                continue
            cands.append((d, bid, aid, ok, diff))
    # the pairs that agree in direction first, nearest first; each stop is used once
    cands.sort(key=lambda c: (0 if c[3] else 1, c[0]))
    same, used, log = {}, set(), []
    for bid, aid in forced.items():
        if bid not in bw['stops'] or aid not in av_pos:
            raise SystemExit('data/source/busway_stops.json: "same" names BusWay stop %s or site stop %s, which does not exist' % (bid, aid))
        same[bid] = aid
        used.add(aid)
        log.append({'bw': bid, 'bw_name': bw['stops'][bid]['name'], 'stop': aid, 'name': av_names[aid],
                    'm': round(metres(bw_pos[bid], av_pos[aid]), 1) if av_pos[aid] else None, 'how': 'by hand'})
    for d, bid, aid, ok, diff in cands:
        if bid in same or aid in used:
            continue
        same[bid] = aid
        used.add(aid)
        log.append({'bw': bid, 'bw_name': bw['stops'][bid]['name'], 'stop': aid, 'name': av_names[aid], 'm': round(d, 1),
                    'how': 'same direction' if ok else ('very close' if ok is False else 'close, direction not known'),
                    'turn': None if diff is None else round(diff)})
    # near misses, for the report: BusWay stops left on their own although an Aveirobus stop is within 60 m
    near = []
    for bid, bp in bw_pos.items():
        if bid in same:
            continue
        best = None
        for aid, ap in av_pos.items():
            if ap is None or abs(ap[0] - bp[0]) > 0.001 or abs(ap[1] - bp[1]) > 0.001:
                continue
            d = metres(bp, ap)
            if d <= 60 and (best is None or d < best[0]):
                ok, diff = same_way(hb.get(bid), ha.get(aid))
                best = (d, aid, ok, diff)
        if best:
            why = 'set apart by hand' if bid in never else ('other direction of travel' if best[2] is False else
                                                          ('that stop is already matched' if best[1] in used else 'more than %d m away' % SAME_M))
            near.append({'bw': bid, 'bw_name': bw['stops'][bid]['name'], 'stop': best[1], 'name': av_names[best[1]], 'm': round(best[0], 1), 'why': why})
    log.sort(key=lambda r: (r['name'], r['bw']))
    near.sort(key=lambda r: (r['bw_name'], r['bw']))
    return same, log, near


def names_differ(bw_name, av_name):
    """Is BusWay's name for a shared stop worth showing next to the Aveirobus name?"""
    b_base, b_side = split_side(bw_name)
    a_base, a_side = split_side(av_name)
    if b_side != a_side:
        return True                 # the letters differ, or only one operator uses a letter here
    kb, ka = norm_key(b_base, True, True), norm_key(a_base, True, True)
    return kb != ka and difflib.SequenceMatcher(None, kb, ka).ratio() < 0.8


def group_stops(bw, same, av_group_of, av_groups):
    """Pairs for the BusWay stops that are not Aveirobus stops. av_groups: {gid: (name, (lat, lon))}.
    -> {bw id: (group id, group name, side)}"""
    ov = overrides()
    forced = {str(k): v for k, v in (ov.get('group') or {}).items()}
    pos = {sid: (s['lat'], s['lon']) for sid, s in bw['stops'].items()}
    out = {}
    own = [sid for sid in bw['stops'] if sid not in same]
    key_of = {sid: name_key(bw['stops'][sid]['name']) for sid in bw['stops']}
    av_by_key = {}
    for gid, (gname, gpos) in av_groups.items():
        av_by_key.setdefault(norm_key(gname, True, True), []).append((gid, gpos))
    # the BusWay stops that became Aveirobus stops pull their other side into the same pair
    pulled = {}
    for bid, aid in same.items():
        pulled.setdefault(key_of[bid], []).append((av_group_of[aid], pos[bid]))
    rest = []
    for sid in own:
        base, side = split_side(bw['stops'][sid]['name'])
        if sid in forced:
            if forced[sid] not in av_groups:
                raise SystemExit('data/source/busway_stops.json: "group" names %s, which is not a stop pair of the site' % forced[sid])
            out[sid] = (forced[sid], av_groups[forced[sid]][0], side)
            continue
        hit = None
        for gid, gpos in av_by_key.get(key_of[sid], []):
            if gpos and metres(pos[sid], gpos) <= JOIN_M and (hit is None or metres(pos[sid], gpos) < hit[0]):
                hit = (metres(pos[sid], gpos), gid)
        for gid, p in pulled.get(key_of[sid], []):
            if metres(pos[sid], p) <= JOIN_M and (hit is None or metres(pos[sid], p) < hit[0]):
                hit = (metres(pos[sid], p), gid)
        if hit:
            out[sid] = (hit[1], av_groups[hit[1]][0], side)
        else:
            rest.append(sid)
    # the others: same name and close together = one pair
    clusters = {}
    for sid in sorted(rest):
        placed = False
        for cl in clusters.setdefault(key_of[sid], []):
            if any(metres(pos[sid], pos[o]) <= GROUP_M for o in cl):
                cl.append(sid)
                placed = True
                break
        if not placed:
            clusters[key_of[sid]].append([sid])
    taken = set(av_groups)
    for key in sorted(clusters):
        for cl in clusters[key]:
            base = split_side(bw['stops'][cl[0]]['name'])[0]
            gid0 = 'bw-' + (slug(base) or 'stop')
            gid, k = gid0, 1
            while gid in taken:
                k += 1
                gid = '%s-%d' % (gid0, k)
            taken.add(gid)
            sides = [split_side(bw['stops'][s]['name'])[1] for s in cl]
            for s, side in zip(cl, sides):
                # a side letter is kept only when it tells the stops of the pair apart
                out[s] = (gid, base, side if sides.count(side) == 1 else '')
    return out


def locality(stop):
    """What BusWay's data says about where a stop is: a street, or the municipality when it gives no street."""
    name, desc = stop['name'], stop.get('desc', '')
    if not desc or desc == name:
        return ''
    if desc.endswith(name):
        return desc[:-len(name)].strip()
    return desc


# ---------------------------------------------------------------- stop order
def lcs_pairs(a, b):
    """Longest common subsequence of two stop lists -> [(index in a, index in b)]."""
    n, m = len(a), len(b)
    table = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        row, nxt = table[i], table[i + 1]
        for j in range(m - 1, -1, -1):
            row[j] = nxt[j + 1] + 1 if a[i] == b[j] else max(nxt[j], row[j + 1])
    out, i, j = [], 0, 0
    while i < n and j < m:
        if a[i] == b[j]:
            out.append((i, j))
            i += 1
            j += 1
        elif table[i + 1][j] >= table[i][j + 1]:
            i += 1
        else:
            j += 1
    return out


def merge_orders(seqs):
    """One stop order that contains every order in seqs (most used first). A stop can appear in it more than once."""
    base = list(seqs[0])
    for seq in seqs[1:]:
        pairs = lcs_pairs(base, seq)
        merged, bi, si = [], 0, 0
        for pb, ps in pairs + [(len(base), len(seq))]:
            merged.extend(base[bi:pb])
            merged.extend(seq[si:ps])
            if pb < len(base):
                merged.append(base[pb])
            bi, si = pb + 1, ps + 1
        base = merged
    return base


def place_in(order, seq):
    """Positions of a trip's stops in the line's stop order (increasing)."""
    out, pos = [], 0
    for s in seq:
        i = order.index(s, pos)
        out.append(i)
        pos = i + 1
    return out


# ---------------------------------------------------------------- services
def season_of(service_id, svc):
    if re.match(r'^F\d{8}$', service_id) and svc['start'] == svc['end']:
        return 'F'
    code = service_id.split('_')[0]
    if code not in SEASONS or code == 'F':
        raise SystemExit('BusWay service %r: its season code %r is not in the legend of the timetable booklet (lib_busway.SEASONS)' % (service_id, code))
    return code


def note_id(season, days):
    """'' for a plain all-year service; 'bwPE' for a season; 'bwA.2' = all year, Tuesdays only (1 = Monday)."""
    only = '' if days is None else '.' + ''.join(str(d + 1) for d in days)
    return '' if season == 'A' and not only else 'bw' + season + only


def note_entry(nid):
    """The footnote text for a note id made by note_id() (Portuguese and English; the site composes the other languages)."""
    m = re.match(r'^bw([A-Z]+)(?:\.(\d+))?$', nid)
    if not m:
        return None
    season, digits = m.group(1), m.group(2)
    s = SEASONS.get(season)
    days = [int(c) - 1 for c in digits] if digits else None
    pt, en, spt, sen = (s['pt'], s['en'], s['short_pt'], s['short_en']) if s else ('', '', '', '')
    if days is not None:
        dpt = 'Só às ' + ' e '.join(WEEKDAY_PT[d] for d in days)
        den = ' and '.join(WEEKDAY_EN[d] for d in days) + ' only'
        pt, en = (pt + ', ' + dpt[0].lower() + dpt[1:] if pt else dpt), (en + ', ' + den if en else den)
        ab_pt = '/'.join(('2.ª', '3.ª', '4.ª', '5.ª', '6.ª')[d] for d in days)
        ab_en = '/'.join(('Mon', 'Tue', 'Wed', 'Thu', 'Fri')[d] for d in days)
        spt, sen = (spt + ' ' + ab_pt).strip(), (sen + ' ' + ab_en).strip()
    out = {'pt': pt, 'en': en, 'short_pt': spt, 'short_en': sen, 'bw': season}
    if days is not None:
        out['days'] = days
    return out


def school_periods():
    """School terms BusWay announced that its data has no dates for yet (calendar.json, "busway_school_periods")."""
    with open(os.path.join(SRC, 'calendar.json'), encoding='utf-8') as f:
        return json.load(f).get('busway_school_periods', [])


def with_school_periods(calendar):
    """The calendar with the school-period services (PE) carried on into the announced terms.
    'gap': the days between the data's last date and the first day of the term, on which these services do not run."""
    out = {}
    for sid, svc in calendar.items():
        svc = dict(svc, gap=[])
        if season_of(sid, svc) == 'PE':
            for p in sorted(school_periods(), key=lambda p: p['start']):
                start, end = p['start'].replace('-', ''), p['end'].replace('-', '')
                if start <= svc['end']:
                    raise SystemExit('BusWay\'s data now has dates for the school term from %s (%s): delete that entry of busway_school_periods in data/source/calendar.json' % (p['start'], sid))
                d = dt.datetime.strptime(svc['end'], '%Y%m%d') + dt.timedelta(days=1)
                while d.strftime('%Y%m%d') < start:
                    svc['gap'].append(d.strftime('%Y%m%d'))
                    d += dt.timedelta(days=1)
                svc['end'] = end
            svc['removed'] = sorted(set(svc['removed']) | set(svc['gap']))
        out[sid] = svc
    return out


def site_services(bw, window, holidays):
    """BusWay's services as day-type services of the site.

    window: (first date, last date) of the site's timetable data. holidays: {date: name} of national public holidays.
    -> (services {id: {...}}, by_source {source id: [(class, site id)]}, info)
    """
    services, by_source = {}, {}
    calendar = with_school_periods(bw['calendar'])
    ymd = lambda d: d.strftime('%Y%m%d')
    covered = set()                 # dates for which the data has a one-day timetable of its own
    for sid, svc in bw['calendar'].items():
        if season_of(sid, svc) == 'F':
            covered.add(svc['start'])
    w0, w1 = ymd(window[0]), ymd(window[1])
    rule_days = sorted(d for d in (ymd(x) for x in holidays) if w0 <= d <= w1 and d not in covered
                       and dt.datetime.strptime(d, '%Y%m%d').weekday() != 6)
    dropped = []
    for sid in sorted(calendar):
        svc = calendar[sid]
        season = season_of(sid, svc)
        if season == 'F' and svc['end'] < w0:
            dropped.append(sid)               # a one-day timetable for a day before the site's data starts
            continue
        if svc.get('added'):
            raise SystemExit('BusWay service %r has added dates; lib_busway does not handle that yet' % sid)
        for cls, wdays in CLASSES:
            on = [d for d in wdays if svc['days'][d]]
            if not on:
                continue
            if season == 'F':
                gid, days = 'BW_SUN', None
            else:
                gid, days = 'BW_' + cls, (None if len(on) == len(wdays) else on)
            new = 'BW.%s.%s' % (sid, cls)
            flags = [1 if (d in on) else 0 for d in range(7)]
            removed = sorted(x for x in svc['removed'] if dt.datetime.strptime(x, '%Y%m%d').weekday() in on)
            added = []
            if season != 'F':
                for d in rule_days:
                    if not (svc['start'] <= d <= svc['end']) or d in svc['gap']:
                        continue
                    wd = dt.datetime.strptime(d, '%Y%m%d').weekday()
                    if cls == 'SUN':
                        added.append(d)                       # the Sunday and public-holiday timetable runs
                    elif wd in on and d not in removed:
                        removed.append(d)                     # weekday and Saturday services do not
                removed.sort()
            services[new] = {'flags': flags, 'start': svc['start'], 'end': svc['end'], 'removed': removed, 'added': added,
                             'group': gid, 'note': note_id(season, days), 'season': season, 'source': sid, 'gap': svc['gap']}
            by_source.setdefault(sid, []).append((cls, new))
    school = [v['end'] for s, v in calendar.items() if season_of(s, v) in ('PE', 'FE')]
    data_school = [v['end'] for s, v in bw['calendar'].items() if season_of(s, v) in ('PE', 'FE')]
    info = {'holiday_rule_days': rule_days, 'covered_days': sorted(covered), 'dropped_services': dropped, 'school_to': max(school) if school else '',
            'school_in_data': max(data_school) if data_school else '', 'school_periods': school_periods()}
    return services, by_source, info


# ---------------------------------------------------------------- days changed by a notice
def special_days():
    """The notices from BusWay (calendar.json, "busway_special_days")."""
    with open(os.path.join(SRC, 'calendar.json'), encoding='utf-8') as f:
        return json.load(f).get('busway_special_days', [])


def service_runs(s, d):
    """Does a site service (site_services()) run on date d (YYYYMMDD)?"""
    if d in s['added']:
        return True
    if d in s['removed']:
        return False
    return s['start'] <= d <= s['end'] and bool(s['flags'][dt.datetime.strptime(d, '%Y%m%d').weekday()])


def apply_special_days(trip_rows, start_of, services):
    """Make the services run exactly what BusWay's notices say. Trips of one service that then run on different days
    are moved to a service of their own (BW.A_DF.SUN becomes BW.A_DF.SUN_S1, and so on). Trip ids do not change.
    trip_rows: rows of trips.txt (changed in place); start_of: {trip id: minute of the first stop}. -> log for the report"""
    clock = lambda x: int(x[:2]) * 60 + int(x[3:])
    log, change = [], {}                                      # change: trip id -> {date: runs?}
    for notice in special_days():
        for rule in notice['rules']:
            for ds in rule['dates']:
                d = ds.replace('-', '')
                pool, before = [], 0
                for r in trip_rows:
                    s = services[r[1]]
                    line, cls = r[0][2:], r[1].split('.')[2]
                    before += service_runs(s, d)
                    if s['season'] != 'F' and s['start'] <= d <= s['end'] and d not in s['gap'] and cls == rule.get('except', {}).get(line, rule['timetable']):
                        pool.append(r)
                run = {r[2] for r in pool}
                key = lambda r: (r[0][2:], int(r[4]))
                if 'only' in rule:
                    run = set()
                    for o in rule['only']:
                        for tm in o['times']:
                            hit = [r[2] for r in pool if key(r) == (o['line'], o['direction']) and start_of[r[2]] == clock(tm)]
                            if len(hit) != 1:
                                raise SystemExit('%s, %s: line %s direction %s has %d trips starting at %s (the notice names one)' % (notice['id'], ds, o['line'], o['direction'], len(hit), tm))
                            run |= set(hit)
                else:
                    limit = {}
                    for o in rule['last_departures']:
                        k = (o['line'], o['direction'])
                        if not any(key(r) == k and start_of[r[2]] == clock(o['time']) for r in pool):
                            raise SystemExit('%s, %s: line %s direction %s has no trip starting at %s' % (notice['id'], ds, o['line'], o['direction'], o['time']))
                        limit[k] = clock(o['time'])
                    run = {r[2] for r in pool if start_of[r[2]] <= limit.get(key(r), clock(rule['others_until']))}
                for r in trip_rows:
                    if service_runs(services[r[1]], d) != (r[2] in run):
                        change.setdefault(r[2], {})[d] = r[2] in run
                kept = {}
                for r in trip_rows:
                    if r[2] in run:
                        kept[r[0][2:]] = kept.get(r[0][2:], 0) + 1
                log.append({'notice': notice['id'], 'source': notice['source'], 'date': ds, 'before': before, 'run': len(run), 'kept': kept,
                            'remarks': notice.get('remarks', [])})
    by_service = {}
    for r in trip_rows:
        by_service.setdefault(r[1], {}).setdefault(tuple(sorted(change.get(r[2], {}).items())), []).append(r)
    for sid, sets in by_service.items():
        base = services[sid]
        n = 0
        for sig in sorted(sets):
            if not sig:
                continue
            new = sid
            if len(sets) > 1:
                n += 1
                new = '%s_S%d' % (sid, n)
                for r in sets[sig]:
                    r[1] = new
            s = dict(base, added=list(base['added']), removed=list(base['removed']))
            for d, runs in sig:
                s['added'] = [x for x in s['added'] if x != d]
                s['removed'] = [x for x in s['removed'] if x != d]
                if service_runs(s, d) != runs:
                    s['added' if runs else 'removed'].append(d)
            s['added'].sort()
            s['removed'].sort()
            services[new] = s
    return log


# ---------------------------------------------------------------- everything together
def build(av_stops, av_trips, av_group_of, av_groups, window, holidays):
    """-> the rows to add to each GTFS table, and what was decided (for the report and the validator).

    av_stops: {site stop id: {'name', 'pos': (lat, lon) | None}};  av_trips: [[stop id, ...]] stop orders of Aveirobus trips.
    """
    bw = load()
    av_pos = {sid: s['pos'] for sid, s in av_stops.items()}
    av_names = {sid: s['name'] for sid, s in av_stops.items()}
    same, log, near = match_stops(bw, av_pos, av_names, av_trips)
    grouped = group_stops(bw, same, av_group_of, av_groups)
    site_id = {bid: same.get(bid) or 'bw' + bid for bid in bw['stops']}
    services, by_source, cal_info = site_services(bw, window, holidays)

    stop_rows, shared = [], {}
    for bid in sorted(bw['stops']):
        s = bw['stops'][bid]
        if bid in same:
            shared[same[bid]] = {'code': bid, 'name': s['name'] if names_differ(s['name'], av_names[same[bid]]) else ''}
            continue
        gid, gname, side = grouped[bid]
        stop_rows.append({'stop_id': site_id[bid], 'stop_code': bid, 'stop_name': s['name'], 'lat': s['lat'], 'lon': s['lon'], 'side': side,
                          'group': gid, 'group_name': gname, 'locality': locality(s)})

    routes, trip_rows, st_rows, shape_rows, used_services, orders = [], [], [], [], set(), {}
    for n, line in enumerate(bw['lines']):
        rid = 'bw' + line['id']
        routes.append([rid, AGENCY, line['short'], line['name'], 3, COLOR, TEXT_COLOR, 100 + n, AGENCY_URL])
        count = {}
        for t in line['trips']:
            count[t['p']] = count.get(t['p'], 0) + 1
        seq_ids = [[site_id[s] for s in p['stops']] for p in line['patterns']]
        place, order_of = {}, {}
        for did in (0, 1):
            ps = [k for k, p in enumerate(line['patterns']) if p['dir'] == did and count.get(k)]
            if not ps:
                continue
            ps.sort(key=lambda k: (-count[k], -len(seq_ids[k]), k))
            order = merge_orders([seq_ids[k] for k in ps])
            order_of[did] = order
            for k in ps:
                place[k] = place_in(order, seq_ids[k])
        orders[rid] = order_of
        # the route line of each stop order, with a point exactly where each stop is, so that it can be cut stop to stop
        for k, p in enumerate(line['patterns']):
            if k not in place:
                continue
            pts = p['shape']
            cum = [0.0]
            for a, b in zip(pts, pts[1:]):
                cum.append(cum[-1] + metres(a, b))
            marks = sorted({min(round(cum[-1], 1), a) for a in p['at']})
            rows, mi = [], 0
            for i, (pt, d) in enumerate(zip(pts, cum)):
                while mi < len(marks) and marks[mi] < d - 0.05:
                    a, b = pts[i - 1], pt
                    f = (marks[mi] - cum[i - 1]) / ((d - cum[i - 1]) or 1.0)
                    rows.append((round(a[0] + f * (b[0] - a[0]), 6), round(a[1] + f * (b[1] - a[1]), 6), marks[mi]))
                    mi += 1
                if mi < len(marks) and abs(marks[mi] - d) <= 0.05:
                    mi += 1
                rows.append((pt[0], pt[1], round(d, 1)))
            p['_dist'] = [min(round(cum[-1], 1), a) for a in p['at']]
            for i, (la, lo, d) in enumerate(rows):
                shape_rows.append(['%s-%d' % (rid, k), la, lo, i + 1, d])
        nth = {}
        for t in line['trips']:
            p = line['patterns'][t['p']]
            did = p['dir']
            last = bw['stops'][p['stops'][-1]]['name']
            for cls, new in by_source.get(t['s'], []):
                nth[(did, cls)] = nth.get((did, cls), 0) + 1
                tid = '%s-%d-%s-%03d' % (rid, did, cls, nth[(did, cls)])
                used_services.add(new)
                trip_rows.append([rid, new, tid, split_side(last)[0], did, '', '%s-%d' % (rid, t['p']), '', '', ''])
                for i, (bid, tm) in enumerate(zip(p['stops'], t['t'])):
                    hhmm = '%02d:%02d:00' % (tm // 60, tm % 60)
                    st_rows.append([tid, hhmm, hhmm, site_id[bid], place[t['p']][i] + 1, 1, p['_dist'][i], 'busway', ''])

    start_of = {}
    for r in st_rows:
        start_of.setdefault(r[0], int(r[1][:2]) * 60 + int(r[1][3:5]))
    cal_info['special'] = apply_special_days(trip_rows, start_of, services)
    used_services = {r[1] for r in trip_rows}

    cal_rows, cal_dates, cal_attr = [], [], []
    for new in sorted(used_services):
        s = services[new]
        cal_rows.append([new] + s['flags'] + [s['start'], s['end']])
        for d in s['added']:
            cal_dates.append([new, d, 1])
        for d in s['removed']:
            cal_dates.append([new, d, 2])
        cal_attr.append([new, s['group'], s['note']])
    return {
        'bw': bw, 'same': same, 'shared': shared, 'site_id': site_id, 'grouped': grouped, 'orders': orders,
        'routes': routes, 'stops': stop_rows, 'trips': trip_rows, 'stop_times': st_rows, 'shapes': shape_rows,
        'calendar': cal_rows, 'calendar_dates': cal_dates, 'calendar_attributes': cal_attr,
        'services': {k: services[k] for k in sorted(used_services)},
        'log': {'_about': 'Written by scripts/build_gtfs.py (lib_busway.py). Do not edit: change data/source/busway_stops.json instead.',
                'feed': bw['feed'], 'same': log, 'near': near, 'calendar': cal_info,
                'own_stops': len(stop_rows), 'shared_stops': len(same)},
    }
