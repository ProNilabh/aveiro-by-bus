// Campus buildings and key places, each with its nearest stops and walking times.
import { t, getLang } from '../i18n.js';
import { S, fold, groupsNear, placeScore, placeName } from '../store.js';
import { h, icon, gmapsUrl, setTitle } from '../ui.js';
import { planHash, placeLabel } from './plan.js';
import * as M from '../mapview.js';

function nearOf(p) { return p.near && p.near.length ? p.near : (p.lat !== undefined ? groupsNear(p.lat, p.lon, 2) : []); }

function row(p) {
  const near = nearOf(p)[0];
  const lang = getLang() === 'pt' ? 'en' : getLang();            // the second line: this page's language, or English on the Portuguese page
  const other = placeName(p, lang);
  const en = other && other !== p.name_pt;
  return h('li', null, h('a', { class: 'item', href: '#/place/' + p.id },
    p.ref ? h('span', { class: 'chip chip--side', style: { minWidth: '30px' } }, p.ref) : null,
    h('span', { class: 'item__main' },
      h('span', { class: 'item__title', lang: 'pt' }, p.name_pt),
      en ? h('span', { class: 'item__sub', style: { display: 'block' }, lang: p.names && p.names[lang] ? lang : 'en' }, other) : null,
      near ? h('span', { class: 'item__sub num', style: { display: 'block' } }, S.net.groups[near.g].n + ', ' + t('plan.walk', { n: near.min }))
        : h('span', { class: 'item__sub', style: { display: 'block' } }, t(p.ap === 'away' ? 'places.away' : 'places.nopos.short'))),
    h('span', { class: 'item__end' }, icon('chev'))));
}

export function placesView(root) {
  setTitle(t('places.title'));
  const input = h('input', { class: 'input', type: 'search', placeholder: t('places.search'), autocomplete: 'off', 'aria-label': t('places.search') });
  root.append(h('div', { class: 'sec stack' }, h('h1', { class: 'h1' }, t('places.title')), input));
  const out = h('div');
  root.append(out);
  function draw() {
    out.textContent = '';
    const f = fold(input.value.trim());
    const hit = S.places.map((p) => ({ p, s: !f ? 1 : Math.max(placeScore(input.value, p), fold(p.note_pt || '').includes(f) || fold(p.note_en || '').includes(f) ? 1 : 0) })).filter((x) => x.s > 0)
      .sort((a, b) => b.s - a.s).map((x) => x.p);
    const key = hit.filter((p) => p.kind !== 'campus'), campus = hit.filter((p) => p.kind === 'campus');
    if (key.length) out.append(h('h2', { class: 'listhead' }, t('places.key')), h('ul', { class: 'list' }, key.map(row)));
    if (campus.length) out.append(h('h2', { class: 'listhead' }, t('places.campus')), h('ul', { class: 'list' }, campus.map(row)));
    if (!hit.length) out.append(h('p', { class: 'empty' }, t('places.none')));
    if (!f && !S.places.some((p) => p.kind === 'campus')) out.append(h('p', { class: 'empty' }, t('places.soon')));
  }
  input.addEventListener('input', draw);
  draw();
  M.resetView();
  M.showNetwork(true);
}

export function placeView(root, id) {
  const p = S.places.find((x) => x.id === id);
  if (!p) { root.append(h('p', { class: 'empty' }, t('places.notfound'))); return; }
  setTitle(placeLabel(p));
  root.append(h('div', { class: 'sec', style: { paddingBottom: '0', borderBottom: '0' } }, h('a', { class: 'back', href: '#/places' }, icon('back'), t('places.title'))));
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
    h('span', { class: 'item__end num' }, t('plan.walk', { n: n.min }), icon('chev')))))));
  root.append(h('div', { class: 'sec stack' },
    h('div', { class: 'row', style: { flexWrap: 'wrap' } },
      h('a', { class: 'btn btn--line btn--small', href: planHash({ kind: 'place', id }, null) }, t('stop.planfrom')),
      h('a', { class: 'btn btn--line btn--small', href: planHash(null, { kind: 'place', id }) }, t('stop.planto'))),
    h('div', null, h('a', { class: 'btn btn--line', href: gmapsUrl([p.lat, p.lon]), target: '_blank', rel: 'noopener' }, icon('ext'), t('plan.gmaps')))));
  M.showPlace(p, near);
}
