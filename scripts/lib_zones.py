"""Where Zone 1 meets Zone 2 on the map: a line worked out from the stops.

Aveirobus publishes the fare zone of every stop (the Z1/Z2 markers of the timetables) but no map of the
zones with real coordinates: its network map is a diagram. The site therefore colours each stop by its own
zone, which is exact, and draws one helper line between the zones, which is not official:

    the line runs halfway between the nearest Zone 1 stop and the nearest Zone 2 stop.

Every stop is on its own side of that line by construction. Far from any stop the line would mean nothing,
so it is drawn only where the nearest stop of each zone is at most MAX_M away.

How: for every pair (a in Zone 1, b in Zone 2) the points at the same distance from both lie on a straight
line (the perpendicular bisector of a-b). The piece of it where no third stop is nearer than a and b is a piece
of the zone edge. The pieces meet end to end and are joined into lines.

Standard library only.
"""
import math

R_EARTH = 6371008.8
MAX_M = 1200.0             # the edge is drawn only where the nearest stop of each zone is within this distance
JOIN_M = 0.5               # two piece ends closer than this are the same point
ROUND_M = 40.0             # corners of the line are rounded off over at most this distance on each side
PAIR_M = 1000.0            # the check looks at every pair of stops in different zones that are closer than this


def round_corners(chain, radius=ROUND_M, steps=4):
    """Round the corners of a line given in metres. The line stays within radius / 2 of the sharp one."""
    if len(chain) < 3 or radius <= 0:
        return list(chain)
    closed = math.hypot(chain[0][0] - chain[-1][0], chain[0][1] - chain[-1][1]) <= JOIN_M
    pts = list(chain[:-1]) if closed else list(chain)
    n = len(pts)
    out = []
    for i in range(n):
        v = pts[i]
        if not closed and i in (0, n - 1):
            out.append(v)
            continue
        p, q = pts[(i - 1) % n], pts[(i + 1) % n]
        a, b = math.hypot(p[0] - v[0], p[1] - v[1]), math.hypot(q[0] - v[0], q[1] - v[1])
        r = min(radius, a / 2, b / 2)
        if r < 1:
            out.append(v)
            continue
        s = (v[0] + (p[0] - v[0]) * r / a, v[1] + (p[1] - v[1]) * r / a)
        e = (v[0] + (q[0] - v[0]) * r / b, v[1] + (q[1] - v[1]) * r / b)
        for k in range(steps + 1):
            t = k / steps
            out.append(((1 - t) ** 2 * s[0] + 2 * t * (1 - t) * v[0] + t * t * e[0], (1 - t) ** 2 * s[1] + 2 * t * (1 - t) * v[1] + t * t * e[1]))
    if closed:
        out.append(out[0])
    return out


def _project(stops):
    """(id, zone, lat, lon) -> local metres around the middle of the stops."""
    lat0 = sum(s[2] for s in stops) / len(stops)
    lon0 = sum(s[3] for s in stops) / len(stops)
    k = math.cos(math.radians(lat0))
    pts = [(math.radians(s[3] - lon0) * R_EARTH * k, math.radians(s[2] - lat0) * R_EARTH) for s in stops]

    def back(x, y):
        return (lat0 + math.degrees(y / R_EARTH), lon0 + math.degrees(x / (R_EARTH * k)))
    return pts, back


