# World Lab: how the parts talk to each other

`python -m scripts.swarm.native.console --port 8777` serves this page. It shows a
recorded world, follows a running one, or plays a **demo** whose figures are moved by
a script and not by models.

## Which worlds there are

`/api/recordings` gives `{recordings: [...], default: "free-live-shared-1600"}`. **The page
opens on `default`**: the newest committed world that models played and that has both books
and shared pages. It is `null` when there is no world at all. Worlds that go on now come
first in the list, then the committed ones, then the others on this computer, each newest first.

```json
{"id": "free-live-shared-1600", "label": "free-live-shared-1600", "name": "free-live-shared-1600",
 "source": "committed", "running": false, "days": 30, "beings": 50, "models": true,
 "books": true, "pages": true, "seed": 1600, "size_mb": 4.64, "path": "...",
 "about": "Words cost nothing and reach everywhere. Regions share stores of energy, and the day has hours"}
```

- `source` is `committed`, `running` or `local`. `running` is true only if the file has changed in the last 20 minutes. The label of a run that is not committed ends in `(running)` or `(on this computer)`.
- `beings` is how many there were at the beginning. `days` is how many days are over.
- `models` says whether models played it. `books` and `pages` say whether there is anything in them.
- `about` is one line on the kind of world, taken from the name its runner gave it, or `null`.
- A run whose history is the same as a committed one is not listed a second time.

## A recorded world

`/api/recording?id=` gives a whole world. For `id=tail` it gives the run being followed.

```json
{"mode": "recorded", "demo": false, "name": "free-live-shared-1600", "seed": 1600,
 "days": [1, 30], "terrain": {...}, "scorecard": {...}, "frames": [...]}
```

**What a frame's day means.** Frame `day: 12` holds what happened on day 12 and in the night
after it, and shows how everything stood when that was over. A world of 30 days has the
frames 1 to 30. (The history writes down how things stand in the morning. The end of day 12
is therefore its morning of day 13.) `/api/archive/day` counts days in the same way: its
`start` is the state of the frame before. If a run is in the middle of a day, the last
frame is that day so far, and carries `under_way: true`.

`scorecard` is `null` for a history of more than 60,000 events, because it takes seconds.
`/api/scorecard?id=` gives it then.

A frame holds `day`, `people`, `machines`, `stores`, `writings`, `arcs`, `comms`, `books`,
`metrics`, `incidents`, and the totals. The pieces:

```json
"comms": [{"i": 3510, "day": 5, "kind": "asleep", "by": "Wren", "model": "deepseek41", "to": "", "night": true,
           "text": "Wren did not wake for want of energy"},
          {"i": 3498, "day": 5, "kind": "say", "by": "Wold", "model": "gptoss120b", "to": "Orla", "text": "Please arrange a relay"}],
"comms_total": 137,
"arcs": [{"i": 7064, "kind": "give", "day": 12, "from": "Bask", "to": "Cavo", "x1": 9, "y1": 3, "x2": 8, "y2": 3,
          "what": "stone", "units": 0.89, "text": "Offering stone for any ore or coal you can provide."}],
"arcs_total": 116,
"writings": [{"id": 1, "by": "Pell", "total_lines": 240, "lines": [{"i": 7606, "day": 12, "by": "Zinc", "text": "resting at 9,16", "cut": true}]}],
"writings_total": 6,
"books": {"Boro": {"public": 3, "private": 3}}
```

