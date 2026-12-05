"""Stop-name helpers shared by the data scripts (standard library only)."""
import re
import unicodedata

SIDE_RE = re.compile(r'^(.*?)(?:\s+-)?\s+([AB])$')

# Abbreviations used on the timetables -> full words, applied on accent-stripped lowercase tokens.
ABBREV = {
    'r': 'rua', 'av': 'avenida', 'qta': 'quinta', 'qt': 'quinta', 'trav': 'travessa', 'tv': 'travessa',
    'dr': 'doutor', 's': 'sao', 'sra': 'senhora', 'sr': 'senhora', 'gen': 'general', 'eng': 'engenheiro',
    'urb': 'urbanizacao', 'pct': 'praceta', 'd': 'dom', 'esc': 'escola', 'cruz': 'cruzamento',
    'c': 'centro', 'n': 'nossa', 'l': 'lourenco', 'j': 'jaime', 'g': 'gomes', 'f': 'freguesia',
    'st': 'santo', 'sta': 'santa', 'prof': 'professor', 'cap': 'capitao', 'alm': 'almirante', 'cons': 'conselheiro',
    't': 'terminal', 'lg': 'largo', 'pc': 'praca', 'pr': 'praca',
}


def strip_accents(s):
    s = s.replace('ª', 'a').replace('º', 'o')
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


def split_side(name):
    """'Forca - Túnel B' -> ('Forca - Túnel', 'B'); 'Escola nº1 - A' -> ('Escola nº1', 'A'); 'Bica' -> ('Bica', '')."""
    m = SIDE_RE.match(name.strip())
    if m:
        return m.group(1).strip(), m.group(2)
    return name.strip(), ''


def slug(name):
    s = strip_accents(name).lower()
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return s


def tokens(name, expand=True):
    """Normalised word list: accents removed, lowercase, punctuation dropped, abbreviations expanded."""
    s = strip_accents(name).lower()
    s = s.replace('/', ' / ')
    s = re.sub(r"[.,;:()\[\]'’\"]", ' ', s)
    s = s.replace('-', ' ')
    out = []
    for t in s.split():
        if t == '/':
            out.append('/')
            continue
        if expand and t in ABBREV:
            t = ABBREV[t]
        out.append(t)
    return out


STOPWORDS = {'de', 'da', 'do', 'das', 'dos', 'e', 'a', 'o'}


def norm_key(name, expand=True, drop_stopwords=False):
    toks = [t for t in tokens(name, expand) if t != '/']
    if drop_stopwords:
        toks = [t for t in toks if t not in STOPWORDS]
    return ' '.join(toks)


def load_official(path):
    """Read official_stop_names.txt -> ordered list of stop names (the part after '## Stops')."""
    names, on = [], False
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('## Stops'):
            on = True
            continue
        if not on or not line.strip() or line.startswith('#'):
            continue
        line = re.sub(r'\s*\[parish:.*?\]\s*$', '', line).strip()
        names.append(line)
    return names


def official_lookup(official):
    """Dictionaries to resolve a printed name to the official spelling."""
    exact = {n: n for n in official}
    by_key = {}
    for n in official:
        by_key.setdefault(norm_key(n), []).append(n)
    by_base_key = {}
    for n in official:
        b, s = split_side(n)
        by_base_key.setdefault(norm_key(b), []).append(n)
    return exact, by_key, by_base_key


def resolve_official(printed, official, lookups=None):
    """Return (official_name, how). how: 'exact' | 'normalised' | 'base+side' | None.
    'base+side': the official list has the base name but not this A/B side (side kept from the timetable)."""
    exact, by_key, by_base_key = lookups or official_lookup(official)
    p = ' '.join(printed.split())
    if p in exact:
        return p, 'exact'
    k = norm_key(p)
    if k in by_key and len(by_key[k]) == 1:
        return by_key[k][0], 'normalised'
    base, side = split_side(p)
    if side:
        # same base present with the other side, or without side
        cands = by_base_key.get(norm_key(base), [])
        for c in cands:
            cb, cs = split_side(c)
            if cs == side:
                return c, 'normalised'
        if cands:
            cb, cs = split_side(cands[0])
            sep = ' - ' if re.search(r'\s-\s[AB]$', cands[0]) else ' '
            return cb + sep + side, 'base+side'
    else:
        cands = by_base_key.get(k, [])
        if len(cands) == 1:
            return cands[0], 'normalised'
    return None, None
