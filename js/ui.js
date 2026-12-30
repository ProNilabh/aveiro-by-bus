// Small DOM helpers, icons and formatters shared by the views.
import { t, tr, trKey, getLang, LANGS } from './i18n.js';
import { S, hm, agencyOf, agencyName, HOME } from './store.js';
import { FEEDBACK_URL, AUTHOR_URL } from './config.js';

export function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  if (attrs) {
    for (const k in attrs) {
      const v = attrs[k];
      if (v === null || v === undefined || v === false) continue;
      if (k === 'class') el.className = v;
      else if (k === 'html') el.innerHTML = v;
      else if (k === 'style' && typeof v === 'object') {
        for (const prop in v) { if (prop.startsWith('--')) el.style.setProperty(prop, v[prop]); else el.style[prop] = v[prop]; }
      }
      else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
      else if (k === 'dataset') Object.assign(el.dataset, v);
      else el.setAttribute(k, v === true ? '' : v);
    }
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  }
  return el;
}

const ICONS = {
  walk: '<circle cx="13" cy="4" r="2"/><path d="M13 8l-3 3v4m3-7l3 3 3 1m-6-4v5l3 3v5m-5-8l-1 4-3 4"/>',
  bus: '<rect x="4" y="3" width="16" height="15" rx="2"/><path d="M4 11h16M8 18v3m8-3v3"/><circle cx="8.5" cy="14.5" r=".8"/><circle cx="15.5" cy="14.5" r=".8"/>',
  ferry: '<path d="M3 15l2 5h14l2-5-9-3z"/><path d="M6 13V8h12v5M10 8V4h4v4"/>',
  swap: '<path d="M7 4v15m0 0l-4-4m4 4l4-4M17 20V5m0 0l-4 4m4-4l4 4"/>',
  locate: '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.2"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/>',
  star: '<path d="M12 3l2.7 5.9 6.3.7-4.7 4.3 1.3 6.3L12 17l-5.6 3.2 1.3-6.3L3 9.6l6.3-.7z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10l2 2M5 19l2-2M17 7l2-2"/>',
  moon: '<path d="M20 14.5A8 8 0 019.5 4 8 8 0 1020 14.5z"/>',
  chev: '<path d="M9 5l7 7-7 7"/>',
  back: '<path d="M15 5l-7 7 7 7"/>',
  ext: '<path d="M14 4h6v6m0-6L10 14M19 14v6H4V5h6"/>',
  warn: '<path d="M12 3l10 18H2z"/><path d="M12 10v5m0 2.5v.5"/>',
  x: '<path d="M5 5l14 14M19 5L5 19"/>',
  pin: '<path d="M12 21s7-6.2 7-11a7 7 0 10-14 0c0 4.8 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
  stop: '<path d="M12 3v18"/><circle cx="12" cy="7" r="3.2"/><circle cx="12" cy="17" r="3.2"/>',
  building: '<path d="M4 21V7l8-4 8 4v14M9 21v-5h6v5M8 10h2m4 0h2M8 13h2m4 0h2"/>',
  plan: '<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="M6 8.5V14a4 4 0 004 4h5.5"/>',
  lines: '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="8" cy="6" r="1.8"/><circle cx="15" cy="12" r="1.8"/><circle cx="10" cy="18" r="1.8"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-9.5v.5"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  map: '<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z"/><path d="M9 4v14m6-12v14"/>',
  turn: '<path d="M4.6 9.2a7.5 7.5 0 0 1 14.45-1.27"/><path d="M20 4.5l-.95 3.45-2.95-2.1"/><path d="M7 12.5h10V20H7z"/>',
  north: '<path d="M12 3l4.2 9H7.8z" fill="currentColor"/><path d="M7.8 12L12 21l4.2-9"/>',
  ticket: '<path d="M3 8a2 2 0 012-2h14a2 2 0 012 2v2a2 2 0 000 4v2a2 2 0 01-2 2H5a2 2 0 01-2-2v-2a2 2 0 000-4z"/><path d="M14 6.5v2m0 2.5v2m0 2.5v2"/>',
  near: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v9M7.5 12h9"/>',
  gear: '<path d="M4 7h9m5 0h2M4 17h3m5 0h8"/><circle cx="15.5" cy="7" r="2.5"/><circle cx="9.5" cy="17" r="2.5"/>',
  wheel: '<circle cx="10" cy="4" r="1.8"/><path d="M10 7.5v6.5h5.5l3 5.5"/><path d="M10 10h5"/><path d="M7 11.8a5 5 0 107.6 6"/>',
  bell: '<path d="M6 17V11a6 6 0 0112 0v6l2 2H4z"/><path d="M10 21.5h4"/>',
  layers: '<path d="M12 3.500l9 5-9 5-9-5z"/><path d="M4.500 12.700L12 17l7.500-4.300M4.500 16.700L12 21l7.500-4.300"/>',
  list: '<path d="M8 6h12M8 12h12M8 18h12"/><path d="M4 6h.5M4 12h.5M4 18h.5"/>',
};
export function icon(name, cls) {
  const s = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"${cls ? ` class="${cls}"` : ''}>${ICONS[name] || ''}</svg>`;
  const span = document.createElement('span');
  span.innerHTML = s;
  return span.firstChild;
}

