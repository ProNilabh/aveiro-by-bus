#!/usr/bin/env python3
"""Write data/REPORT.md: what was corrected, what is uncertain, what is approximate, what did not match.

Reads the transcriptions in data/source/, the placement log and the GTFS files. Standard library only.
Usage: python3 scripts/make_report.py
"""
import csv
import datetime as dt
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib_names import load_official, split_side
from lib_calendar import Calendar, GROUPS, NOTES
from lib_feed import Overlay
from lib_geo import stops_off_route
import build_gtfs as B

ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', 'source')
GTFS = os.path.join(ROOT, 'data', 'gtfs')


def read(name):
    with open(os.path.join(GTFS, name), newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def main():
    sources = B.load_sources()
    official = set(load_official(os.path.join(SRC, 'official_stop_names.txt')))
    stops = read('stops.txt')
    trips = read('trips.txt')
    stop_times = read('stop_times.txt')
    log_path = os.path.join(SRC, 'placement_log.json')
    plog = json.load(open(log_path, encoding='utf-8')) if os.path.exists(log_path) else {}
    cal = Calendar()
    out = []
    w = out.append

    w('# Data report')
    w('')
    w('Generated %s by `scripts/make_report.py`. It lists every correction made while reading the official timetables, '
      'every cell that could not be read with certainty, every stop placed by an approximation rule, and everything that did not match.' % dt.date.today().isoformat())
    w('')
    overlay = Overlay()
    ver = B.app_version()
    if ver.get('version'):
        w('Release %s (%s).' % (ver['version'], ver.get('date', '')))
        w('')
    if overlay.present:
        w('Which source decides what: the Aveirobus timetable PDFs for lines, times, day types and validity dates, always; '
          '`official_stop_names.txt` for spellings; the operator\'s GTFS export shared by the Câmara Municipal de Aveiro (section 6) for '
          'which stop of a pair a line calls at, stop positions, route lines and times at stops with no printed time; '
          'OpenStreetMap for the map, the campus, and the few stops and routes the export does not have.')
    else:
        w('Source of truth: the Aveirobus timetable PDFs for lines, stop order, times, day types and validity dates; '
          '`official_stop_names.txt` for spellings; OpenStreetMap only for positions and road shapes.')
    w('')

    # ------------------------------------------------------------------ summary
    w('## Lines on the site')
    w('')
    w('| Line | PDF | Read from | Valid from (as printed) | Directions | Stops | Tables | Columns | Trips in GTFS | Uncertain cells |')
    w('|---|---|---|---|---|---|---|---|---|---|')
    trips_by_route = defaultdict(int)
    for t in trips:
        trips_by_route[t['route_id']] += 1
    unc_by_route = defaultdict(int)
    trip_route = {t['trip_id']: t['route_id'] for t in trips}
    for st in stop_times:
        if st.get('uncertain'):
            unc_by_route[trip_route[st['trip_id']]] += 1
    for entry, src in sources:
        pdf = src['pdf']
        ntab = sum(len(d['tables']) for d in src['directions'])
        ncol = sum(t['columns'] for d in src['directions'] for t in d['tables'])
        nstops = len({s['name'] for d in src['directions'] for s in d['stops']})
        w('| %s | %s | %s | %s | %d | %d | %d | %d | %d | %d |' % (
            entry['short_name'], pdf['file'], 'text layer' if pdf.get('format') == 'text' else 'image (OCR + visual check)',
            pdf.get('valid_from', ''), len(src['directions']), nstops, ntab, ncol, trips_by_route[entry['id']], unc_by_route[entry['id']]))
    w('')
    for entry, src in sources:
        w('- **%s**: "%s"' % (entry['short_name'], src['pdf'].get('validity_text', '')))
    w('')

    # ------------------------------------------------------------------ 1 corrections
    w('## 1. Reading corrections')
    w('')
    any_corr = False
    for entry, src in sources:
        corr = src.get('ocr_corrections', [])
        res = src.get('name_resolutions', [])
        if not corr and not res:
            continue
        any_corr = True
        w('### Line %s (%s)' % (entry['short_name'], src['pdf']['file']))
        w('')
        if corr and 'ocr' in corr[0]:
            w('Text-recognition (OCR) corrections, each checked against the page image:')
            w('')
            w('| Where | OCR read | Corrected to | Why |')
            w('|---|---|---|---|')
            for c in corr:
                w('| %s | `%s` | `%s` | %s |' % (c.get('where', ''), c.get('ocr', ''), c.get('fixed', ''), c.get('why', '')))
            w('')
        elif corr:
            w('Stop names: what was read from the image, and the official name used on the site. Every one was compared with the image. '
              '"OCR misread" means the image shows the official spelling and only the text recognition got it wrong; '
              '"printed differently" means the timetable itself abbreviates or spells the name differently from `official_stop_names.txt`.')
            w('')
            w('| Where | Read from the image | Official name used | Kind |')
            w('|---|---|---|---|')
            for c in corr:
                w('| %s | `%s` | `%s` | %s |' % (c.get('where', ''), c['printed'], c['official'], c.get('kind', c.get('how', ''))))
            w('')
        seen = set()
        rows = []
        for r in res:
            key = (r['printed'], r['official'])
            if key in seen or r['printed'] == r['official']:
                continue
            seen.add(key)
            rows.append(r)
        if rows:
            w('Names printed differently from the official list (the official spelling is used on the site):')
            w('')
            w('| Printed in the PDF | Official name used | Note |')
            w('|---|---|---|')
            how = {'normalised': 'abbreviation or punctuation', 'base+side': 'official list has no A/B for this stop; side kept from the PDF', 'manual': 'matched by hand'}
            for r in rows:
                w('| %s | %s | %s |' % (r['printed'], r['official'], r.get('note') or how.get(r['how'], r['how'])))
            w('')
    if not any_corr:
        w('None.')
        w('')

    # ------------------------------------------------------------------ 2 uncertain
    w('## 2. Uncertain cells')
    w('')
    unc = []
    for entry, src in sources:
        for d in src['directions']:
            for table in d['tables']:
                for name, cells in table['rows']:
                    for c, cell in enumerate(cells.split(), 1):
                        if cell.endswith('?'):
                            unc.append((entry['short_name'], d['headsign'], table['day_type'], name, c, cell))
        for u in src.get('uncertain', []):
            unc.append((entry['short_name'], '', '', u.get('where', ''), '', u.get('what', '')))
    if unc:
        w('Shown on the site with a "?" after the time.')
        w('')
        w('| Line | Direction | Day type | Stop | Column | Value |')
        w('|---|---|---|---|---|---|')
        for u in unc:
            w('| %s | %s | %s | %s | %s | %s |' % u)
    else:
        w('None. Every time cell was read with certainty.')
    w('')

    # ------------------------------------------------------------------ 3 approximations
    w('## 3. Stop positions that are not certain')
    w('')
    approx = [s for s in stops if s.get('position_source', '').startswith('approx')]
    order = [s for s in stops if s.get('position_source') == 'osm:order']
    missing = [s for s in stops if s.get('position_source') == 'missing']
    n_osm = sum(1 for s in stops if s.get('position_source') == 'osm')
    n_man = sum(1 for s in stops if s.get('position_source') == 'manual')
    n_feed = sum(1 for s in stops if s.get('position_source') == 'feed')
    alias = [s for s in stops if s.get('position_source') == 'feed:alias']
    w('%d stops in total: %d with the official position from the operator\'s GTFS export (section 6), %d more from that export under an older stop name (3.0), '
      '%d found in OpenStreetMap by name, %d taken from an OpenStreetMap stop point by order (3.1), %d set by hand, '
      '%d placed by an approximation rule (3.2), %d without a position.' % (len(stops), n_feed, len(alias), n_osm, len(order), n_man, len(approx), len(missing)))
    w('')
    w('Everything in 3.0, 3.1 and 3.2 is drawn on the map with a dashed outline, marked on the stop page, and listed in `tools/place-stops.html`, '
      'where each one can be confirmed or moved by tapping the map.')
    w('')
    if alias:
        w('### 3.0 From the export, under an older stop name')
        w('')
        w('| Stop | Official code | In the export | Why it is taken to be this stop |')
        w('|---|---|---|---|')
        for s in alias:
            w('| %s | %s | %s | The timetable edition in force prints this stop with an A/B letter; the export (older) has one stop with this street name, '
              'and it lies on the line\'s path on this side. To be confirmed on the ground. |' % (s['stop_name'], s.get('stop_code', ''), s.get('position_note', '')))
        w('')
    lines_of = defaultdict(set)
    for entry, src in sources:
        for d in src['directions']:
            for s in d['stops']:
                lines_of[s['name']].add(entry['short_name'])
    w('### 3.1 Taken from an OpenStreetMap stop point by order, not by name')
    w('')
    if order:
        w('OpenStreetMap has a stop point on the route, on the correct side of the road and in the right place between its neighbours, '
          'but with no name or a different name. The point is real; which timetable stop it is was worked out from the stop order, '
          'the printed times, the street names and the stop across the road. Please check these first.')
        w('')
        w('| Stop | Lines | How it was identified |')
        w('|---|---|---|')
        for s in order:
            w('| %s | %s | %s |' % (s['stop_name'], ', '.join(sorted(lines_of[s['stop_name']])), s.get('position_note', '')))
        w('')
    else:
        w('None.')
        w('')
    w('### 3.2 Placed by an approximation rule')
    w('')
    w('Rules: **opposite** = across the road from the other side of the same stop. '
      '**street** = the stop is named after a street, so it is placed where the route runs along that street. '
      '**timing** = placed along the route between its neighbours in proportion to the printed times. '
      '**interpolated** = evenly spaced between its neighbours (no printed times to go by). '
      'All are 7 m to the right of the road centre line in the direction of travel.')
    w('')
    if approx:
        w('| Stop | Rule | Detail | Lines |')
        w('|---|---|---|---|')
        for s in approx:
            w('| %s | %s | %s | %s |' % (s['stop_name'], s['position_source'].split(':', 1)[1], s.get('position_note', ''), ', '.join(sorted(lines_of[s['stop_name']]))))
        w('')
    else:
        w('None.')
        w('')
    if missing:
        w('No position at all (not shown on the map, not usable in the trip planner until placed):')
        w('')
        for s in missing:
            w('- %s' % s['stop_name'])
        w('')
    # The placement log describes the OpenStreetMap matching. It only says something about the site for the stops
    # whose position still comes from that matching, so everything taken from it is limited to those stops.
    from_osm = {s['stop_name'] for s in stops if not s.get('position_source', '').startswith('feed') and s.get('position_source') != 'manual'}
    similar = [x for x in plog.get('similar', []) if x['stop'] in from_osm]
    if similar:
        w('### 3.3 OpenStreetMap stop points with a similar name nearby')
        w('')
        w('Hints for checking the stops that are not on an official position. These points were not used, because the official stop list has the two names as separate stops '
          'or because the point is not on the line\'s route.')
        w('')
        w('| Stop | OpenStreetMap point | Its name | Distance |')
        w('|---|---|---|---|')
        for x in similar:
            w('| %s | %s | %s | %d m |' % (x['stop'], x['osm_id'], x['osm_name'], x['distance_m']))
        w('')

    # ------------------------------------------------------------------ 4 mismatches
    w('## 4. Things that did not match')
    w('')
    w('### 4.1 Stop names against the official list')
    w('')
    rows = []
    for s in stops:
        if s['stop_name'] not in official:
            base, side = split_side(s['stop_name'])
            rows.append('- **%s**: the official list has "%s" with no A/B. The timetable prints both sides, so the site keeps the letter.' % (s['stop_name'], base))
    w('\n'.join(rows) if rows else 'Every stop name is in the official list exactly.')
    w('')
    w('### 4.2 A/B letters: OpenStreetMap against the timetable')
    w('')
    diff = [x for x in plog.get('osm_ref_differs', []) if x['stop'] in from_osm]
    w('The A/B letter on the site comes from the timetable and, where the operator\'s GTFS export names the stop, from the export (6.2); never from OpenStreetMap. '
      'This list covers the %d stops whose position still comes from OpenStreetMap.' % sum(1 for s in stops if s.get('position_source', '').startswith('osm')))
    w('')
    if diff:
        w('For these the OpenStreetMap `ref` tag carries the other letter:')
        w('')
        w('| Stop on the site | OpenStreetMap point | OSM ref |')
        w('|---|---|---|')
        for x in diff:
            w('| %s | %s | %s |' % (x['stop'], x['osm_id'], x['osm_ref']))
    else:
        w('No differences.')
    w('')
    w('### 4.3 Stops with no printed time (shown with ≈)')
    w('')
    for entry, src in sources:
        for d in src['directions']:
            timed = set()
            for table in d['tables']:
                timed |= {r[0] for r in table['rows']}
            est = [s['name'] for s in d['stops'] if s['name'] not in timed]
            if est:
                w('- Line %s to %s: %s' % (entry['short_name'], d['headsign'], ', '.join(est)))
    w('')
    src_count = defaultdict(int)
    for st in stop_times:
        src_count[st.get('time_source', '')] += 1
    w('In `stop_times.txt` they have `timepoint=0`, and `time_source` says where the minute comes from: `pdf` printed (%d), '
      '`feed` the operator\'s GTFS export (%d), `est` estimated (%d). An export time is used only on a trip that exists in the export, '
      'between two printed times that the export has at the same minute, and only when the export\'s times fit between them in order. '
      'Estimates are interpolated between the nearest known times, in proportion to distance along the route, and rounded down to the minute.'
      % (src_count['pdf'], src_count['feed'], src_count['est']))
    w('')
    w('### 4.4 Placement notes')
    w('')
    w('About the stops that are still placed from OpenStreetMap or by an approximation rule, and about the routes traced on OpenStreetMap.')
    w('')
    notes = []
    for x in plog.get('conflicts', []):
        if x['stop'] not in from_osm:
            continue
        notes.append('- %s: more than one OpenStreetMap point fits; used %s (others: %s)' % (x['stop'], x['chosen'], ', '.join(x['alternatives'])))
    for x in plog.get('no_path', []):
        notes.append('- Line %s direction %s: no road path found in pass %s (straight lines used)' % (x['line'], x['dir'], x['pass']))
    osm_paths = json.load(open(os.path.join(SRC, 'shapes.json'), encoding='utf-8')) if os.path.exists(os.path.join(SRC, 'shapes.json')) else {}
    for key, shp in sorted(osm_paths.items()):
        left = [x for x in shp.get('left_side_stops', []) if x in from_osm]
        if left:
            notes.append('- Line %s: these stops sit on the left of the traced path (check their side): %s' % (key, ', '.join(left)))
        unplaced = [x for x in shp.get('unplaced', []) if x in {s['stop_name'] for s in missing}]
        if unplaced:
            notes.append('- Line %s: not placed: %s' % (key, ', '.join(unplaced)))
    short_name = {entry['id']: entry['short_name'] for entry, _ in sources}
    spurs = {}
    for key, shp in sorted(osm_paths.items()):
        for name, metres in shp.get('spurs', []):
            spurs.setdefault((key.split(':')[0], name), metres)
    for (lid, name), metres in sorted(spurs.items()):
        notes.append('- Line %s: %s is not on the street network the route was traced on (%d m from the nearest street). '
                     'The route is joined to the stop by a straight line.' % (short_name.get(lid, lid), name, metres))
    for rid, did, name, metres in stops_off_route(stops, trips, stop_times, read('shapes.txt')):
        notes.append('- Line %s direction %s: the drawn route does not reach %s; its point for that stop is %d m from the stop. See the notes on that line in 4.5.' % (
            short_name.get(rid, rid), did, name, metres))
    w('\n'.join(notes) if notes else 'None.')
    w('')
    bridged = plog.get('bridged', [])
    if bridged:
        w('The street data used for drawing has gaps. Between these stops no road link was found, so the line is drawn straight '
          'and distances (used only to estimate times at stops without a printed time) are a little short there:')
        w('')
        seen = set()
        for x in bridged:
            key = (x['line'], x['from'], x['to'])
            if key in seen:
                continue
            seen.add(key)
            w('- Line %s: %s → %s' % (x['line'], x['from'], x['to']))
        w('')
    w('### 4.5 Notes on individual lines')
    w('')
    for entry, src in sources:
        ns = src.get('report_notes', [])
        if not ns:
            continue
        w('**Line %s**' % entry['short_name'])
        w('')
        for n in ns:
            w('- %s' % n)
        w('')
    places_path = os.path.join(SRC, 'places.json')
    if os.path.exists(places_path):
        pl = json.load(open(places_path, encoding='utf-8'))['places']
        camp = [x for x in pl if x.get('kind') == 'campus']
        w('### 4.6 Campus buildings and places')
        w('')
        w('%d entries from the legend of the UA campus map, plus %d other places. %d are positioned on an OpenStreetMap building, '
          '%d have an approximate position taken from the campus drawing (fitted to the matched buildings: median error 10 m, largest 28 m), '
          '%d without a position, and %d outside Aveiro.' % (
              len(camp), len(pl) - len(camp), sum(1 for x in camp if str(x.get('source', '')).startswith('osm')),
              sum(1 for x in camp if x.get('ap') == 'approx'), sum(1 for x in camp if x.get('ap') == 'missing'), sum(1 for x in camp if x.get('ap') == 'away')))
        w('')
        w('| Map code | Name | Position | How |')
        w('|---|---|---|---|')
        for x in camp:
            state = {'approx': 'approximate', 'missing': 'none', 'away': 'outside Aveiro'}.get(x.get('ap'), 'OpenStreetMap')
            if state != 'OpenStreetMap' or 'identified by where' in x.get('match', ''):
                w('| %s | %s | %s | %s |' % (x.get('ref', ''), x['name_pt'], state, x.get('match') or x.get('note_en', '')))
        w('')
        w('All other campus entries match an OpenStreetMap building by its number, letter or name.')
        w('')

    zones_section(w)

    # ------------------------------------------------------------------ 5 calendar
    w('## 5. Day types and the calendar')
    w('')
    w('Feed window: %s to %s. Outside it the site says it has no data.' % (cal.start, cal.end))
    w('')
    used = sorted({t['service_id'] for t in trips})
    attr = {r['service_id']: r for r in read('calendar_attributes.txt')}
    w('| Service | Printed day type | Footnote | Days it runs in the window |')
    w('|---|---|---|---|')
    sp_path = os.path.join(SRC, 'special_days_log.json')
    special = json.load(open(sp_path, encoding='utf-8')) if os.path.exists(sp_path) else {'services': {}, 'days': []}
    for sid in used:
        g, n = attr[sid]['service_group'], attr[sid]['service_note']
        taken = [x for x in special['services'].get(sid, ['', '', []])[2] if dt.date.fromisoformat(x) in cal.dates(g, n)]
        w('| %s | %s | %s | %d |' % (sid, GROUPS[g]['pt'], (NOTES[n]['pt'] if n else '') + (' (trips that do not run on the special days of 5.1)' if sid in special['services'] else ''),
                                     len(cal.dates(g, n)) - len(taken)))
    w('')
    w('Assumptions (all can be changed in `data/source/calendar.json`):')
    w('')
    w('- Public holidays are Portugal\'s 13 mandatory national holidays plus Aveiro\'s municipal holiday, 12 May (Santa Joana). '
      'Carnival Tuesday is optional and is treated as a normal day. Holidays in the window: %s.' % ', '.join(
          '%s (%s)' % (x.isoformat(), cal.holidays[x]['pt']) for x in sorted(cal.holidays) if cal.start <= x <= cal.end))
    w('- "Dias úteis" = Monday to Friday except those holidays. "Fim-de-semana e feriados" = Saturdays, Sundays and those holidays.')
    w('- "Domingos ou 2.ª feira se feriado" is read as: runs on Sunday, except when the Monday is a public holiday, in which case it runs on that Monday instead. '
      'No Monday in the current window is a holiday, so this reading changes nothing yet.')
    for sy in cal.raw['school_years']:
        w('- School year %s (%s): terms %s; breaks inside terms %s.' % (sy['label'], sy['source'], '; '.join('%s to %s' % tuple(t) for t in sy['terms']),
                                                                        '; '.join('%s to %s' % tuple(t) for t in sy.get('breaks', [])) or 'none'))
        for a in sy.get('assumptions', []):
            w('  - %s' % a)
    w('')

    w('### 5.1 Days changed by a notice from Aveirobus')
    w('')
    if not special['days']:
        w('None.')
        w('')
    else:
        w('Listed in `data/source/calendar.json` under `special_days`. A trip that does not run on such a day keeps its place in the line timetable; '
          'the trip planner and the stop pages leave it out on that day.')
        w('')
        line_name = {entry['id']: entry['short_name'] for entry, _ in sources}
        for src_text in sorted({e['source'] for e in special['days']}):
            w('**%s**' % src_text)
            w('')
            for e in [x for x in special['days'] if x['source'] == src_text]:
                w('- %s: %d of the %d trips of that day run%s.' % (e['date'], e['running_before'] - len(e['cancelled']), e['running_before'],
                    '' if e['last'] else ' (' + ', '.join('Line %s %d' % (line_name.get(k, k), v) for k, v in sorted(e['kept'].items())) + ')'))
            lasts = [e for e in special['days'] if e['source'] == src_text and e['last']]
            if lasts:
                e = lasts[0]
                same = all([(x['line'], x['direction'], x['trip'], x['not_running']) for x in o['last']] == [(x['line'], x['direction'], x['trip'], x['not_running']) for x in e['last']] for o in lasts)
                w('')
                w('Last departures%s. Each time in the notice was matched to exactly one trip of the weekday timetable; the trips of the same line and direction that start later do not run.' % (
                    ' (the same on %s)' % ' and '.join(o['date'] for o in lasts) if same else ' on ' + e['date']))
                w('')
                w('| Line | Direction | Last departure in the notice | Printed in the timetable | Trips that do not run (start time, from) |')
                w('|---|---|---|---|---|')
                for x in e['last']:
                    w('| %s | %s | %s %s%s | %s | %s |' % (line_name.get(x['line'], x['line']), x['direction'], x['time'], x['stop'],
                        ' (the notice calls it "%s")' % x['printed_as'] if x['printed_as'] else '', 'yes' if x['printed'] else 'no (≈ time)',
                        '; '.join('%s %s' % (t[1], t[2]) for t in x['not_running']) or 'none'))
                w('')
        w('How the notice was read: "os serviços realizar-se-ão sendo que as últimas carreiras serão" is taken to mean that the normal timetable of the day applies '
          'up to and including the departure named for each line and direction. Line 12 has no trips on these days (school holidays) and is not in the notice.')
        w('')

    if overlay.present:
        export_section(w, overlay, sources, stops, trips, stop_times)

    path = os.path.join(ROOT, 'data', 'REPORT.md')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    print('wrote data/REPORT.md (%d lines)' % len(out))


def zones_section(w):
    """4.7: fare zones. The timetables against the network map, the stops whose zone is not clear, the dotted line."""
    path = os.path.join(SRC, 'zones.json')
    net_path = os.path.join(ROOT, 'data', 'network.json')
    if not os.path.exists(path) or not os.path.exists(net_path):
        return
    notes = json.load(open(path, encoding='utf-8'))
    net = json.load(open(net_path, encoding='utf-8'))
    S = net['stops']
    count = lambda z: sum(1 for x in S.values() if x['z'] == z)
    nm = notes.get('network_map', {})
    w('### 4.7 Fare zones')
    w('')
    w('Every stop has the zone printed on the stop diagram of its line timetable (the Z1/Z2 markers; ZF for the ferry): %d stops in Zone 1, '
      '%d in Zone 2 and %d on the ferry. No stop has two different zones in two timetables.' % (count('Z1'), count('Z2'), count('ZF')))
    w('')
    w('The places where a line passes from one zone to the other were compared with the official network map (`%s`, "%s"), '
      'which shades the Zone 1 area. Checked by eye on %s:' % (nm.get('file', ''), nm.get('edition', ''), nm.get('checked', '')))
    w('')
    w('| Line | Last Zone 2 stop | First Zone 1 stop | Network map |')
    w('|---|---|---|---|')
    for c in notes.get('crossings', []):
        if c.get('network_map') == 'same':
            res = 'same place'
        else:
            b = c.get('network_map_between', {})
            res = '**differs**: between %s (Zone 2) and %s (Zone 1)' % (b.get('zone2', '?'), b.get('zone1', '?'))
        w('| %s | %s | %s | %s |' % (c['line'], c['zone2'], c['zone1'], res))
    w('')
    for c in notes.get('crossings', []):
        if c.get('note'):
            w('Line %s: %s' % (c['line'], c['note']))
            w('')
    un = notes.get('unclear', [])
    if un:
        w('Stops whose zone is therefore **not clear**. The site keeps the timetable\'s zone in the data and in GTFS, '
          'shows these stops as "Zone 1 or 2" with the reason, draws them in grey on the map and leaves them out of the dotted line below. '
          'To be confirmed with Aveirobus:')
        w('')
        for u in un:
            w('- %s: Zone %s in the line %s timetable, Zone %s on the network map.' % (', '.join(u['stops']), u['timetable'][1:], u['line'], u['network_map'][1:]))
        w('')
    z = net.get('zones') or {}
    if z.get('edge'):
        cfg = notes.get('edge', {})
        w('**The dotted line on the map** between Zone 1 and Zone 2 is not an official boundary. Aveirobus publishes no map of the zones with real '
          'coordinates (its network map is a diagram), so the line is worked out from the stops by `scripts/lib_zones.py`: it runs halfway between '
          'the nearest Zone 1 stop and the nearest Zone 2 stop, so that every stop is on its own side. It is drawn only where both zones have a stop '
          'within %d m, and its corners are rounded over %d m. Length: %.1f km in %d piece(s). `scripts/validate.py` (check 14) works it out again '
          'and checks that it passes between every Zone 1 and Zone 2 stop less than 1 km apart.' % (
              cfg.get('max_m', 0), cfg.get('round_m', 0), z.get('length_m', 0) / 1000.0, len(z['edge'])))
        w('')


def export_section(w, overlay, sources, stops, trips, stop_times):
    """Section 6: what the operator's GTFS export is, what was taken from it and everything that differed."""
    a, log = overlay.about, overlay.log
    short = {e['id']: e['short_name'] for e, _ in sources}
    ymd = lambda x: '%s-%s-%s' % (x[:4], x[4:6], x[6:8]) if len(x) == 8 else x
    w('## 6. The operator\'s GTFS export')
    w('')
    w('The Câmara Municipal de Aveiro (Divisão de Mobilidade e Transportes) shared a GTFS export of the Aveirobus network with this project on %s. '
      'It was made by the operator (%s, version %s) and covers %s to %s: %d routes, %d stops, %d trips on %d days, all in the school holidays. '
      'It is therefore not used for the timetables: it has no school-day trips, no Line 12, Line 11 on its earlier route and Azul and Verde on their earlier timetable. '
      'The raw files are not in this repository; `scripts/import_feed.py` compared them with the transcriptions and kept what follows in `data/source/feed/`.'
      % (a.get('received', ''), a.get('publisher', ''), a.get('version', ''), ymd(a.get('start', '')), ymd(a.get('end', '')),
         a['export']['routes'], a['export']['stops'], a['export']['trips'], a['export']['service_days']))
    w('')

    # ---- 6.1
    w('### 6.1 Printed times checked against the export')
    w('')
    w('Every trip of the transcriptions that runs on a day type the export has (a weekday outside school term, a Saturday) was paired with the export trip '
      'sharing the most printed times. "Next trip" means the minute is in the export at the same stop, in the trip the same bus makes next (terminal loops, 6.4).')
    w('')
    w('| Line | In the export as | Trips compared | Paired | Printed times | Same trip, same minute | Same minute, next trip | Not in the export |')
    w('|---|---|---|---|---|---|---|---|')
    tot = defaultdict(int)
    for e, _ in sources:
        r = log['lines'][e['id']]
        if not r.get('same_edition'):
            why = 'not in the export' if not r.get('route') else 'timetable changed since the export: stop order only'
            w('| %s | %s | %s | | | | | |' % (e['short_name'], r.get('route', ''), why))
            continue
        w('| %s | %s | %d | %d | %d | %d | %d | %d |' % (e['short_name'], r['route'], r['compared'], r['paired'], r['printed'], r['same'], r['adjoining'], len(r['absent'])))
        for k in ('compared', 'paired', 'printed', 'same', 'adjoining'):
            tot[k] += r[k]
        tot['absent'] += len(r['absent'])
    w('| **All** | | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** |' % (tot['compared'], tot['paired'], tot['printed'], tot['same'], tot['adjoining'], tot['absent']))
    w('')
    absent = [(short[e['id']], x) for e, _ in sources for x in log['lines'][e['id']].get('absent', [])]
    if absent:
        w('Printed times that are not in the export. Each was read again in the PDF page image: the site shows what is printed, and keeps it.')
        w('')
        w('| Line | Direction | Timetable column | Stop | PDF (on the site) | Export |')
        w('|---|---|---|---|---|---|')
        for line, x in absent:
            w('| %s | %s | %s | %s | %s | %s |' % (line, x['direction'], x['column'], x['stop'], x['pdf'], x['export'] or 'no such call'))
        w('')
    extra = [(short[e['id']], x) for e, _ in sources for x in log['lines'][e['id']].get('export_only_trips', []) if log['lines'][e['id']].get('same_edition')]
    if extra:
        w('Export trips with no trip of their own on the site:')
        w('')
        for line, x in extra:
            w('- Line %s, %s. The PDF prints it as the second part of the column that starts earlier, so on the site it is the end of that trip.' % (line, x))
        w('')

    # ---- 6.2
    w('### 6.2 Stops: where the export and the PDF diagrams differ')
    w('')
    pos_how = log.get('positions_decided', {})
    w('Stop by stop, the paired trips say which official stop (code) each stop of a line is: %d stop positions were settled by paired trips, %d by stop order, '
      '%d by name alone, %d under an older name, and %d have no official stop.' % (pos_how.get('trip', 0), pos_how.get('order', 0), pos_how.get('name', 0), pos_how.get('alias', 0), pos_how.get('none', 0)))
    w('')
    if log.get('names_adopted'):
        w('The export names the other stop of an A/B pair (or the stop without a letter) at these places. The export assigns stops trip by trip from the operator\'s '
          'own system, and its choice is consistent with the direction of travel, so the site uses the export\'s stop:')
        w('')
        w('| Line | Direction | Stop no. | PDF diagram prints | Export (used on the site) | Official code | Paired trips |')
        w('|---|---|---|---|---|---|---|')
        for x in log['names_adopted']:
            line, d = x['line'].split(':')
            w('| %s | %s | %d | %s | %s | %s | %d |' % (short[line], d, x['position'], x['pdf'], x['export'], x['code'], x['trips']))
        w('')
    for x in log.get('ambiguous', []):
        line, d = x['line'].split(':')
        w('- Line %s direction %s, %s: the export is not consistent with itself (%s). The site keeps %s, as the PDF prints.' % (short[line], d, x['stop'], '; '.join(x['export']), x['used']))
    if log.get('ambiguous'):
        w('')
    if log.get('splits'):
        w('One official name, two different stops. The site shows them as two stops and adds the line to the name:')
        w('')
        w('| Name | Stop 1 | Stop 2 | Apart |')
        w('|---|---|---|---|')
        for x in log['splits']:
            s1, s2 = x['stops'][0], x['stops'][1]
            w('| %s | code %s, Line %s | code %s, Line %s | %d m |' % (x['stop'], s1['code'], ', '.join(s1['lines']), s2['code'], ', '.join(s2['lines']), x['apart_m']))
        w('')
    added = []
    for e, src in sources:
        for d in src['directions']:
            for s in d['stops']:
                if s.get('added_from'):
                    added.append((e['short_name'], d['headsign'], s['name']))
    if added:
        w('Stops added to a line because the export\'s trips call there and the PDF diagram for that direction does not show them (details in 4.5):')
        w('')
        for line, head, name in added:
            w('- Line %s to %s: %s' % (line, head, name))
        w('')
    nocode = log.get('stops_without_code', [])
    if nocode:
        w('Stops with no official stop in the export (they keep their OpenStreetMap or approximate position): %s.' % '; '.join('%s (Line %s)' % (x['stop'], x['line']) for x in nocode))
        w('')

    # ---- 6.3
    w('### 6.3 Times and route lines taken from the export')
    w('')
    tm = log.get('times', {})
    w('- Times: of %d calls at stops with no printed time on the paired trips, %d take the export\'s minute; %d keep the estimate because a printed time next to them '
      'differs from the export (6.1). Compared with the estimate the site makes without the export (in proportion to distance, rounded down), '
      'the export is the same minute at %d, one minute later at %d and one minute earlier at %d; '
      '%d differ by more than three minutes.' % (tm.get('between', 0), tm.get('taken', 0), tm.get('kept: printed time differs from the export', 0),
                                                  tm.get('estimate +0', 0), tm.get('estimate -1', 0), tm.get('estimate +1', 0), tm.get('estimate off by more than 3', 0)))
    rl = log.get('route_lines', {})
    n_exp = sum(v for k, v in rl.items() if k.startswith('from the export'))
    w('- Route lines: on the lines the export has in their current form, the route between two consecutive calls comes from the export for %d stretches; '
      '%d stretches are not in it and are traced on OpenStreetMap.' % (n_exp, rl.get('no route in the export', 0)))
    for lid, er in sorted(log.get('route_lines_earlier_route', {}).items()):
        w('- Line %s is in the export on an earlier route. %d of its %d stretches run between two stops that are the same official stops and follow each other '
          'directly in the export as well; those are drawn from the export. The other %d are traced on OpenStreetMap.' % (
              short[lid], er['from_export'], er['from_export'] + er['traced'], er['traced']))
    none = [short[l] for l in log.get('lines_without_route', [])]
    if none:
        w('- Not in the export at all, so traced on OpenStreetMap: Line %s.' % ', '.join(none))
    off = log.get('stop_offset_from_route_line_m', {})
    if off.get('stops'):
        w('- In the export every stop lies within %.1f m of the route line of the trips that call there (median %.1f m).' % (off['max'], off['median']))
    w('')
    miss = log.get('route_lines_missing', [])
    if miss:
        w('Stretches not in the export: ' + '; '.join('Line %s, %s → %s (%s)' % (short[x['line'].split(':')[0]], x['from'], x['to'], x['why']) for x in miss) + '.')
        w('')

    # ---- 6.4
    w('### 6.4 Terminal loops: one bus, printed in both directions')
    w('')
    w('On Lines 2, 6, 8 and 10 the PDF prints the loop at the end of the line twice: as the last rows of the outward table and as the first rows of the return table. '
      'In the export the outward trip ends before the loop and the loop belongs to the return trip. The site keeps both trips as printed, links them '
      '(`continues_as` and `block_id` in `trips.txt`), gives the shared stops the same minutes, and lists each bus once on a stop page.')
    w('')
    linked = defaultdict(int)
    for t in trips:
        if t.get('continues_as'):
            linked[t['route_id']] += 1
    if linked:
        w('Linked trips: ' + ', '.join('Line %s %d' % (short[k], v) for k, v in sorted(linked.items(), key=lambda kv: [e['id'] for e, _ in sources].index(kv[0]))) + '.')
        w('')
    lost = log.get('site_calls_missing_in_export', [])
    if lost:
        by = defaultdict(list)
        for x in lost:
            by[x['line']].append(x['stop'])
        w('Loop runs that the PDF prints and the export does not have (kept as printed):')
        w('')
        for k, v in by.items():
            line, d = k.split(':')
            w('- Line %s direction %s: %s … %s (%d stops), on one trip.' % (short[line], d, v[0], v[-1], len(v)))
        w('')

    # ---- 6.5
    w('### 6.5 Positions: the export against OpenStreetMap and the approximation rules')
    w('')
    w('Before version 0.1.0 every stop position came from OpenStreetMap or from an approximation rule. Those positions are still worked out '
      '(`data/source/stop_positions.json`) and are now only the fallback. For the stops that have an official position, this is how far the fallback is from it:')
    w('')
    pc = log.get('position_check', {})
    names = {'osm': 'OpenStreetMap', 'approx': 'approximation rule'}
    w('| Fallback source | Stops | Median distance to the official position | More than 50 m | More than 100 m | Largest |')
    w('|---|---|---|---|---|---|')
    for k, v in sorted(pc.get('by_previous_source', {}).items()):
        w('| %s | %d | %d m | %d | %d | %d m |' % (names.get(k, k), v['stops'], v['median_m'], v['over_50m'], v['over_100m'], v['max_m']))
    w('')
    far = [x for x in pc.get('further_than_50m', []) if (x.get('old_src') or '').startswith('osm')]
    if far:
        w('OpenStreetMap stop points more than 50 m from the official position of the stop with that name. The site now uses the official position; '
          'one of the two is wrong, the stop has moved, or two stops share the name (as at Patela). Worth a look on the ground, the university stops first:')
        w('')
        w('| Stop | Lines | OpenStreetMap is away by | Found in OpenStreetMap by |')
        w('|---|---|---|---|')
        for x in far:
            w('| %s | %s | %d m | %s |' % (x['name'], ', '.join(x['lines']), x['m'], 'order' if x['old_src'] == 'osm:order' else 'name'))
        w('')


if __name__ == '__main__':
    main()
