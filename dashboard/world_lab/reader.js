// WORLD LAB · The reader: whole books, conversations, shared pages, the list of beings and search.
// It lies over the globe and leaves the clock, the slider and the list of acts in sight, so the
// replay can go on while somebody reads. Clicks on [data-do] are handled in app.js.

import { DASH, count, esc, foldable, marked, modelColor, nameTag, num, partyName, keyFocus, plural, toLabel } from './reader_text.js';

const KIND_NAMES = {
  say: 'Messages', wrote: 'Shared pages', give: 'Gifts', public: 'Public books', private: 'Private books',
};

function goDay(day) {
  return `<button type="button" class="link" data-do="day" data-day="${esc(day)}">Go to day ${esc(day)}</button>`;
}

export class Reader {
  /** host: { words, frame(), day(), isDemo(), onView(view) } */
  constructor(host) {
    this.host = host;
    this.el = document.getElementById('wl-reader');
    this.view = null; // { v: 'books'|'talk'|'pages'|'beings'|'search', who?, other?, page?, i?, day?, q? }
    this.past = [];
    this.follow = true;
    this.columns = 'both'; // 'both' | 'public' | 'private'
    this.withSaid = true;
    this.sort = { key: 'name', down: false };
    this.filter = '';
    this.searchKind = 'all';
    this._turn = 0;
    this._sideKey = '';
    this._opener = null;

    this.el.innerHTML = `
      <header class="rd-head">
        <button type="button" class="xbtn" id="rd-back" title="Back (Backspace)">◀ Back</button>
        <h2 id="rd-title"></h2>
        <div id="rd-tools" class="rd-tools"></div>
        <button type="button" class="xbtn" id="rd-close" title="Close (Esc)">✕ Close</button>
      </header>
      <div class="rd-body">
        <nav id="rd-side" class="rd-side" aria-label="List"></nav>
        <div class="rd-main">
          <div id="rd-cols" class="rd-cols"></div>
          <div id="rd-scroll" class="rd-scroll" tabindex="0"></div>
        </div>
      </div>`;
    this.title = this.el.querySelector('#rd-title');
    this.tools = this.el.querySelector('#rd-tools');
    this.side = this.el.querySelector('#rd-side');
    this.cols = this.el.querySelector('#rd-cols');
    this.main = this.el.querySelector('#rd-scroll');
    this.el.querySelector('#rd-back').addEventListener('click', () => this.back());
    this.el.querySelector('#rd-close').addEventListener('click', () => this.close());
    // Whoever scrolls by hand wants to read: the replay stops pulling the page along.
    for (const ev of ['wheel', 'pointerdown', 'keydown', 'touchmove']) {
      this.main.addEventListener(ev, () => this._setFollow(false), { passive: true });
    }
    this.el.addEventListener('input', (e) => this._onInput(e));
    this.el.addEventListener('change', (e) => this._onChange(e));
    this.el.addEventListener('click', (e) => this._onClick(e));
  }

  get isOpen() {
    return this.view !== null;
  }

  open(view, { keep = true } = {}) {
    if (!this.isOpen) this._opener = keyFocus();
    if (this.view && keep && JSON.stringify(this.view) !== JSON.stringify(view)) this.past.push({ ...this.view, top: this.main.scrollTop });
    this.view = view;
    this.follow = view.i === undefined && view.top === undefined && view.day === undefined;
    this.el.hidden = false;
    document.body.classList.add('reading');
    this.render();
    this.host.onView(this.view);
  }

  back() {
    const last = this.past.pop();
    if (last) this.open(last, { keep: false });
    else this.close();
  }

  close() {
    if (!this.isOpen) return;
    this.view = null;
    this.past = [];
    this._turn += 1;
    this.el.hidden = true;
    document.body.classList.remove('reading');
    this.host.onView(null);
    if (this._opener?.isConnected) this._opener.focus({ preventScroll: true });
  }

  /** Another world was opened: nothing that is on the page belongs to it. */
  reset() {
    this._sideKey = '';
    this.close();
  }

  /** The replay stands on another day. */
  onDay() {
    if (!this.isOpen) return;
    this._markDay();
    if (this.view.v === 'beings') this.render();
    else if (this.follow) this._scrollToDay(this.host.day(), true);
  }

