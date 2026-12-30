// About: unofficial status, who made it, sources, the fare-zone colours, feedback, privacy. Everything that is not the planner lives here.
import { t } from '../i18n.js';
import { S, feedDates, agencyName, HOME } from '../store.js';
import { h, fmtDateLong, setTitle, madeBy, feedbackLink } from '../ui.js';
import { FEEDBACK_URL, REPO_URL } from '../config.js';
import { liveOn } from '../realtime.js';
import { setting } from '../settings.js';
import * as M from '../mapview.js';

export function aboutView(root, q) {
  setTitle(t('about.title'));
  const f = feedDates();
  const app = S.net.app || {};
  const ex = S.net.export;          // the operator's schedule data shared by the Câmara (null when the build does not use it)
  const ymd = (x) => (x && x.length === 8 ? x.slice(0, 4) + '-' + x.slice(4, 6) + '-' + x.slice(6, 8) : x);
  const ext = (href, text, cls) => h('a', { href, target: '_blank', rel: 'noopener', class: cls || null }, text);
  const bwId = Object.keys(S.net.agencies).find((a) => a !== HOME), bw = bwId ? S.net.agencies[bwId] : null;
  root.append(
    h('div', { class: 'sec' }, h('h1', { class: 'h1' }, t('about.title'))),
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.unofficial.h')), h('p', null, madeBy(), ' ' + t('about.unofficial')),
      h('p', null, t('about.official') + ' ', ext('https://www.aveirobus.pt/', 'aveirobus.pt'), bw ? [' · ', ext(bw.url, bw.url.replace(/^https?:\/\/(www\.)?/, '').replace(/\/.*$/, ''))] : null, '. ',
        h('a', { href: '#/fares' }, t('about.fares')), '.')),
    // the feedback form if there is one, otherwise GitHub issues if a repository is given, otherwise nothing
    FEEDBACK_URL ? h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.error.h')), h('p', null, t('about.error')), h('p', null, feedbackLink(t('about.error.link'), 'solo')))
      : REPO_URL ? h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.error.h')), h('p', null, t('about.error.gh')), h('p', null, ext(REPO_URL + '/issues', t('about.error.gh.link'), 'solo'))) : null,
    h('div', { class: 'sec prose', id: 'access' }, h('h2', { class: 'h2', tabindex: '-1' }, t('access.h')),
      h('ul', null, h('li', null, t('access.ab')), h('li', null, t('access.help')), bwId ? h('li', null, t('access.other', { op: agencyName(bwId) })) : null, h('li', null, t('access.stops'))),
      h('p', { class: 'small muted' }, t('access.src', { date: fmtDateLong(S.net.agencies[HOME].wheel || S.net.generated) }))),
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.data.h')),
      h('ul', null, h('li', null, t('about.data.timetables')), h('li', null, t('about.data.names')),
        ex ? h('li', null, t('about.data.export', { a: fmtDateLong(ymd(ex.start)), b: fmtDateLong(ymd(ex.end)) })) : null,
        bw && bw.data ? h('li', null, t('about.data.other', { op: agencyName(bwId), date: fmtDateLong(ymd(bw.data.version)), got: fmtDateLong(bw.data.imported) })) : null,
        S.fares ? h('li', null, t('about.data.fares', { a: fmtDateLong(S.fares.AVEIROBUS.doc.in_force), b: S.fares.BUSWAY ? fmtDateLong(S.fares.BUSWAY.doc.in_force) : '' })) : null,
        h('li', null, t(ex ? 'about.data.map' : 'about.data.map.only')), h('li', null, t('about.data.maps')), S.fares ? h('li', null, t('about.data.sales')) : null, h('li', null, t('about.data.campus')), liveOn() ? h('li', null, t('about.data.live')) : null, h('li', null, t('about.data.est')), h('li', null, t('about.data.approx'))),
      h('p', null, t('plan.note')),
      h('p', null, t('about.updated', { date: fmtDateLong(S.net.generated), a: fmtDateLong(f.start), b: fmtDateLong(f.end) })),
      app.version ? h('p', { class: 'small muted' }, t('about.version', { v: app.version, date: fmtDateLong(app.date) })) : null),
    // what the colours of the stops and the dotted line on the map mean
    S.net.zones ? h('div', { class: 'sec prose', id: 'zones' }, h('h2', { class: 'h2' }, t('about.zones.h')), h('p', null, t('about.zones'))) : null,
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.privacy.h')), h('p', null, t('about.privacy') + ' ' + t('about.privacy.follow')), h('p', null, t(liveOn() ? 'about.privacy.net' : 'about.privacy.net.map') + ' ' + t('about.privacy.maps'))),
    h('div', { class: 'sec prose' }, h('h2', { class: 'h2' }, t('about.license.h')), h('p', null, t('about.license') + (M.canTurnMap() ? ' ' + t('about.license.turn') : '')), REPO_URL ? h('p', null, ext(REPO_URL, t('about.source'), 'solo')) : null),
  );
  // New interface: every section after the first is folded under its heading; the content is the same
  if (setting.ui() === 'new') {
    [...root.querySelectorAll('.sec.prose')].slice(1).forEach((sec) => {
      const box = h('details', { class: 'sec prose acc', id: sec.id || null }), head = sec.querySelector('.h2');
      sec.replaceWith(box);
      box.append(h('summary', { class: 'fold__sum' }, head), ...sec.childNodes);
    });
  }
  // #/about?s=access opens the page at that section
  if (q && q.s === 'access') setTimeout(() => { const el = document.getElementById('access'); if (el) { if (el.tagName === 'DETAILS') el.open = true; document.dispatchEvent(new CustomEvent('abb:expand')); el.scrollIntoView({ block: 'start' }); el.firstElementChild.focus({ preventScroll: true }); } }, 120);
  M.resetView();
  M.showNetwork(false);
}
