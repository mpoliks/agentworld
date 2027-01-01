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
| `/api/archive/day?id=&day=` | `{day, hours, start: {name: [x, y]}, acts: [{i, hour, kind, by, at, to, label, …}], other}`: one day, act by act; see below |

`i` is the place of the event in the history, the same everywhere. In a day frame each
piece of `comms` carries `i`, and `cut: true` when its text is shortened there;
`comms_total` says how many pieces the day had.

## A day, hour by hour

`/api/archive/day` gives all that is needed to play one day. It works for recorded
worlds, for `tail` and for the demo.

```json
{"day": 5, "hours": "recorded",
 "start": {"Pram": [20, 19]},
 "acts": [
  {"i": 3094, "hour": 3.68, "kind": "say", "by": "Pram", "at": [20, 19], "to": ["Zeld"], "label": "Zeld", "text": "Pram, at 20,19. I walk to 15,19 today with"},
  {"i": 3095, "hour": 3.68, "till": 12.68, "kind": "move", "by": "Pram", "at": [15, 19], "to": [], "label": ""},
  {"i": 3465, "hour": 13.94, "kind": "give", "by": "Pram", "at": [15, 19], "to": ["Wold"], "label": "Wold", "what": "energy", "units": 3.32, "text": "Settles the stone account in full"},
  {"i": 3500, "hour": 24, "kind": "gather", "by": "program 1", "at": [23, 4], "to": [], "label": "", "number": 1, "what": "energy", "units": 1.08}],
 "other": {"remember": 10, "refused": 20}}
```

- `start` is where each being stood in the morning. Only those alive that morning are in it.
- `acts` stand in the order of the history. **Sort them by `hour` to play them**: one who works for nine hours also speaks in the first of them, and a reply comes from somebody else meanwhile.
- `hour` runs from 0 to 24 and says when an act begins. Work also has `till`, the hour at which it is done: a piece of work takes 3 hours, and a way takes one for every 2 tiles.
- `hours` is `"recorded"` when the history knows the hour of every answer. Words and gifts then have that hour. What comes after a way in the same answer happens when the way is done. In older worlds there was no clock: `hours` is `"guessed"`, the acts are spread evenly between hours 6 and 22 in their order, and nothing has a `till`. Say so on the page.
- Hour 24 is the night. Machines work then (`by` is `"program 1"`), and then it turns out who falls asleep, wakes or dies. Hour 0 is what was there before anybody did anything: the first machines on day 1.
- `at` is where the one who acts stands. For `move` it is the square the being goes to, and its next acts follow from there. After the last act of the day everybody stands where the next morning finds them.
- `to` is always a list of names, also of machines (`"program 3"`), and is empty when there is nobody. A word that more than three heard has an empty `to`, for the history does not name them, and `label` says `"8 near"`. `label` is `to` in words, or `"page 1"`.
- `number` is the number of the machine, or of the page for `wrote`. `what` and `units` say how much of which thing.
- Keys that do not apply are left out. `cut: true` is there when a text was shortened, which happens only on days with more than 240,000 characters.

The kinds: `move`, `gather`, `say`, `wrote` (a line on a shared page), `book` (`text` is what it
wrote in its public book, `private` in its private one; either can be missing), `give`, `take`
(`to` is whom or what it takes from), `program` (a machine is begun, `text` says what it is),
`build`, `rewrite` (`text` is the new description or code), `removed`, `open` (`good` says
whether the word was right), `lock` (`on`), `picked up`, `smelt` and `burn` (`got` is what
came out), `ran` (a machine had its night), `asleep`, `woke`, `died`, and `born` (`to` is the
child). `other` counts what is not among the acts, such as notes and refused acts.

## Words used on the page

- A being's **public book** can be read by all others, its **private book** by nobody else. **Shared pages** are what several beings write on. These are three different things.
- **Demo** always means a scripted world. Models play only in recorded and followed worlds.
- The beings' world has no water. Nothing on the globe may suggest that it has.