// "Made by a master's student at the University of Aveiro." No name; the middle part is a link only if AUTHOR_URL is set.
export function madeBy() {
  const who = t('made.who');
  return h('span', null, t('made.pre') + ' ', AUTHOR_URL ? h('a', { href: AUTHOR_URL, target: '_blank', rel: 'noopener' }, who) : who, '.');
}

// A link to the feedback form (a Google Form, so it opens in a new tab and sends no referrer). null when no form is set.
export function feedbackLink(label, cls) {
  if (!FEEDBACK_URL) return null;
  return h('a', { class: cls || null, href: FEEDBACK_URL, target: '_blank', rel: 'noopener noreferrer' }, label);
}

// A line's badge. Aveirobus lines are filled with their own colour. BusWay publishes no line colours: its badges are
// outlined and carry a small "BW", so the two operators can be told apart without relying on colour.
export function badge(lineId, large) {
  const m = S.lineMeta[lineId];
  if (!m) return h('span', { class: 'badge', style: { background: '#555' } }, lineId);
  if (agencyOf(lineId) !== HOME) {
    return h('span', { class: 'badge badge--o' + (large ? ' badge--lg' : '') }, h('i', { 'aria-hidden': 'true' }, 'BW'), h('span', { class: 'vh' }, agencyName(agencyOf(lineId)) + ' '), m.short);
  }
  const el = h('span', { class: 'badge' + (large ? ' badge--lg' : ''), style: { background: m.color, color: m.text } });
  if (m.mode === 'ferry') el.append(icon('ferry'));
  el.append(m.short);
  return el;
}

export function lineLabel(lineId) {
  const m = S.lineMeta[lineId];
  if (!m) return lineId;
  if (m.mode === 'ferry') return t('line.ferry');
  if (agencyOf(lineId) !== HOME) return agencyName(agencyOf(lineId)) + ' ' + t('line.label', { n: m.short });
  return t('line.label', { n: m.short });
}