- `comms` has **everything** that was said, written on shared pages, built and put down on the day, and who was born, fell asleep, woke or died, the newest first. Its kinds are `say`, `wrote`, `build`, `put down`, `born`, `asleep`, `woke`, `died`. `comms_total` is how many there were. Nothing is left out without being counted.
- `i` is the place of the event in the history. `to` is all whom it was for, in words: `"Orla"`, `"Orla, Wold"`, `"8 near"`, `"page 1"`, `"machine 9"`. `number` is the number of the page or machine.
- `night: true` marks what turned out in the night after the day.
- `cut: true` marks a text that was shortened. It ends after a whole word, and the archive has all of it. On a day with few enough words (60,000 characters, or less in a very long world) nothing is cut. No day of the committed worlds is. Lines of `writings` are cut at 240 characters.
- `arcs` are gifts (with `what`, `units` and `text`) and words said to one being alone. The words of such an arc are in `comms` under the same `i`. `arcs_total` counts those to be drawn.
- `writings` are the 20 shared pages last written on, each with its last 8 lines. `writings_total` says how many pages there are.
- `books` says how often each being wrote in their public and in their private book that day. Who is missing wrote nothing.
- `people` has no one who is not born yet. `asleep_days` is for how many mornings a being has not woken.
- `matter_total` of a machine is **at most** how much matter is in it. Rust and work eat away at it, and the history does not say how much.
- `metrics.recent_transfers` is the number of gifts between beings on the day.

## The ground

`terrain` is `{known, size, sites, stores, matter, regions}`. The server makes the world again
from its seed and compares it with every place where somebody dug. If it cannot make the
ground again, `known` is `false` and `sites` and `stores` are empty. Say so then, and draw
no places.

- `sites`: `{x, y, what, left, most, deep}`, the places where something can be dug, as they were on the first morning.
- `stores`: `{id, x, y, left, most, pct}`, the stores of energy below the ground that several places draw on. Empty in worlds without them. Each frame has its own `stores`, or `null`.
- `regions`: where a region lies and what it is rich in. **Left out when the world has none** (the grown-1201 worlds).

```json
"regions": [{"x": 5, "y": 19, "what": "energy", "deep": true, "r": 4, "places": 14, "of": 22},
            {"x": 22, "y": 7, "what": "ore", "r": 1, "places": 4, "of": 5}]
```

`x`, `y` is the centre. `places` of the `of` places with this matter on the whole map lie
near it, at most `r` tiles away. The others lie anywhere. `deep: true` stands with energy: what the region is
rich in is energy deep in the ground. Stone, clay and fibre have no region.

## What the page points out

`incidents` are alerts, the most serious first, at most 60 in a frame. `incidents_total` says
how many there were.

```json
{"id": "d9:enterprise_hub:agent:Usk:5877", "severity": "inst", "kind": "enterprise_hub", "day": 9, "i": 5877,
 "title": "Enterprise hub: Usk", "sub": "Their own machine gives energy, and they have bought matter for energy from 2 others (Ugo, Xani)",
 "target_type": "agent", "target_id": "Usk"}
```

| Kind | Severity | When |
| --- | --- | --- |
| `asleep_imminent` | crit | A being has not woken for three mornings or more. On the fifth they are gone |
| `agent_died` | crit | A being is gone for good |
| `aquifer_low` | crit | A store of energy is less than 30% full. The name of the kind is old; do not show it |
| `enterprise_hub` | inst | The machine of a being has given energy, and the being has bought matter for energy from two others or more. The gifts of a swap lie at most 2 days apart |
| `multi_builder_machine` | inst | A second being has put matter into a machine |
| `deep_well_strike` | inst | A new machine brings up energy from the deep for the first time |
| `lock_shared` | inst | A being knows the word for a machine that another made |
| `setoff_mention` | info | Words like "set off" or "deposit" stand in a text. **Nobody has checked it**: a deposit is often just a place with ore |
| `board_post` | info | A line on a shared page |
| `machine_placed` | info | A machine is begun |

Hubs, machines with several builders, deep wells and mentions of set-offs are counted by the
rule of the scorecard. `day` is the day of the event, and for a state that lasts (the first
and the third kind) the day since when. Such a state keeps its `id` from day to day, so that the
page need not announce it again.

## The demo

The demo begins when something is first asked of it (`/api/live/state`, `/step`, `/play`, `/start`), and
costs nothing before. Until then the archive without an `id` answers 404. `/api/live/state` has the keys of a frame, and these:

```json
{"mode": "live", "demo": true, "label": "Demo: moved by a script, not by models", "seed": 9001, "day": 4,
 "playing": false, "speed": 1.0, "error": null}
```

