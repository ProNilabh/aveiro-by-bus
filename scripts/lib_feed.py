"""The extract of the official GTFS feed that the site uses (standard library only).

The Câmara Municipal de Aveiro shared a GTFS export of the Aveirobus network made by the operator
(AVEIRO TRANSDEV) on 18 August 2026. scripts/import_feed.py compares that export with the timetable
transcriptions and keeps, in data/source/feed/, only what the site takes from it:

  about.json      where the export came from, its dates, and what was compared
  stops.json      official stop code -> [name in the export, latitude, longitude]
  positions.json  for every line direction, one entry per stop of the transcription:
                  [official stop code or null, name adopted from the export or null, variant, how]
                  (variant > 0: a second stop that carries the same official name, e.g. Patela A;
                   how: "trip" paired trips call there, "order" same place in the stop order, "name" same
                   name, "alias" the export has it under an older name: position to be confirmed)
  times.json      trip id -> {stop position: minutes}: the export's time at stops where the PDF prints none
  segments.json   line direction -> {"i-j": [[lat, lon], ...]}: the route between two consecutive calls
  log.json        everything that differed, for data/REPORT.md

The raw export is not kept in the repository. Without this folder the build falls back to
OpenStreetMap positions and estimated times, exactly as before.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FEED_DIR = os.path.join(ROOT, 'data', 'source', 'feed')

FILES = ('about', 'stops', 'positions', 'times', 'segments', 'log')


class Overlay:
    def __init__(self, folder=None, use=True):
        self.dir = folder or FEED_DIR
        self.present = bool(use) and os.path.exists(os.path.join(self.dir, 'positions.json'))
        for name in FILES:
            path = os.path.join(self.dir, name + '.json')
            data = {}
            if self.present and os.path.exists(path):
                with open(path, encoding='utf-8') as f:
                    data = json.load(f)
            setattr(self, name, data)

    def position(self, key, i):
        """-> (official stop code or None, adopted name or None, variant, how) for stop i of a line direction."""
        row = self.positions.get(key)
        if not row or i >= len(row) or not row[i]:
            return None, None, 0, None
        code, name, variant, how = (list(row[i]) + [None, None, 0, None])[:4]
        return code or None, name or None, int(variant or 0), how

    def stop(self, code):
        """-> (name, lat, lon) of an official stop code, or None."""
        s = self.stops.get(code) if code else None
        return (s[0], float(s[1]), float(s[2])) if s else None


def write(folder, name, data, compact=True):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + '.json')
    with open(path, 'w', encoding='utf-8') as f:
        if compact:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
        else:
            json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write('\n')
    return os.path.getsize(path)
