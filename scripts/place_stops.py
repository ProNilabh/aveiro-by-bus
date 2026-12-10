#!/usr/bin/env python3
"""Give every timetable stop a position and trace each line's path along the roads.

This step needs the two OpenStreetMap exports from the project kit (they are NOT shipped
with the site because they are large):

    python3 scripts/place_stops.py \
        --stops   path/to/osm_stops_routes.geojson \
        --streets path/to/osm_buildings_places_streets.geojson

What it does (see MAINTAINING.md, "How the data was made"):
  1. Normalises names (accents, R./Rua, Av./Avenida ...) and looks every official stop name up
     among the OSM stop points. The A/B letter is NOT taken from OSM: it is decided by the
     direction of travel (Portugal drives on the right, so the stop is on the right-hand side).
  2. Traces each direction's path through the located stops on the OSM road network.
  3. A stop whose name is not in OSM can still take an OSM stop point that sits on the route,
     on the right-hand side, between its located neighbours, where order and printed times agree
     (`match: order`, listed in the report so it can be checked).
  4. Stops still without a position are placed by an approximation rule and flagged `approx`.
  5. Positions in data/source/manual_positions.json (exported by tools/place-stops.html) win.
  6. An entry of data/source/stop_positions.json marked "keep": true is left as it is.

These positions are the fallback. Where the operator's GTFS export has the stop (data/source/feed/),
scripts/build.py uses the official position instead.

Outputs: data/source/stop_positions.json, data/source/shapes.json, data/source/placement_log.json

With --paths-only LINES (for example --paths-only 11,12) it does one thing only: it traces the paths of those
lines again, through the positions the site uses now (official positions from data/source/feed/ included), and
replaces their entries in data/source/shapes.json. Nothing else is touched. Use it for the lines whose route is
drawn from OpenStreetMap after stops have moved. A later full run remembers those lines and traces them the
same way again.

Standard library only.
"""
import argparse
import heapq
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib_geo import (to_xy, to_lonlat, dist_xy, project_on_segment, side_of, polyline_length,
                     locate_on_polyline, point_at, simplify)
from lib_names import norm_key, split_side, tokens, STOPWORDS

ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', 'source')

DRIVABLE = {'motorway': 1.0, 'motorway_link': 1.0, 'trunk': 1.0, 'trunk_link': 1.0, 'primary': 1.0, 'primary_link': 1.0,
            'secondary': 1.0, 'secondary_link': 1.0, 'tertiary': 1.0, 'tertiary_link': 1.0, 'unclassified': 1.1,
            'residential': 1.25, 'living_street': 1.6, 'pedestrian': 6.0, 'service': 1.5}
WRONG_SIDE_PENALTY = 150.0     # metres of path we would rather drive than accept a stop on the left
SNAP_WEIGHT = 2.0
RIGHT_OFFSET = 7.0             # metres from the road centre line for approximated stops
GAP_M = 75.0                   # loose street ends closer than this are joined (holes in the street data)


# ----------------------------------------------------------------------------- road graph