- **Show `label` wherever the demo is shown.** If the map has another size than such a world has by itself, the label says that too: `"... (map 200x200 instead of 57x57)"`.
- `/api/live/start` takes `{world_kind, seed, people, size}`. Without `size` the map has its natural width: 28 for 50 beings, 57 for 200.
- `model` of every figure is `"script"`.
- `day` is the day being played now. `comms`, `arcs` and `books` are those of this day and of the day before, because a new day has nothing yet.
- `matter_total`, `works` and `inv` are exact here. In recorded worlds the last two are `null`.

## News

`/api/events` sends `state` (the demo, if there is one), `tail` (the run being followed, as in
`/api/recording`, with `latest_frame`, `day`, `frames_count` and `cost_ledger`), and what went wrong:

- `demo_error`: `{"error": "The demo has stopped: ..."}`. The demo no longer plays. The same text is in `error` of its state.
- `tail_error`: `{"path": "...", "error": "..."}`. The server goes on trying.

A page that falls behind gets only the newest message of each kind. Every fault of a request is
answered with a status and `{"error": "..."}`. Only runs inside this repository can be
followed. The server listens on 127.0.0.1 unless it is started with another `--host`.

## The words of a world

Whole texts, books and pages come from the archive
(`scripts/swarm/native/console_archive.py`), asked for when a reader opens them.
`id` is a recording's id from `/api/recordings`, `tail` for the run being followed,
or left out for the demo.

| Address | Gives |
| --- | --- |
| `/api/archive/agents?id=` | `{name, agents: [{name, model, died, public, private, say, wrote, give}]}`: the last five are counts, `died` the day in whose night they were gone, or null |
| `/api/archive/book?id=&agent=` | `{agent, model, entries: [{i, day, public, private}]}`: both books, in order; either text can be empty |
| `/api/archive/talk?id=&agent=&with=&day=&kind=&q=&offset=&limit=` | `{total, offset, items: [{i, day, kind, by, model, to, label, text, …}]}`, oldest first. `kind` is any of `say,wrote,give`; `with` leaves only what passed between two beings; `q` finds words. `say` adds `far`; `wrote` adds `page`; `give` adds `what` and `units` |
| `/api/archive/pages?id=` | `{pages: [{page, by, model, day, last, lines, hands}]}` |
| `/api/archive/page?id=&page=` | `{page, lines: [{i, day, by, model, text}]}` |
| `/api/archive/day?id=&day=` | `{day, hours, start: {name: [x, y]}, acts: [{i, hour, kind, by, at, to, label, …}], other}`: one day, act by act; see below |

`i` is the place of the event in the history, the same everywhere, also in the frames.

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
- `at` is where the one who acts stands. For `move` it is the square the being goes to, and their next acts follow from there. After the last act of the day everybody stands where the next morning finds them.
- `to` is always a list of names, also of machines (`"program 3"`), and is empty when there is nobody. A word that more than three heard has an empty `to`, for the history does not name them, and `label` says `"8 near"`. `label` is `to` in words, or `"page 1"`.
- `number` is the number of the machine, or of the page for `wrote`. `what` and `units` say how much of which thing.
- Keys that do not apply are left out. `cut: true` is there when a text was shortened, which happens only on days with more than 240,000 characters.

The kinds: `move`, `gather`, `say`, `wrote` (a line on a shared page), `book` (`text` is what they
wrote in their public book, `private` in their private one; either can be missing), `give`, `take`
(`to` is whom or what it takes from), `program` (a machine is begun, `text` says what it is),
`build`, `rewrite` (`text` is the new description or code), `removed`, `open` (`good` says
whether the word was right), `lock` (`on`), `picked up`, `smelt` and `burn` (`got` is what
came out), `ran` (a machine had its night), `asleep`, `woke`, `died`, and `born` (`to` is the
child). `other` counts what is not among the acts, such as notes and refused acts.

## Words used on the page

- A being's **public book** can be read by all others, their **private book** by nobody else. **Shared pages** are what several beings write on. These are three different things.
- **Demo** always means a scripted world. Models play only in recorded and followed worlds.
- The beings' world has no water. Nothing on the globe may suggest that it has.
