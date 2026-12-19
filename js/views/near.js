// Near me: where the phone is, and the stops closest to it.
// The position is asked for only when the button is pressed (on the map, or on this page). It stays in this page's memory
// until the page is reloaded or closed: it is never stored, never put in the address bar and never sent anywhere.
import { t } from '../i18n.js';
import { S, groupsNear, linesByAgency, walkDist } from '../store.js';
import { h, icon, badge, setTitle } from '../ui.js';
import { planHash, setGeo } from './plan.js';
import { FAR_LIMIT_M } from '../planner.js';
import * as M from '../mapview.js';

const NEAR_N = 5;                 // how many stops are listed
let me = null;                    // { lat, lon, acc } once the phone has answered
let state = 'idle';               // idle | asking | denied

function show() {
  // open the page, or draw it again when it is already open
  if (location.hash.replace(/\?.*$/, '') === '#/near') document.dispatchEvent(new CustomEvent('abb:render'));
  else location.hash = '#/near';
}

export function locate() {
  if (!navigator.geolocation) { state = 'denied'; show(); return; }
  state = 'asking';
  M.setLocating(true);
  show();
  navigator.geolocation.getCurrentPosition((pos) => {
    me = { lat: pos.coords.latitude, lon: pos.coords.longitude, acc: pos.coords.accuracy };
    state = 'idle';
    M.setLocating(false);
    setGeo(me.lat, me.lon);       // the planner's "My location" can use the same reading
    show();
  }, () => { state = 'denied'; M.setLocating(false); show(); }, { enableHighAccuracy: true, timeout: 15000, maximumAge: 30000 });
}

function lineBadges(g) {
  const out = [];
  for (const part of linesByAgency(g.stops)) for (const id of part.lines) out.push(badge(id), ' ');
  return out;
}

export function nearView(root) {
  setTitle(t('near.title'));
  root.append(h('div', { class: 'sec', style: { paddingBottom: '0', borderBottom: '0' } }, h('a', { class: 'back', href: '#/stops' }, icon('back'), t('stops.title'))));
  const head = h('div', { class: 'sec stack' }, h('h1', { class: 'h1' }, t('near.title')));
  root.append(head);
  const button = (label) => h('button', { type: 'button', class: 'btn', onclick: locate }, icon('near'), label);
  if (state === 'asking') { head.append(h('p', { 'aria-live': 'polite' }, t('plan.locating'))); return; }
  if (!me) {
    head.append(h('p', null, t(state === 'denied' ? 'plan.loc.denied' : 'near.intro')), button(t(state === 'denied' ? 'near.again' : 'near.go')),
      h('p', { class: 'small muted' }, t('near.private')));
    M.resetView();
    return;
  }
  const near = groupsNear(me.lat, me.lon, NEAR_N);
  M.showMe(me.lat, me.lon, me.acc);
  if (!near.length || near[0].m > FAR_LIMIT_M) {
    head.append(h('p', null, t('plan.loc.far', { km: FAR_LIMIT_M / 1000 })), button(t('near.again')));
    M.showNear(me.lat, me.lon, []);
    return;
  }
  head.append(h('p', { class: 'sub' }, t('near.sub', { n: near.length })));
  root.append(h('ul', { class: 'list' }, near.map((n) => {
    const g = S.net.groups[n.g];
    return h('li', null, h('a', { class: 'item', href: '#/stop/' + n.g },
      h('span', { class: 'item__main' },
        h('span', { class: 'item__title', lang: 'pt' }, g.n),
        h('span', { class: 'item__sub num', style: { display: 'block' } }, t('plan.walkm', { n: n.min, m: Math.round(walkDist(n.m)) })),
        h('span', { class: 'item__badges' }, lineBadges(g))),
      h('span', { class: 'item__end' }, icon('chev'))));
  })));
  root.append(h('div', { class: 'sec stack' },
    h('div', { class: 'row', style: { flexWrap: 'wrap' } },
      h('a', { class: 'btn btn--line btn--small', href: planHash({ kind: 'geo', lat: me.lat, lon: me.lon }, null) }, t('stop.planfrom')),
      h('button', { type: 'button', class: 'btn btn--line btn--small', onclick: locate }, icon('near'), t('near.again'))),
    h('p', { class: 'small muted' }, t('near.approx') + ' ' + t('near.private'))));
  M.showNear(me.lat, me.lon, near);
}
