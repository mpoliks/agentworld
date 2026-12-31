# World Lab: how the parts talk to each other

`python -m scripts.swarm.native.console --port 8777` serves this page. It shows a
recorded world, follows a running one, or plays a **demo** whose figures are moved by
a script and not by models.

## The words of a world

The day frames carry short pieces only. Whole texts come from the archive
(`scripts/swarm/native/console_archive.py`), asked for when a reader opens them.
`id` is a recording's id from `/api/recordings`, `tail` for the run being followed,
or left out for the demo.

| Address | Gives |
| --- | --- |
| `/api/archive/agents?id=` | `{name, agents: [{name, model, died, public, private, say, wrote, give}]}`: the last five are counts, `died` a day or null |
| `/api/archive/book?id=&agent=` | `{agent, model, entries: [{i, day, public, private}]}`: both books, in order; either text can be empty |
| `/api/archive/talk?id=&agent=&with=&day=&kind=&q=&offset=&limit=` | `{total, offset, items: [{i, day, kind, by, model, to, label, text, …}]}`, oldest first. `kind` is any of `say,wrote,give`; `with` leaves only what passed between two beings; `q` finds words. `say` adds `far`; `wrote` adds `page`; `give` adds `what` and `units` |
| `/api/archive/pages?id=` | `{pages: [{page, by, model, day, last, lines, hands}]}` |
| `/api/archive/page?id=&page=` | `{page, lines: [{i, day, by, model, text}]}` |

`i` is the place of the event in the history, the same everywhere. In a day frame each
piece of `comms` carries `i`, and `cut: true` when its text is shortened there;
`comms_total` says how many pieces the day had.

## Words used on the page

- A being's **public book** can be read by all others, its **private book** by nobody else. **Shared pages** are what several beings write on. These are three different things.
- **Demo** always means a scripted world. Models play only in recorded and followed worlds.
- The beings' world has no water. Nothing on the globe may suggest that it has.