def zone_edge(stops, inner='Z1', outer='Z2', max_m=MAX_M, round_m=ROUND_M):
    """stops: iterable of (stop_id, zone, lat, lon). Returns (lines, info).

    lines: [[(lat, lon), ...], ...]   info: what was done, for the report and the checks.
    """
    stops = [s for s in stops if s[1] in (inner, outer) and s[2] is not None and s[3] is not None]
    # two stops on exactly the same spot count once (same zone) or cannot be separated (different zones)
    seen, uniq, clash = {}, [], []
    for s in stops:
        key = (round(s[2], 7), round(s[3], 7))
        if key in seen:
            if seen[key][1] != s[1]:
                clash.append((seen[key][0], s[0]))
            continue
        seen[key] = s
        uniq.append(s)
    stops = uniq
    info = {'inner': inner, 'outer': outer, 'max_m': max_m, 'round_m': round_m, 'stops': len(stops), 'same_spot_other_zone': clash, 'pieces': 0, 'lines': 0, 'length_m': 0}
    A = [i for i, s in enumerate(stops) if s[1] == inner]
    B = [i for i, s in enumerate(stops) if s[1] == outer]
    if not A or not B:
        return [], info
    pts, back = _project(stops)
    reach = 2 * max_m
    pieces = []
    for a in A:
        ax, ay = pts[a]
        # every stop that could matter for a piece between a and some b: within 2 x max_m of a, nearest first
        near = sorted((math.hypot(px - ax, py - ay), i) for i, (px, py) in enumerate(pts) if i != a and abs(px - ax) <= reach and abs(py - ay) <= reach)
        near = [(d, i) for d, i in near if d <= reach]
        for dab, b in near:
            if stops[b][1] != outer or dab <= 0:
                continue
            bx, by = pts[b]
            mx, my = (ax + bx) / 2, (ay + by) / 2
            ux, uy = -(by - ay) / dab, (bx - ax) / dab          # unit vector along the bisector
            half = dab / 2
            if half > max_m:
                continue
            span = math.sqrt(max_m * max_m - half * half)       # |t| <= span keeps the piece within max_m of a and b
            lo, hi = -span, span
            for _, c in near:
                if c == b:
                    continue
                cx, cy = pts[c]
                # p(t) = m + t u. Stop c is nearer than a where  2 t (u . (c - a)) > |c - m|^2 - half^2
                den = 2 * (ux * (cx - ax) + uy * (cy - ay))
                num = (cx - mx) ** 2 + (cy - my) ** 2 - half * half
                if abs(den) < 1e-9:
                    if num < 0:
                        lo, hi = 1.0, 0.0                        # c is nearer everywhere on this bisector
                        break
                    continue
                t = num / den
                if den > 0:
                    hi = min(hi, t)
                else:
                    lo = max(lo, t)
                if hi - lo <= 1e-6:
                    break
            if hi - lo > 1e-6:
                pieces.append(((mx + lo * ux, my + lo * uy), (mx + hi * ux, my + hi * uy)))
    info['pieces'] = len(pieces)

    # join the pieces end to end
    def key(p):
        return (round(p[0] / JOIN_M), round(p[1] / JOIN_M))
    ends = {}
    for k, (p, q) in enumerate(pieces):
        for e, pt in ((0, p), (1, q)):
            kx, ky = key(pt)
            ends.setdefault((kx, ky), []).append((k, e))

    def partner(k, e):
        """Another piece that ends where end e of piece k is."""
        px, py = pieces[k][e]
        kx, ky = key((px, py))
        best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for k2, e2 in ends.get((kx + dx, ky + dy), []):
                    if k2 == k or used[k2]:
                        continue
                    qx, qy = pieces[k2][e2]
                    d = math.hypot(qx - px, qy - py)
                    if d <= JOIN_M and (best is None or d < best[0]):
                        best = (d, k2, e2)
        return best

    used = [False] * len(pieces)
    lines = []
    for k0 in range(len(pieces)):
        if used[k0]:
            continue
        used[k0] = True
        chain = [pieces[k0][0], pieces[k0][1]]
        for forward in (True, False):
            k, e = k0, (1 if forward else 0)
            while True:
                nxt = partner(k, e)
                if not nxt:
                    break
                _, k2, e2 = nxt
                used[k2] = True
                other = pieces[k2][1 - e2]
                if forward:
                    chain.append(other)
                else:
                    chain.insert(0, other)
                k, e = k2, 1 - e2
        lines.append(chain)
    lines.sort(key=lambda c: -sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(c, c[1:])))
    info['lines'] = len(lines)
    info['length_m'] = int(round(sum(math.hypot(q[0] - p[0], q[1] - p[1]) for c in lines for p, q in zip(c, c[1:]))))
    info['line_lengths_m'] = [int(round(sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(c, c[1:])))) for c in lines]
    info['corners'] = sum(max(0, len(c) - 2) for c in lines)
    return [[back(x, y) for x, y in round_corners(c, round_m)] for c in lines], info