  // -------------------------------------------------------------------------

  async render() {
    const turn = ++this._turn;
    const v = this.view;
    this.el.querySelector('#rd-back').disabled = false;
    this.el.querySelector('#rd-back').hidden = this.past.length === 0;
    this.el.dataset.view = v.v;
    try {
      if (v.v === 'books') await this._books(v, turn);
      else if (v.v === 'talk') await this._talk(v, turn);
      else if (v.v === 'pages') await this._pages(v, turn);
      else if (v.v === 'search') await this._search(v, turn);
      else await this._beings(v, turn);
    } catch (err) {
      if (turn === this._turn) this.main.innerHTML = `<p class="empty">This could not be read: ${esc(err.message)}</p>`;
    }
  }

  _wait(what) {
    this.main.innerHTML = `<p class="empty">Reading ${esc(what)}…</p>`;
  }

  _settle(v) {
    this._markDay();
    if (v.top !== undefined) this.main.scrollTop = v.top;
    else if (v.i !== undefined) this._scrollToPiece(v.i);
    else this._scrollToDay(v.day ?? this.host.day(), false);
  }

  _scrollToPiece(i) {
    const el = this.main.querySelector(`[data-i="${Number(i)}"]`);
    if (!el) {
      this._scrollToDay(this.view?.day ?? this.host.day(), false);
      return;
    }
    const day = el.closest('.rd-day')?.querySelector('.rd-dayhead')?.offsetHeight || 0;
    this.main.scrollTop += el.getBoundingClientRect().top - this.main.getBoundingClientRect().top - day - 10;
    el.classList.add('found');
  }

  _dayAt(day) {
    let best = null;
    for (const s of this.main.querySelectorAll('.rd-day')) {
      if (Number(s.dataset.day) <= day) best = s;
      else break;
    }
    return best;
  }

  _scrollToDay(day, smooth) {
    const el = this._dayAt(day);
    if (!el) return;
    const top = this.main.scrollTop + el.getBoundingClientRect().top - this.main.getBoundingClientRect().top;
    this.main.scrollTo({ top, behavior: smooth ? 'smooth' : 'auto' });
  }

  _markDay() {
    const day = this.host.day();
    for (const s of this.main.querySelectorAll('.rd-day')) {
      s.classList.toggle('now', Number(s.dataset.day) === day);
      s.classList.toggle('later', Number(s.dataset.day) > day);
    }
  }

  _setFollow(on) {
    if (this.follow === on) return;
    this.follow = on;
    const box = this.tools.querySelector('[data-set="follow"]');
    if (box) box.checked = on;
    if (on) this._scrollToDay(this.host.day(), true);
  }

  _dayHead(day, note = '') {
    return `<header class="rd-dayhead"><b>Day ${esc(day)}</b><span class="rd-here">the replay stands here</span><span class="rd-note">${note}</span>${goDay(day)}</header>`;
  }

  _byDay(items, draw) {
    const days = [];
    for (const it of items) {
      if (!days.length || days[days.length - 1].day !== it.day) days.push({ day: it.day, items: [] });
      days[days.length - 1].items.push(it);
    }
    return days.map((d) => `<section class="rd-day" data-day="${esc(d.day)}">${this._dayHead(d.day)}${d.items.map(draw).join('')}</section>`).join('');
  }

  _followBox() {
    return `<label class="check"><input type="checkbox" data-set="follow" ${this.follow ? 'checked' : ''}> Move with the replay</label>`;
  }

  // --- the list of beings at the side ---------------------------------------

  async _beingSide(v, turn) {
    const agents = await this.host.words.agents();
    if (turn !== this._turn) return null;
    const key = `beings:${agents.length}`;
    if (this._sideKey !== key) {
      this._sideKey = key;
      this.side.innerHTML = `
        <input class="wl-input" type="search" data-set="filter" placeholder="Find a being" aria-label="Find a being" value="${esc(this.filter)}">
        <div class="side-list">${agents.map((a) => `
          <button type="button" class="side-row" data-do="books" data-who="${esc(a.name)}" style="--c:${modelColor(a.model)}" title="${esc(`${a.name}, ${a.model}: ${a.public} public and ${a.private} private entries`)}">
            <span class="side-name">${esc(a.name)}${a.died ? ' †' : ''}</span><span class="side-n">${count(Math.max(a.public, a.private))}</span>
          </button>`).join('')}</div>`;
      this._applyFilter();
    }
    for (const row of this.side.querySelectorAll('.side-row')) {
      const on = row.dataset.who === v.who;
      if (on && !row.classList.contains('active')) row.scrollIntoView({ block: 'nearest' });
      row.classList.toggle('active', on);
    }
    return agents;
  }

