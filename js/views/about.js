// About: unofficial status, who made it, sources, the fare-zone colours, feedback, privacy. Everything that is not the planner lives here.
import { t } from '../i18n.js';
import { S, feedDates } from '../store.js';
import { h, fmtDateLong, setTitle, madeBy, feedbackLink } from '../ui.js';
import { FEEDBACK_URL, REPO_URL } from '../config.js';
import { liveOn } from '../realtime.js';
import * as M from '../mapview.js';

export function aboutView(root) {
  setTitle(t('about.title'));
  const f = feedDates();
  const app = S.net.app || {};
  const ex = S.net.export;          // the operator's schedule data shared by the Câmara (null when the build does not use it)
  const ymd = (x) => (x && x.length === 8 ? x.slice(0, 4) + '-' + x.slice(4, 6) + '-' + x.slice(6, 8) : x);
  const ext = (href, text, cls) => h('a', { href, target: '_blank', rel: 'noopener', class: cls || null }, text);
  root.append(
    h('div', { class: 'sec' }, h('h1', { class: 'h1' }, t('about.title'))),
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.unofficial.h')), h('p', null, madeBy(), ' ' + t('about.unofficial')),
      h('p', null, t('about.official') + ' ', ext('https://www.aveirobus.pt/', 'aveirobus.pt'), '. ', ext('https://www.aveirobus.pt/gama-tarifaria', t('about.fares')), '.')),
    // the feedback form if there is one, otherwise GitHub issues if a repository is given, otherwise nothing
    FEEDBACK_URL ? h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.error.h')), h('p', null, t('about.error')), h('p', null, feedbackLink(t('about.error.link'), 'solo')))
      : REPO_URL ? h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.error.h')), h('p', null, t('about.error.gh')), h('p', null, ext(REPO_URL + '/issues', t('about.error.gh.link'), 'solo'))) : null,
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.data.h')),
      h('ul', null, h('li', null, t('about.data.timetables')), h('li', null, t('about.data.names')),
        ex ? h('li', null, t('about.data.export', { a: fmtDateLong(ymd(ex.start)), b: fmtDateLong(ymd(ex.end)) })) : null,
        h('li', null, t(ex ? 'about.data.map' : 'about.data.map.only')), h('li', null, t('about.data.campus')), liveOn() ? h('li', null, t('about.data.live')) : null, h('li', null, t('about.data.est')), h('li', null, t('about.data.approx'))),
      h('p', null, t('plan.note')),
      h('p', null, t('about.updated', { date: fmtDateLong(S.net.generated), a: fmtDateLong(f.start), b: fmtDateLong(f.end) })),
      app.version ? h('p', { class: 'small muted' }, t('about.version', { v: app.version, date: fmtDateLong(app.date) })) : null),
    // what the colours of the stops and the dotted line on the map mean
    S.net.zones ? h('div', { class: 'sec prose', id: 'zones' }, h('h2', { class: 'h2' }, t('about.zones.h')), h('p', null, t('about.zones'))) : null,
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.privacy.h')), h('p', null, t('about.privacy')), h('p', null, t(liveOn() ? 'about.privacy.net' : 'about.privacy.net.map'))),
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.license.h')), h('p', null, t('about.license') + (M.canTurnMap() ? ' ' + t('about.license.turn') : '')), REPO_URL ? h('p', null, ext(REPO_URL, t('about.source'), 'solo')) : null),
  );
  M.resetView();
  M.showNetwork(false);
}
