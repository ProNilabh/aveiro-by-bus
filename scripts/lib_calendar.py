"""Day types ("services") used by the timetables, turned into concrete dates.

Every timetable table has a printed day type (e.g. "DIAS ÚTEIS"); some cells carry a
footnote that narrows it (e.g. school days only). Here each combination becomes a
service with an explicit set of dates inside the feed window from data/source/calendar.json.
Standard library only.
"""
import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# Printed day types -> group code. The key is matched after upper-casing and removing a trailing '*'.
DAY_TYPES = {
    'DIAS ÚTEIS': 'WD',
    'DIAS ÚTEIS | WORKING DAYS': 'WD',
    'DIAS ÚTEIS (EXCETO AGOSTO)': 'WD_XAUG',
    'FIM-DE-SEMANA E FERIADOS': 'WE',
    'SÁBADOS, DOMINGOS E FERIADOS | SATURDAYS, SUNDAYS AND PUBLIC HOLIDAYS': 'WE',
    'DOMINGOS OU 2.ª FEIRA SE FERIADO': 'SUN_ACAD',
}

GROUPS = {
    'WD': {'pt': 'Dias úteis', 'en': 'Weekdays', 'order': 1},
    'WD_XAUG': {'pt': 'Dias úteis (exceto agosto)', 'en': 'Weekdays (except August)', 'order': 1},
    'WE': {'pt': 'Fim de semana e feriados', 'en': 'Weekends and public holidays', 'order': 2},
    'SUN_ACAD': {'pt': 'Domingos ou 2.ª feira se feriado', 'en': 'Sundays, or Monday if it is a public holiday', 'order': 3},
}

# Footnote letters used in the source files (suffix on a time, e.g. "07:45j").
NOTES = {
    'e': {'pt': 'Escolar – período coincidente com o calendário escolar em vigor',
          'en': 'School days only (runs while the school calendar is in session)', 'short_pt': 'Escolar', 'short_en': 'School days'},
    'j': {'pt': 'Realiza-se apenas do início da época escolar até 30 de junho',
          'en': 'Runs only from the start of the school year until 30 June', 'short_pt': 'Até 30 jun', 'short_en': 'Until 30 Jun'},
    'q': {'pt': 'Escolar 4.ª e 6.ª feira – realiza-se à 4.ª e 6.ª feira no período coincidente com o calendário escolar em vigor',
          'en': 'School days, Wednesdays and Fridays only', 'short_pt': 'Escolar 4.ª/6.ª', 'short_en': 'School Wed/Fri'},
    't': {'pt': 'Escolar 2.ª, 3.ª e 5.ª feira – realiza-se à 2.ª, 3.ª e 5.ª feira no período coincidente com o calendário escolar em vigor',
          'en': 'School days, Mondays, Tuesdays and Thursdays only', 'short_pt': 'Escolar 2.ª/3.ª/5.ª', 'short_en': 'School Mon/Tue/Thu'},
    'ne': {'pt': 'Só fora do período escolar (nos dias escolares o serviço inclui mais paragens)',
           'en': 'Outside school days only (on school days this service calls at more stops)', 'short_pt': 'Fora do período escolar', 'short_en': 'Non-school days'},
    'nj': {'pt': 'Só de 1 de julho até ao início da época escolar',
           'en': 'Only from 1 July until the start of the school year', 'short_pt': 'Jul–set', 'short_en': 'Jul–Sep'},
    'a': {'pt': 'Realiza-se no período entre o 2.º domingo de setembro e até 30 de junho',
          'en': 'Runs only between the 2nd Sunday of September and 30 June', 'short_pt': 'Set–jun', 'short_en': 'Sep–Jun'},
}
GROUP_NOTE = {'SUN_ACAD': 'a'}


def d(s):
    return dt.date.fromisoformat(s)


def daterange(a, b):
    x = a
    while x <= b:
        yield x
        x += dt.timedelta(days=1)


def easter(year):
    """Gregorian Easter Sunday (anonymous / Meeus algorithm)."""
    a = year % 19
    b, c = divmod(year, 100)
    dd, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - dd - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return dt.date(year, month, day)