// Day types, timetable footnotes and public holidays: the data has them in Portuguese and English,
// the other languages keep their wording in their own text list.
export function groupText(g) { return trKey('g.' + g, S.net.day_groups[g]); }
export function noteText(id) { const n = S.net.notes[id]; return n && n.bw ? seasonNote(n, false) : trKey('n.' + id, n); }
export function noteShort(id) { const n = S.net.notes[id]; return n && n.bw ? seasonNote(n, true) : trKey('n.' + id + '.s', n ? { pt: n.short_pt, en: n.short_en } : ''); }
// BusWay's footnotes are a season code of its timetable booklet (bw: 'PE' = school period ...) and sometimes the weekdays a
// trip is limited to (days: [1] = Tuesdays). They are put together here, so that every language has them without a text
// for each combination.
function seasonNote(n, short) {
  const season = n.bw && n.bw !== 'A' ? t('bw.s.' + n.bw + (short ? '.s' : '')) : '';
  if (!n.days) return season;
  const names = n.days.map((d) => weekdayName(d, short));
  const days = short ? names.join('/') : t('bw.only', { days: names.join(', ') });
  return [season, days].filter(Boolean).join(short ? ' ' : ', ');
}
// "Tuesday" / "terça-feira" (0 = Monday), in the language of the page.
export function weekdayName(d, short) {
  const locale = (LANGS.find((x) => x.id === getLang()) || LANGS[0]).locale;
  return new Intl.DateTimeFormat(locale, { weekday: short ? 'short' : 'long', timeZone: 'UTC' }).format(new Date(Date.UTC(2024, 0, 1 + d, 12)));
}
// A price in euro from cents, written the way the page's language writes it: "€2.00" / "2,00 €". 0 = free.
export function eur(cents) {
  if (cents === 0) return t('fare.free');
  const locale = (LANGS.find((x) => x.id === getLang()) || LANGS[0]).locale;
  return new Intl.NumberFormat(locale, { style: 'currency', currency: 'EUR' }).format(cents / 100);
}
export function holidayText(hol) { return hol ? trKey('hol.' + hol.pt, hol) : ''; }

export function dur(min) {
  if (min < 60) return t('plan.min', { n: min });
  return t('plan.hmin', { h: Math.floor(min / 60), n: String(min % 60).padStart(2, '0') });
}

