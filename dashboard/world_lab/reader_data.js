// WORLD LAB · Asks the archive for whole books, messages, shared pages and acts.
// The shapes are fixed in README.md. Answers are kept, so a text is asked for once.

const PAGE = 1000;

export class WorldWords {
  constructor() {
    this.id = null; // a recording's id, 'tail' for the run being followed, '' for the demo
    this.kept = new Map();
    this.noActs = false;
    this.hasActs = false;
  }

  open(id) {
    if (id === this.id) return;
    this.id = id;
    this.kept.clear();
    this.noActs = false;
    this.hasActs = false;
  }

  /** The world has grown (a followed run, the demo): ask again when somebody looks. */
  forget() {
    this.kept.clear();
  }

  _keep(key, make) {
    const had = this.kept.get(key);
    if (had) return had.promise;
    const entry = { value: undefined, promise: null };
    entry.promise = make().then((v) => {
      entry.value = v;
      return v;
    }, (err) => {
      if (this.kept.get(key) === entry) this.kept.delete(key);
      throw err;
    });
    this.kept.set(key, entry);
    return entry.promise;
  }

  /** An answer that is already here, or undefined. */
  peek(key) {
    return this.kept.get(key)?.value;
  }

  async _ask(what, params = {}) {
    const q = new URLSearchParams();
    if (this.id) q.set('id', this.id);
    for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== null && v !== '') q.set(k, v);
    const res = await fetch(`/api/archive/${what}?${q}`);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw Object.assign(new Error(data.error || `The server answered ${res.status}`), { status: res.status });
    return data;
  }

  agents() {
    return this._keep('agents', () => this._ask('agents').then((d) => d.agents || []));
  }

  book(agent) {
    return this._keep(`book:${agent}`, () => this._ask('book', { agent }));
  }

  /** Who began a machine, all the orders it got, and its trouble. Null when the server does not know. */
  machine(number) {
    return this._keep(`machine:${number}`, () => this._ask('machine', { number }).catch((err) => { if (err.status === 404) return null; throw err; }));
  }

  pages() {
    return this._keep('pages', () => this._ask('pages').then((d) => d.pages || []));
  }

  page(number) {
    return this._keep(`page:${number}`, () => this._ask('page', { page: number }).then((d) => d.lines || []));
  }

  /** Every message, line and gift that fits, however many there are. */
  talk({ agent = '', other = '', day = '', kind = '', words = '' } = {}) {
    return this._keep(`talk:${agent}:${other}:${day}:${kind}:${words}`, async () => {
      const items = [];
      for (;;) {
        const d = await this._ask('talk', { agent, with: other, day, kind, q: words, offset: items.length, limit: PAGE });
        items.push(...(d.items || []));
        if (!d.items?.length || items.length >= (d.total ?? 0)) return items;
      }
    });
  }

  /** The acts of one day with their hours, or null when this server does not serve them. */
  async day(day) {
    if (this.noActs) return null;
    try {
      const d = await this._keep(`day:${day}`, () => this._ask('day', { day }));
      this.hasActs = true;
      return d;
    } catch (err) {
      if (err.status !== 404) return null;
      // A day that was not played also answers 404. Only a world without any such day has no acts.
      if (!this.hasActs) this.noActs = true;
      return this.hasActs ? { day, hours: 'recorded', start: null, acts: [] } : null;
    }
  }

  /**
   * Looks for words in all books. The archive's q= covers messages, shared pages and gifts only,
   * so the books are read here, four at a time. onPart gets the finds so far.
   */
  async searchBooks(words, onPart, stillWanted = () => true) {
    const q = words.trim().toLowerCase();
    const todo = (await this.agents()).filter((a) => a.public || a.private).map((a) => a.name);
    const total = todo.length;
    const found = [];
    let done = 0;
    const worker = async () => {
      while (todo.length && stillWanted()) {
        const who = todo.shift();
        const book = await this.book(who);
        for (const e of book.entries || []) {
          for (const kind of ['public', 'private']) {
            if (e[kind].toLowerCase().includes(q)) found.push({ i: e.i, day: e.day, kind, by: who, model: book.model, text: e[kind] });
          }
        }
        done += 1;
        if (stillWanted()) onPart(found, done, total);
      }
    };
    await Promise.all([worker(), worker(), worker(), worker()]);
    return found;
  }
}
