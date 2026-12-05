// About: unofficial status, sources, how to report an error.
import { t } from '../i18n.js';
import { S, feedDates } from '../store.js';
import { h, fmtDateLong, setTitle } from '../ui.js';
import * as M from '../mapview.js';

// Placeholder until the repository exists: change this one line (see README).
export const REPO_URL = 'https://github.com/USERNAME/aveiro-bus';

export function aboutView(root) {
  setTitle(t('about.title'));
  const f = feedDates();
  const ext = (href, text, cls) => h('a', { href, target: '_blank', rel: 'noopener', class: cls || null }, text);
  root.append(
    h('div', { class: 'sec' }, h('h1', { class: 'h1' }, t('about.title'))),
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.unofficial.h')), h('p', null, t('about.unofficial')),
      h('p', null, t('about.official') + ' ', ext('https://www.aveirobus.pt/', 'aveirobus.pt'), '. ', ext('https://www.aveirobus.pt/gama-tarifaria', t('about.fares')), '.')),
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.data.h')),
      h('ul', null, h('li', null, t('about.data.timetables')), h('li', null, t('about.data.names')), h('li', null, t('about.data.map')), h('li', null, t('about.data.campus')), h('li', null, t('about.data.est')), h('li', null, t('about.data.approx'))),
      h('p', null, t('about.updated', { date: fmtDateLong(S.net.generated), a: fmtDateLong(f.start), b: fmtDateLong(f.end) }))),
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.error.h')), h('p', null, t('about.error')), h('p', null, ext(REPO_URL + '/issues', t('about.error.link'), 'solo'))),
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.privacy.h')), h('p', null, t('about.privacy'))),
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.license.h')), h('p', null, t('about.license')), h('p', null, ext(REPO_URL, t('about.source'), 'solo'))),
  );
  M.resetView();
  M.showNetwork(false);
}