def expected_holidays(year):
    """Portugal's 13 mandatory national holidays + Aveiro's municipal holiday, computed independently."""
    e = easter(year)
    fixed = [(1, 1), (4, 25), (5, 1), (5, 12), (6, 10), (8, 15), (10, 5), (11, 1), (12, 1), (12, 8), (12, 25)]
    out = {dt.date(year, m, day) for m, day in fixed}
    out |= {e - dt.timedelta(days=2), e, e + dt.timedelta(days=60)}
    return out


def second_sunday_of_september(year):
    x = dt.date(year, 9, 1)
    while x.weekday() != 6:
        x += dt.timedelta(days=1)
    return x + dt.timedelta(days=7)


class Calendar:
    def __init__(self, path=None):
        path = path or os.path.join(ROOT, 'data', 'source', 'calendar.json')
        self.raw = json.load(open(path, encoding='utf-8'))
        self.start = d(self.raw['feed_start_date'])
        self.end = d(self.raw['feed_end_date'])
        self.holidays = {d(h['date']): h for h in self.raw['holidays']}
        self.days = list(daterange(self.start, self.end))
        self.school = set()
        self.to_june = set()
        for sy in self.raw['school_years']:
            for a, b in sy['terms']:
                self.school |= set(daterange(d(a), d(b)))
            for a, b in sy.get('breaks', []):
                self.school -= set(daterange(d(a), d(b)))
            self.to_june |= set(daterange(d(sy['first_day']), d(sy['june_30'])))
        self.sunday_seasons = [(d(s['start']), d(s['end'])) for s in self.raw['sunday_evening_seasons']]
        self._cache = {}

    def is_holiday(self, x):
        return x in self.holidays

    def weekdays(self):
        return {x for x in self.days if x.weekday() < 5 and x not in self.holidays}

    def base(self, group):
        if group == 'WD':
            return self.weekdays()
        if group == 'WD_XAUG':
            return {x for x in self.weekdays() if x.month != 8}
        if group == 'WE':
            return {x for x in self.days if x.weekday() >= 5 or x in self.holidays}
        if group == 'SUN_ACAD':
            out = set()
            for x in self.days:
                if not any(a <= x <= b for a, b in self.sunday_seasons):
                    continue
                nxt = x + dt.timedelta(days=1)
                prv = x - dt.timedelta(days=1)
                if x.weekday() == 6 and nxt not in self.holidays:
                    out.add(x)                      # an ordinary Sunday
                elif x.weekday() == 0 and x in self.holidays:
                    out.add(x)                      # Monday holiday: runs on the Monday instead of the Sunday
            return out
        raise KeyError(group)

    def dates(self, group, note=''):
        key = (group, note)
        if key in self._cache:
            return self._cache[key]
        b = self.base(group)
        school = b & self.school
        if note == '':
            out = b
        elif note == 'e':
            out = school
        elif note == 'ne':
            out = b - self.school
        elif note == 'j':
            out = b & self.to_june
        elif note == 'nj':
            out = b - self.to_june
        elif note == 'q':
            out = {x for x in school if x.weekday() in (2, 4)}
        elif note == 't':
            out = {x for x in school if x.weekday() in (0, 1, 3)}
        elif note == 'a':
            out = b
        else:
            raise KeyError(note)
        self._cache[key] = out
        return out


def service_id(group, note=''):
    return group if not note or note == GROUP_NOTE.get(group) else '%s_%s' % (group, note.upper())


def encode_gtfs(dates, start, end):
    """Turn a date set into (weekday flags, added dates, removed dates) the GTFS way."""
    by_wd = {i: [] for i in range(7)}
    for x in daterange(start, end):
        by_wd[x.weekday()].append(x)
    flags = []
    for i in range(7):
        on = sum(1 for x in by_wd[i] if x in dates)
        flags.append(1 if by_wd[i] and on * 2 > len(by_wd[i]) else 0)
    added = sorted(x for x in dates if not flags[x.weekday()])
    removed = sorted(x for x in daterange(start, end) if flags[x.weekday()] and x not in dates)
    return flags, added, removed
