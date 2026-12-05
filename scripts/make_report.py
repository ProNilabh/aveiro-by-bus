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
    w('%d stops in total: %d found in OpenStreetMap by name, %d taken from an OpenStreetMap stop point by order (3.1), %d set by hand, '
      '%d placed by an approximation rule (3.2), %d without a position.' % (len(stops), n_osm, len(order), n_man, len(approx), len(missing)))
    w('')
    w('Everything in 3.1 and 3.2 is drawn on the map with a dashed outline, marked on the stop page, and listed in `tools/place-stops.html`, '
      'where each one can be confirmed or moved by tapping the map.')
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
    similar = plog.get('similar', [])
    if similar:
        w('### 3.3 OpenStreetMap stop points with a similar name nearby')
        w('')
        w('Hints for checking the stops above. These points were not used, because the official stop list has the two names as separate stops '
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
    diff = plog.get('osm_ref_differs', [])
    if diff:
        w('The A/B letter on the site comes from the timetable and the direction of travel (the stop is on the right-hand side of the road), '
          'never from OpenStreetMap. For these stops the OpenStreetMap `ref` tag carries the other letter:')
        w('')
        w('| Stop on the site | OpenStreetMap point | OSM ref |')
        w('|---|---|---|')
        for x in diff:
            w('| %s | %s | %s |' % (x['stop'], x['osm_id'], x['osm_ref']))
    else:
        w('No differences.')
    w('')
    w('### 4.3 Stops with no printed time (times estimated, shown with ≈)')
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
    w('Their times are interpolated between the printed times before and after, in proportion to distance along the route, and rounded down to the minute. '
      'In `stop_times.txt` they have `timepoint=0`.')
    w('')
    w('### 4.4 Placement notes')
    w('')
    notes = []
    for x in plog.get('conflicts', []):
        notes.append('- %s: more than one OpenStreetMap point fits; used %s (others: %s)' % (x['stop'], x['chosen'], ', '.join(x['alternatives'])))
    for x in plog.get('no_path', []):
        notes.append('- Line %s direction %s: no road path found in pass %s (straight lines used)' % (x['line'], x['dir'], x['pass']))
    for key, shp in sorted(json.load(open(os.path.join(SRC, 'shapes.json'), encoding='utf-8')).items()) if os.path.exists(os.path.join(SRC, 'shapes.json')) else []:
        if shp.get('left_side_stops'):
            notes.append('- Line %s: these stops sit on the left of the traced path (check their side): %s' % (key, ', '.join(shp['left_side_stops'])))
        if shp.get('unplaced'):
            notes.append('- Line %s: not placed: %s' % (key, ', '.join(shp['unplaced'])))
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

    # ------------------------------------------------------------------ 5 calendar
    w('## 5. Day types and the calendar')
    w('')
    w('Feed window: %s to %s. Outside it the site says it has no data.' % (cal.start, cal.end))
    w('')
    used = sorted({t['service_id'] for t in trips})
    attr = {r['service_id']: r for r in read('calendar_attributes.txt')}
    w('| Service | Printed day type | Footnote | Days it runs in the window |')
    w('|---|---|---|---|')
    for sid in used:
        g, n = attr[sid]['service_group'], attr[sid]['service_note']
        w('| %s | %s | %s | %d |' % (sid, GROUPS[g]['pt'], NOTES[n]['pt'] if n else '', len(cal.dates(g, n))))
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

    path = os.path.join(ROOT, 'data', 'REPORT.md')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    print('wrote data/REPORT.md (%d lines)' % len(out))


if __name__ == '__main__':
    main()
