// The viewer without its server: what the page asks is answered from the files that console_page.py wrote beside it.
{
  const real = window.fetch.bind(window);
  const kept = new Map();
  const file = (path) => {
    if (!kept.has(path)) {
      kept.set(path, real(path).then((r) => {
        if (!r.ok) throw Object.assign(new Error('That is not on this page.'), { status: 404 });
        return r.json();
      }));
    }
    return kept.get(path);
  };
  const missing = (text) => Object.assign(new Error(text), { status: 404 });

  const talk = async (at, q) => {
    const kinds = (q.get('kind') || '').split(',').filter(Boolean);
    const wanted = kinds.length ? kinds : ['say', 'wrote', 'give'];
    const agent = q.get('agent') || '';
    const other = q.get('with') || '';
    const day = q.get('day') ? Number(q.get('day')) : null;
    const words = (q.get('q') || '').trim().toLowerCase();
    let carried = 0;
    const found = (await file(`${at}/talk.json`)).filter((t) => {
      if (day !== null && t.day !== day) return false;
      const ends = [t.by, t.label, ...(t.to || []), ...(t.kind === 'say' ? String(t.label).split(', ') : [])];
      if ((agent && !ends.includes(agent)) || (other && !ends.includes(other))) return false;
      if (agent && other && t.by !== agent && t.by !== other) return false;
      if (words && !String(t.text || '').toLowerCase().includes(words)) return false;
      if (t.carried && !wanted.includes('carried')) {
        carried += wanted.includes('give') ? 1 : 0;
        return false;
      }
      return wanted.includes(t.carried ? 'carried' : t.kind);
    });
    const from = Number(q.get('offset') || 0);
    const items = found.slice(from, from + Number(q.get('limit') || 200));
    return { total: found.length, offset: from, items, ...(carried ? { carried } : {}) };
  };

  const answer = async (path, q) => {
    if (path === '/api/recordings') return file('data/worlds.json');
    const at = `data/${encodeURIComponent(q.get('id') || '')}`;
    if (path === '/api/recording') return file(`${at}/recording.json`);
    if (path === '/api/scorecard') return (await file(`${at}/recording.json`)).scorecard;
    if (!path.startsWith('/api/archive/')) {
      if (path.endsWith('/pause') || path.endsWith('/stop')) return {};
      throw missing('This page only shows what has been recorded.');
    }
    const what = path.slice('/api/archive/'.length);
    if (what === 'agents') return file(`${at}/agents.json`);
    if (what === 'talk') return talk(at, q);
    const pick = async (name, key, text) => {
      const all = await file(`${at}/${name}.json`);
      const one = (name === 'pages' ? all.lines : all)[key];
      if (!one) throw missing(text);
      return one;
    };
    if (what === 'day') return pick('days', Number(q.get('day')), 'That day is not recorded.');
    if (what === 'book') return pick('books', q.get('agent'), 'There is no being of that name.');
    if (what === 'machine') return pick('machines', q.get('number'), 'There is no such machine.');
    if (what === 'pages') return { pages: (await file(`${at}/pages.json`)).pages };
    if (what === 'page') return pick('pages', q.get('page'), 'There is no such page.');
    throw missing('That is not on this page.');
  };

  window.fetch = async (url, opts) => {
    const asked = String(url?.url || url);
    if (!asked.startsWith('/api/')) return real(url, opts);
    const u = new URL(asked, 'http://here');
    try {
      return new Response(JSON.stringify(await answer(u.pathname, u.searchParams)), { headers: { 'Content-Type': 'application/json' } });
    } catch (err) {
      return new Response(JSON.stringify({ error: err.message }), { status: err.status || 500 });
    }
  };
  window.EventSource = class extends EventTarget {
    close() {}
  };
  document.documentElement.classList.add('static');
}