def check_edge(stops, lines, inner='Z1', outer='Z2', max_m=MAX_M, step_m=25.0, pair_m=PAIR_M):
    """Measure a drawn edge against its own rule. Returns a dict (all distances in metres).

    worst_gap     along the line, the largest difference between the distance to the nearest inner stop and to the
                  nearest outer stop (0 = exactly halfway; rounded corners add up to the rounding distance)
    farthest      along the line, the largest distance to the nearest stops (the rule says: at most max_m)
    nearest_stop  how close the line comes to any stop, and at which stop
    unseparated   pairs of stops in different zones, closer than pair_m, that do not have the line between them
    pairs         how many such pairs were looked at
    """
    stops = [s for s in stops if s[1] in (inner, outer) and s[2] is not None and s[3] is not None]
    res = {'worst_gap': 0.0, 'farthest': 0.0, 'nearest_stop': None, 'unseparated': [], 'pairs': 0, 'samples': 0}
    if not stops or not lines:
        return res
    lat0 = sum(s[2] for s in stops) / len(stops)
    lon0 = sum(s[3] for s in stops) / len(stops)
    k = math.cos(math.radians(lat0))

    def xy(lat, lon):
        return (math.radians(lon - lon0) * R_EARTH * k, math.radians(lat - lat0) * R_EARTH)
    P = [(xy(s[2], s[3]), s) for s in stops]
    PA = [(p, s) for p, s in P if s[1] == inner]
    PB = [(p, s) for p, s in P if s[1] == outer]
    segs = []
    for line in lines:
        pts = [xy(la, lo) for la, lo in line]
        segs.extend(zip(pts, pts[1:]))

    nearest = None
    for (x1, y1), (x2, y2) in segs:
        length = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(math.ceil(length / step_m)))
        for i in range(steps + 1):
            f = i / steps
            x, y = x1 + (x2 - x1) * f, y1 + (y2 - y1) * f
            da, sa = min((math.hypot(p[0] - x, p[1] - y), s[0]) for p, s in PA)
            db, sb = min((math.hypot(p[0] - x, p[1] - y), s[0]) for p, s in PB)
            res['worst_gap'] = max(res['worst_gap'], abs(da - db))
            res['farthest'] = max(res['farthest'], min(da, db))
            d, sid = (da, sa) if da <= db else (db, sb)
            if nearest is None or d < nearest[1]:
                nearest = (sid, d)
            res['samples'] += 1
    res['nearest_stop'] = nearest

    def crosses(p, q, a, b):
        def side(u, v, w):
            return (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
        return (side(a, b, p) > 0) != (side(a, b, q) > 0) and (side(p, q, a) > 0) != (side(p, q, b) > 0)
    for pa, sa in PA:
        for pb, sb in PB:
            if abs(pa[0] - pb[0]) > pair_m or abs(pa[1] - pb[1]) > pair_m or math.hypot(pa[0] - pb[0], pa[1] - pb[1]) > pair_m:
                continue
            res['pairs'] += 1
            x0, x1 = min(pa[0], pb[0]), max(pa[0], pb[0])
            y0, y1 = min(pa[1], pb[1]), max(pa[1], pb[1])
            c = 0
            for a, b in segs:
                if max(a[0], b[0]) < x0 or min(a[0], b[0]) > x1 or max(a[1], b[1]) < y0 or min(a[1], b[1]) > y1:
                    continue
                if crosses(pa, pb, a, b):
                    c += 1
            if c % 2 == 0:
                res['unseparated'].append((sa[0], sb[0], c))
    return res
