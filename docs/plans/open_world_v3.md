# Open World v3: Scale, Epistemic Fog, Ontological Depth & Starting Diversity

*Architectural & experimental specification by Antigravity for Marek Poliks (1 Jan 2027). Additive layer on top of `Relays` / `Crews` (`scripts/swarm/native/open_world.py`) — leaves `crews.py`, `relays.py`, and all existing v1/v2 worlds 100% untouched.*

---

## 1. Diagnosis: Why `1752b` Still Reads Like a Closed Logistics Spreadsheet

Even with `3%` storage decay and four multi-region Relays live on `1752b`, transcripts on Days 1–3 converged immediately onto sterile, clean, tactical Slack/Jira prose (*"MATTER FOR BUILDING - Resources Known (Day 2) Coal: 8,16 (280+ remaining)"*, *"Pell at 15,18, holding 43.99 energy and 8.16 fibre"*). Four structural bottlenecks baked into the v1/v2 substrate force this:

1. **Forced status-report writing (`LOOKS_BACK`):** The prompt explicitly commands every being on every turn to write books *"in whole sentences, with names and numbers, so that a reader who knows nothing else of it understands it."*
2. **Closed, 100%-legible ontology:** Only 10 substances, 10 fixed machine jobs, exact tile quantities visible on sight, and one scalar objective (`energy`). There is nothing opaque, discoverable, cultural, or interpretive to theorize about or contest.
3. **Frictionless global Slack:** Free global DMs, globally readable public books, and a global shared wiki erase information locality, rumor, espionage, couriers, and regional cultural divergence.
4. **Undersized world & homogeneous starting states:** `50` identical blank-slate beings on `28×28` (`784` tiles) share identical physiology, starting energy, zero skills, zero heirlooms, and zero divergent curiosities or temperaments.

---

## 2. Design Mandate: 2–3 Orders Richer Without Compromising the Research Project

Every v3 mechanism must obey four hard scientific invariants:
1. **Strict neutrality:** Zero economic, political, or strategic coaching in `rules()` — physical and sensory facts only.
2. **Exact integer-hundredths conservation (`Sandbox.audit()`):** Energy and every raw/refined/compound matter unit balance dawn-to-dawn across beings, machines, ground tiles, relays, and anomalies.
3. **Isolated deterministic RNGs for matched-seed identification:** Biomes (`seed:biomes`), anomalies (`seed:anomalies`), starting diversity (`seed:origins`), and relays (`seed:relays`) never perturb each other or vary across `--think-scale` arms.
4. **Measurable institutional + epistemic + cultural outcomes:** All Phase 2 (`coase_compare.py` / `institutions_v2.py`) metrics continue to work alongside new discovery, information-network, charter, and linguistic-diversity metrics.

---

## 3. Six Structural Upgrades in `OpenWorld` (`scripts/swarm/native/open_world.py`)