  _applyFilter() {
    const q = this.filter.trim().toLowerCase();
    for (const row of this.side.querySelectorAll('.side-row')) {
      row.hidden = Boolean(q) && !`${row.dataset.who} ${row.title}`.toLowerCase().includes(q);
    }
  }

  // --- books -----------------------------------------------------------------

  async _books(v, turn) {
    const who = v.who;
    this.title.textContent = who ? `${who}: public and private book` : 'Books';
    this.tools.innerHTML = `
      <span class="seg" role="group" aria-label="Which book">
        ${[['both', 'Side by side'], ['public', 'Public book'], ['private', 'Private book']].map(([k, t]) => `<button type="button" class="xbtn ${this.columns === k ? 'active' : ''}" data-cols="${k}">${t}</button>`).join('')}
      </span>
      <label class="check"><input type="checkbox" data-set="said" ${this.withSaid ? 'checked' : ''}> With what they said</label>
      ${this._followBox()}`;
    this.cols.innerHTML = this._bookHeads();
    this._wait('the books');
    const agents = await this._beingSide(v, turn);
    if (!agents) return;
    const me = agents.find((a) => a.name === who);
    if (!me) {
      this.main.innerHTML = '<p class="empty">Choose a being from the list to read their two books.</p>';
      return;
    }
    const [book, talk] = await Promise.all([
      this.host.words.book(who),
      this.withSaid ? this.host.words.talk({ agent: who }) : [],
    ]);
    if (turn !== this._turn) return;
    if (!book.entries.length) {
      this.main.innerHTML = `<p class="empty">${esc(who)} has written nothing in a book.${agents.some((a) => a.public || a.private) ? '' : ' Nobody kept books in this world.'}</p>`;
      return;
    }
    this.main.innerHTML = this._bookDays(who, book.entries, talk.filter((t) => t.by === who));
    this.main.dataset.cols = this.columns;
    this._settle(v);
  }

  _bookHeads() {
    const pub = '<div class="col-head pub"><b>Public book</b> all can read it</div>';
    const prv = '<div class="col-head prv"><b>Private book</b> nobody else can read it</div>';
    return this.columns === 'public' ? pub : this.columns === 'private' ? prv : pub + prv;
  }

  /**
   * One row for each time the being wrote. On the left what the others can know: the public
   * text and what was said, written or given in that same turn. On the right the private text.
   */
  _bookDays(who, entries, said) {
    const rows = entries.map((e) => ({ ...e, said: [] }));
    let r = 0;
    const loose = [];
    for (const s of said) {
      while (r + 1 < rows.length && rows[r + 1].i < s.i) r += 1;
      if (rows[r].i < s.i && rows[r].day === s.day) rows[r].said.push(s);
      else loose.push({ i: s.i, day: s.day, public: '', private: '', said: [s] });
    }
    const all = [...rows, ...loose].sort((a, b) => a.i - b.i);
    const pubN = {};
    for (const e of entries) pubN[e.day] = (pubN[e.day] || 0) + 1;
    const saidCell = (s) => {
      const head = s.kind === 'give'
        ? `gave ${nameOrMachine(s)} ${num(s.units, 2)} ${esc(s.what)}`
        : s.kind === 'wrote' ? `wrote on shared page ${esc(s.page)}` : `said to ${esc(toLabel(s.to.length ? s.to : s.label))}`;
      const open = s.kind === 'wrote'
        ? `data-do="page" data-page="${esc(s.page)}" data-i="${s.i}"`
        : `data-do="talk" data-who="${esc(who)}" data-other="${esc(s.to.length === 1 ? s.to[0] : '')}" data-i="${s.i}"`;
      return `<div class="said k-${esc(s.kind)}"><button type="button" class="said-head" ${open}>${head}</button>${s.text ? `<div class="words">${esc(s.text)}</div>` : ''}</div>`;
    };
    const cell = (cls, text, more, none) => `<div class="cell ${cls}">${text ? `<div class="words">${esc(text)}</div>` : `<div class="none">${none}</div>`}${more}</div>`;
    const draw = (e) => `<div class="entry" data-i="${e.i}">
      ${this.columns === 'private' ? '' : cell('pub', e.public, e.said.map(saidCell).join(''), e.said.length ? '' : 'Nothing written here this time.')}
      ${this.columns === 'public' ? '' : cell('prv', e.private, '', 'Nothing written here this time.')}
    </div>`;
    const shown = this.columns === 'private' ? all.filter((e) => e.private) : all;
    const html = this._byDay(shown, draw);
    return html || '<p class="empty">Nothing in this book.</p>';
  }

