// Choosing between the Classic and the New interface: a question on the first visit, and the same two cards in Settings.
import { t } from '../i18n.js';
import { h } from '../ui.js';
import { prefs } from '../store.js';
import { setting, setSetting } from '../settings.js';

// Small drawings of the two interfaces (made for this site; no text in them).
const PIC = {
  classic: '<svg viewBox="0 0 200 130" aria-hidden="true"><rect width="200" height="130" fill="#e4e9ee"/><path d="M96 98L140 70l22 8 38-30" fill="none" stroke="#0b7a75" stroke-width="4"/><circle cx="140" cy="70" r="4" fill="#fff" stroke="#14202e" stroke-width="2"/><path d="M0 0h84v130H0z" fill="#fff"/><path d="M0 0h84v18H0z" fill="#0f2d52"/><path d="M8 9h34" stroke="#fff" stroke-width="4"/><path d="M8 28h14M28 28h14M48 28h14M68 28h10" stroke="#9aa7b5" stroke-width="3"/><path d="M8 34h14" stroke="#0e7a4b" stroke-width="2"/><path d="M8.5 42.500h67v10h-67zM8.500 56.500h67v10h-67z" fill="none" stroke="#9aa7b5"/><path d="M8 72h68v11H8z" fill="#0e7a4b"/><path d="M8 94h30M8 114h30" stroke="#14202e" stroke-width="5"/><path d="M0 104h84" stroke="#d3d9e0"/><path d="M64 94h12M64 114h12" stroke="#9aa7b5" stroke-width="4"/><path d="M84 0v130" stroke="#9aa7b5"/></svg>',
  new: '<svg viewBox="0 0 200 130" aria-hidden="true"><rect width="200" height="130" fill="#e9e9ea"/><path d="M96 104l44-30 22 8 38-30" fill="none" stroke="#cc0f1b" stroke-width="4"/><circle cx="140" cy="74" r="4" fill="#fff" stroke="#17181a" stroke-width="2"/><path d="M0 0h200v18H0z" fill="#17181a"/><path d="M8 9h26" stroke="#fff" stroke-width="4"/><path d="M52 8h16M76 8h16M100 8h16M124 8h16" stroke="#c9cacd" stroke-width="3"/><path d="M52 16h16" stroke="#e0202c" stroke-width="4"/><rect x="8" y="26" width="82" height="96" rx="7" fill="#fff"/><rect x="14" y="32" width="70" height="26" rx="5" fill="#ececee"/><path d="M20 39h30M20 51h38" stroke="#17181a" stroke-width="4"/><circle cx="76" cy="45" r="5" fill="#fff" stroke="#cc0f1b" stroke-width="1.500"/><rect x="14" y="64" width="70" height="11" rx="5.500" fill="#cc0f1b"/><g stroke-width="4"><path d="M14 90h11M73 90h11M14 110h11M73 110h11" stroke="#17181a"/><path d="M32 90h34" stroke="#0b7a75"/><path d="M32 110h16" stroke="#9a6200"/><path d="M50 110h16" stroke="#3b6a8f"/></g></svg>',
};

// Two buttons with a picture. done(value) runs after a choice.
export function lookCards(done) {
  const box = h('div', { class: 'looks', role: 'group', 'aria-label': t('look.h') });
  const known = prefs.get('ui', null) !== null;
  for (const id of ['classic', 'new']) {
    box.append(h('button', { type: 'button', class: 'lookcard', dataset: { look: id }, 'aria-pressed': known ? String(setting.ui() === id) : null, onclick: () => {
      setSetting('ui', id);
      box.querySelectorAll('.lookcard').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.look === id)));
      done(id);
    } },
    h('span', { html: PIC[id] }),
    h('span', { class: 'lookcard__t' },
      h('span', { class: 'lookcard__n' }, t('look.' + id), id === 'new' ? h('span', { class: 'tag' }, t('look.trial')) : null),
      h('span', { class: 'lookcard__s' }, t('look.' + id + '.sub')))));
  }
  return box;
}

// Asked once. Closing it without a choice keeps the Classic interface.
export function askLook(done) {
  if (prefs.get('ui', null) !== null) return;
  const box = h('dialog', { class: 'look', 'aria-labelledby': 'lookT' });
  if (!box.showModal) return;
  box.append(h('h2', { id: 'lookT', tabindex: '-1', autofocus: true }, t('look.title')), h('p', null, t('look.sub')), lookCards(() => box.close()));
  box.addEventListener('close', () => {
    if (prefs.get('ui', null) === null) setSetting('ui', 'classic');
    box.remove();
    done();
  });
  document.body.append(box);
  box.showModal();
}