### 3.1 Planetary Scale & Six Physical Biomes (`150` beings × `240×240` = `57,600` tiles, `73×` area)
- **Population & map scaling:** Default `150` beings (any multiple of `50`, preserving `handover.PANEL`'s exact model mix) on `size = max(80, round(math.sqrt(people * 384)))` (`139×139` for 50, `196×196` for 100, **`240×240` for 150**, `277×277` for 200). Crossing the globe on foot takes **15–25 days** (longer with loads through Basalt Highlands, Volcanic Rifts, or dust storms), while starting populations cluster into `8–10` regional valleys (`12–16` neighbours locally on Day 1, separated from other settlements by `60–140` tiles of wilderness) so both local civic life and multi-week continental expeditions emerge naturally.
- **Six deterministic physical biomes** (purely dry planetary geology — zero fake water — with real mechanical modifiers):

| Biome | Walk cost | Climate living cost | Wind / Sun / Fire | Characteristic deposits |
|---|---:|---:|---|---|
| **Basalt Highlands** (`highlands`) | `1.35×` | `1.15×` (cold) | Wind `1.35×`, Sun `0.9×` | `ore`, `quartz`, `stone`, `coal` |
| **Alkali Flats** (`alkali`) | `0.85×` | `1.05×` | Sun `1.35×`, Wind `0.8×` | `salt`, `sand`, `sulfur` |
| **Red Badlands** (`badlands`) | `1.10×` | `1.00×` | Normal | `clay`, `copper`, `ore`, `stone` |
| **Volcanic Rift** (`rift`) | `1.45×` | `1.15×` | Fire/smelt `1.25×` | `obsidian`, `coal`, `sulfur`, `ore` |
| **Scrub Steppe** (`steppe`) | `0.95×` | `0.90×` (mild) | Regrow `1.25×` | `timber`, `fibre`, `resin`, `herbs` |
| **Crystalline Frontier** (`frontier`) | `1.15×` | `1.05×` | Sparse springs, richest deep stores | `quartz`, `salt`, `copper`, + **Anomalies** |

### 3.2 Expanded Matter Taxonomy & Open Compound Synthesis (`combine`)
- **14 raw materials:** legacy 8 (`stone, clay, fibre, ore, coal, sand, copper, salt`) + 6 biome-native (`timber, obsidian, sulfur, quartz, resin, herbs`).
- **6 refined / synthesized compounds** (`iron`, `glass` via `fire`, plus `steel`, `ceramic`, `tonic`, `lens`, `pigment`, `sealant` via `combine` — and open-ended named craft recipes recorded per-agent so **knowledge of working recipes is local**, not globally broadcast!).
  - `steel` (`iron + coal`): high-strength structural matter for heavy machines & weapons.
  - `ceramic` (`clay + quartz`): heat/weather-resistant shelter & kiln material.
  - `tonic` (`herbs + salt`): medicinal compound (`use`/`consume` restores lost memory and grants a 1-day living-cost reduction!).
  - `lens` (`glass + quartz`): survey & optics component (doubles sight clarity on opaque deposits and boosts `signal` tower range!).
  - `sealant` (`resin + sulfur`): weatherproofing compound that cuts machine rust & local energy leak when held in a machine!
  - `pigment` (`clay + resin`): durable marking/cultural compound for permanent steles and high-visibility monuments.
- **Knowledge locality for `combine`:** A being discovers a compound by experimenting (`combine` with 2 materials) or learning it from someone/a physical scroll; once discovered, the recipe is recorded in that being's `known_recipes`, NOT automatically unlocked for all 150 beings.

### 3.3 Opaque Deposits & 12 Unlabeled World Anomalies (`inspect`, `feed`)
- **Qualitative sight (Fog of Measurement):** From `SEE = 4`, un-inspected resource sites show qualitative sensory descriptions (*"rich pale vein"*, *"faint dark seam"*, *"deep hum underfoot"*) rather than exact 3-digit integer stocks — exact measurements require `inspect` (or holding a `lens` / standing on the site after digging).
- **12+ Unlabeled Frontier Anomalies** (`round(12 * people / 150)`), placed across the frontier and biomes with **purely sensory descriptions** (their mechanics are **never** listed in `rules()`!):
  1. **Vitrified Ring** (*"a ring of warm vitrified pillars humming softly; dust drifts inward"*): feeding `quartz` + `copper` activates a 10-day resonance field that halves energy storage leak and grants `+1` bonus mind answer within `5` tiles.
  2. **Pitch Dome** (*"a cracked basalt dome seeping black resinous tar; sharp smell of sulfur"*): `inspect` + tapping yields volatile high-heat fuel (`coal` + `resin` / direct geothermal energy burst), or reacts violently if struck with force.
  3. **Grooved Monolith** (*"weathered slate slabs cut with deep geometric channels"*): posting a charter or attaching a `lens` turns it into a permanent high-range regional beacon (`28` tiles) readable across the valley.
  4. **Luminescent Sink** (*"a sunken hollow lined with pale glowing moss"*): tending it with `salt` + `clay` triggers a 10-day bloom of `herbs` and `resin` (`regrow × 2.5`) and lowers local living cost by `25%`.
- Agents must **explore, experiment (`inspect`, `give`, `write`, `build`), hypothesize, debate, hoard secrets, or contest control** of Anomalies.

### 3.4 Breaking the Global Slack (Local Voice, Signal Towers & Physical Charters)
- **Local speech (`HEAR = 5`):** `say` reaches beings within `5` tiles — no free telepathic cross-map DMs!
- **Signal Towers (`signal` job & `signal` act):** Beings can build signal towers (rated by `engineer` on `signal`, boosted by `copper` + `glass`/`lens` + height) that relay short transmissions up to `24` tiles (and chain tower-to-tower across the continent!). Whoever builds, powers, and locks a tower controls long-distance information flow.
- **Physical Writings, Local Public Books & Multi-Signature Charters (`write`, `sign`, `post`):**
  - **Public books are local:** You see a being's public mark only when within `SEE` (or when reading a physical copy they posted/handed over). No global lookup across 150 strangers!
  - **No global shared-pages wiki:** Instead, beings inscribe **physical scrolls** (`write` on `1.00` of matter), **post steles/boards** (`post`) fixed to a tile (readable within `SEE`), hand scrolls physically to couriers, and **co-sign (`sign`)** physical charters with unforgeable hand-marks (`In Mirt's hand (day 7): ...`), creating auditable treaties, IOUs, guild rolls, maps, and decrees.

### 3.5 Freed Voice & Four-Axis Seeded Starting Diversity (`seed:origins`)
- **Freed voice:** Deletes the `LOOKS_BACK` status-report straitjacket (*"with names and numbers, so that a reader who knows nothing else of it understands it"*). Tells beings simply that they have a private book only they see and a public mark seen by those who meet them — they may write notes, doubts, rumours, plans, poems, warnings, bargains, or nothing.
- **Four orthogonal axes of starting diversity** (deterministic per seed, identical across matched `--think-scale` arms):
  1. **Regional & Endowment Spread:** Spawned across `6–8` biome clusters (plus lone frontier drifters); log-normal starting energy (`12E`–`45E`, mean ~`25E`); asymmetric starting matter/heirlooms (a few start with a weathered tool, raw stock, or a physical map scroll pointing toward a distant Anomaly; others start empty-handed).
  2. **Embodied Aptitudes (`habit`):** Each being begins with 1–2 modest practiced skills (e.g., stonework, fire-tending, foraging, building, hauling) creating natural comparative advantage from Hour 1.
  3. **Fragmentary Memories & Rumors:** Each being wakes up with `2–3` partial, non-uniform memories (e.g., a biome landmark, an unverified rumor of a humming ring to the northeast, or a half-remembered craft hint like *"sand and quartz fused clear"*). No single being has the whole map.
  4. **Existential Temperament (12 orthogonal non-economic dispositions):** A single neutral sentence reflecting distinct curiosity, caution, sociability, skepticism, chronicling, wandering, hospitality, or territoriality — **zero economic/political jargon**, strictly breaking RLHF homogeneity.

### 3.6 Hearth Villages & Preserved Economic Pull
- **Hearth synergy:** When 2+ awake beings end the day near an active shelter (`live` machine) or fire, their nightly living cost drops by `15%` — giving physical gravity to settlements, taverns, and civic plazas.
- **Relays preserved at scale:** `6` Relays across `95×95` (scaling with population `round(4 * people / 100)`), retaining Claude Code's `3%` leak, `1 mix/day`, and P3-Direct settlement so cross-continental logistics still pulls real trade alongside discovery and civic life.

---

## 4. Research Protocol Preservation & New Evaluation Dimensions

Running matched-seed pairs (`--open-world --seed S --think-scale 1.0` vs `0.25`) holds **biomes, deposits, 12 anomalies, 6 relays, and all 150 starting beings' locations, endowments, aptitudes, rumors, and temperaments bit-for-bit identical**.

Alongside all existing Phase 2 metrics (`coase_compare.py`), Open World v3 tracks:
1. **Epistemic & Discovery:** `anomalies_inspected`, `anomalies_activated`, `compounds_discovered`, `recipe_diffusion_count`.
2. **Information Infrastructure:** `local_says`, `signal_transmissions`, `physical_scrolls_created`, `steles_posted`, `multi_signature_charters` (`len(signers) >= 2`).
3. **Discourse & Cultural Richness:** vocabulary entropy (type-token ratio & Shannon entropy of books/speech), fraction of non-coordinate/non-inventory discourse, regional lexical divergence across the 6 biomes.
4. **Civic & Spatial Emergence:** hearth settlement clusters, cross-biome caravan distance, contested anomaly/relay incidents.