  // --- conversations -----------------------------------------------------------

  async _talk(v, turn) {
    const words = this.host.words;
    this.title.textContent = v.who ? (v.other ? `${partyName(v.who)} and ${partyName(v.other)}` : `All that ${v.who} said and gave`) : 'Conversations';
    this.tools.innerHTML = this._followBox();
    this.cols.innerHTML = '';
    this._wait('the conversation');
    const agents = await words.agents();
    if (turn !== this._turn) return;
    if (!v.who) {
      await this._beingSideFor('talk', agents, v);
      this.main.innerHTML = '<p class="empty">Choose a being from the list, then the one they spoke with.</p>';
      return;
    }
    const all = await words.talk({ agent: v.who });
    if (turn !== this._turn) return;
    this._partners(v, agents, all);
    const items = v.other ? await words.talk({ agent: v.who, other: v.other }) : all;
    if (turn !== this._turn) return;
    const models = Object.fromEntries(agents.map((a) => [a.name, a.model]));
    const n = { say: 0, wrote: 0, give: 0 };
    for (const t of items) n[t.kind] += 1;
    const doors = [v.who, v.other].filter((x) => x && models[x] !== undefined)
      .map((x) => `${nameTag(x, models[x])}<button type="button" class="xbtn" data-do="books" data-who="${esc(x)}">${esc(x)}'s books</button>`).join('');
    const span = items.length ? `, day ${items[0].day} to ${items[items.length - 1].day}` : '';
    this.cols.innerHTML = `<div class="talk-head"><span>${plural(n.say, 'message')}${n.wrote ? `, ${plural(n.wrote, 'line')} on shared pages` : ''}, ${plural(n.give, 'gift')}${span}</span>${doors}</div>`;
    if (!items.length) {
      this.main.innerHTML = '<p class="empty">Nothing was said or given between these two.</p>';
      return;
    }
    const note = v.other ? `<p class="rd-foot">Words that either of them said to everyone near are not in this list: the history does not say who heard them. They are under “All that ${esc(v.who)} said and gave”.</p>` : '';
    this.main.innerHTML = this._byDay(items, (t) => this._message(t, v.who, models)) + note;
    this._settle(v);
  }

  _message(t, left, models) {
    const to = t.to.length ? t.to.map((x) => nameTag(x, models[x])).join(' ') : `<span class="dim">${esc(t.kind === 'wrote' ? '' : toLabel(t.label))}</span>`;
    const what = t.kind === 'give'
      ? `<span class="dim">gives</span> ${to} <b class="amount ${t.what === 'energy' ? 'en' : 'mat'}">${num(t.units, 2)} ${esc(t.what)}</b>`
      : t.kind === 'wrote'
        ? `<button type="button" class="link" data-do="page" data-page="${esc(t.page)}" data-i="${t.i}">on shared page ${esc(t.page)}</button>`
        : `<span class="dim">to</span> ${to}${t.far ? '<span class="dim">(sent far)</span>' : ''}`;
    return `<article class="msg ${t.by === left ? 'left' : 'right'} k-${esc(t.kind)}" data-i="${t.i}" style="--c:${modelColor(t.model)}">
      <div class="msg-head">${nameTag(t.by, t.model)} ${what}<span class="msg-day">day ${esc(t.day)}</span></div>
      ${t.text ? `<div class="words">${esc(t.text)}</div>` : t.kind === 'give' ? '' : '<div class="none">No words.</div>'}
    </article>`;
  }

