"""Small geometry helpers (standard library only). Coordinates are (lon, lat) unless stated."""
import math

LAT0, LON0 = 40.64, -8.65
KX = 111320.0 * math.cos(math.radians(LAT0))
KY = 110574.0


def to_xy(lon, lat):
    """Local flat projection in metres, good to well under 1 m across the Aveiro area."""
    return ((lon - LON0) * KX, (lat - LAT0) * KY)


def to_lonlat(x, y):
    return (x / KX + LON0, y / KY + LAT0)


def haversine_m(lon1, lat1, lon2, lat2):
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def dist_xy(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def project_on_segment(p, a, b):
    """Closest point to p on segment a-b. Returns (t in [0,1], (x, y), distance)."""
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return 0.0, a, dist_xy(p, a)
    t = ((p[0] - ax) * dx + (p[1] - ay) * dy) / l2
    t = max(0.0, min(1.0, t))
    q = (ax + t * dx, ay + t * dy)
    return t, q, dist_xy(p, q)


def side_of(p, a, b):
    """> 0 if p is to the LEFT of the direction a->b, < 0 if to the RIGHT (x east, y north)."""
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def polyline_length(pts):
    return sum(dist_xy(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def locate_on_polyline(p, pts):
    """Closest point on a polyline. Returns (distance_along, (x, y), offset_distance, segment_index)."""
    best = None
    acc = 0.0
    for i in range(len(pts) - 1):
        t, q, d = project_on_segment(p, pts[i], pts[i + 1])
        seg = dist_xy(pts[i], pts[i + 1])
        if best is None or d < best[2]:
            best = (acc + t * seg, q, d, i)
        acc += seg
    return best


def point_at(pts, s):
    """Point at distance s along a polyline, plus the unit direction there."""
    acc = 0.0
    for i in range(len(pts) - 1):
        seg = dist_xy(pts[i], pts[i + 1])
        if seg == 0:
            continue
        if acc + seg >= s:
            t = (s - acc) / seg
            x = pts[i][0] + t * (pts[i + 1][0] - pts[i][0])
            y = pts[i][1] + t * (pts[i + 1][1] - pts[i][1])
            return (x, y), ((pts[i + 1][0] - pts[i][0]) / seg, (pts[i + 1][1] - pts[i][1]) / seg)
        acc += seg
    a, b = pts[-2], pts[-1]
    seg = dist_xy(a, b) or 1.0
    return pts[-1], ((b[0] - a[0]) / seg, (b[1] - a[1]) / seg)


def simplify(pts, tol):
    """Douglas-Peucker on xy points."""
    if len(pts) < 3:
        return list(pts)
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        best, bi = 0.0, None
        for k in range(i + 1, j):
            _, _, d = project_on_segment(pts[k], pts[i], pts[j])
            if d > best:
                best, bi = d, k
        if bi is not None and best > tol:
            keep[bi] = True
            stack.append((i, bi))
            stack.append((bi, j))
    return [p for p, k in zip(pts, keep) if k]


def stops_off_route(stops, trips, stop_times, shapes, limit=25.0):
    """Where a drawn route does not reach a stop it calls at.

    All four arguments are rows of the GTFS files as dicts (stops.txt, trips.txt, stop_times.txt, shapes.txt).
    A call's place on the route is the point of its trip's shape at the call's shape_dist_traveled.
    -> list of (route_id, direction_id, stop_name, metres), one per stop and direction, largest distance first,
    for the calls whose place on the route is more than `limit` metres from the stop itself."""
    from bisect import bisect_left
    pos = {}
    for r in stops:
        if r.get('stop_lat') and r.get('stop_lon'):
            pos[r['stop_id']] = (r['stop_name'], to_xy(float(r['stop_lon']), float(r['stop_lat'])))
    by_shape = {}
    for r in shapes:
        by_shape.setdefault(r['shape_id'], []).append((int(r['shape_pt_sequence']), float(r['shape_dist_traveled']),
                                                      to_xy(float(r['shape_pt_lon']), float(r['shape_pt_lat']))))
    geo = {}
    for sid, rows in by_shape.items():
        rows.sort()
        geo[sid] = ([x[1] for x in rows], [x[2] for x in rows])
    trip = {t['trip_id']: t for t in trips}
    worst = {}
    for r in stop_times:
        t = trip.get(r['trip_id'])
        if not t or not t.get('shape_id') or r.get('shape_dist_traveled') in (None, '') or r['stop_id'] not in pos or t['shape_id'] not in geo:
            continue
        cum, pts = geo[t['shape_id']]
        d = float(r['shape_dist_traveled'])
        k = bisect_left(cum, d)
        if k <= 0:
            q = pts[0]
        elif k >= len(cum):
            q = pts[-1]
        else:
            span = cum[k] - cum[k - 1]
            f = (d - cum[k - 1]) / span if span else 0.0
            q = (pts[k - 1][0] + f * (pts[k][0] - pts[k - 1][0]), pts[k - 1][1] + f * (pts[k][1] - pts[k - 1][1]))
        name, xy = pos[r['stop_id']]
        off = dist_xy(xy, q)
        key = (t['route_id'], t['direction_id'], name)
        if off > limit and off > worst.get(key, 0.0):
            worst[key] = off
    return sorted(((k[0], k[1], k[2], round(v)) for k, v in worst.items()), key=lambda x: (-x[3], x[0], x[1], x[2]))
