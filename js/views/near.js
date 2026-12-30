// Near me: where the phone is, and the stops closest to it.
// The position is asked for only when the button is pressed (on the map, or on this page), and then followed: the dot and
// this list move along (js/position.js). It is never stored, never put in the address bar and never sent anywhere.
import { t } from '../i18n.js';
import { S, groupsNear, linesByAgency, walkDist, distM } from '../store.js';
import { follow, unfollow, onPosition } from '../position.js';
import { h, icon, badge, setTitle } from '../ui.js';
import { planHash, setGeo } from './plan.js';
import { FAR_LIMIT_M } from '../planner.js';
import * as M from '../mapview.js';

const NEAR_N = 5;                 // how many stops are listed
const MOVED_M = 25;               // the list is worked out again after moving this far
let me = null;                    // { lat, lon, acc } once the phone has answered
let state = 'idle';               // idle | asking | denied

function show() {
  // open the page, or draw it again when it is already open
  if (location.hash.replace(/\?.*$/, '') === '#/near') document.dispatchEvent(new CustomEvent('abb:render'));
  else location.hash = '#/near';
}

let listed = null, relist = null;  // where the list was worked out, and how to do it again

export function locate() {
  if (!me) { state = 'asking'; M.setLocating(true); show(); }
  follow((p) => { me = p; state = 'idle'; M.setLocating(false); show(); }, () => { me = null; state = 'denied'; M.setLocating(false); show(); });
}
// every new position: the dot moves on whatever page is open, the planner's "My location" is the newest one
onPosition((p) => {
  me = p;
  setGeo(p.lat, p.lon);
  M.showMe(p.lat, p.lon, p.acc);
  if (location.hash.replace(/\?.*$/, '') !== '#/near' || state === 'asking') return;
  M.keepInView(p.lat, p.lon);
  if (relist && listed && distM(listed.lat, listed.lon, p.lat, p.lon) >= MOVED_M) relist();
});
function stopFollowing() { unfollow(); me = null; state = 'idle'; M.hideMe(); show(); }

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
  M.showMe(me.lat, me.lon, me.acc);
  const stop = () => h('button', { type: 'button', class: 'btn btn--line btn--small', onclick: stopFollowing }, icon('x'), t('near.stop'));
  const near = groupsNear(me.lat, me.lon, NEAR_N);
  relist = null;
  if (!near.length || near[0].m > FAR_LIMIT_M) {
    head.append(h('p', null, t('plan.loc.far', { km: FAR_LIMIT_M / 1000 })), button(t('near.again')), h('p', null, stop()));
    M.showNear(me.lat, me.lon, []);
    return;
  }
  head.append(h('p', { class: 'sub' }, t('near.sub', { n: near.length })), h('p', { class: 'small' }, t('near.live')));
  const ul = h('ul', { class: 'list' });
  const fill = (list) => {
    listed = { lat: me.lat, lon: me.lon };
    ul.textContent = '';
    for (const n of list) {
      const g = S.net.groups[n.g];
      ul.append(h('li', null, h('a', { class: 'item', href: '#/stop/' + n.g },
        h('span', { class: 'item__main' },
          h('span', { class: 'item__title', lang: 'pt' }, g.n),
          h('span', { class: 'item__sub num', style: { display: 'block' } }, t('plan.walkm', { n: n.min, m: Math.round(walkDist(n.m)) })),
          h('span', { class: 'item__badges' }, lineBadges(g))),
        h('span', { class: 'item__end' }, icon('chev')))));
    }
  };
  fill(near);
  relist = () => {
    if (ul.contains(document.activeElement)) return;             // somebody is choosing a stop with the keyboard: do not pull it away
    const list = groupsNear(me.lat, me.lon, NEAR_N);
    if (!list.length || list[0].m > FAR_LIMIT_M) { show(); return; }
    fill(list);
    M.showNear(me.lat, me.lon, list, true);
  };
  root.append(ul);
  root.append(h('div', { class: 'sec stack' },
    h('div', { class: 'row', style: { flexWrap: 'wrap' } },
      h('a', { class: 'btn btn--line btn--small', href: planHash({ kind: 'geo', lat: me.lat, lon: me.lon }, null) }, t('stop.planfrom')),
      h('button', { type: 'button', class: 'btn btn--line btn--small', onclick: locate }, icon('near'), t('near.again')), stop()),
    h('p', { class: 'small muted' }, t('near.approx') + ' ' + t('near.private'))));
  M.showNear(me.lat, me.lon, near);
}