  async _beingSideFor(what, agents, v) {
    this._sideKey = `${what}-who`;
    this.side.innerHTML = `
      <input class="wl-input" type="search" data-set="filter" placeholder="Find a being" aria-label="Find a being" value="">
      <div class="side-list">${agents.map((a) => `<button type="button" class="side-row ${a.name === v.who ? 'active' : ''}" data-do="talk" data-who="${esc(a.name)}" style="--c:${modelColor(a.model)}" title="${esc(a.model)}"><span class="side-name">${esc(a.name)}</span><span class="side-n">${count(a.say + a.give)}</span></button>`).join('')}</div>`;
    this.filter = '';
  }

  _partners(v, agents, all) {
    const key = `partners:${v.who}:${all.length}`;
    if (this._sideKey !== key) {
      this._sideKey = key;
      const models = Object.fromEntries(agents.map((a) => [a.name, a.model]));
      this.side.innerHTML = `
        <label class="side-pick">Being
          <select class="wl-input" data-set="talker">${agents.map((a) => `<option ${a.name === v.who ? 'selected' : ''}>${esc(a.name)}</option>`).join('')}</select>
        </label>
        <div class="side-title">Spoke and traded with</div>
        <div class="side-list">
          <button type="button" class="side-row" data-do="talk" data-who="${esc(v.who)}" data-other=""><span class="side-name">Everyone</span><span class="side-n">${count(all.length)}</span></button>
          ${partners(v.who, all).map(([name, p]) => `<button type="button" class="side-row" data-do="talk" data-who="${esc(v.who)}" data-other="${esc(name)}" style="--c:${modelColor(models[name])}" title="${esc(`${plural(p.say, 'message')}, ${plural(p.give, 'gift')}`)}"><span class="side-name">${esc(partyName(name))}</span><span class="side-n">${count(p.say + p.give)}</span></button>`).join('')}
        </div>`;
    }
    for (const row of this.side.querySelectorAll('.side-row')) {
      const on = row.dataset.other === (v.other || '');
      if (on && !row.classList.contains('active')) row.scrollIntoView({ block: 'nearest' });
      row.classList.toggle('active', on);
    }
  }

  // --- shared pages --------------------------------------------------------------

  async _pages(v, turn) {
    const words = this.host.words;
    this.title.textContent = v.page ? `Shared page ${v.page}` : 'Shared pages';
    this.cols.innerHTML = '';
    this._wait('the shared pages');
    const pages = await words.pages();
    if (turn !== this._turn) return;
    const key = `pages:${pages.length}`;
    if (this._sideKey !== key) {
      this._sideKey = key;
      this.side.innerHTML = `<div class="side-title">${plural(pages.length, 'shared page')}</div><div class="side-list">${pages.map((p) => `
        <button type="button" class="side-row tall" data-do="page" data-page="${esc(p.page)}" style="--c:${modelColor(p.model)}">
          <span class="side-name">Page ${esc(p.page)}, begun by ${esc(p.by)}</span>
          <span class="side-sub">${plural(p.lines, 'line')}, ${plural(p.hands?.length || 0, 'hand')}, day ${esc(p.day)} to ${esc(p.last)}</span>
        </button>`).join('')}</div>`;
    }
    for (const row of this.side.querySelectorAll('.side-row')) row.classList.toggle('active', Number(row.dataset.page) === Number(v.page));
    if (!pages.length) {
      this.tools.innerHTML = '';
      this.main.innerHTML = '<p class="empty">Nobody has written on a shared page in this world.</p>';
      return;
    }
    if (!v.page) {
      this.tools.innerHTML = '';
      this.main.innerHTML = '<p class="empty">Choose a page from the list. Several beings write on the same page, and all can read it.</p>';
      return;
    }
    this.tools.innerHTML = `
      <button type="button" class="xbtn" data-jump="first">First line</button>
      <button type="button" class="xbtn" data-jump="last">Last line</button>
      ${this._followBox()}`;
    const lines = await words.page(v.page);
    if (turn !== this._turn) return;
    const p = pages.find((x) => Number(x.page) === Number(v.page));
    this.cols.innerHTML = `<div class="talk-head"><span>${plural(lines.length, 'line')}${p?.hands ? ` by ${plural(p.hands.length, 'being')}` : ''}, from the first to the last</span></div>`;
    let n = 0;
    this.main.innerHTML = this._byDay(lines, (ln) => {
      n += 1;
      return `<article class="line" data-i="${ln.i}" style="--c:${modelColor(ln.model)}"><div class="msg-head"><span class="line-n">${n}</span>${nameTag(ln.by, ln.model)}<button type="button" class="link" data-do="books" data-who="${esc(ln.by)}" data-day="${esc(ln.day)}">their books that day</button></div><div class="words">${esc(ln.text)}</div></article>`;
    });
    this._settle(v);
  }