class Graph:
    def __init__(self):
        self.xy = []                 # node id -> (x, y)
        self.key2id = {}
        self.adj = defaultdict(list)  # u -> [edge index]
        self.edges = []              # (u, v, length, attrs dict)
        self.grid = defaultdict(list)
        self.cell = 60.0

    def node(self, lon, lat):
        k = (round(lon, 7), round(lat, 7))
        i = self.key2id.get(k)
        if i is None:
            i = len(self.xy)
            self.key2id[k] = i
            self.xy.append(to_xy(lon, lat))
        return i

    def add_edge(self, u, v, attrs):
        if u == v:
            return None
        length = dist_xy(self.xy[u], self.xy[v])
        idx = len(self.edges)
        self.edges.append((u, v, length, attrs))
        self.adj[u].append(idx)
        return idx

    def find_edge(self, u, v):
        for ei in self.adj.get(u, ()):
            if self.edges[ei][1] == v:
                return ei
        return None

    def build_index(self):
        self.grid.clear()
        for ei, (u, v, length, attrs) in enumerate(self.edges):
            ax, ay = self.xy[u]
            bx, by = self.xy[v]
            x0, x1 = sorted((ax, bx))
            y0, y1 = sorted((ay, by))
            for cx in range(int(x0 // self.cell), int(x1 // self.cell) + 1):
                for cy in range(int(y0 // self.cell), int(y1 // self.cell) + 1):
                    self.grid[(cx, cy)].append(ei)

    def edges_near(self, p, radius):
        r = int(radius // self.cell) + 1
        cx, cy = int(p[0] // self.cell), int(p[1] // self.cell)
        seen = set()
        out = []
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                for ei in self.grid.get((cx + dx, cy + dy), ()):
                    if ei in seen:
                        continue
                    seen.add(ei)
                    u, v, length, attrs = self.edges[ei]
                    t, q, d = project_on_segment(p, self.xy[u], self.xy[v])
                    if d <= radius:
                        out.append((d, ei, t, q))
        out.sort()
        return out


def build_graph(streets_fc, routes):
    g = Graph()
    for f in streets_fc['features']:
        geom, p = f['geometry'], f['properties']
        if geom['type'] != 'LineString' or p.get('highway') not in DRIVABLE:
            continue
        if p.get('access') in ('no', 'private') and p.get('bus') != 'yes' and p.get('psv') != 'yes':
            continue
        cs = geom['coordinates']
        ow = p.get('oneway')
        fwd = ow != '-1'
        back = not (ow in ('yes', 'true', '1') or p.get('junction') == 'roundabout') or ow == '-1'
        if ow == '-1':
            fwd = False
        attrs = {'name': p.get('name', ''), 'hw': p['highway'], 'factor': DRIVABLE[p['highway']], 'refs': set(),
                 'way': p.get('@id')}
        ids = [g.node(c[0], c[1]) for c in cs]
        for a, b in zip(ids, ids[1:]):
            if fwd:
                g.add_edge(a, b, attrs)
            if back:
                g.add_edge(b, a, attrs)
    # Bus route relations: mark the edges they use, and add any missing (unnamed) pieces.
    added = 0
    for rel in routes:
        ref = rel['ref']
        if rel['route'] == 'ferry':
            continue
        for part in rel['parts']:
            ids = [g.node(c[0], c[1]) for c in part]
            for a, b in zip(ids, ids[1:]):
                e1, e2 = g.find_edge(a, b), g.find_edge(b, a)
                if e1 is None and e2 is None:
                    attrs = {'name': '', 'hw': 'relation', 'factor': 1.0, 'refs': {ref}, 'way': None}
                    g.add_edge(a, b, attrs)
                    g.add_edge(b, a, attrs)
                    added += 1
                else:
                    for e in (e1, e2):
                        if e is not None:
                            g.edges[e][3]['refs'].add(ref)
    # The street file has named streets only: roundabouts and unnamed junction links are missing, so streets end a
    # few metres short of each other. Join every such loose end to the nearest other streets within GAP_M, at a
    # cost that keeps real roads and mapped bus routes preferred.
    deg = defaultdict(set)
    for u, v, length, attrs in g.edges:
        deg[u].add(v)
        deg[v].add(u)
    cell = 80.0
    grid = defaultdict(list)
    for nid, (x, y) in enumerate(g.xy):
        grid[(int(x // cell), int(y // cell))].append(nid)
    gaps_added = 0
    gap_attrs = {'name': '', 'hw': 'gap', 'factor': 2.5, 'refs': set(), 'way': None}
    for nid in list(deg):
        if len(deg[nid]) != 1:
            continue
        x, y = g.xy[nid]
        near = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for m in grid.get((int(x // cell) + dx, int(y // cell) + dy), ()):
                    if m != nid and m not in deg[nid]:
                        d = dist_xy(g.xy[nid], g.xy[m])
                        if d <= GAP_M:
                            near.append((d, m))
        near.sort()
        for d, m in near[:3]:
            g.add_edge(nid, m, gap_attrs)
            g.add_edge(m, nid, gap_attrs)
            gaps_added += 1
    g.build_index()
    return g, added, gaps_added


OWN_ROUTE_FACTOR = {'default': 0.55, 'current': 0.18}
_trust = {}


def edge_cost(g, ei, line_ref):
    u, v, length, attrs = g.edges[ei]
    f = attrs['factor']
    if line_ref in attrs['refs']:
        f *= OWN_ROUTE_FACTOR[_trust.get(line_ref, 'default')]
    elif attrs['refs']:
        f *= 0.8
    return length * f


def dijkstra(g, sources, targets, line_ref, cutoff):
    """sources: {node: initial cost}; targets: set of nodes. Returns {target: (cost, [edge idx path])} for reached targets."""
    dist = dict(sources)
    prev = {}
    pq = [(c, n) for n, c in sources.items()]
    heapq.heapify(pq)
    left = set(targets)
    found = {}
    while pq and left:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e18):
            continue
        if u in left:
            left.discard(u)
            found[u] = d
        if d > cutoff:
            break
        for ei in g.adj.get(u, ()):
            v = g.edges[ei][1]
            nd = d + edge_cost(g, ei, line_ref)
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                prev[v] = ei
                heapq.heappush(pq, (nd, v))
    out = {}
    for t, d in found.items():
        path = []
        n = t
        while n in prev and n not in sources:
            ei = prev[n]
            path.append(ei)
            n = g.edges[ei][0]
        # walk back fully (sources may also have prev if improved; stop at first source hit)
        out[t] = (d, path[::-1])
    return out


# ----------------------------------------------------------------------------- OSM stops

def load_osm_stops(fc):
    stops = []
    for f in fc['features']:
        if f['geometry']['type'] != 'Point':
            continue
        p = f['properties']
        rels = p.get('@relations', [])
        roles = {r.get('role', '') for r in rels}
        is_platform = (p.get('highway') == 'bus_stop' or p.get('public_transport') == 'platform'
                       or any(r.startswith('platform') for r in roles) or p.get('amenity') == 'ferry_terminal')
        if not is_platform:
            continue
        lon, lat = f['geometry']['coordinates']
        names = []
        for k in ('name', 'alt_name', 'old_name', 'official_name', 'short_name'):
            if p.get(k):
                names += [x.strip() for x in str(p[k]).split(';') if x.strip()]
        kind = 'ferry' if p.get('amenity') == 'ferry_terminal' else 'bus'
        stops.append({'id': p['@id'], 'lon': lon, 'lat': lat, 'xy': to_xy(lon, lat), 'name': p.get('name', ''), 'kind': kind,
                      'names': names, 'ref': str(p.get('ref', '')), 'local_ref': str(p.get('local_ref', '')),
                      'rels': [(r['rel'], r.get('role', ''), r['reltags'].get('ref', ''), r['reltags'].get('name', ''),
                                r['reltags'].get('network', ''), r['reltags'].get('operator', '')) for r in rels],
                      'operator': p.get('operator', ''), 'network': p.get('network', '')})
    return stops


def load_routes(fc):
    routes = []
    for f in fc['features']:
        p = f['properties']
        if p.get('type') != 'route':
            continue
        if 'aveirobus' not in (p.get('network', '') + p.get('operator', '')).lower():
            continue
        g = f['geometry']
        parts = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
        name = p.get('name', '')
        ref = p.get('ref', '')
        if not ref:
            ref = 'AZUL' if 'Azul' in name else 'VERDE' if 'Verde' in name else name
        routes.append({'id': int(p['@id'].split('/')[1]), 'ref': ref, 'name': name, 'parts': parts, 'route': p.get('route', 'bus')})
    return routes


def osm_keys(st):
    """All normalised name keys an OSM stop can be found under (side letters removed)."""
    keys = set()
    for n in st['names']:
        base, side = split_side(n)
        keys.add(norm_key(base))
        keys.add(norm_key(base, drop_stopwords=True))
        keys.add(norm_key(n))
    if st['ref'] and st['name']:
        keys.add(norm_key('%s (%s)' % (st['name'], st['ref'])))
    return keys


def stop_keys(official_name):
    base, side = split_side(official_name)
    return [norm_key(base), norm_key(base, drop_stopwords=True), norm_key(official_name)]


# ----------------------------------------------------------------------------- per-direction tracing

def candidates_for_point(g, xy, radius_steps=(40, 80, 160, 320)):
    """Directed-edge candidates near a point: (emission cost, edge idx, t, q, right_side, dist)."""
    for r in radius_steps:
        near = g.edges_near(xy, r)
        if near:
            break
    else:
        return []
    out = []
    for d, ei, t, q in near[:14]:
        u, v, length, attrs = g.edges[ei]
        right = side_of(xy, g.xy[u], g.xy[v]) < 0
        cost = d * SNAP_WEIGHT + (0.0 if right else WRONG_SIDE_PENALTY)
        out.append({'cost': cost, 'ei': ei, 't': t, 'q': q, 'right': right, 'd': d})
    return out


def link(g, a, b, line_ref):
    """Cheapest drive from candidate a (continuing forward on its edge) to candidate b. -> (cost, [xy points])"""
    ua, va, la, _ = g.edges[a['ei']]
    ub, vb, lb, _ = g.edges[b['ei']]
    if a['ei'] == b['ei'] and b['t'] >= a['t']:
        return (b['t'] - a['t']) * la, [a['q'], b['q']]
    straight = dist_xy(a['q'], b['q'])
    cutoff = max(2500.0, straight * 5 + 800)
    start_cost = (1 - a['t']) * edge_cost(g, a['ei'], line_ref)
    res = dijkstra(g, {va: start_cost}, {ub}, line_ref, cutoff)
    if ub not in res:
        return None, None
    cost, path = res[ub]
    cost += b['t'] * edge_cost(g, b['ei'], line_ref)
    pts = [a['q'], g.xy[va]]
    for ei in path:
        pts.append(g.xy[g.edges[ei][1]])
    pts.append(b['q'])
    return cost, pts


def trace(g, stop_sets, line_ref):
    """Viterbi over stops. stop_sets[i] = list of position options {'key':..., 'xy':...}.
    Returns per stop the chosen option index, its candidate, and the full path points; or None if no path."""
    layers = []
    for opts in stop_sets:
        layer = []
        for oi, o in enumerate(opts):
            for c in candidates_for_point(g, o['xy']):
                c2 = dict(c)
                c2['opt'] = oi
                c2['cost'] += o.get('bias', 0.0)
                layer.append(c2)
        layers.append(layer)
    if any(not l for l in layers):
        return None
    best = [[c['cost'] for c in layers[0]]]
    back = [[None] * len(layers[0])]
    seg = {}
    bridged = set()
    for i in range(1, len(layers)):
        row, brow = [], []
        for j, cj in enumerate(layers[i]):
            bv, bk = 1e18, None
            for k, ck in enumerate(layers[i - 1]):
                if best[i - 1][k] >= 1e17:
                    continue
                key = (i, k, j)
                cost, pts = link(g, ck, cj, line_ref)
                if cost is None:
                    # no drivable link in the road data (a missing street, a one-way mapped the wrong way):
                    # bridge the hop with a straight line, at a cost high enough that any real road wins
                    d = dist_xy(ck['q'], cj['q'])
                    cost, pts = d * 4.0 + 1500.0, [ck['q'], cj['q']]
                    bridged.add(key)
                seg[key] = pts
                tot = best[i - 1][k] + cost + cj['cost']
                if tot < bv:
                    bv, bk = tot, k
            row.append(bv)
            brow.append(bk)
        best.append(row)
        back.append(brow)
    j = min(range(len(layers[-1])), key=lambda x: best[-1][x])
    if best[-1][j] >= 1e17:
        return None
    chosen = [None] * len(layers)
    segs = [None] * len(layers)
    for i in range(len(layers) - 1, -1, -1):
        chosen[i] = dict(layers[i][j])
        k = back[i][j]
        if i > 0:
            segs[i] = seg[(i, k, j)]
            chosen[i]['bridged'] = (i, k, j) in bridged
        j = k
    return chosen, segs, best[-1][min(range(len(layers[-1])), key=lambda x: best[-1][x])]


def join_path(chosen, segs):
    """Concatenate hop polylines; return (points, distance along for each stop)."""
    pts = [chosen[0]['q']]
    dists = [0.0]
    acc = 0.0
    for i in range(1, len(chosen)):
        s = segs[i]
        for a, b in zip(s, s[1:]):
            d = dist_xy(a, b)
            if d > 0:
                pts.append(b)
                acc += d
        dists.append(acc)
    return pts, dists


# ----------------------------------------------------------------------------- main logic

GENERIC_STREET_WORDS = {'rua', 'avenida', 'travessa', 'largo', 'praca', 'praceta', 'estrada', 'alameda', 'cais', 'rotunda', 'viela', 'beco', 'caminho'}


def load_lines():
    reg = json.load(open(os.path.join(SRC, 'lines.json'), encoding='utf-8'))
    lines = []
    for entry in reg:
        src = json.load(open(os.path.join(SRC, 'lines', entry['id'] + '.json'), encoding='utf-8'))
        lines.append((entry, src))
    return lines


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


class Timing:
    """Printed times of one direction, to estimate where an unlocated stop sits between two located ones."""

    def __init__(self, direction):
        import build_gtfs as B
        self.cols = []            # each: {stop index: minutes}
        for table in direction['tables']:
            cols = B.table_columns(table)
            ridx = B.row_indices(direction, table)
            for col in cols:
                self.cols.append({ridx[r]: c['t'] for r, c in enumerate(col) if c})
        self.timed = set()
        for c in self.cols:
            self.timed |= set(c)

    def fraction(self, a, k, b):
        fr = [(c[k] - c[a]) / (c[b] - c[a]) for c in self.cols if a in c and k in c and b in c and c[b] > c[a]]
        return median(fr) if fr else None


def chain_parts(parts, start_xy):
    """Join the pieces of a route relation into one polyline starting near start_xy."""
    todo = [[to_xy(c[0], c[1]) for c in p] for p in parts if len(p) > 1]
    if not todo:
        return []
    cur = None
    out = []
    end = start_xy
    while todo:
        best = None
        for i, p in enumerate(todo):
            for rev in (False, True):
                first = p[-1] if rev else p[0]
                d = dist_xy(end, first)
                if best is None or d < best[0]:
                    best = (d, i, rev)
        d, i, rev = best
        p = todo.pop(i)
        if rev:
            p = p[::-1]
        out += p if not out else p[1:] if dist_xy(out[-1], p[0]) < 1 else p
        end = out[-1]
    return out


SPUR_M = 25.0                  # a terminus further than this from the road network is joined to the path by a straight line


def write_shapes(shapes):
    with open(os.path.join(SRC, 'shapes.json'), 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join(' %s: %s' % (json.dumps(k), json.dumps(v, ensure_ascii=False, separators=(',', ':'))) for k, v in sorted(shapes.items())) + '\n}\n')


def retrace_paths(g, wanted):
    """--paths-only: trace the paths of these lines again through the positions the site uses now."""
    import build_gtfs as B
    from lib_feed import Overlay
    overlay = Overlay()
    built = B.build(overlay, quiet=True)
    shapes = json.load(open(os.path.join(SRC, 'shapes.json'), encoding='utf-8'))
    done = 0
    for entry, src in load_lines():
        if entry['id'] not in wanted:
            continue
        if src.get('mode') == 'ferry':
            print('line %s is a ferry: not traced on roads' % entry['id'])
            continue
        ref = entry.get('osm_ref', 'L' + entry['id'])
        _trust[ref] = entry.get('osm_route', 'default')
        for d in src['directions']:
            key = '%s:%s' % (entry['id'], d['direction_id'])
            rows = built['resolved'][key]
            located = []
            for i, r in enumerate(rows):
                pos = built['stops'][r['id']]['pos']
                if pos:
                    located.append((i, r['pdf'], to_xy(pos['lon'], pos['lat'])))
            res = trace(g, [[{'key': n, 'xy': xy}] for i, n, xy in located], ref) if len(located) >= 2 else None
            if res is None:
                print('line %s: no path found, the stored path is kept' % key)
                continue
            chosen, segs, cost = res
            pts, dists = join_path(chosen, segs)
            names = [n for i, n, xy in located]
            off = [dist_xy(xy, c['q']) for (i, n, xy), c in zip(located, chosen)]
            from_export = overlay.segments.get(key, {})
            spurs = []
            # a terminus that is not on the road network (inside a bus station, on a campus road the street file
            # does not have): join it to the path with a straight line, unless the export draws that stretch
            if off[-1] > SPUR_M and ('%d-%d' % (located[-2][0], located[-1][0])) not in from_export:
                pts.append(located[-1][2])
                dists[-1] += off[-1]
                spurs.append([names[-1], round(off[-1])])
            if off[0] > SPUR_M and ('%d-%d' % (located[0][0], located[1][0])) not in from_export:
                pts.insert(0, located[0][2])
                dists = [0.0] + [x + off[0] for x in dists[1:]]
                spurs.append([names[0], round(off[0])])
            away = [[n, round(o)] for n, o in zip(names, off) if o > SPUR_M and not any(n == sp[0] for sp in spurs)]
            bridged = [[names[k - 1], names[k]] for k, c in enumerate(chosen) if c.get('bridged')]
            ll = [to_lonlat(*q) for q in simplify(pts, 1.5)]
            shapes[key] = {
                'points': [[round(lat, 6), round(lon, 6)] for lon, lat in ll],
                'stops': [[n, round(x, 1)] for n, x in zip(names, dists)],
                'length_m': round(dists[-1], 1),
                'left_side_stops': [n for n, c in zip(names, chosen) if not c['right']],
                'unplaced': [r['pdf'] for r in rows if not built['stops'][r['id']]['pos']],
                'traced_through': 'positions on the site',
                'spurs': spurs, 'away_from_path': away, 'bridged': bridged,
            }
            done += 1
            print('line %s: %d stops, %.0f m; straight line to a terminus: %s; stops more than %d m from the path: %s; on the left: %s; no road link: %s' % (
                key, len(names), dists[-1], spurs or 'none', SPUR_M, away or 'none', shapes[key]['left_side_stops'] or 'none', bridged or 'none'))
    if done:
        write_shapes(shapes)
        print('data/source/shapes.json: %d paths replaced. Now run: python3 scripts/build.py' % done)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stops', required=True)
    ap.add_argument('--streets', required=True)
    ap.add_argument('--debug', default='', help='comma-separated line ids: print the order-matching candidates')
    ap.add_argument('--paths-only', default='', help='comma-separated line ids: only trace these lines\' paths again, through the positions the site uses now')
    args = ap.parse_args()

    from lib_names import load_official
    stops_fc = json.load(open(args.stops, encoding='utf-8'))
    streets_fc = json.load(open(args.streets, encoding='utf-8'))
    osm_stops = load_osm_stops(stops_fc)
    routes = load_routes(stops_fc)
    g, added, gaps_added = build_graph(streets_fc, routes)
    print('graph: %d nodes, %d directed edges (%d relation-only pieces, %d joins across holes in the street data); %d OSM stop points' % (
        len(g.xy), len(g.edges), added, gaps_added, len(osm_stops)))
    if args.paths_only:
        retrace_paths(g, {x.strip() for x in args.paths_only.split(',') if x.strip()})
        return

    by_key = defaultdict(list)
    for st in osm_stops:
        st['keys'] = osm_keys(st)
        for k in st['keys']:
            by_key[k].append(st)
    osm_by_id = {st['id']: st for st in osm_stops}
    official_keys = set()
    for n in load_official(os.path.join(SRC, 'official_stop_names.txt')):
        official_keys.update(stop_keys(n))

    manual_path = os.path.join(SRC, 'manual_positions.json')
    manual = json.load(open(manual_path, encoding='utf-8')).get('stops', {}) if os.path.exists(manual_path) else {}

    lines = load_lines()
    log = {'matched': [], 'order': [], 'approx': [], 'conflicts': [], 'wrong_side': [], 'no_path': [], 'osm_ref_differs': [], 'bridged': []}

    jobs, ferries = [], []
    for entry, src in lines:
        ref = entry.get('osm_ref', 'L' + entry['id'])
        _trust[ref] = entry.get('osm_route', 'default')
        for d in src['directions']:
            job = {'line': entry['id'], 'ref': ref, 'dir': d['direction_id'], 'names': [s['name'] for s in d['stops']], 'direction': d}
            (ferries if src.get('mode') == 'ferry' else jobs).append(job)

    def member_of(st, ref):
        return any(r[2] == ref or (ref in ('AZUL', 'VERDE') and ref.lower() in r[3].lower()) for r in st['rels'])

    def options_for(name, ref):
        if name in manual:
            lat, lon = manual[name]
            return [{'key': 'manual', 'xy': to_xy(lon, lat)}]
        seen, opts = set(), []
        for k in stop_keys(name):
            for st in by_key.get(k, ()):
                if st['id'] in seen or st['kind'] != 'bus':
                    continue
                seen.add(st['id'])
                o = {'key': st['id'], 'xy': st['xy'], 'osm': st}
                if member_of(st, ref):
                    o['bias'] = -15.0          # a stop point on this line's own OSM route is preferred
                opts.append(o)
        return opts

    # ---- pass 1: stops whose names are in OSM; A/B decided by the side of travel
    votes = defaultdict(lambda: defaultdict(list))   # name -> osm id -> [(line, dir, right)]
    for job in jobs:
        sets, idx = [], []
        for i, n in enumerate(job['names']):
            opts = options_for(n, job['ref'])
            if opts:
                sets.append(opts)
                idx.append(i)
        res = trace(g, sets, job['ref']) if len(sets) >= 2 else None
        if res is None:
            log['no_path'].append({'line': job['line'], 'dir': job['dir'], 'pass': 1})
            continue
        chosen, segs, cost = res
        for i, c, opts in zip(idx, chosen, sets):
            votes[job['names'][i]][opts[c['opt']]['key']].append((job['line'], job['dir'], c['right']))

    positions, claimed = {}, {}
    for name, v in votes.items():
        ranked = sorted(v.items(), key=lambda kv: (-sum(1 for x in kv[1] if x[2]), -len(kv[1])))
        key, uses = ranked[0]
        if len(ranked) > 1:
            log['conflicts'].append({'stop': name, 'chosen': key, 'alternatives': {k: [(a, b) for a, b, _ in u] for k, u in ranked[1:]}})
        if key == 'manual':
            lat, lon = manual[name]
            positions[name] = {'lat': lat, 'lon': lon, 'source': 'manual'}
            continue
        st = osm_by_id[key]
        positions[name] = {'lat': st['lat'], 'lon': st['lon'], 'source': 'osm', 'match': 'name', 'osm_id': key, 'osm_name': st['name'],
                           'osm_ref': st['ref'], 'right_side': any(x[2] for x in uses)}
        claimed.setdefault(key, []).append(name)
    # one OSM point claimed by both sides of a pair: it belongs to the side that has it on the right; when both
    # traces had it on the right (a terminus loop), the OSM letter breaks the tie. The loser takes the other point
    # of the pair when OSM has exactly one more with the same name close by.
    for key, names in claimed.items():
        if len(names) < 2:
            continue
        st = osm_by_id[key]
        right = [n for n in names if positions[n].get('right_side')]
        pool = right or names
        pool.sort(key=lambda n: 0 if split_side(n)[1] and split_side(n)[1] == st['ref'] else 1)
        keep = pool[:1]
        for n in names:
            if n in keep:
                continue
            positions.pop(n)
            others = [o for k in stop_keys(n) for o in by_key.get(k, ()) if o['id'] != key and o['kind'] == 'bus' and dist_xy(o['xy'], st['xy']) <= 80
                      and not any(p.get('osm_id') == o['id'] for p in positions.values())]
            others = list({o['id']: o for o in others}.values())
            if len(others) == 1:
                o = others[0]
                positions[n] = {'lat': o['lat'], 'lon': o['lon'], 'source': 'osm', 'match': 'name', 'osm_id': o['id'], 'osm_name': o['name'],
                                'osm_ref': o['ref'], 'right_side': True}
            else:
                log['wrong_side'].append({'stop': n, 'osm_id': key, 'kept_for': keep})
    for name, p in list(positions.items()):
        if p['source'] == 'osm' and not p.get('right_side') and split_side(name)[1]:
            positions.pop(name)
            log['wrong_side'].append({'stop': name, 'osm_id': p['osm_id'], 'kept_for': []})
    used_nodes = {p['osm_id'] for p in positions.values() if p.get('osm_id')}

    # ---- street name index (for the 'street' rule)
    street_edges = defaultdict(set)
    street_tokens = {}
    for ei, (u, v, length, attrs) in enumerate(g.edges):
        if attrs['name']:
            key = norm_key(attrs['name'], drop_stopwords=True)
            street_edges[key].add(ei)
            street_tokens[key] = set(key.split())

    def streets_for(part):
        key = norm_key(part, drop_stopwords=True)
        if key in street_edges:
            return [key]
        toks = set(key.split())
        if not (toks & GENERIC_STREET_WORDS):
            return []
        kind = toks & GENERIC_STREET_WORDS
        rest = toks - GENERIC_STREET_WORDS
        if len(rest) < 2:
            return []
        return [k for k, tk in street_tokens.items() if rest <= tk and (kind & tk)]

    all_names = {n for job in jobs for n in job['names']}

    def sibling_of(name):
        base, side = split_side(name)
        if not side:
            return None
        return next((o for o in all_names if split_side(o)[0] == base and split_side(o)[1] not in ('', side)), None)

    def xy_of(p):
        return to_xy(p['lon'], p['lat'])

    def right_offset(pts, s, off=RIGHT_OFFSET):
        q, d = point_at(pts, s)
        return (q[0] + d[1] * off, q[1] - d[0] * off)

    trace_cache = {}

    def trace_located(job):
        """Path through the stops that have a position. -> (pts, cum, {stop index: distance along}, chosen) or None"""
        located = [(i, n) for i, n in enumerate(job['names']) if n in positions]
        if len(located) < 2:
            return None
        ck = (job['line'], job['dir'], tuple((i, positions[n]['lat'], positions[n]['lon']) for i, n in located))
        if ck in trace_cache:
            return trace_cache[ck]
        trace_cache[ck] = out = _trace_located(job, located)
        return out

    def _trace_located(job, located):
        sets = [[{'key': n, 'xy': to_xy(positions[n]['lon'], positions[n]['lat'])}] for i, n in located]
        res = trace(g, sets, job['ref'])
        if res is None:
            return None
        chosen, segs, cost = res
        pts, dists = join_path(chosen, segs)
        cum = [0.0]
        for a, b in zip(pts, pts[1:]):
            cum.append(cum[-1] + dist_xy(a, b))
        return pts, cum, {i: d for (i, n), d in zip(located, dists)}, chosen

    def gaps(job, loc):
        """Runs of unlocated stops between two located ones: (i0, [missing indices], i1)."""
        names = job['names']
        out = []
        i = 0
        while i < len(names):
            if names[i] in positions:
                i += 1
                continue
            j = i
            while j < len(names) and names[j] not in positions:
                j += 1
            prev = max([k for k in loc if k < i], default=None)
            nxt = min([k for k in loc if k >= j], default=None)
            out.append((prev, list(range(i, j)), nxt))
            i = j
        return out

    def street_run(pts, cum, s0, s1, base):
        """Longest stretch of the path inside [s0, s1] that runs along a street named in the stop name."""
        runs = []
        for part in [x.strip() for x in base.replace(' - ', ' / ').split('/') if x.strip()]:
            for key in streets_for(part):
                eset = street_edges[key]
                seg = []
                for q in range(len(pts) - 1):
                    mid_s = (cum[q] + cum[q + 1]) / 2
                    if not (s0 <= mid_s <= s1):
                        continue
                    mid = ((pts[q][0] + pts[q + 1][0]) / 2, (pts[q][1] + pts[q + 1][1]) / 2)
                    if any(ei in eset for dd, ei, t, pq in g.edges_near(mid, 6)):
                        seg.append((cum[q], cum[q + 1]))
                if seg:
                    runs.append((part, seg[0][0], seg[-1][1], sum(y - x for x, y in seg)))
        runs = [r for r in runs if r[3] >= 40]
        return max(runs, key=lambda r: r[3]) if runs else None

    def expected(job, loc, i0, miss, i1, pts, cum):
        """Where each missing stop of a gap should be along the path, and what that estimate rests on:
        'sibling' (the other side of the road has a firm position), 'street' (the route runs along the street
        the stop is named after), 'timing' (printed times) or 'even' (nothing better)."""
        tm = job.get('_timing')
        if tm is None:
            tm = job['_timing'] = Timing(job['direction'])
        s0, s1 = loc[i0], loc[i1]
        out = []
        for n, k in enumerate(miss):
            name = job['names'][k]
            e = {'s': None, 'how': 'even'}
            if k in tm.timed:
                a_ = max([x for x in loc if x < k and x in tm.timed], default=None)
                b_ = min([x for x in loc if x > k and x in tm.timed], default=None)
                if a_ is not None and b_ is not None:
                    f = tm.fraction(a_, k, b_)
                    if f is not None:
                        e['s'] = loc[a_] + f * (loc[b_] - loc[a_])
                        e['how'] = 'timing'
            if e['s'] is None:
                e['s'] = s0 + (s1 - s0) * (n + 1) / (len(miss) + 1)
            e['timing'] = e['how'] == 'timing'
            run = street_run(pts, cum, s0, s1, split_side(name)[0])
            if run:
                part, ra, rb, length = run
                e.update(how='street', part=part, lo=ra, hi=rb)
                pad = min(10.0, (rb - ra) / 2)
                e['s'] = min(max(e['s'], ra + pad), rb - pad) if e['timing'] else (ra + rb) / 2
            sib = sibling_of(name)
            if sib in positions and positions[sib]['source'] != 'approx':
                sx = to_xy(positions[sib]['lon'], positions[sib]['lat'])
                best = None
                for q in range(len(pts) - 1):
                    if cum[q + 1] < s0 or cum[q] > s1:
                        continue
                    t, pq, d = project_on_segment(sx, pts[q], pts[q + 1])
                    if d <= 120 and (best is None or d < best[1]):
                        best = (cum[q] + t * (cum[q + 1] - cum[q]), d)
                if best:
                    e.update(how='sibling', s=best[0], sib=sib)
            out.append(e)
        # keep them inside the gap and in order
        lo = s0
        step = min(25.0, (s1 - s0) / (len(miss) + 1))
        for n in range(len(out)):
            out[n]['s'] = max(lo + step, min(out[n]['s'], s1 - step * (len(out) - n)))
            lo = out[n]['s']
        return out

    def nodes_in_gap(pts, cum, s0, s1, ref):
        """Unclaimed OSM stop points on the right-hand side of the path inside a gap."""
        found = []
        for st in osm_stops:
            if st['kind'] != 'bus' or st['id'] in used_nodes or (st['keys'] & official_keys):
                continue
            best = None
            x, y = st['xy']
            for k in range(len(pts) - 1):
                if cum[k + 1] < s0 or cum[k] > s1:
                    continue
                a, b = pts[k], pts[k + 1]
                if min(a[0], b[0]) - 20 > x or max(a[0], b[0]) + 20 < x or min(a[1], b[1]) - 20 > y or max(a[1], b[1]) + 20 < y:
                    continue
                t, q, d = project_on_segment(st['xy'], a, b)
                along = cum[k] + t * (cum[k + 1] - cum[k])
                if d <= 16 and s0 + 15 <= along <= s1 - 15 and side_of(st['xy'], a, b) < 0 and (best is None or d < best[1]):
                    best = (along, d)
            if best:
                found.append({'s': best[0], 'st': st, 'member': member_of(st, ref)})
        found.sort(key=lambda c: c['s'])
        merged = []
        for c in found:                      # two points for one physical stop (different operators): keep one
            if merged and c['s'] - merged[-1]['s'] < 25:
                if c['member'] and not merged[-1]['member']:
                    merged[-1] = c
                continue
            merged.append(c)
        return merged

    def allowed(e, c, tol):
        d = abs(e['s'] - c['s'])
        if e['how'] == 'sibling':
            return d <= 120
        if e['how'] == 'street':
            return e['lo'] - 40 <= c['s'] <= e['hi'] + 40
        return d <= (max(tol, 320.0) if c['member'] else tol)

    def assign(exp, cands, tol):
        """Order-preserving match of missing stops to stop points. A point that belongs to this line's own OSM
        route is certainly one of the line's stops, so leaving it unused is expensive."""
        n, m = len(exp), len(cands)
        INF = 1e18
        dp = [[INF] * (m + 1) for _ in range(n + 1)]
        back = [[None] * (m + 1) for _ in range(n + 1)]
        dp[0][0] = 0.0
        for i in range(n + 1):
            for j in range(m + 1):
                if dp[i][j] >= INF:
                    continue
                if i < n and dp[i][j] + tol < dp[i + 1][j]:
                    dp[i + 1][j] = dp[i][j] + tol
                    back[i + 1][j] = (i, j, None)
                if j < m:
                    skip = tol * (4.0 if cands[j]['member'] else 0.6)
                    if dp[i][j] + skip < dp[i][j + 1]:
                        dp[i][j + 1] = dp[i][j] + skip
                        back[i][j + 1] = (i, j, None)
                if i < n and j < m and allowed(exp[i], cands[j], tol):
                    d = abs(exp[i]['s'] - cands[j]['s'])
                    if dp[i][j] + d < dp[i + 1][j + 1]:
                        dp[i + 1][j + 1] = dp[i][j] + d
                        back[i + 1][j + 1] = (i, j, (i, j))
        pairs = {}
        i, j = n, m
        while (i, j) != (0, 0):
            pi, pj, pair = back[i][j]
            if pair:
                pairs[pair[0]] = pair[1]
            i, j = pi, pj
        return pairs

    # ---- pass 2a: unnamed / differently named OSM stop points on the route, matched by order and timing.
    # Whole-minute times cannot always tell neighbouring stops apart, so proposals are committed in rounds:
    # first the ones whose A and B sides agree (the two points face each other), then the rest.
    for rnd in range(8):
        proposals = {}
        for job in jobs:
            tr = trace_located(job)
            if tr is None:
                continue
            pts, cum, loc, chosen = tr
            for i0, miss, i1 in gaps(job, loc):
                if i0 is None or i1 is None:
                    continue
                exp = expected(job, loc, i0, miss, i1, pts, cum)
                cands = nodes_in_gap(pts, cum, loc[i0], loc[i1], job['ref'])
                if args.debug and job['line'] in args.debug.split(','):
                    print('DEBUG round %d %s gap %s -> %s' % (rnd, job['line'], job['names'][i0], job['names'][i1]))
                    for n, k in enumerate(miss):
                        print('   want %-34s exp %7.0f (%s)' % (job['names'][k], exp[n]['s'] - loc[i0], exp[n]['how']))
                    for c in cands:
                        print('   cand %-18s at %7.0f member=%s name=%r' % (c['st']['id'], c['s'] - loc[i0], c['member'], c['st']['name']))
                if not cands:
                    continue
                members = [c for c in cands if c['member']]
                if len(members) >= len(miss):
                    cands = members
                spacing = (loc[i1] - loc[i0]) / (len(miss) + 1)
                tol = max(70.0, min(260.0, 0.5 * spacing)) if len(cands) != len(miss) else max(120.0, min(400.0, 0.9 * spacing))
                for n, cj in assign(exp, cands, tol).items():
                    name = job['names'][miss[n]]
                    pr = {'name': name, 'job': job, 'st': cands[cj]['st'], 'member': cands[cj]['member'], 'delta': abs(exp[n]['s'] - cands[cj]['s']),
                          'how': exp[n]['how'], 'between': (job['names'][i0], job['names'][i1])}
                    if name not in proposals or pr['delta'] < proposals[name]['delta']:
                        proposals[name] = pr
        if not proposals:
            break
        commit = []
        for name, pr in proposals.items():
            sib = sibling_of(name)
            if sib is None:
                commit.append(pr)                                   # a stop with one side only
            elif sib in positions and positions[sib]['source'] != 'approx':
                if dist_xy(pr['st']['xy'], xy_of(positions[sib])) <= 150:
                    commit.append(pr)                               # faces its already placed other side
            elif sib in proposals:
                if dist_xy(pr['st']['xy'], proposals[sib]['st']['xy']) <= 150:
                    commit.append(pr)                               # both sides proposed, facing each other
                elif rnd >= 1 and pr['delta'] < proposals[sib]['delta']:
                    commit.append(pr)                               # they disagree: the better fit first, the other side follows it
            elif rnd >= 2:
                commit.append(pr)                                   # the other side has no OSM point at all
        taken = set()
        done = 0
        for pr in sorted(commit, key=lambda x: x['delta']):
            st = pr['st']
            if st['id'] in used_nodes or st['id'] in taken or pr['name'] in positions:
                continue
            taken.add(st['id'])
            used_nodes.add(st['id'])
            done += 1
            positions[pr['name']] = {'lat': st['lat'], 'lon': st['lon'], 'source': 'osm', 'match': 'order', 'osm_id': st['id'], 'osm_name': st['name'],
                                     'osm_ref': st['ref'], 'right_side': True,
                                     'detail': 'OSM stop point %s, on the route between %s and %s%s; its OSM name is %s' % (
                                         st['id'], pr['between'][0], pr['between'][1], ' and part of this line\'s OSM route' if pr['member'] else '',
                                         '"%s"' % st['name'] if st['name'] else 'empty')}
            log['order'].append({'stop': pr['name'], 'line': pr['job']['line'], 'osm_id': st['id'], 'osm_name': st['name'], 'member': pr['member'],
                                 'evidence': pr['how'], 'off_expected_m': round(pr['delta']), 'round': rnd})
        if not done and rnd >= 2:
            break

    # ---- terminus joins: stops with no position at the very end of one direction and the very start of the
    # line's other direction lie on the turn between the two; place them along that turn.
    by_line = defaultdict(list)
    for job in jobs:
        by_line[job['line']].append(job)
    joins = []
    for line, lj in by_line.items():
        for ja in lj:
            for jb in lj:
                if ja is jb and len(lj) > 1:
                    continue
                tail = []
                for n in reversed(ja['names']):
                    if n in positions:
                        break
                    tail.insert(0, n)
                head = []
                for n in jb['names']:
                    if n in positions:
                        break
                    head.append(n)
                if not tail and not head:
                    continue
                la = next((n for n in reversed(ja['names']) if n in positions), None)
                fb = next((n for n in jb['names'] if n in positions), None)
                if la is None or fb is None:
                    continue
                mid = tail + [n for n in head if n not in tail]
                joins.append({'line': line, 'ref': ja['ref'], 'dir': 'turn %s>%s' % (ja['dir'], jb['dir']), 'names': [la] + mid + [fb],
                              'direction': {'tables': [], 'stops': [{'name': n} for n in [la] + mid + [fb]]}})

    # ---- pass 2b: approximation rules for the rest
    for job in joins + jobs:
        tr = trace_located(job)
        if tr is None:
            for n in job['names']:
                if n not in positions:
                    log['approx'].append({'stop': n, 'line': job['line'], 'rule': 'unplaced'})
            continue
        pts, cum, loc, chosen = tr
        if len(pts) < 2 or cum[-1] < 5:
            continue                      # a turn that starts and ends at the same point: nothing to place along
        for i0, miss, i1 in gaps(job, loc):
            if i0 is None or i1 is None:
                for k in miss:
                    log['approx'].append({'stop': job['names'][k], 'line': job['line'], 'rule': 'unplaced', 'detail': 'outside the located part of the route'})
                continue
            s0, s1 = loc[i0], loc[i1]
            exp = expected(job, loc, i0, miss, i1, pts, cum)
            placed = []
            for n, k in enumerate(miss):
                name = job['names'][k]
                e = exp[n]
                between = (job['names'][i0], job['names'][i1])
                if e['how'] == 'sibling':
                    rule, detail = 'opposite', 'across the road from %s' % e['sib']
                elif e['how'] == 'street':
                    rule = 'street'
                    detail = ('on %s, where the route runs along it (%d m); position along it from the printed times' if e['timing']
                              else 'middle of the route\'s run along %s (%d m)') % (e['part'], round(e['hi'] - e['lo']))
                elif e['how'] == 'timing':
                    rule, detail = 'timing', 'placed along the route between %s and %s in proportion to the printed times' % between
                else:
                    rule, detail = 'interpolated', 'evenly spaced along the route between %s and %s' % between
                sib = sibling_of(name)
                if e['how'] != 'sibling' and sib in positions:
                    # the other side was itself approximated a moment ago: keep the two facing each other
                    sx = to_xy(positions[sib]['lon'], positions[sib]['lat'])
                    best = None
                    for q in range(len(pts) - 1):
                        if cum[q + 1] < s0 or cum[q] > s1:
                            continue
                        t, pq, d = project_on_segment(sx, pts[q], pts[q + 1])
                        if d <= 120 and (best is None or d < best[1]):
                            best = (cum[q] + t * (cum[q + 1] - cum[q]), d)
                    if best:
                        e['s'] = best[0]
                        rule, detail = 'opposite', 'across the road from %s, which is itself approximate' % sib
                placed.append([k, name, e['s'], rule, detail])
            lo = s0
            for item in placed:              # keep the order of the timetable
                item[2] = max(item[2], lo + 10)
                item[2] = min(item[2], s1 - 5)
                lo = item[2]
            for k, name, s, rule, detail in placed:
                lon, lat = to_lonlat(*right_offset(pts, s))
                positions[name] = {'lat': lat, 'lon': lon, 'source': 'approx', 'rule': rule, 'detail': detail}
                log['approx'].append({'stop': name, 'line': job['line'], 'rule': rule})

    # ---- pass 3: final paths through every placed stop
    shapes = {}
    for job in jobs:
        tr = trace_located(job)
        names = [n for n in job['names'] if n in positions]
        if tr is None:
            log['no_path'].append({'line': job['line'], 'dir': job['dir'], 'pass': 3})
            pts = [to_xy(positions[n]['lon'], positions[n]['lat']) for n in names]
            dists = [0.0]
            for a, b in zip(pts, pts[1:]):
                dists.append(dists[-1] + dist_xy(a, b))
            wrong = []
        else:
            pts, cum, loc, chosen = tr
            dists = [loc[i] for i in sorted(loc)]
            wrong = [n for n, c in zip(names, chosen) if not c['right']]
            for k, c in enumerate(chosen):
                if c.get('bridged'):
                    log['bridged'].append({'line': job['line'], 'dir': job['dir'], 'from': names[k - 1], 'to': names[k]})
        ll = [to_lonlat(*p) for p in simplify(pts, 1.5)]
        shapes['%s:%s' % (job['line'], job['dir'])] = {
            'points': [[round(lat, 6), round(lon, 6)] for lon, lat in ll],
            'stops': [[n, round(d, 1)] for n, d in zip(names, dists)],
            'length_m': round(dists[-1], 1) if dists else 0,
            'left_side_stops': wrong,
            'unplaced': [n for n in job['names'] if n not in positions],
        }

    # ---- ferry: terminals and the ferry route from OSM
    for job in ferries:
        for n in job['names']:
            if n in positions or n in manual:
                continue
            cands = [st for k in stop_keys(n) for st in by_key.get(k, ()) if st['kind'] == 'ferry']
            cands.sort(key=lambda st: 0 if any(r[2] == job['ref'] for r in st['rels']) else 1)
            if cands:
                st = cands[0]
                positions[n] = {'lat': st['lat'], 'lon': st['lon'], 'source': 'osm', 'match': 'name', 'osm_id': st['id'], 'osm_name': st['name'], 'osm_ref': st['ref']}
        names = [n for n in job['names'] if n in positions]
        if len(names) < 2:
            continue
        a = to_xy(positions[names[0]]['lon'], positions[names[0]]['lat'])
        b = to_xy(positions[names[-1]]['lon'], positions[names[-1]]['lat'])
        parts = [p for r in routes if r['route'] == 'ferry' and r['ref'] == job['ref'] for p in r['parts']][:]
        rel = next((r for r in routes if r['route'] == 'ferry' and r['ref'] == job['ref']), None)
        pts = chain_parts(rel['parts'], a) if rel else []
        if not pts or dist_xy(pts[-1], b) > 150:
            pts = [a, b]
        ll = [to_lonlat(*p) for p in simplify(pts, 1.5)]
        shapes['%s:%s' % (job['line'], job['dir'])] = {
            'points': [[round(lat, 6), round(lon, 6)] for lon, lat in ll],
            'stops': [[names[0], 0.0], [names[-1], round(polyline_length(pts), 1)]],
            'length_m': round(polyline_length(pts), 1), 'left_side_stops': [], 'unplaced': [n for n in job['names'] if n not in positions],
        }

    for name, p in positions.items():
        if p['source'] == 'osm':
            base, side = split_side(name)
            if side and p.get('osm_ref') in ('A', 'B') and p['osm_ref'] != side:
                log['osm_ref_differs'].append({'stop': name, 'osm_id': p['osm_id'], 'osm_ref': p['osm_ref']})
            if p.get('match') == 'name':
                log['matched'].append({'stop': name, 'osm_id': p['osm_id'], 'osm_name': p['osm_name']})

    # stops not found by name: OSM stop points nearby whose names look alike are listed as hints for checking
    log['similar'] = []
    for name, p in sorted(positions.items()):
        if p.get('match') == 'name' or p['source'] == 'manual':
            continue
        want = set(norm_key(split_side(name)[0], drop_stopwords=True).split()) - GENERIC_STREET_WORDS
        if not want:
            continue
        here = to_xy(p['lon'], p['lat'])
        for st in osm_stops:
            if st['kind'] != 'bus' or not st['name'] or st['id'] == p.get('osm_id'):
                continue
            d = dist_xy(here, st['xy'])
            if d > 400:
                continue
            have = set(norm_key(split_side(st['name'])[0], drop_stopwords=True).split())
            common = want & have
            if len(common) >= 2 or (len(want) == 1 and common):
                log['similar'].append({'stop': name, 'osm_id': st['id'], 'osm_name': st['name'], 'distance_m': round(d)})

    out = {}
    for n, p in sorted(positions.items()):
        q = {k: v for k, v in p.items() if k != 'right_side'}
        q['lat'] = round(q['lat'], 6)
        q['lon'] = round(q['lon'], 6)
        out[n] = q
    # An entry marked "keep": true in the stored file was decided by hand there (its "detail" says why): it is not recomputed.
    prev_path = os.path.join(SRC, 'stop_positions.json')
    if os.path.exists(prev_path):
        for n, q in json.load(open(prev_path, encoding='utf-8')).items():
            if q.get('keep') and n in out:
                out[n] = q
    with open(os.path.join(SRC, 'stop_positions.json'), 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join(' %s: %s' % (json.dumps(n, ensure_ascii=False), json.dumps(p, ensure_ascii=False)) for n, p in out.items()) + '\n}\n')
    # Paths that were traced through the positions the site uses (--paths-only) stay that way: they are traced
    # again below, after the new files are written.
    keep_path = os.path.join(SRC, 'shapes.json')
    sticky = set()
    if os.path.exists(keep_path):
        sticky = {k.split(':')[0] for k, v in json.load(open(keep_path, encoding='utf-8')).items() if v.get('traced_through')}
    write_shapes(shapes)
    json.dump(log, open(os.path.join(SRC, 'placement_log.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    c = lambda f: sum(1 for p in out.values() if f(p))
    print('placed %d stops: %d by name in OSM, %d by order on the route, %d approximate, %d manual' % (
        len(out), c(lambda p: p.get('match') == 'name'), c(lambda p: p.get('match') == 'order'), c(lambda p: p['source'] == 'approx'), c(lambda p: p['source'] == 'manual')))
    for k in ('conflicts', 'wrong_side', 'no_path', 'osm_ref_differs', 'bridged'):
        print(' %s: %d' % (k, len(log[k])))
    if sticky:
        print('tracing again through the positions the site uses: line(s) %s' % ', '.join(sorted(sticky)))
        retrace_paths(g, sticky)


if __name__ == '__main__':
    main()
