// Settings: how the site looks, how fast you walk, and how the get-off alert works.
import { t } from '../i18n.js';
import { h, setTitle, feedbackLink } from '../ui.js';
import { setting, setSetting, applySpeed } from '../settings.js';
import { signal, stopSignal, canVibrate } from './ride.js';
import { lookCards } from './look.js';
import * as M from '../mapview.js';

let seq = 0;
const changed = () => document.dispatchEvent(new CustomEvent('abb:look'));      // main.js puts the look on the page and the map

function toggle(key, label, sub) {
  const id = 'set' + (++seq);
  const box = h('input', { type: 'checkbox', role: 'switch', id, class: 'switch', 'aria-describedby': id + 'd' });
  box.checked = setting[key]();
  box.addEventListener('change', () => { setSetting(key, box.checked); changed(); });
  return h('div', { class: 'set__row' }, h('label', { class: 'set__label', for: id }, h('span', { class: 'set__name' }, label), box), h('p', { class: 'small muted', id: id + 'd' }, sub));
}
function choice(key, label, options, sub, after) {
  const id = 'set' + (++seq);
  const pick = h('div', { class: 'pick', role: 'group', 'aria-labelledby': id });
  const draw = () => [...pick.children].forEach((b, i) => b.setAttribute('aria-pressed', options[i][0] === setting[key]() ? 'true' : 'false'));
  for (const [val, text] of options) pick.append(h('button', { type: 'button', onclick: () => { setSetting(key, val); draw(); after(); } }, text));
  draw();
  return h('div', { class: 'set__row' }, h('p', { class: 'set__name', id }, label), pick, sub ? h('p', { class: 'small muted' }, sub) : null);
}

export function settingsView(root) {
  setTitle(t('set.title'));
  const test = h('button', { type: 'button', class: 'btn btn--line btn--small', onclick: () => { signal(); setTimeout(stopSignal, 2500); } }, t('set.alert.test'));
  root.append(
    h('div', { class: 'sec stack' }, h('h1', { class: 'h1' }, t('set.title')), h('p', { class: 'sub' }, t('set.saved'))),
    h('div', { class: 'sec' }, h('h2', { class: 'h2' }, t('look.h')), lookCards(changed), h('p', { class: 'small muted set__row' }, t('look.same'), ' ', feedbackLink(t('look.tell')))),
    h('div', { class: 'sec' }, h('h2', { class: 'h2' }, t('set.look.h')),
      toggle('cb', t('set.cb'), t('set.cb.sub')),
      toggle('hc', t('set.hc'), t('set.hc.sub')),
      choice('fs', t('set.fs'), [0, 1, 2].map((n) => [n, t('set.fs.' + n)]), null, changed)),
    h('div', { class: 'sec' }, h('h2', { class: 'h2' }, t('map.type')),
      choice('map', t('map.type'), M.MAPS.map((k) => [k, t('map.' + k)]), t('map.type.sub'), () => M.setBase(setting.map()))),
    h('div', { class: 'sec' }, h('h2', { class: 'h2' }, t('set.trip.h')),
      choice('speed', t('set.speed'), [0, 1, 2].map((n) => [n, t('set.speed.' + n)]), t('set.speed.sub'), applySpeed),
      h('p', { class: 'small muted set__row' }, t('set.trip.sub'))),
    h('div', { class: 'sec', id: 'alert' }, h('h2', { class: 'h2' }, t('ride.title')),
      h('p', { class: 'set__row' }, t('set.alert')),
      choice('ahead', t('set.alert.when'), [1, 2].map((n) => [n, t('set.alert.when.' + n)]), null, () => {}),
      choice('signal', t('set.alert.how'), ['both', 'vib', 'screen'].map((k) => [k, t('set.alert.' + k)]), canVibrate() ? null : t('set.alert.novib'), () => {}),
      h('div', { class: 'set__row' }, test)),
  );
  M.resetView();
  M.showNetwork(false);
}