  // --- all beings -------------------------------------------------------------------

  async _beings(v, turn) {
    this.title.textContent = `The beings, day ${this.host.day()}`;
    this.cols.innerHTML = '';
    this._sideKey = '';
    this.side.innerHTML = '';
    if (!this.main.querySelector('table')) this._wait('the list');
    const agents = await this.host.words.agents();
    if (turn !== this._turn) return;
    this.tools.innerHTML = `<span class="dim">${plural(agents.length, 'being')}. Click a name to see them on the globe. Counts are for the whole history.</span>`;
    const now = new Map((this.host.frame()?.people || []).map((p) => [p.name, p]));
    const rows = agents.map((a) => {
      const p = now.get(a.name);
      return { ...a, state: !p ? DASH : !p.alive ? 'dead' : p.awake ? 'awake' : 'asleep', energy: p?.alive ? p.energy : null };
    });
    const { key, down } = this.sort;
    rows.sort((a, b) => {
      const x = a[key];
      const y = b[key];
      const d = typeof x === 'string' || typeof y === 'string' ? String(x).localeCompare(String(y)) : (x ?? -1) - (y ?? -1);
      return (down ? -d : d) || a.name.localeCompare(b.name);
    });
    const heads = [['name', 'Name'], ['model', 'Model'], ['state', 'State'], ['energy', 'Energy'], ['public', 'Public entries'], ['private', 'Private entries'], ['say', 'Messages'], ['wrote', 'Page lines'], ['give', 'Gifts']];
    const top = this.main.scrollTop;
    this.main.innerHTML = `<table class="roster"><thead><tr>${heads.map(([k, t]) => `<th aria-sort="${key === k ? (down ? 'descending' : 'ascending') : 'none'}"><button type="button" data-sort="${k}">${t}${key === k ? (down ? ' ▼' : ' ▲') : ''}</button></th>`).join('')}<th></th></tr></thead>
      <tbody>${rows.map((a) => `<tr class="is-${a.state}">
        <td>${nameTag(a.name, a.model)}</td><td>${esc(a.model)}</td><td>${a.state === 'dead' && a.died ? `dead since the night of day ${esc(a.died)}` : a.state}</td><td class="n">${num(a.energy, 2)}</td>
        <td class="n">${count(a.public)}</td><td class="n">${count(a.private)}</td><td class="n">${count(a.say)}</td><td class="n">${count(a.wrote)}</td><td class="n">${count(a.give)}</td>
        <td><button type="button" class="xbtn" data-do="books" data-who="${esc(a.name)}">Books</button> <button type="button" class="xbtn" data-do="talk" data-who="${esc(a.name)}">Conversations</button></td></tr>`).join('')}</tbody></table>`;
    this.main.scrollTop = v.top ?? top;
  }

  // --- search -----------------------------------------------------------------------

