// Campus buildings and key places: one row of the combined list (views/stops.js) and the place page with its nearest stops.
import { t, getLang } from '../i18n.js';
import { S, groupsNear, placeName, walkMin } from '../store.js';
import { h, icon, gmapsUrl, setTitle } from '../ui.js';
import { planHash, placeLabel } from './plan.js';
import { loadSales, stationHours } from './buy.js';
import * as M from '../mapview.js';

function nearOf(p) { return p.near && p.near.length ? p.near : (p.lat !== undefined ? groupsNear(p.lat, p.lon, 2) : []); }

export function placeRow(p) {
  const near = nearOf(p)[0];
  const lang = getLang() === 'pt' ? 'en' : getLang();            // the second line: this page's language, or English on the Portuguese page
  const other = placeName(p, lang);
  const en = other && other !== p.name_pt;
  return h('li', null, h('a', { class: 'item', href: '#/place/' + p.id },
    p.ref ? h('span', { class: 'chip chip--side', style: { minWidth: '30px' } }, p.ref) : null,
    h('span', { class: 'item__main' },
      h('span', { class: 'item__title', lang: 'pt' }, p.name_pt),
      en ? h('span', { class: 'item__sub', style: { display: 'block' }, lang: p.names && p.names[lang] ? lang : 'en' }, other) : null,
      near ? h('span', { class: 'item__sub num', style: { display: 'block' } }, S.net.groups[near.g].n + ', ' + t('plan.walk', { n: walkMin(near.m) }))
        : h('span', { class: 'item__sub', style: { display: 'block' } }, t(p.ap === 'away' ? 'places.away' : 'places.nopos.short'))),
    h('span', { class: 'item__end' }, icon('chev'))));
}

export function placeView(root, id) {
  const p = S.places.find((x) => x.id === id);
  if (!p) { root.append(h('p', { class: 'empty' }, t('places.notfound'))); return; }
  setTitle(placeLabel(p));
  root.append(h('div', { class: 'sec', style: { paddingBottom: '0', borderBottom: '0' } }, h('a', { class: 'back', href: '#/stops?v=places' }, icon('back'), t('stops.title'))));
  const lang2 = getLang() === 'pt' ? 'en' : getLang();
  const other = placeName(p, lang2);
  const en = other && other !== p.name_pt;
  const note = getLang() === 'pt' ? p.note_pt : (p.note_en || p.note_pt);
  root.append(h('div', { class: 'sec' },
    h('div', { class: 'row', style: { alignItems: 'flex-start' } },
      p.ref ? h('span', { class: 'badge badge--lg', style: { background: 'var(--text)', color: 'var(--bg)' } }, p.ref) : null,
      h('div', null, h('h1', { class: 'h1', lang: 'pt' }, p.name_pt), en ? h('p', { class: 'sub', lang: p.names && p.names[lang2] ? lang2 : 'en' }, other) : null)),
    note ? h('p', { class: 'small muted', style: { marginTop: '8px' } }, note) : null,
    p.ap === 'approx' ? h('p', { class: 'small', style: { marginTop: '6px' } }, h('span', { class: 'chip chip--warn' }, '≈'), ' ', t('places.approx')) : null));
  if (p.lat === undefined) { root.append(h('p', { class: 'empty' }, t('places.nopos'))); M.resetView(); return; }
  const near = nearOf(p);
  root.append(h('h2', { class: 'listhead' }, t('places.near')));
  root.append(h('ul', { class: 'list' }, near.map((n) => h('li', null, h('a', { class: 'item', href: '#/stop/' + n.g },
    h('span', { class: 'item__main' }, h('span', { class: 'item__title' }, S.net.groups[n.g].n)),
    h('span', { class: 'item__end num' }, t('plan.walk', { n: walkMin(n.m) }), icon('chev')))))));
  root.append(h('div', { class: 'sec stack' },
    h('div', { class: 'row', style: { flexWrap: 'wrap' } },
      h('a', { class: 'btn btn--line btn--small', href: planHash({ kind: 'place', id }, null) }, t('stop.planfrom')),
      h('a', { class: 'btn btn--line btn--small', href: planHash(null, { kind: 'place', id }) }, t('stop.planto'))),
    h('div', null, h('a', { class: 'btn btn--line', href: gmapsUrl([p.lat, p.lon]), target: '_blank', rel: 'noopener' }, icon('ext'), t('plan.gmaps')))));
  if (id === 'terminal-rodoviario') {
    const box = h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('buy.hours')));
    loadSales().then((D) => { box.append(...stationHours(D).flat().filter(Boolean), h('p', null, h('a', { class: 'solo', href: '#/fares?v=buy' }, t('fares.buy')))); }).catch(() => box.remove());
    root.append(box);
  }
  M.showPlace(p, near);
}
