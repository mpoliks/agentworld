// WORLD LAB · The running list: every act of the day at its hour, in plain words.
// The clock calls show(t) on every frame; only what is new is added to the page.

import { clock, esc, modelColor, actFamily, actWords, groupActs, shorten } from './reader_text.js';

const ROWS = 420; // as many lines as the page holds at once; earlier ones come back on a click
const NIGHT = 24;
const BUSY = 1500; // from so many lines a day on, digging and walking would drown the rest

export const FAMILIES = [['all', 'All'], ['words', 'Words'], ['gifts', 'Gifts'], ['books', 'Books'], ['news', 'News'], ['work', 'Work']];

/**
 * Gives every act the moment at which it is shown, and puts them in that order. What the history puts at
 * hour 24 is the night. The globe plays it in the last stretch before midnight, and `night` tells at what
 * hour it shows which act: { dusk, at: Map(i => hour) }. What the globe does not time is spread evenly.
 */
export function timeActs(acts, night = { dusk: 22, at: new Map() }) {
  const inTime = acts.map((a) => ({ ...a, hour: Number(a.hour ?? 0) })).sort((a, b) => a.hour - b.hour || a.i - b.i);
  const groups = groupActs(inTime).map((g) => ({ ...g, t: g.hour, family: actFamily(g.kind) }));
  const late = groups.filter((g) => g.hour >= NIGHT);
  late.forEach((g, j) => { g.t = night.at.get(g.i) ?? night.dusk + ((j + 1) / late.length) * (NIGHT - night.dusk); });
  groups.sort((a, b) => a.t - b.t);
  let seen = 0;
  groups.forEach((g, k) => {
    seen += g.n;
    g.k = k;
    g.seen = seen; // acts of the day up to and with this one
  });
  return groups;
}

export class Feed {
  constructor(el, models) {
    this.el = el;
    this.models = models; // (name) => model
    this.family = 'all';
    this.groups = [];
    this.rows = [];
    this.lo = 0;
    this.hi = 0;
    this.timed = true;
    this.stick = true;
    el.addEventListener('scroll', () => {
      this.stick = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
      el.parentElement.classList.toggle('held', !this.stick);
    }, { passive: true });
  }

  /** groups: what timeActs gave. timed: false when the day has no hours and is shown at once. */
  setDay(groups, timed = true) {
    this.groups = groups;
    this.busy = groups.length > BUSY;
    this.timed = timed;
    this.stick = true;
    this.el.parentElement.classList.remove('held');
    this._filter();
  }

  setFamily(family) {
    this.family = family;
    this._filter();
  }

  _filter() {
    this.rows = this.family === 'all' ? (this.busy ? this.groups.filter((g) => g.family !== 'work') : this.groups) : this.groups.filter((g) => g.family === this.family);
    this.lo = 0;
    this.hi = 0;
    this.el.innerHTML = '';
    if (this.t !== undefined) this.show(this.t);
  }

  /** How many acts there have been by the time t. */
  count(t) {
    const n = this._upTo(this.groups, t);
    return n ? this.groups[n - 1].seen : 0;
  }

  get total() {
    return this.groups.length ? this.groups[this.groups.length - 1].seen : 0;
  }

  _upTo(list, t) {
    if (!this.timed) return list.length;
    let a = 0;
    let b = list.length;
    while (a < b) {
      const m = (a + b) >> 1;
      if (list[m].t <= t) a = m + 1;
      else b = m;
    }
    return a;
  }

  show(t) {
    this.t = t;
    const want = this._upTo(this.rows, t);
    if (want === this.hi && this.el.childElementCount) return;
    if (want <= this.lo || want - this.hi > ROWS) {
      this.lo = Math.max(0, want - ROWS);
      this.hi = this.lo;
      this.el.innerHTML = '';
    }
    if (want < this.hi) {
      for (; this.hi > want; this.hi -= 1) this.el.lastElementChild?.remove();
    } else if (want > this.hi) {
      this.el.querySelector('.empty')?.remove();
      let html = '';
      for (let k = this.hi; k < want; k += 1) html += this._row(this.rows[k], k);
      this.hi = want;
      this.el.insertAdjacentHTML('beforeend', html);
      while (this.stick && this.hi - this.lo > ROWS) {
        this.el.querySelector('.act')?.remove();
        this.lo += 1;
      }
    }
    this._earlier();
    if (!this.hi) this.el.innerHTML = `<p class="empty">${this.rows.length ? 'Nothing has happened yet today.' : 'No such act on this day.'}</p>`;
    if (this.stick) this.el.scrollTop = this.el.scrollHeight;
  }

  _earlier() {
    const had = this.el.querySelector('.feed-more');
    if (!this.lo) {
      had?.remove();
      return;
    }
    const text = `Show ${this.lo} earlier`;
    if (had) had.textContent = text;
    else this.el.insertAdjacentHTML('afterbegin', `<button type="button" class="xbtn wide feed-more" data-do="earlier">${text}</button>`);
  }

  showEarlier() {
    const from = Math.max(0, this.lo - 300);
    let html = '';
    for (let k = from; k < this.lo; k += 1) html += this._row(this.rows[k], k);
    const first = this.el.querySelector('.act');
    const was = this.el.scrollHeight;
    if (first) first.insertAdjacentHTML('beforebegin', html);
    this.lo = from;
    this.stick = false;
    this._earlier();
    this.el.scrollTop += this.el.scrollHeight - was;
  }

  toNow() {
    this.stick = true;
    this.el.parentElement.classList.remove('held');
    this.el.scrollTop = this.el.scrollHeight;
  }

  act(k) {
    return this.rows[k];
  }

  _row(g, k) {
    const w = actWords(g);
    const both = Boolean(w.quote && w.secret);
    const words = (text, cls, lead) => {
      const line = text.replace(/\s+/g, ' ').trim();
      if (!line) return '';
      const short = shorten(line, both ? 75 : 110);
      return ` ${lead}<q class="${cls}">${esc(short ?? line)}${short || g.cut ? ' …' : ''}</q>`;
    };
    return `<button type="button" class="act f-${g.family} k-${esc(String(g.kind).replace(/\W/g, '-'))}" data-do="act" data-k="${k}">${this.timed ? `<span class="act-h">${clock(g.hour)}</span>` : ''}<span class="act-t"><b style="color:${modelColor(this.models(g.by))}">${esc(w.who)}</b> ${esc(w.rest)}${words(w.quote, '', both ? '<i>public</i> ' : '')}${words(w.secret, 'prv', both ? '<i>private</i> ' : '')}</span></button>`;
  }
}