  async _search(v, turn) {
    this.title.textContent = 'Search all words';
    this.tools.innerHTML = '';
    this._sideKey = '';
    this.side.innerHTML = '';
    if (!this.cols.querySelector('#rd-q')) {
      this.cols.innerHTML = `<div class="search-head"><input id="rd-q" class="wl-input" type="search" data-set="q" placeholder="A word or a few words, as they wrote them" aria-label="Words to find"><div id="rd-kinds" class="seg"></div><span id="rd-found" class="dim" aria-live="polite"></span></div>`;
      const box = this.cols.querySelector('#rd-q');
      box.value = v.q || '';
      box.focus();
    }
    const q = (v.q || '').trim();
    if (q.length < 2) {
      this.hits = [];
      this.cols.querySelector('#rd-kinds').innerHTML = '';
      this.cols.querySelector('#rd-found').textContent = '';
      this.main.innerHTML = '<p class="empty">Searches the public and private books, the messages, the shared pages and the words that went with gifts.</p>';
      return;
    }
    this.shownHits = 60;
    this.openHits = new Set();
    this._wait('all words');
    const talk = (await this.host.words.talk({ words: q })).map((t) => ({ ...t }));
    if (turn !== this._turn) return;
    this.hits = talk;
    this._drawHits(q, 'Reading the books…');
    let last = 0;
    await this.host.words.searchBooks(q, (found, done, total) => {
      if (turn !== this._turn) return;
      this.hits = [...talk, ...found];
      if (done === total || performance.now() - last > 600) {
        last = performance.now();
        this._drawHits(q, done < total ? `Still reading: the books of ${done} of ${total} beings are done…` : '');
      }
    }, () => turn === this._turn);
    if (turn === this._turn) {
      this._drawHits(q, '');
      if (v.top !== undefined) this.main.scrollTop = v.top;
    }
  }

  _drawHits(q, doing) {
    const n = { all: this.hits.length };
    for (const h of this.hits) n[h.kind] = (n[h.kind] || 0) + 1;
    this.cols.querySelector('#rd-kinds').innerHTML = [['all', 'All'], ...Object.entries(KIND_NAMES)].map(([k, t]) => `<button type="button" class="xbtn ${this.searchKind === k ? 'active' : ''}" data-hits="${k}">${t} ${count(n[k] || 0)}</button>`).join('');
    const hits = this.hits.filter((h) => this.searchKind === 'all' || h.kind === this.searchKind).sort((a, b) => a.i - b.i || a.kind.localeCompare(b.kind));
    const part = hits.slice(0, this.shownHits);
    this.cols.querySelector('#rd-found').textContent = doing || (part.length < hits.length ? `${count(part.length)} of ${count(hits.length)} shown` : plural(hits.length, 'find'));
    this.main.innerHTML = part.map((h) => this._hit(h, q)).join('')
      + (part.length < hits.length ? `<button type="button" class="xbtn wide" data-more-hits="1">Show ${count(Math.min(60, hits.length - part.length))} more of ${count(hits.length)}</button>` : '')
      || `<p class="empty">${doing ? esc(doing) : `Nobody used the words “${esc(q)}”.`}</p>`;
  }

  _hit(h, q) {
    const book = h.kind === 'public' || h.kind === 'private';
    const where = book ? `<span class="tag ${h.kind === 'public' ? 'pub' : 'prv'}">${h.kind} book</span>`
      : h.kind === 'wrote' ? `<span class="tag">shared page ${esc(h.page)}</span>`
        : h.kind === 'give' ? `<span class="tag">gift: ${num(h.units, 2)} ${esc(h.what)} to ${esc(toLabel(h.to.length ? h.to : h.label))}</span>`
          : `<span class="tag">to ${esc(toLabel(h.to.length ? h.to : h.label))}</span>`;
    const key = `${h.kind}:${h.i}`;
    const whole = this.openHits.has(key);
    const at = h.text.toLowerCase().indexOf(q.toLowerCase());
    let from = Math.max(0, at - 110);
    let to = Math.min(h.text.length, Math.max(at, 0) + 210);
    if (from > 0) from = h.text.indexOf(' ', from) + 1 || from;
    if (from > at && at >= 0) from = Math.max(0, at - 20);
    if (to < h.text.length) to = Math.max(h.text.lastIndexOf(' ', to), at + q.length);
    const cut = from > 0 || to < h.text.length;
    const body = whole || !cut ? marked(h.text, q) : `${from > 0 ? '… ' : ''}${marked(h.text.slice(from, to), q)}${to < h.text.length ? ' …' : ''}`;
    const door = book ? `<button type="button" class="link" data-do="books" data-who="${esc(h.by)}" data-i="${h.i}">Open the book here</button>`
      : h.kind === 'wrote' ? `<button type="button" class="link" data-do="page" data-page="${esc(h.page)}" data-i="${h.i}">Open the page here</button>`
        : `<button type="button" class="link" data-do="talk" data-who="${esc(h.by)}" data-other="${esc(h.to.length === 1 ? h.to[0] : '')}" data-i="${h.i}">Open the conversation here</button>`;
    return `<article class="hit" style="--c:${modelColor(h.model)}"><div class="msg-head">${nameTag(h.by, h.model)}${where}<span class="msg-day">day ${esc(h.day)}</span></div>
      <div class="words">${body}</div>
      <div class="hit-doors">${cut ? `<button type="button" class="link" data-hit="${esc(key)}">${whole ? 'Show less' : `Show the whole text (${count(h.text.length)} characters)`}</button>` : ''}${door}${goDay(h.day)}</div></article>`;
  }