const WD = { en: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'], pt: ['seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom'] };
const MON = { en: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], pt: ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'] };
const MONL = { en: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
  pt: ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'] };
function parts(dateStr) {
  const d = new Date(dateStr + 'T12:00:00Z');
  return { wd: (d.getUTCDay() + 6) % 7, day: d.getUTCDate(), mon: d.getUTCMonth(), year: d.getUTCFullYear() };
}
// "Mon 7 Dec" / "seg, 7 dez"
export function fmtDate(dateStr) {
  const p = parts(dateStr), l = getLang();
  if (l === 'pt') return `${WD.pt[p.wd]}, ${p.day} ${MON.pt[p.mon]}`;
  if (l === 'en') return `${WD.en[p.wd]} ${p.day} ${MON.en[p.mon]}`;
  return intlDate(dateStr, { weekday: 'short', day: 'numeric', month: 'short' });
}
// The other languages use the browser's own date wording for that language.
function intlDate(dateStr, opts) {
  const locale = (LANGS.find((x) => x.id === getLang()) || LANGS[0]).locale;
  return new Intl.DateTimeFormat(locale, Object.assign({ timeZone: 'UTC' }, opts)).format(new Date(dateStr + 'T12:00:00Z'));
}
// "13 September 2026" / "13 de setembro de 2026"
export function fmtDateLong(dateStr) {
  if (!dateStr) return '';
  const p = parts(dateStr);
  if (getLang() === 'pt') return `${p.day} de ${MONL.pt[p.mon]} de ${p.year}`;
  if (getLang() === 'en') return `${p.day} ${MONL.en[p.mon]} ${p.year}`;
  return intlDate(dateStr, { day: 'numeric', month: 'long', year: 'numeric' });
}

export function timeEl(min, est, unc) {
  const el = h('span', { class: 't' + (est ? ' is-est' : '') });
  if (est) el.append(h('span', { 'aria-hidden': 'true' }, '≈'), h('span', { class: 'vh' }, t('plan.est') + ' '));
  el.append(hm(min));
  if (unc) el.append('?');
  return el;
}

export function stopName(id) { const s = S.net.stops[id]; return s ? s.n : id; }

// A stop's fare zone: "Zone 1", "Zone 2", "Zone F (ferry)", or "Zone 1 or 2" where the official sources disagree (see data/source/zones.json).
// Takes a stop, or anything with a zone in z: zoneText({ z: 'Z2' }).
export function zoneText(s) {
  const n = (z) => String(z || '').replace(/^Z/, '');
  if (s.zq) return t('stop.zone.or', { a: n(s.z), b: n(s.zq) });
  if (s.z === 'ZF') return t('map.zone.ferry');
  return t('line.zone', { z: n(s.z) });
}
// The month of an edition, "October 2026" / "outubro de 2026", from '2026-10'.
export function fmtMonth(ym) {
  if (!/^\d{4}-\d{2}$/.test(ym || '')) return ym || '';
  const locale = (LANGS.find((x) => x.id === getLang()) || LANGS[0]).locale;
  return new Intl.DateTimeFormat(locale, { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(new Date(ym + '-15T12:00:00Z'));
}
export function groupName(gid) { const g = S.net.groups[gid]; return g ? g.n : gid; }

export function gmapsUrl(dest, origin) {
  let u = 'https://www.google.com/maps/dir/?api=1';
  if (origin) u += '&origin=' + origin[0].toFixed(6) + ',' + origin[1].toFixed(6);
  u += '&destination=' + dest[0].toFixed(6) + ',' + dest[1].toFixed(6) + '&travelmode=transit';
  return u;
}

export function alertBox(a, compact) {
  const fold = compact === 'fold';           // title only, a tap opens the rest: for notices above a list of trips or departures
  if (fold) compact = false;
  const box = h(fold ? 'details' : 'div', fold ? { class: 'alert alert--fold' } : { class: 'alert' + (compact ? ' alert--compact' : ''), role: 'note' });
  box.append(h(fold ? 'summary' : 'p', { class: 'alert__title' }, icon('warn'), h('span', null, tr(a.title)), fold ? icon('chev') : null));
  if (!compact) {
    box.append(h('p', { class: 'alert__text' }, tr(a.text)));
    const meta = h('p', { class: 'alert__meta' });
    // "Since 3 December 2026, until 20 December 2026." or "Since 3 December 2026. No end date announced."
    const since = a.from ? t('alert.since', { date: fmtDateLong(a.from) }) : '';
    const end = a.until ? t('alert.until', { date: fmtDateLong(a.until) }) : t('alert.open');
    let when = end;
    if (since) when = a.until ? since + ', ' + end : since + '. ' + end;
    meta.append(when.charAt(0).toUpperCase() + when.slice(1) + '. ');
    if (a.source && a.source.url) meta.append(t('alert.source') + ': ', h('a', { href: a.source.url, rel: 'noopener', target: '_blank' }, tr(a.source.label) || a.source.url));
    box.append(meta);
  }
  return box;
}

export function setTitle(text) { document.title = (text ? text + ' – ' : '') + 'Aveiro by Bus (' + t('app.unofficial') + ')'; }

// How late (or early) a bus is running, in minutes, as the live feed says.
export const lateText = (n) => (n > 0 ? t('rt.late', { n }) : n < 0 ? t('rt.early', { n: -n }) : t('rt.ontime'));
export function liveTag(n) { return h('small', { class: 'live' + (n > 0 ? ' live--late' : '') }, lateText(n)); }
// Places on a page that show a live delay. They are filled in, and changed later, without drawing the page again.
export function liveSlots() {
  const list = [];
  return {
    // get: the minutes, or null for "not known"; make: what to show for a number
    add(get, make, tag) {
      const el = h(tag || 'span', { class: 'liveslot', hidden: true });
      let was;
      const up = () => {
        const n = get();
        if (n === was) return;
        was = n;
        el.textContent = '';
        el.hidden = n === null;
        if (n !== null) el.append(make ? make(n) : liveTag(n));
      };
      up();
      list.push(up);
      return el;
    },
    on(fn) { list.push(fn); fn(); },
    update() { for (const fn of list) fn(); },
    clear() { list.length = 0; },
  };
}