  // --- what happens inside the reader ----------------------------------------------

  _onInput(e) {
    const set = e.target.dataset.set;
    if (set === 'filter') {
      this.filter = e.target.value;
      this._applyFilter();
    } else if (set === 'q') {
      clearTimeout(this._typing);
      this._typing = setTimeout(() => {
        if (this.view?.v !== 'search') return;
        this.view = { v: 'search', q: e.target.value };
        this.searchKind = 'all';
        this.render();
        this.host.onView(this.view);
      }, 350);
    }
  }

  _onChange(e) {
    const set = e.target.dataset.set;
    if (set === 'follow') this._setFollow(e.target.checked);
    else if (set === 'said') {
      this.withSaid = e.target.checked;
      this._redrawBooks();
    } else if (set === 'talker') this.open({ v: 'talk', who: e.target.value });
  }

  /** Draws the books again in another form and stays on the day that was being read. */
  _redrawBooks() {
    const top = this.main.getBoundingClientRect().top;
    const here = [...this.main.querySelectorAll('.rd-day')].find((s) => s.getBoundingClientRect().bottom > top + 4);
    const follow = this.follow;
    this.view = { v: 'books', who: this.view.who, day: here ? Number(here.dataset.day) : undefined };
    this.render().then(() => this._setFollow(follow));
  }

  _onClick(e) {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.cols) {
      this.columns = b.dataset.cols;
      this._redrawBooks();
    } else if (b.dataset.jump) {
      this._setFollow(false);
      this.main.scrollTop = b.dataset.jump === 'first' ? 0 : this.main.scrollHeight;
    } else if (b.dataset.sort) {
      const key = b.dataset.sort;
      this.sort = { key, down: this.sort.key === key ? !this.sort.down : !['name', 'model', 'state'].includes(key) };
      this.render();
    } else if (b.dataset.hits) {
      this.searchKind = b.dataset.hits;
      this.shownHits = 60;
      this._drawHits((this.view.q || '').trim(), '');
    } else if (b.dataset.moreHits) {
      const top = this.main.scrollTop;
      this.shownHits += 60;
      this._drawHits((this.view.q || '').trim(), '');
      this.main.scrollTop = top;
    } else if (b.dataset.hit) {
      const top = this.main.scrollTop;
      const key = b.dataset.hit;
      if (this.openHits.has(key)) this.openHits.delete(key);
      else this.openHits.add(key);
      this._drawHits((this.view.q || '').trim(), '');
      this.main.scrollTop = top;
    }
  }
}

function nameOrMachine(s) {
  return esc(toLabel(s.to.length ? s.to : s.label));
}

/** Whom a being spoke and traded with, the most first: [[name, { say, give }], …]. */
export function partners(who, items, upToDay = Infinity) {
  const n = new Map();
  for (const t of items) {
    if (t.day > upToDay || t.kind === 'wrote') continue;
    const others = t.by === who ? t.to : [t.by];
    for (const o of others) {
      if (!o || o === who) continue;
      if (!n.has(o)) n.set(o, { say: 0, give: 0 });
      n.get(o)[t.kind] += 1;
    }
  }
  return [...n.entries()].sort((a, b) => (b[1].say + b[1].give) - (a[1].say + a[1].give) || a[0].localeCompare(b[0]));
}

export { foldable };
