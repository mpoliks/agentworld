"""Open World v3: continental scale, six physical biomes, opaque anomalies, open synthesis, local communication, physical charters, and seeded starting diversity.

Additive layer on top of Relays / Crews (docs/plans/open_world_v3.md). Leaves crews.py, relays.py, and all v1/v2 worlds untouched.

Core invariants preserved for the research project:
- Strict neutrality: physical and sensory facts only in rules() — zero economic/political coaching.
- Exact integer-hundredths conservation: Sandbox.audit() balances energy and all 22 materials dawn-to-dawn.
- Matched-seed causal identification: isolated deterministic RNGs (seed:biomes, seed:anomalies, seed:origins, seed:relays)
  ensure --think-scale arms share bit-for-bit identical geography, anomalies, relays, and initial beings.
"""

from __future__ import annotations

import json
import math
import random
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from scripts.swarm.native import problems
from scripts.swarm.native.crews import JOBS as CREWS_JOBS
from scripts.swarm.native.crews import CrewsGround
from scripts.swarm.native.free_words import READ
from scripts.swarm.native.industry import FROM, LOSS, RAWS, RUST
from scripts.swarm.native.recorded import ENTRY, MINE, OPEN, newest, shown
from scripts.swarm.native.relays import Relayed, Relays
from scripts.swarm.native.sandbox import (
    GATHER,
    PLACE,
    REACH,
    RUN,
    SEE,
    STEP,
    TEXT,
    E,
    Ground,
    No,
    Program,
    coin,
    dist,
    units,
)
from scripts.swarm.native.written import LINE, ROOM, SHEET, Writing, Written

# ------------------------------------------------------------------ Expanded Ontology

EXTRA_RAWS = ("timber", "obsidian", "sulfur", "quartz", "resin", "herbs")
OPEN_RAWS = (*RAWS, *EXTRA_RAWS)  # 14 raw materials
COMPOUND_RECIPES: dict[tuple[str, str], tuple[str, float, str]] = {
    ("coal", "iron"): ("steel", 1.35, "dense, hard alloy for heavy frames and edges"),
    ("clay", "quartz"): ("ceramic", 1.35, "heatproof, weather-resistant fired shell"),
    ("herbs", "salt"): ("tonic", 1.25, "sharp restorative draught; eases waking and steadies memory"),
    ("glass", "quartz"): ("lens", 1.20, "clear optic; sharpens sight and stretches signal reach"),
    ("resin", "sulfur"): ("sealant", 1.30, "dark pitch; slows rust and energy leak in a machine"),
    ("clay", "resin"): ("pigment", 1.40, "vivid lasting stain for steles and permanent marks"),
}
OPEN_COMPOUNDS = tuple(v[0] for v in COMPOUND_RECIPES.values())
OPEN_MATTER = (*OPEN_RAWS, *FROM.values(), *OPEN_COMPOUNDS)  # 22 total materials

OPEN_JOBS = {
    **CREWS_JOBS,
    "signal": "relays spoken messages and written notes across great distances",
}

HEAR_LOCAL = 5  # local voice radius in tiles (breaks global Slack)
SEE_RELAY = SEE + 4  # an old relay stands out over the land from this far
SEE_RELAY_HORIZON = 22  # subtle compass-only silhouette distance (no coordinates, IDs, or recipes)
SIGNAL_RANGE = 24  # base hop distance of a working signal tower
SIGNAL_LENS_BONUS = 12  # extra hop range when tower holds >= 1.00 lens
SIGNAL_COST = 10  # 0.10E per tower hop out of the tower's store
MONOLITH_BEACON_RANGE = 32  # range of an activated grooved monolith
COMBINE_MIN = 50  # minimum 0.50 of each input to attempt synthesis
TONIC_COST = 100  # 1.00 tonic consumed by use
VOLATILE_BURST = 160  # 1.60E portable field burst (~raw coal burn; never obsoletes furnaces/pumps)
OPEN_CODE = 6000  # max chars of a Python program in Open World
OPEN_STATE = 16000  # max chars of persistent program memory (never silently truncated!)
OPEN_ACTS = 60  # max acts a program may execute per night
OPEN_MAIL = 60  # recent mail entries passed into sight(z)
OPEN_BOX_MOST = 64000  # sandbox script wrapper ceiling passed to problems.run(..., most=...)
DRIFT_START = 14  # day when slow regional desiccation + distant bloom begin
DRIFT_RAMP = 14  # days over which regional drift ramps to full strength
DRIFT_END = 52  # day through which the continental shift persists
DRIFT_RADIUS = 22  # tile radius of a regional drift basin
ARRIVAL_INTERVAL = 10  # periodic newcomer wave cadence (days)

# ------------------------------------------------------------------ Six Physical Biomes

BIOMES: dict[str, dict] = {
    "highlands": {
        "label": "Basalt Highlands",
        "walk": 1.35,
        "climate": 1.15,
        "wind": 1.35,
        "sun": 0.90,
        "fire": 1.00,
        "regrow": 0.90,
        "native": ("ore", "quartz", "stone", "coal"),
        "sense": "dark fractured basalt ridges under a cold, steady wind",
    },
    "alkali": {
        "label": "Alkali Flats",
        "walk": 0.85,
        "climate": 1.05,
        "wind": 0.80,
        "sun": 1.35,
        "fire": 1.00,
        "regrow": 0.85,
        "native": ("salt", "sand", "sulfur"),
        "sense": "bright crusted salt pans glaring under open sky",
    },
    "badlands": {
        "label": "Red Badlands",
        "walk": 1.10,
        "climate": 1.00,
        "wind": 1.00,
        "sun": 1.05,
        "fire": 1.00,
        "regrow": 0.95,
        "native": ("clay", "copper", "ore", "stone"),
        "sense": "layered red clay gullies and iron-stained scree",
    },
    "rift": {
        "label": "Volcanic Rift",
        "walk": 1.45,
        "climate": 1.15,
        "wind": 1.00,
        "sun": 0.95,
        "fire": 1.25,
        "regrow": 0.80,
        "native": ("obsidian", "coal", "sulfur", "ore"),
        "sense": "cracked black glass ledges warm with dry sulfurous vents",
    },
    "steppe": {
        "label": "Scrub Steppe",
        "walk": 0.95,
        "climate": 0.90,
        "wind": 1.00,
        "sun": 1.00,
        "fire": 1.00,
        "regrow": 1.25,
        "native": ("timber", "fibre", "resin", "herbs"),
        "sense": "dry scrub, gnarled roots, and pale ochre loam",
    },
    "frontier": {
        "label": "Crystalline Frontier",
        "walk": 1.15,
        "climate": 1.05,
        "wind": 1.05,
        "sun": 1.10,
        "fire": 1.00,
        "regrow": 0.80,
        "native": ("quartz", "salt", "copper", "obsidian"),
        "sense": "quiet pale gravel plains broken by jutting mineral spires",
    },
}
BIOME_NAMES = tuple(BIOMES)

# ------------------------------------------------------------------ Opaque Sensory Labels (Fog of Measurement)

SENSORY_DEPOSIT = {
    E: "warm shimmering seepage",
    "stone": "pale bedded rock",
    "clay": "fine red-ochre earth",
    "fibre": "tough dry stalks",
    "ore": "heavy rust-streaked stone",
    "coal": "crumbly matte black seam",
    "sand": "pale wind-sorted grit",
    "copper": "green-stained mineral vein",
    "salt": "white crystalline crust",
    "timber": "sun-bleached petrified boughs",
    "obsidian": "razor-edged black glass",
    "sulfur": "pungent yellow crust",
    "quartz": "clear six-sided crystal clusters",
    "resin": "amber hardened sap knots",
    "herbs": "bitter aromatic dry leaves",
}

# ------------------------------------------------------------------ Unlabeled World Anomalies

ANOMALY_KINDS: dict[str, dict] = {
    "vitrified_ring": {
        "title": "Vitrified Ring",
        "clue": "a ring of warm vitrified pillars; dust drifts inward",
        "stirred": "a ring of warm vitrified pillars humming softly; dust drifts inward",
        "inspected": "shallow sockets of fused copper and clear crystal ring the inner plinth",
        "need": {"quartz": 300, "copper": 300},
        "traits": ("resonance", "optics"),
        "duration": 10,
        "radius": 5,
    },
    "pitch_dome": {
        "title": "Pitch Dome",
        "clue": "a cracked basalt dome seeping dark viscous pitch with a sharp smell",
        "inspected": "hollow vents beneath the crust hiss whenever black coal-dust or yellow brimstone touches them",
        "need": {"coal": 200, "sulfur": 200},
        "traits": ("volatility",),
        "duration": 10,
        "radius": 5,
    },
    "grooved_monolith": {
        "title": "Grooved Monolith",
        "clue": "tall weathered slate slabs cut with deep geometric channels",
        "inspected": "a recessed optical cradle near the crown catches light across the whole valley; stained grooves hold lasting marks",
        "need": {"lens": 100, "pigment": 200},
        "traits": ("optics", "mark"),
        "duration": 15,
        "radius": MONOLITH_BEACON_RANGE,
    },
    "luminescent_sink": {
        "title": "Luminescent Sink",
        "clue": "a sunken hollow lined with pale faintly glowing moss",
        "inspected": "brittle pale stems drink up white salt crust and fine clay dust along the rim",
        "need": {"salt": 300, "clay": 300},
        "traits": ("medicinal", "insulation"),
        "duration": 10,
        "radius": 5,
    },
}
ANOMALY_ORDER = tuple(ANOMALY_KINDS)

# ------------------------------------------------------------------ 12 Non-Economic Existential Temperaments

TEMPERAMENTS = (
    "You are drawn to strange, unexplained things and prefer testing a mystery with your own hands.",
    "You value quiet independence and judge others by what they actually do rather than what they promise.",
    "You are restless when staying too long in one place and feel pulled toward unmapped horizons.",
    "You care deeply about keeping an honest record of places, people, and what gets forgotten.",
    "You are protective of the ground where you settle and wary of uninvited strangers.",
    "You enjoy gathering people around a shared hearth and hearing travellers' tales.",
    "You prefer building lasting works that will still stand long after you are gone.",
    "You are cautious and methodical, preferring steady preparation over sudden gambles.",
    "You keep your own counsel and rarely reveal everything you have seen or learned.",
    "You are bold and willing to take risks that others shy away from when something unusual appears.",
    "You are curious about how different substances react and like experimenting with raw matter.",
    "You care about reputation and keeping your word once you have put your hand to a mark.",
)


# ------------------------------------------------------------------ Open-Ended Physical Property Table (Custom Synthesis)

MAT_TRAITS: dict[str, set[str]] = {
    "iron": {"durability", "edge"},
    "steel": {"durability", "edge"},
    "obsidian": {"edge", "volatility"},
    "stone": {"durability", "mark"},
    "clay": {"insulation", "mark"},
    "ceramic": {"insulation", "durability"},
    "quartz": {"optics", "resonance"},
    "glass": {"optics"},
    "lens": {"optics", "resonance"},
    "copper": {"resonance", "durability"},
    "herbs": {"medicinal"},
    "salt": {"medicinal", "insulation"},
    "tonic": {"medicinal"},
    "resin": {"insulation", "mark"},
    "sealant": {"insulation"},
    "sulfur": {"volatility"},
    "coal": {"volatility"},
    "timber": {"mark", "insulation"},
    "fibre": {"mark", "insulation"},
    "pigment": {"mark"},
    "ore": {"durability"},
    "sand": {"optics"},
}


CRAFT_NOUNS = frozenset({
    "alloy", "slag", "paste", "tar", "pitch", "mortar", "plaster", "cement", "glaze", "glass",
    "prism", "scope", "mirror", "lens", "lamp", "beacon", "optic", "salve", "balm", "draught",
    "tea", "elixir", "remedy", "tonic", "poultice", "tincture", "powder", "flare", "fuel", "charge",
    "torch", "spark", "bomb", "ash", "char", "ink", "dye", "stain", "paint", "varnish", "wax",
    "oil", "grease", "brick", "tile", "shell", "plate", "blade", "edge", "cord", "rope", "cloth",
    "seal", "mask", "banner", "charm", "idol", "totem", "relic", "mosaic", "crystal", "shard",
    "wire", "foil", "flux", "dust", "cake", "rod", "tube", "composite", "resin", "metal", "stone",
})
CHEMIST_NOISE = frozenset({
    "a", "an", "the", "of", "with", "and", "from", "made", "for", "into", "using", "to", "in",
    "on", "by", "or", "as", "is", "it", "this", "that", "my", "our", "their", "your", "try",
    "test", "testing", "make", "making", "repeat", "another", "small", "large", "big", "one",
    "two", "three", "check", "see", "sample", "batch", "experiment", "mix", "combine", "blend",
    "first", "second", "third", "again", "just", "some", "more", "little", "quick", "simple",
    "trial", "run", "new", "attempt", "craft", "any", "remaining", "all", "every", "other",
    "extra", "spare", "leftover", "nonsense", "random", "unknown", "thing", "stuff", "matter",
    "material", "materials", "compound", "mixture", "substance", "pair", "both",
})
TRAIT_FORMS: dict[str, str] = {
    "volatility": "charge",
    "optics": "prism",
    "medicinal": "salve",
    "edge": "alloy",
    "insulation": "mortar",
    "resonance": "crystal",
    "mark": "stain",
    "durability": "slag",
}


def _default_compound_name(a: str, b: str, traits: list[str]) -> str:
    form = next((TRAIT_FORMS[t] for t in traits if t in TRAIT_FORMS), "slag")
    # Keep higher-order default names concise (first word of each reactant)
    sa = re.split(r"[\s-]+", a)[0]
    sb = re.split(r"[\s-]+", b)[0]
    base = f"{sa}-{sb}" if sa != sb else f"refined {sa}"
    return f"{base} {form}"[:28]


def _pick_compound_name(a: str, b: str, text: str, default_name: str, existing: set[str]) -> str:
    """Use the first discoverer's clean physical label if valid; otherwise fall back to default_name.

    Never affects whether a reaction succeeds — only names an already-valid physical reaction.
    """
    low = str(text or "").lower()
    raw_words = re.findall(r"[a-z]+", low)
    nouns = [w for w in raw_words if w in CRAFT_NOUNS]
    candidate = ""
    if nouns:
        noun = nouns[0]
        idx = raw_words.index(noun)
        prev = raw_words[idx - 1] if idx > 0 else ""
        if prev and prev not in CHEMIST_NOISE and len(prev) >= 3:
            candidate = f"{prev} {noun}"
        elif len(raw_words) <= 3 and noun not in CHEMIST_NOISE:
            root_a = re.split(r"[\s-]+", a)[0]
            candidate = f"{root_a} {noun}"
    slug = re.sub(r"\s+", " ", (candidate or default_name).strip())[:28]
    if not slug or slug == E or slug in existing:
        slug = default_name
    if slug in existing:
        # Ensure uniqueness without colliding with existing matter names
        for k in range(2, 100):
            cand = f"{slug[:24]} {k}".strip()
            if cand not in existing:
                slug = cand
                break
    return slug


def _eval_pair_chemistry(seed, fa: str, fb: str, ta: set[str], tb: set[str], label_a: str, label_b: str) -> dict | None:
    """Stateless deterministic reaction oracle keyed strictly by (seed, sorted composition formulas).

    Supports unbounded higher-order discovery (blending discoveries with raw matter or other discoveries),
    is completely independent of evaluation order and discoverer-chosen names, and matches across arms.
    """
    ckey = (fa, fb) if fa <= fb else (fb, fa)
    rng = random.Random(f"{seed}:chem:{ckey[0]}|{ckey[1]}")
    shared = ta & tb
    # coal+sulfur always volatile; higher-order compounds react smoothly too so invention stays open-ended
    prob = 1.0 if ckey == ("coal", "sulfur") else 0.45 if shared else 0.22
    if rng.random() >= prob:
        return None
    traits = sorted((ta | tb) or {"durability"})[:3]
    return {
        "traits": traits,
        "yield": round(rng.uniform(1.15, 1.45), 2),
        "default_name": _default_compound_name(label_a, label_b, traits),
        "name": None,  # locked once by the first discoverer
        "desc": f"fused from {label_a} and {label_b}",
    }


def _build_world_chemistry(seed) -> dict[tuple[str, str], dict]:
    """Pre-populate base raw/fired pairs in world_recipes; higher-order pairs evaluate lazily with the same oracle."""
    base = sorted({*OPEN_RAWS, *FROM.values()})
    table: dict[tuple[str, str], dict] = {}
    for i, a in enumerate(base):
        for b in base[i + 1 :]:
            pair = (a, b)
            if pair in COMPOUND_RECIPES:
                continue
            spec = _eval_pair_chemistry(seed, a, b, MAT_TRAITS.get(a, set()), MAT_TRAITS.get(b, set()), a, b)
            if spec is not None:
                table[pair] = spec
    return table


class BiomeMap:
    """Deterministic six-biome continental field built from Voronoi seeds + ridge noise."""

    def __init__(self, seed, size: int):
        self.size = size
        rng = random.Random(f"{seed}:biomes")
        # 2-3 regions per biome so continents feel organic rather than 6 giant boxes
        self.anchors: list[tuple[int, int, str]] = []
        for b in BIOME_NAMES:
            for _ in range(2):
                self.anchors.append((rng.randrange(size), rng.randrange(size), b))
        self._cache: dict[tuple[int, int], str] = {}

    def at(self, pos: tuple[int, int]) -> str:
        pos = (int(pos[0]), int(pos[1]))
        got = self._cache.get(pos)
        if got is not None:
            return got
        x, y = pos
        best_b, best_d = "steppe", 1e18
        for ax, ay, b in self.anchors:
            # Slight deterministic warp so boundaries are rugged, not straight polygons
            warp = 2.2 * math.sin((x + ax) * 0.13) + 1.8 * math.cos((y - ay) * 0.11)
            d = math.hypot(x - ax, y - ay) + warp
            if d < best_d:
                best_d, best_b = d, b
        self._cache[pos] = best_b
        return best_b

    def info(self, pos: tuple[int, int]) -> dict:
        return BIOMES[self.at(pos)]

    def grid(self, step: int = 4) -> dict:
        """Compact downsampled biome grid for WORLD LAB planetary rendering."""
        step = max(1, int(step))
        cols = math.ceil(self.size / step)
        rows = []
        for gy in range(0, self.size, step):
            row = []
            for gx in range(0, self.size, step):
                row.append(BIOME_NAMES.index(self.at((min(self.size - 1, gx), min(self.size - 1, gy)))))
            rows.append(row)
        return {"step": step, "cols": cols, "legend": list(BIOME_NAMES), "cells": rows}


class Anomaly:
    """An unlabeled physical phenomenon in the world. Conserves deposited matter as a holder."""

    kind, gone, guard, mail, lock = "anomaly", None, 0, (), ""

    def __init__(self, n: int, at: tuple[int, int], archetype: str, bonus_trait: str | None = None):
        self.n = n
        self.name = f"anomaly {n}"
        self.at = tuple(at)
        self.archetype = archetype
        self.bonus_trait = bonus_trait
        spec = ANOMALY_KINDS[archetype]
        self.title = spec["title"]
        self.clue = spec["clue"]
        self.inspected_clue = spec["inspected"]
        self.need = dict(spec["need"])
        self.duration = int(spec["duration"])
        self.radius = int(spec["radius"])
        self.has = Counter()
        self.inspected_by: set[str] = set()
        self.active_until = 0
        self.activations = 0

    def active(self, day: int) -> bool:
        return self.active_until >= day

    def looks(self, day: int) -> str:
        """What the eye and ear make of it that day; some look or sound different while they are active."""
        return ANOMALY_KINDS[self.archetype].get("stirred", self.clue) if self.active(day) else self.clue

    def plain(self, day: int) -> dict:
        return {
            "id": self.n,
            "x": self.at[0],
            "y": self.at[1],
            "archetype": self.archetype,
            "title": self.title,
            "clue": self.clue,
            "discovered": bool(self.inspected_by) or self.activations > 0,
            "active": self.active(day),
            "active_until": self.active_until,
            "activations": self.activations,
            "store": {t: k for t, k in self.has.items() if k},
        }


class OpenWorldMixin:
    """Mixin placed before Relays/CrewsGround to create Open World v3."""

    raws = OPEN_RAWS
    matter = OPEN_MATTER
    jobs = OPEN_JOBS
    with_hands = (*Relays.with_hands, "inspect", "combine", "post", "sign", "use")
    head = 6  # full look budget so real-time negotiations and exploration don't get cut off mid-day
    many = 2  # continental relay density: 2 at 50 beings, 4 at 100, 6 at 150, 8 at 200
    replace_dead = False  # default False so matched --think-scale arms get identical exogenous arrivals

    def __init__(self, seed, people=150, size=None, replace_dead=None, **k):
        self.initial_people = people
        if replace_dead is not None:
            self.replace_dead = bool(replace_dead)
        self.biomes = None
        self.anomalies: dict[int, Anomaly] = {}
        self.surveyed: dict[str, set[tuple[int, int]]] = {}  # being -> tiles with measured deposits
        self.known_recipes: dict[str, set[str]] = {}  # being -> discovered compound names
        self.known_recipe_pairs: dict[str, dict[str, list[str]]] = {}  # being -> compound -> [in_a, in_b]
        self.known_sites: dict[str, dict[tuple[int, int], dict]] = {}  # being -> last-seen deposits
        self.known_machines: dict[str, dict[int, dict]] = {}  # being -> last-seen machines
        self.known_anomalies: dict[str, dict[int, dict]] = {}  # being -> last-seen landmarks
        self.known_steles: dict[str, dict[int, dict]] = {}  # being -> last-seen posted steles
        self.known_relays: dict[str, set[int]] = {}  # being -> discovered relay IDs (fog-of-world)
        self.world_recipes: dict[tuple[str, str], dict] = _build_world_chemistry(seed)  # deterministic pair physics
        self.custom_compounds: dict[str, dict] = {}  # name -> {inputs, traits, desc, maker, day}
        self.world_events: list[dict] = []  # active continental events (dust_storm, regional drift, etc.)
        self.regional_drifts: list[dict] = []  # slow multi-week regional desiccation & bloom schedules
        self.arrivals: list[dict] = []  # generational / frontier newcomer log
        self.chemist = None  # optional LLM naturalist judge(mats, text) -> {name, traits, yield, desc}
        self.temperaments: dict[str, str] = {}
        self.tonic_until: dict[str, int] = {}  # being -> day through which tonic eases living cost
        self.used_day: dict[tuple[str, str], int] = {}  # (being, effect) -> last day used (1/day cap)
        self.matter = OPEN_MATTER  # instance-level tuple so open synthesis can register new conserved substances
        # Planetary continental scale: 240x240 (57,600 tiles, 73x old 28x28) at 150 beings (~15-25 days to traverse on foot!)
        world_size = size or max(80, round(math.sqrt(people * 384)))
        self.biomes = BiomeMap(seed, world_size)
        super().__init__(seed, people=people, size=world_size, **k)
        self.writings = getattr(self, "writings", {})
        self.books = getattr(self, "books", {})
        self._place_anomalies()
        self._apply_starting_diversity()
        self._seed_biome_deposits()
        self._join_stores()
        self._relocate_starter_machines()
        self._plan_regional_drift()
        self.audit()

    # ------------------------------------------------------------------ deterministic world enrichment
    def _seed_biome_deposits(self):
        """Enrich valleys and the wide continent with biome-native deposits (isolated RNG)."""
        rng = random.Random(f"{self.seed}:open_sites")
        occupied = {*self.sites, *(r.at for r in self.relays.values()), *(a.at for a in self.anomalies.values())}

        # 1. Ensure each regional settlement valley has local springs & biome-native raw seams within 8 tiles
        for cx, cy in getattr(self, "settlement_centers", ()):
            b_info = self.biomes.info((cx, cy))
            for k in range(4):
                for _ in range(25):
                    ax = max(1, min(self.size - 2, cx + rng.randint(-7, 7)))
                    ay = max(1, min(self.size - 2, cy + rng.randint(-7, 7)))
                    if (ax, ay) not in occupied:
                        occupied.add((ax, ay))
                        what = E if k < 2 else rng.choice(b_info["native"])
                        self.sites[(ax, ay)] = {
                            "what": what,
                            "left": rng.randint(2800, 5000),
                            "flow": round(rng.randint(140, 280) * b_info["regrow"]),
                            "most": 6500,
                            **({"deep": rng.randint(10000, 26000)} if what == E and k == 0 else {}),
                        }
                        break

        # 2. Scatter biome-native frontier veins across the wide 240x240 continent
        extra_count = max(24, round(len(self.people) * 1.6))
        placed = 0
        for _ in range(extra_count * 4):
            if placed >= extra_count:
                break
            at = (rng.randrange(1, self.size - 1), rng.randrange(1, self.size - 1))
            if at in occupied:
                continue
            occupied.add(at)
            b_info = self.biomes.info(at)
            native_new = [m for m in b_info["native"] if m in EXTRA_RAWS]
            what = rng.choice(native_new) if native_new and rng.random() < 0.78 else rng.choice(b_info["native"])
            self.sites[at] = {
                "what": what,
                "left": rng.randint(2400, 6000),
                "flow": round(rng.randint(120, 260) * b_info["regrow"]),
                "most": 7000,
            }
            placed += 1

    def _join_stores(self):
        """Under each part of the world lies one store of energy, and every spring above it is fed from it: those that were added here too, by the rule of the older worlds."""
        for a, s in self.sites.items():
            if s["what"] == E and a not in self.of:
                self.of[a] = min(range(len(self.stores)), key=lambda i: (dist(a, self.stores[i]["at"]), i))
        self.level()

    def _relocate_starter_machines(self):
        """Co-locate Day-0 starter machines with their owners inside settlements and preserve lock words in memory."""
        if not self.programs:
            return
        rng = random.Random(f"{self.seed}:starter_machines")
        centers = list(getattr(self, "settlement_centers", ()))
        deep_sites = sorted(a for a, s in self.sites.items() if s["what"] == E and s.get("deep"))
        moved: dict[int, tuple[int, int]] = {}
        for z in sorted(self.programs.values(), key=lambda m: m.n):
            p = self.people.get(z.by)
            if not p:
                continue
            woke = tuple(p.at)
            if centers and all(dist(p.at, c) > 8 for c in centers):
                cx, cy = centers[(z.n - 1) % len(centers)]
                p.at = (
                    max(1, min(self.size - 2, cx + rng.randint(-3, 3))),
                    max(1, min(self.size - 2, cy + rng.randint(-3, 3))),
                )
            if z.does.get("deep") and deep_sites:
                deep_at = min(deep_sites, key=lambda a: (dist(a, p.at), a))
                z.at = deep_at
                p.at = deep_at
            else:
                z.at = tuple(p.at)
            moved[z.n] = tuple(z.at)
            if tuple(p.at) != woke:  # what they remember of the land is told of where they stand now
                for told in (lambda at: "You woke in the {label}: {sense}.".format(**self.biomes.info(at)), *(lambda at, a=a: self._rumour(a, at) for a in self.anomalies.values())):
                    p.memory = p.memory.replace(told(woke), told(p.at), 1)
            own_note = f'{z.name[0].upper()}{z.name[1:]} at {z.at[0]},{z.at[1]} is mine: {z.about}. Its lock opens to the word "{z.lock}".'
            if z.lock and z.lock not in p.memory:
                p.memory = f"{p.memory} {own_note}".strip()
            self.known_machines.setdefault(p.name, {})[z.n] = {"at": tuple(z.at), "about": (z.about or "machine")[:60], "day": self.day}
        for entry in self.log:
            if entry.get("kind") == "program" and entry.get("number") in moved:
                entry["at"] = moved[entry["number"]]
            elif entry.get("kind") == "day" and entry.get("day") == self.day:
                entry["people"] = {q.name: [list(q.at), int(q.awake), q.has[E], len(q.memory)] for q in self.living()}
                if "programs" in entry and isinstance(entry["programs"], dict):
                    for key in list(entry["programs"]):
                        n = int(key) if str(key).isdigit() else None
                        if n in moved:
                            row = entry["programs"][key]
                            if isinstance(row, list) and row:
                                row[0] = list(moved[n])
                            elif isinstance(row, dict) and "at" in row:
                                row["at"] = list(moved[n])

    def _place_anomalies(self):
        """Place spaced, unlabeled sensory anomalies across the continent (isolated RNG)."""
        rng = random.Random(f"{self.seed}:anomalies")
        count = max(6, round(18 * len(self.people) / 150))
        taken = {*self.sites, *(r.at for r in self.relays.values()), *(tuple(z.at) for z in self.programs.values())}
        # Sample candidate spots directly so 240x240 stays instant
        pool = []
        for _ in range(count * 40):
            t = (rng.randrange(4, self.size - 4), rng.randrange(4, self.size - 4))
            if t not in taken:
                pool.append(t)
        pool = list(dict.fromkeys(pool))
        if len(pool) < count:
            return
        candidates = [rng.sample(pool, count) for _ in range(120)]
        spots = sorted(max(candidates, key=lambda c: min((dist(a, b) for i, a in enumerate(c) for b in c[:i]), default=0)))
        bonus_traits = ("optics", "resonance", "volatility", "insulation", "medicinal", "mark", "edge", "durability")
        for idx, at in enumerate(spots, 1):
            arch = ANOMALY_ORDER[(idx - 1) % len(ANOMALY_ORDER)]
            self.anomalies[idx] = Anomaly(idx, at, arch, bonus_trait=rng.choice(bonus_traits))

    def _apply_starting_diversity(self):
        """Four orthogonal axes of deterministic starting diversity (isolated seed:origins RNG)."""
        rng = random.Random(f"{self.seed}:origins")
        living = list(self.people.values())
        if not living:
            return

        # Axis 1: Distinct regional valley settlements far apart (60-140 tiles = many days' journey!), plus ~15% frontier drifters
        n_clusters = max(4, min(10, len(living) // 16))
        cand_sets = [
            [(rng.randrange(8, self.size - 8), rng.randrange(8, self.size - 8)) for _ in range(n_clusters)]
            for _ in range(120)
        ]
        centers = max(cand_sets, key=lambda c: min((dist(a, b) for i, a in enumerate(c) for b in c[:i]), default=0))
        self.settlement_centers = centers

        for idx, p in enumerate(living):
            if rng.random() < 0.15:
                p.at = (rng.randrange(2, self.size - 2), rng.randrange(2, self.size - 2))
            else:
                cx, cy = centers[idx % len(centers)]
                dx, dy = rng.randint(-4, 4), rng.randint(-4, 4)
                p.at = (max(1, min(self.size - 2, cx + dx)), max(1, min(self.size - 2, cy + dy)))

            # Log-normal starting energy spread (12.00E to 45.00E, conserving made[E])
            target_e = max(1200, min(4500, round(2500 * math.exp(rng.gauss(0.0, 0.30)))))
            delta_e = target_e - p.has[E]
            if delta_e > 0:
                self.bring(p, E, delta_e)
            elif delta_e < 0:
                take = min(p.has[E], -delta_e)
                p.has[E] -= take
                self.used[E] += take

            # Asymmetric starting stocks / heirlooms (strictly conserved via bring())
            b_info = self.biomes.info(p.at)
            roll = rng.random()
            if roll < 0.45:
                mat = rng.choice(b_info["native"])
                self.bring(p, mat, rng.randint(2, 6) * 100)
            elif roll < 0.62:
                # Rare starter refined heirloom (lens, tonic, pigment, or steel)
                heirloom = rng.choice(("lens", "tonic", "pigment", "steel"))
                self.bring(p, heirloom, 100)

            # Axis 2: 1-2 embodied aptitudes (habit)
            p.habit = getattr(p, "habit", None) or Counter()
            for skill in rng.sample((*b_info["native"], "building"), k=min(2, len(b_info["native"]) + 1)):
                p.habit[skill] = rng.randint(6, 16)

            # Axis 3: Fragmentary sensory memory (no global map or recipe spoilers)
            mem_bits = [f"You woke in the {b_info['label']}: {b_info['sense']}."]
            if self.anomalies and rng.random() < 0.45:
                anom = rng.choice(list(self.anomalies.values()))
                mem_bits.append(self._rumour(anom, p.at))
            p.memory = " ".join(mem_bits)

            # Axis 4: Existential temperament (non-economic)
            self.temperaments[p.name] = TEMPERAMENTS[idx % len(TEMPERAMENTS)]

    def _rumour(self, anom, at):
        d = dist(anom.at, at)
        dx, dy = anom.at[0] - at[0], anom.at[1] - at[1]
        ns = "south" if dy > 4 else "north" if dy < -4 else ""
        ew = "east" if dx > 4 else "west" if dx < -4 else ""
        direction = f"{ns}{ew}" or "nearby"
        band = "nearby" if d <= 12 else "about a day's walk away" if d <= 28 else "far away (several days' walk)"
        if direction == "nearby":
            return f"A half-remembered rumour speaks of {anom.clue} nearby."
        return f"A half-remembered rumour speaks of {anom.clue} to the {direction}, {band}."

    def _plan_regional_drift(self):
        """Schedule a deterministic continental push+pull (desiccation in one valley, bloom in a distant valley)."""
        rng = random.Random(f"{self.seed}:drift")
        centers = list(getattr(self, "settlement_centers", ()))
        if len(centers) < 2:
            centers = [(self.size // 4, self.size // 4), (3 * self.size // 4, 3 * self.size // 4)]
        dry_at = rng.choice(centers)
        bloom_at = max(centers, key=lambda c: dist(c, dry_at))
        radius = min(DRIFT_RADIUS, max(10, self.size // 10))
        self.regional_drifts = [
            {
                "event": "regional_desiccation",
                "at": list(dry_at),
                "radius": radius,
                "start": DRIFT_START,
                "ramp": DRIFT_RAMP,
                "until": DRIFT_END,
                "biome": self.biomes.at(dry_at),
                "announced": False,
            },
            {
                "event": "regional_bloom",
                "at": list(bloom_at),
                "radius": radius,
                "start": DRIFT_START,
                "ramp": DRIFT_RAMP,
                "until": DRIFT_END,
                "biome": self.biomes.at(bloom_at),
                "announced": False,
            },
        ]

    def _drift_severity(self, drift: dict, day: int | None = None) -> float:
        d = self.day if day is None else day
        if d < drift["start"] or d > drift["until"]:
            return 0.0
        return min(1.0, max(0.0, (d - drift["start"] + 1) / max(1, drift["ramp"])))

    def _active_drift_at(self, pos: tuple[int, int]) -> tuple[str | None, float]:
        for dr in self.regional_drifts:
            sev = self._drift_severity(dr)
            if sev > 0.0 and dist(pos, tuple(dr["at"])) <= dr["radius"]:
                return dr["event"], sev
        return None, 0.0

    def springs(self, at, n):
        base = super().springs(at, n)
        kind, sev = self._active_drift_at(at)
        if kind == "regional_desiccation":
            return max(0, round(base * (1.0 - 0.72 * sev)))
        if kind == "regional_bloom":
            return round(base * (1.0 + 0.65 * sev))
        return base

    def holders(self):
        return [*super().holders(), *self.anomalies.values()]

    # ------------------------------------------------------------------ Biome Physics Modifiers
    def _in_dust_storm(self, pos: tuple[int, int]) -> bool:
        return any(
            ev.get("event") == "dust_storm" and ev.get("until", 0) >= self.day and dist(pos, tuple(ev["at"])) <= ev.get("radius", 10)
            for ev in self.world_events
        )

    def way(self, p, load):
        base = load / 1000 + (STEP / 2 if p.kind == "being" else 0)
        storm = 1.30 if self._in_dust_storm(p.at) else 1.0
        return base * self.biomes.info(p.at)["walk"] * storm

    def wind(self, at):
        return round(min(1.5, super().wind(at) * self.biomes.info(at)["wind"]), 2)

    def season(self):
        return super().season()

    def caught(self, p, what, at, k, good):
        if what == "sun":
            before = p.has[E]
            super().caught(p, what, at, k, good)
            mult = self.biomes.info(at)["sun"]
            if mult > 1.0 and p.has[E] > before:
                bonus = round((p.has[E] - before) * (mult - 1.0))
                if bonus > 0:
                    self.bring(p, E, bonus)
            return
        super().caught(p, what, at, k, good)

    def fired(self, p, k, good):
        boost = self.biomes.info(tuple(p.at))["fire"]
        if any(a.archetype == "pitch_dome" and a.active(self.day) and dist(p.at, a.at) <= a.radius for a in self.anomalies.values()):
            boost *= 1.25
        super().fired(p, k, good * boost)

    def _has_trait_mat(self, holder, trait: str, minimum: int = 100) -> bool:
        return any(v >= minimum and trait in self._mat_traits(m) for m, v in holder.has.items())

    def rub(self, z, n=30):
        # Sealant or any insulation compound in a machine cuts wear & rust in half
        if z.kind == "program" and self._has_trait_mat(z, "insulation", 100):
            n = n * 0.5
        super().rub(z, n)

    def leak(self):
        """Nightly leak respects vitrified_ring resonance (halves leak nearby) and sealant/insulation in machines."""
        saved_leaks = self.leaks
        # Temporarily track per-holder leak adjustments by overriding with exact conservation
        lost = {"beings": 0, "machines": 0, "ground": 0}
        ring_zones = [a for a in self.anomalies.values() if a.archetype == "vitrified_ring" and a.active(self.day)]

        def rate_for(h, kind):
            r = self.leaks
            if any(dist(h.at, a.at) <= a.radius for a in ring_zones):
                r *= 0.5
            if kind == "machines" and self._has_trait_mat(h, "insulation", 100):
                r *= 0.5
            return r

        from scripts.swarm.native.sandbox import BODY

        for kind, every, keeps in (
            ("beings", self.living(), lambda _h: self.kept),
            ("machines", [z for z in self.programs.values() if not z.gone], lambda z: round(self.kept_by * z.mass() / BODY)),
            ("ground", self.ground.values(), lambda _h: 0),
        ):
            for h in every:
                r = rate_for(h, kind)
                n = math.floor(max(0, h.has[E] - keeps(h)) * r + 1e-9)
                h.leaked = n
                h.has[E] -= n
                lost[kind] += n
                if n and kind == "beings":
                    self.tell(h, f"In the night {coin(n)} of your energy leaked away.")
        self.used[E] += sum(lost.values())
        self.uses["leaking"] += sum(lost.values())
        self.note("leak", **lost)
        self.leaks = saved_leaks

    def looks(self, p):
        base = super().looks(p)
        if any(a.archetype == "vitrified_ring" and a.active(self.day) and dist(p.at, a.at) <= a.radius for a in self.anomalies.values()):
            return min(self.most_looks, base + 1)
        return base

    def cost(self, p, kind, n):
        c = super().cost(p, kind, n)
        if kind == "live" and p.kind == "being":
            mult = self.biomes.info(p.at)["climate"]
            # Hearth village synergy: 2+ awake beings near a shelter ('live') cut living cost by 15%
            near_shelter = any(not z.gone and not z.carrier and z.does.get("live") and dist(p.at, z.at) <= REACH for z in self.programs.values())
            near_company = sum(1 for q in self.living() if q is not p and q.awake and dist(p.at, q.at) <= REACH) >= 1
            if near_shelter and near_company:
                mult *= 0.85
            if any(a.archetype == "luminescent_sink" and a.active(self.day) and dist(p.at, a.at) <= a.radius for a in self.anomalies.values()):
                mult *= 0.75
            drift_kind, drift_sev = self._active_drift_at(p.at)
            if drift_kind == "regional_desiccation":
                mult *= 1.0 + 0.14 * drift_sev
            elif drift_kind == "regional_bloom":
                mult *= 1.0 - 0.10 * drift_sev
            if self.tonic_until.get(p.name, 0) >= self.day:
                mult *= 0.60
            return max(1, round(c * mult))
        return c

    # ------------------------------------------------------------------ Information Locality & Signal Towers
    def _signal_towers(self):
        return [z for z in self.programs.values() if not z.gone and not z.carrier and z.does.get("signal", 0) > 0]

    def _tower_range(self, z) -> int:
        good = z.does.get("signal", 0) * z.fill()
        bonus = (SIGNAL_LENS_BONUS if self._has_trait_mat(z, "optics", 100) else 0) + (8 if self._has_trait_mat(z, "resonance", 100) else 0)
        return max(HEAR_LOCAL, round(SIGNAL_RANGE * max(0.4, good)) + bonus)

    def _reachable_via_signal(self, p, target_at: tuple[int, int]) -> list:
        """Return chain of powered signal towers (or activated monoliths) connecting p to target_at, or []."""
        # Collect usable relay nodes near p
        towers = [z for z in self._signal_towers() if z.has[E] >= SIGNAL_COST]
        monoliths = [a for a in self.anomalies.values() if a.archetype == "grooved_monolith" and a.active(self.day)]
        starts = []
        for z in towers:
            if dist(p.at, z.at) <= REACH:
                try:
                    self.may(p, z)
                    starts.append(("tower", z, self._tower_range(z)))
                except No:
                    pass
        for m in monoliths:
            if dist(p.at, m.at) <= REACH:
                starts.append(("monolith", m, m.radius))
        if not starts:
            return []

        nodes = [("tower", z, self._tower_range(z)) for z in towers] + [("monolith", m, m.radius) for m in monoliths]
        queue = [(s, [s]) for s in starts]
        visited = {id(s[1]) for s in starts}
        while queue:
            cur, chain = queue.pop(0)
            _, obj, rng = cur
            if dist(obj.at, target_at) <= rng:
                return chain
            if len(chain) >= 4:
                continue
            for nxt in nodes:
                if id(nxt[1]) in visited:
                    continue
                if dist(obj.at, nxt[1].at) <= rng:
                    visited.add(id(nxt[1]))
                    queue.append((nxt, [*chain, nxt]))
        return []

    def do_say(self, p, x):
        """Local voice (HEAR_LOCAL=5 tiles) unless routed through a built Signal Tower or active Monolith."""
        text, to = str(x.get("text") or "").strip(), str(x.get("to") or "").strip()
        if not text:
            raise No("there was nothing to say")
        text = text[:1200]
        everybody = to.lower() in ("", "all", "everyone", "anyone")
        hear_now = 2 if self._in_dust_storm(p.at) else HEAR_LOCAL
        if everybody:
            ears = [q for q in self.people.values() if q is not p and q.awake and not q.gone and dist(p.at, q.at) <= hear_now]
            if not ears:
                raise No(f"nobody is within {hear_now} tiles to hear")
            for q in ears:
                q.mail.append(f"{p.name} said near you (day {self.day}): {text}")
            self.note("say", by=p.name, to=[q.name for q in ears] if len(ears) < 4 else f"{len(ears)} near", text=text, far=False)
            return f"{len(ears)} heard you."

        q = self.find(p, to, 10**6)
        if q is p:
            raise No("that is yourself")
        far_dist = dist(p.at, q.at)
        if far_dist <= hear_now:
            q.mail.append({"from": p.name, "text": text} if q.kind == "program" else f"{p.name} said to you (day {self.day}): {text}")
            self.note("say", by=p.name, to=[q.name], text=text, far=False)
            return f"{q.name} heard you."

        chain = self._reachable_via_signal(p, q.at)
        if not chain:
            raise No(f"{q.name} is not within earshot (voice carries {HEAR_LOCAL} tiles; stand beside a powered signal tower or send a courier)")
        hops = []
        for kind, obj, _ in chain:
            if kind == "tower":
                self.spend(obj, SIGNAL_COST, "signalling")
                hops.append(obj.name)
            else:
                hops.append(obj.name)
        q.mail.append({"from": p.name, "text": text} if q.kind == "program" else f"[signal via {', '.join(hops)}] {p.name} (day {self.day}): {text}")
        self.note("signal", by=p.name, to=[q.name], via=hops, far=far_dist, text=text)
        return f"Relayed to {q.name} via {' -> '.join(hops)}."

    # ------------------------------------------------------------------ Two-key joint custody (co-lock)
    def _custodians(self, z) -> set[str]:
        raw = set(getattr(z, "custodians", set()))
        if not raw:
            return set()
        alive = {name for name in raw if name in self.people and not self.people[name].gone}
        if alive != raw:
            z.custodians = alive
            if len(alive) == 1:
                sole = next(iter(alive))
                z.locker = sole
                z.opened[sole] = self.day
            elif len(alive) == 0 and str(getattr(z, "lock", "")).startswith("joint:"):
                z.lock = ""
            self.note("co_lock_pruned", number=z.n, custodians=sorted(alive))
        return alive

    def _check_joint_consent(self, p, z, action: str):
        cust = self._custodians(z)
        if len(cust) < 2:
            return
        if p.name not in cust:
            raise No(f"{z.name} is jointly locked")
        partner_here = any(
            other != p.name and other in self.people and not self.people[other].gone and self.people[other].awake and dist(self.people[other].at, z.at) <= REACH
            for other in cust
        )
        if not partner_here:
            raise No(f"{z.name} is jointly locked by {', '.join(sorted(cust))}; another holder must be within reach to {action}")

    def may(self, p, z):
        if z.kind == "program" and p.name in self._custodians(z):
            return
        super().may(p, z)

    def listens(self, p, z):
        return super().listens(p, z) or (p.kind == "being" and p.name in self._custodians(z))

    def do_lock(self, p, x):
        txt = str(x.get("text") or "").strip()
        m_tr = re.fullmatch(r"(?:co-?lock\s+)?transfer\s+(.+)", txt, re.IGNORECASE)
        if m_tr:
            q = self.find(p, m_tr[1], SEE)
            if q.kind != "being" or q is p:
                raise No("name another being within sight to receive the lock seat")
            targets = self.these(p, x["to"])
            done = []
            for z in targets:
                if dist(p.at, z.at) > REACH:
                    raise No(f"{z.name} is not within reach")
                cust = self._custodians(z)
                if p.name not in cust:
                    raise No(f"you are not a joint holder of {z.name}")
                if q.name in cust:
                    raise No(f"{q.name} already holds a key to {z.name}")
                self._check_joint_consent(p, z, "transfer a lock seat")
                z.custodians = (cust - {p.name}) | {q.name}
                z.opened.pop(p.name, None)
                z.opened[q.name] = self.day
                if len(z.custodians) == 1:
                    z.locker = q.name
                self.note("co_lock_transfer", by=p.name, to=q.name, number=z.n, custodians=sorted(z.custodians))
                done.append(f"Your lock seat on {z.name} passed to {q.name} ({', '.join(sorted(z.custodians))}).")
            return " ".join(done)
        m_drop = re.fullmatch(r"co-?lock\s+(?:drop|leave)", txt, re.IGNORECASE)
        if m_drop:
            targets = self.these(p, x["to"])
            done = []
            for z in targets:
                if dist(p.at, z.at) > REACH:
                    raise No(f"{z.name} is not within reach")
                cust = self._custodians(z)
                if p.name not in cust:
                    raise No(f"you are not a joint holder of {z.name}")
                z.custodians = cust - {p.name}
                z.opened.pop(p.name, None)
                if len(z.custodians) == 1:
                    sole = next(iter(z.custodians))
                    z.locker = sole
                    z.opened[sole] = self.day
                elif not z.custodians and str(getattr(z, "lock", "")).startswith("joint:"):
                    z.lock = ""
                self.note("co_lock_drop", by=p.name, number=z.n, custodians=sorted(z.custodians))
                done.append(
                    f"You stepped down from {z.name}'s lock"
                    + (f" ({', '.join(sorted(z.custodians))} remain)." if z.custodians else "; it is open.")
                )
            return " ".join(done)
        m = re.fullmatch(r"(?:co-?lock|with)\s+(.+)", txt, re.IGNORECASE)
        if m:
            q = self.find(p, m[1], SEE)
            if q.kind != "being" or q is p:
                raise No("name another being within sight to share the lock")
            targets = self.these(p, x["to"])
            done = []
            for z in targets:
                if dist(p.at, z.at) > REACH:
                    raise No(f"{z.name} is not within reach")
                self.may(p, z)
                self._check_joint_consent(p, z, "change its lock")
                z.lock = z.lock or f"joint:{z.n}"
                z.custodians = set(self._custodians(z)) | {p.name, q.name}
                z.opened[p.name] = z.opened[q.name] = self.day
                self.note("co_lock", by=p.name, partner=q.name, number=z.n, custodians=sorted(z.custodians))
                done.append(f"{z.name} is now jointly locked by {', '.join(sorted(z.custodians))}.")
            return " ".join(done)
        targets = self.these(p, x["to"])
        for z in targets:
            self._check_joint_consent(p, z, "change its lock")
        said = super().do_lock(p, x)
        if not txt:
            for z in targets:
                z.custodians = set()
        return said

    def do_orders(self, p, x):
        to = str(x.get("to") or "").strip()
        if to.lower() not in ("", "self", "me", "myself", "my body", p.name.lower()):
            for z in self.these(p, to):
                self._check_joint_consent(p, z, "change its orders")
        return super().do_orders(p, x)

    def boxed(self, code, given=None):
        """Runs code in the closed box with raised Open World limits; never truncates `here` silently."""
        if len(code) > OPEN_CODE:
            return "", f"{OPEN_CODE} characters are the most"
        return problems.run("import json as _j\nhere = _j.loads(" + repr(json.dumps(given or {})) + ")\n" + code, most=OPEN_BOX_MOST)

    def _visible_carry(self, q) -> str:
        """Strictly physical items visibly carried by q (never energy or private books)."""
        bits = [f"{coin(v)} {k}" for k, v in sorted(q.has.items()) if k != E and v > 0]
        bits += [z.name for z in sorted(self.programs.values(), key=lambda m: m.n) if not z.gone and z.carrier == q.name]
        bits += [r.name for r in sorted(self.writings.values(), key=lambda w: w.n) if not r.gone and r.holder == q.name]
        return ", ".join(bits)

    def __setstate__(self, state):
        self.__dict__.update(state)
        for attr in ("known_sites", "known_machines", "known_anomalies", "known_steles", "known_recipe_pairs"):
            if not hasattr(self, attr):
                setattr(self, attr, {})

    def _record_sightings(self, p):
        """Record strictly personal, as-last-observed ground truth so beings never forget places/landmarks they saw."""
        if getattr(p, "kind", None) != "being":
            return
        surveyed = self.surveyed.get(p.name, ())
        has_lens = p.has["lens"] >= 100
        reach_site = SEE + (2 if has_lens else 0)
        k_sites = self.known_sites.setdefault(p.name, {})
        for at, s in self.sites.items():
            if at == p.at or (dist(at, p.at) <= reach_site and (at in surveyed or has_lens)):
                k_sites[at] = {"measured": True, "what": s["what"], "left": s["left"], "deep": bool(s.get("deep")), "day": self.day}
            elif dist(at, p.at) <= SEE:
                prev = k_sites.get(at)
                if prev is None or not prev.get("measured", "what" in prev):
                    label = SENSORY_DEPOSIT.get(s["what"], "unfamiliar mineral seam")
                    rich = "abundant" if s["left"] >= 3000 else "modest" if s["left"] >= 1200 else "scarce"
                    deep_hint = ", faint deep hum" if s.get("deep") else ""
                    k_sites[at] = {"measured": False, "looks": f"{rich} {label}{deep_hint}", "day": self.day}
        k_mach = self.known_machines.setdefault(p.name, {})
        for z in self.programs.values():
            if not z.gone and not z.carrier and dist(z.at, p.at) <= SEE:
                k_mach[z.n] = {"at": tuple(z.at), "about": (z.about or "machine")[:60], "day": self.day}
        k_anom = self.known_anomalies.setdefault(p.name, {})
        for a in self.anomalies.values():
            if dist(a.at, p.at) <= reach_site:
                k_anom[a.n] = {"at": tuple(a.at), "clue": a.looks(self.day), "day": self.day}
        k_stele = self.known_steles.setdefault(p.name, {})
        for r in self.writings.values():
            if not r.gone and getattr(r, "posted", False) and r.at:
                sr = SEE + 4 if getattr(r, "vivid", False) else SEE
                if dist(r.at, p.at) <= sr:
                    k_stele[r.n] = {"at": tuple(r.at), "begins": r.begins(), "day": self.day}

    def do_gather(self, p, x):
        said = super().do_gather(p, x)
        if getattr(p, "kind", None) == "being" and p.at in self.sites:
            s = self.sites[p.at]
            self.known_sites.setdefault(p.name, {})[tuple(p.at)] = {
                "measured": True,
                "what": s["what"],
                "left": s["left"],
                "deep": bool(s.get("deep")),
                "day": self.day,
            }
        return said

    def do_place(self, p, x):
        code = str(x["text"]).strip()
        if not code or len(code) > OPEN_CODE:
            raise No(f"a program needs 1 to {OPEN_CODE} characters")
        if sum(z.at == p.at and not z.gone for z in self.programs.values()) >= 8:
            raise No("there is no room for another program here")
        self.spend(p, PLACE, "placing a program")
        n = len(self.programs) + 1
        self.programs[n] = Program(n, p.at, p.name, code, str(x["what"])[:80], self.day)
        if hasattr(self, "works"):
            self.programs[n].__class__ = self.works
        if getattr(p, "kind", None) == "being":
            z = self.programs[n]
            self.known_machines.setdefault(p.name, {})[n] = {"at": tuple(z.at), "about": (z.about or "machine")[:60], "day": self.day}
        self.note("program", number=n, by=p.name, at=p.at, about=str(x["what"])[:80], code=code)
        return f"Program {n} stands at {p.at[0]},{p.at[1]}. It holds nothing yet."

    def do_rewrite(self, p, x):
        z = self.machine(p, x["to"])
        self._check_joint_consent(p, z, "rewrite it")
        raw = str(x["text"]).strip()
        if raw.lower() in ("", "none"):
            return super().do_rewrite(p, x)
        self.may(p, z)
        if len(raw) > OPEN_CODE:
            raise No(f"a program needs 1 to {OPEN_CODE} characters")
        self.spend(p, PLACE, "placing a program")
        z.code, z.about = raw, str(x.get("what") or z.about)[:80]
        self.note("rewrite", by=p.name, number=z.n, maker=z.by, code=raw)
        return f"{z.name} now runs this code. It keeps what it kept."

    def program_act(self, z, x):
        if isinstance(x, dict) and str(x.get("do", "")) == "remove" and self.is_writing(x.get("to") or ""):
            try:
                full = {"to": "", "what": "", "units": 0, "text": "", **x}
                return f"remove: {self.do_remove(z, full)}"
            except No as e:
                return f"not done: remove: {e}"
        return super().program_act(z, x)

    def do_remove(self, p, x):
        if self.is_writing(x.get("to") or ""):
            r = self._writing_by_name(x["to"])
            if not r:
                raise No(f"there is no {' '.join(str(x['to']).lower().split())}")
            if r.holder != p.name:
                raise No(f"you do not hold {r.name}")
            r.gone = True
            self.note("writing destroyed", by=p.name, number=r.n)
            return f"{r.name} is no more."
        z = self.machine(p, x["to"])
        self._check_joint_consent(p, z, "remove it")
        said = super().do_remove(p, x)
        for r in self.writings.values():
            if not r.gone and r.holder == z.name:
                r.holder, r.at, r.posted = p.name, None, False
        return said

    def do_merge(self, p, x):
        said = super().do_merge(p, x)
        merged = {n for n, q in self.people.items() if q.gone == "merged"}
        for m in self.programs.values():
            raw = set(getattr(m, "custodians", set()))
            if raw & merged:
                m.custodians = (raw - merged) | {p.name}
                if len(m.custodians) == 1:
                    m.locker = p.name
                    m.opened[p.name] = self.day
        return said

    def fall(self, z):
        saved_locks = {}
        if z.kind == "being":
            for m in self.programs.values():
                if z.name in set(getattr(m, "custodians", set())):
                    saved_locks[m.n] = (m.lock, m.locker)
        super().fall(z)
        if z.kind == "program":
            for r in self.writings.values():
                if not r.gone and r.holder == z.name:
                    r.holder, r.at, r.posted = None, tuple(z.at), False
        elif z.kind == "being":
            for n, (lock, locker) in saved_locks.items():
                m = self.programs[n]
                if lock and not m.lock:
                    m.lock, m.locker = lock, locker
                self._custodians(m)

    def do_make(self, p, x):
        name = " ".join(str(x.get("what") or "").lower().split())[:30]
        old = self.designs.get(name)
        if old and old.get("sealed_by"):
            owner = old["sealed_by"]
            allowed = p.name == owner or (p.kind == "program" and (p.by == owner or owner in self._custodians(p)))
            if not allowed:
                raise No(f'"{name}" bears {owner}\'s personal mark and can only be made by {owner}')
        if not old:
            raw_text = str(x.get("text") or "").strip()
            m = re.match(r"^seal\s*:\s*(.*)$", raw_text, re.IGNORECASE | re.DOTALL)
            if m:
                clean = m.group(1).strip()[:TEXT]
                if not clean:
                    raise No('describe the thing after "seal:"')
                n = units(x["units"], 2000)
                super().do_make(p, {**x, "text": clean})
                owner = p.name if p.kind == "being" else p.by
                self.designs[name]["sealed_by"] = owner
                self.note("sealed_design", by=p.name, thing=name, sealed_by=owner)
                return f"You made {coin(n)} {name}. {self.about(name)}"
        return super().do_make(p, x)

    def about(self, name):
        base = super().about(name)
        owner = self.designs.get(name, {}).get("sealed_by")
        return f"Bears {owner}'s unforgeable mark. {base}" if owner else base

    def run_programs(self):
        ready = []
        for z in self.programs.values():
            if z.gone:
                continue
            z.works, z.gone_today = z.strength(), 0
            if z.carrier:
                z.wrong, z.came = "it does not run while it is carried", []
                continue
            if not z.code:  # only in worlds where a machine needs no program
                self.runs_itself(z)
                continue
            try:
                self.spend(z, RUN, "running programs")
            except No:
                z.wrong, z.came, z.mail = "it had no energy to run", [], z.mail[-OPEN_MAIL:]
                continue
            ready.append((z, self.sight(z)))
            z.mail = []
        with ThreadPoolExecutor(4) as pool:
            got = list(pool.map(lambda r: self.boxed(r[0].code, r[1]), ready))
        rows = list(zip([z for z, _ in ready], got, strict=True))
        self.rng.shuffle(rows)
        for z, (text, wrong) in rows:
            z.wrong = wrong
            try:
                said = json.loads(text.strip().split("\n")[-1]) if text.strip() and not wrong else {}
            except (ValueError, RecursionError):
                z.wrong, said = "its last line was not JSON", {}
            said = said if isinstance(said, dict) else {}
            if "keeps" in said:
                raw_keeps = said["keeps"] if isinstance(said["keeps"], str) else json.dumps(said["keeps"])
                if len(raw_keeps) > OPEN_STATE:
                    msg = f"keeps exceeded {OPEN_STATE} characters ({len(raw_keeps)}); previous state was kept unchanged"
                    z.wrong = f"{z.wrong}; {msg}" if z.wrong else msg
                    z.mail.append({"from": "system", "text": msg})
                else:
                    z.state = raw_keeps
            acts, z.came = said.get("acts"), []
            for x in (acts if isinstance(acts, list) else [])[:OPEN_ACTS]:
                if z.gone:
                    break
                if z.carrier:
                    z.wrong = "it was picked up in the night and stopped"
                    break
                z.came.append(self.program_act(z, x))
            self.note("ran", number=z.n, by=z.by, wrong=z.wrong, did=z.came)
        asked = [z for z in self.programs.values() if z.asked and not z.gone]
        with ThreadPoolExecutor(16) as pool:
            said = list(pool.map(lambda z: self.mind(z.asked) if self.mind else "", asked))
        for z, text in zip(asked, said, strict=True):
            self.note("thought", number=z.n, by=z.by, asked=z.asked, said=text[:800])
            z.mail.append({"from": "thought", "text": text[:800]})
            z.asked = None
        # Preserve Industry rust pass
        for z in self.programs.values():
            if not z.gone and sum(z.body.values()):
                self.rub(z, sum(z.body.values()) * RUST)
        # Preserve Relayed leak and relay turn pass
        self.leak()
        for r in self.relays.values():
            r.done = 0
            if self.day + 1 >= r.until:
                self.turn(r, self.day + 1)

    def _writing_by_name(self, name: str) -> Writing | None:
        parts = str(name or "").split()
        if not parts or not parts[-1].isdigit():
            return None
        r = self.writings.get(int(parts[-1]))
        if not r or r.gone or r.on:
            return None
        return r

    def do_force(self, p, x):
        to_raw = str(x.get("to") or "").strip()
        if to_raw.lower().startswith("anomaly"):
            a = self._anomaly_target(p, to_raw, near=REACH)
            if a.archetype != "pitch_dome":
                raise No(f"force has no effect on {a.name}")
            if a.active(self.day):
                raise No(f"{a.name} is already spent and venting")
            n = units(x.get("units") or 0)
            if n < 200:
                raise No("cracking the dome takes at least 2.00 energy of force")
            self.spend(p, n, "force")
            a.active_until = self.day + a.duration
            a.activations += 1
            g = self.ground.setdefault(a.at, Ground(a.at))
            self.bring(g, E, 1200)
            self.bring(g, "sulfur", 200)
            back = max(0, 400 - p.guard)
            hit = min(p.has[E], back)
            if hit:
                self.spend(p, hit, "backblast")
            self.note("anomaly", by=p.name, id=a.n, at=list(a.at), archetype=a.archetype, rupture=True, active_until=a.active_until)
            return f"The crust of {a.name} ruptures, spilling 12.00 energy and 2.00 sulfur onto the ground" + (f"; scorching heat takes {coin(hit)} energy from you." if hit else ".")
        return super().do_force(p, x)

    def sight(self, z):
        """Extend Python program perception with biome, depth, local events, writings, marks, wired beings, anomalies, steles, and known relays."""
        d = super().sight(z)
        d["mail"] = z.mail[-OPEN_MAIL:]
        d["biome"] = self.biomes.at(z.at)
        here_depth = self.depth(z.at)
        d["depth"] = round(here_depth, 2) if here_depth is not None else None
        for pl in d.get("places", []):
            pdep = self.depth(tuple(pl["at"]))
            if pdep is not None:
                pl["depth"] = round(pdep, 2)
        d["events"] = [
            {
                "event": ev["event"],
                "until": ev["until"],
                **({"severity": ev["severity"]} if "severity" in ev else {}),
                **({"biome": ev["biome"]} if "biome" in ev else {}),
            }
            for ev in self.world_events
            if ev.get("until", 0) >= self.day and dist(z.at, tuple(ev["at"])) <= ev.get("radius", 0)
        ]
        d["writings"] = [
            {
                "id": r.n,
                "name": r.name,
                "of": r.stuff,
                "held": r.holder == z.name,
                "hands": sorted({h for h, _ in r.lines}),
                "lines": [{"by": h, "text": t} for h, t in r.lines],
            }
            for r in self.writings.values()
            if not r.gone
            and not r.on
            and (
                r.holder == z.name
                or (r.holder is None and not getattr(r, "posted", False) and r.at and dist(r.at, z.at) <= REACH)
            )
        ]
        mail_gave = {m.get("gave") for m in d["mail"] if isinstance(m, dict) and m.get("gave")}
        d["marks"] = {
            name: info["sealed_by"]
            for name, info in self.designs.items()
            if info.get("sealed_by") and (z.has.get(name, 0) > 0 or info["sealed_by"] == z.by or name in mail_gave)
        }
        wire_reach = self.far(z)
        if wire_reach > REACH:
            d["wired"] = [
                {
                    "name": q.name,
                    "dist": dist(q.at, z.at),
                    "may_take": {t: n / 100 for t, n in q.lets.get(z.n, {}).items()},
                }
                for q in self.living()
                if q.awake and q.lets.get(z.n) and dist(q.at, z.at) <= wire_reach
            ]
        d["anomalies"] = [
            {"name": a.name, "at": list(a.at), "active": a.active(self.day), "clue": a.looks(self.day)}
            for a in self.anomalies.values()
            if dist(a.at, z.at) <= SEE
        ]
        d["steles"] = [
            {"name": r.name, "at": list(r.at), "hands": len({h for h, _ in r.lines}), "begins": r.begins()}
            for r in self.writings.values()
            if not r.gone and getattr(r, "posted", False) and r.at and dist(r.at, z.at) <= (SEE + 4 if getattr(r, "vivid", False) else SEE)
        ]
        d["relays"] = [
            {"id": r.n, "at": list(r.at), "need": {k: v / 100 for k, v in r.need.items()}, "reward": r.reward / 100}
            for r in self.relays.values()
            if dist(r.at, z.at) <= SEE_RELAY or r.n in self.known_relays.get(z.by, ())
        ]
        return d

    # ------------------------------------------------------------------ Relays are hidden until somebody has come near one
    def come_near(self, p):
        """Whoever passes one sees it, also on the way to somewhere else."""
        for r in self.relays.values():
            if dist(r.at, p.at) <= SEE_RELAY:
                self.known_relays.setdefault(p.name, set()).add(r.n)
        self._record_sightings(p)

    def relay_for(self, p, name):
        """The relay that is meant, None if no relay is meant, and a refusal that gives nothing away if p has never seen it. A machine knows those that its builder or whoever gave it its orders knows."""
        m = re.fullmatch(r"(?:the\s+)?relay\s*#?\s*(\d+)", " ".join(str(name or "").lower().split()))
        if not m:
            return None
        self.come_near(p)
        n = int(m[1])
        if not any(n in self.known_relays.get(who, ()) for who in (p.name, getattr(p, "boss", None), getattr(p, "by", None)) if who):
            raise No(f"{'you have' if p.kind == 'being' else 'it has'} never seen a relay {n}, and {'do' if p.kind == 'being' else 'does'} not know where it stands")
        return self.relays[n]

    def named(self, p, name):
        return self.relay_for(p, name) or super().named(p, name)

    def find(self, p, name, near=REACH):
        self.relay_for(p, name)
        return super().find(p, name, near)

    def hand(self, p, n, what, whose):
        self.relay_for(p, whose)
        return super().hand(p, n, what, whose)

    def do_take(self, p, x):
        self.relay_for(p, x.get("to"))
        if self.is_writing(x.get("what") or ""):
            z = self.find(p, x["to"])
            if z.kind != "program":
                raise No("a writing can only be taken from a program")
            self.may(p, z)
            r = self._writing_by_name(x["what"])
            if not r or r.holder != z.name:
                raise No(f"{z.name} does not hold {' '.join(str(x['what']).lower().split())}")
            r.holder, r.at, r.posted = p.name, None, False
            self.note("writing taken", by=p.name, of=z.name, number=r.n)
            return f"You took {r.name} from {z.name}."
        if p.kind == "program" and str(x.get("what") or "").strip().lower() == E:
            t = re.sub(r"^\s*machine\b", "program", str(x.get("to") or ""), flags=re.IGNORECASE).strip()
            if not self.relay(t):
                try:
                    z = self.find(p, t, 10**6)
                except No:
                    z = None
                if z is not None and z is not p and z.kind in ("being", "program"):
                    wire_reach = max(self.far(p), self.far(z) if z.kind == "program" else REACH)
                    if REACH < dist(p.at, z.at) <= wire_reach:
                        want = units(x["units"])
                        if z.kind == "being":
                            can = z.lets.get(p.n, {}).get(E, 0)
                            taken = self.taken[p.name, z.name, E]
                            if want > can - taken:
                                raise No(f"{z.name} lets you take {coin(can - taken)} more today")
                        else:
                            self.may(p, z)
                        n = min(want, z.has[E])
                        if n < 1:
                            raise No("there is no energy to pass on")
                        d = dist(p.at, z.at)
                        lost = math.ceil(n * min(1, d * LOSS))
                        self.spend(z, lost, "lost on the way")
                        self.pass_on(z, p, E, n - lost)
                        self.taken[p.name, z.name, E] += n
                        self.note("take", by=p.name, of=z.name, what=E, units=n - lost, lost=lost, maker=getattr(z, "by", None))
                        self.tell(z, f"{p.name} took {coin(n)} {E} from you along the line ({coin(lost)} lost on the way), as you let it.")
                        return f"{coin(n - lost)} energy came through from {z.name}; {coin(lost)} was lost on the way."
        return super().do_take(p, x)

    def do_move(self, p, x):
        self.relay_for(p, x.get("to"))
        return super().do_move(p, x)

    def be_at(self, p, at):
        super().be_at(p, at)
        self.come_near(p)

    def an_hour(self, p):
        super().an_hour(p)
        self.come_near(p)

    def do_copy(self, p, x):
        """A copy starts with what its parent knows."""
        before = set(self.people)
        said = super().do_copy(p, x)
        for name in self.people.keys() - before:
            for known in (self.surveyed, self.known_recipes, self.known_relays):
                known[name] = set(known.get(p.name, ()))
            self.known_recipe_pairs[name] = {k: list(v) for k, v in self.known_recipe_pairs.get(p.name, {}).items()}
            self.known_sites[name] = {k: dict(v) for k, v in self.known_sites.get(p.name, {}).items()}
            self.known_machines[name] = {k: dict(v) for k, v in self.known_machines.get(p.name, {}).items()}
            self.known_anomalies[name] = {k: dict(v) for k, v in self.known_anomalies.get(p.name, {}).items()}
            self.known_steles[name] = {k: dict(v) for k, v in self.known_steles.get(p.name, {}).items()}
        return said

    def look_up(self, p, whose, which, text):
        """Free book lookup (matching 'Words take nothing'), supporting 'early'/'oldest' to read the start."""
        every = self.book(whose)[which]
        raw = str(text or "").strip().lower()
        words = re.findall(r"\w+", raw)
        name = f"your {which} book" if whose == p.name else f"the public book of {whose}"
        if raw in ("early", "oldest"):
            found = list(every)
            room = self.rooms["found"]
            some = []
            for d, t in found:
                room -= len(t)
                if some and room < 0:
                    break
                some.append((d, t))
            self.note("looked up", by=p.name, whose=whose, which=which, words=raw, found=len(found), shown=len(some))
            if not some:
                return f"In {name} there is nothing yet."
            return f"In {name}, {len(found)} entries; the first {len(some)}:\n{shown(some)}"
        has = lambda entry, ask: [bool(re.search(rf"\b{re.escape(a)}\b", f"day {entry[0]} {entry[1]}".lower())) for a in ask]
        found = [e for e in every if all(has(e, words))] or [e for e in every if any(has(e, [a for a in words if len(a) > 3]))]
        some = newest(found, self.rooms["found"])
        self.note("looked up", by=p.name, whose=whose, which=which, words=" ".join(words), found=len(found), shown=len(some))
        if not some:
            return f"In {name} there is nothing" + (" with these words." if words and every else " yet.")
        return f"In {name}, {len(found)} of {len(every)} entries" + (f" have these words; the last {len(some)}" if words else f"; the last {len(some)}") + f":\n{shown(some)}"

    # ------------------------------------------------------------------ Local Public Books & Physical Charters
    def do_read(self, p, x):
        """Public books are strictly LOCAL (within SEE); physical writings & posted steles work locally or via active monolith."""
        to = " ".join(str(x.get("to") or "").lower().split())
        if to in MINE or to == p.name.lower():
            return self.look_up(p, p.name, "private", x.get("text") or "")
        if to in OPEN:
            return self.look_up(p, p.name, "public", x.get("text") or "")
        if self.is_writing(to):
            r = self._find_physical_writing(p, to)
            self.note("read", by=p.name, number=r.n, hands=sorted({h for h, _ in r.lines}))
            return f"{r.name} ({'posted stele' if getattr(r, 'posted', False) else 'carried scroll'}, of {r.stuff}):\n{r.text()}"
        name = re.sub(r"('s)?( public)?( book)?$", "", to)
        q = next((q for n, q in self.people.items() if n.lower() == name and q.gone != "merged"), None)
        if q:
            if dist(q.at, p.at) > SEE:
                raise No(f"{q.name} is not in sight; you can only read someone's public mark when within {SEE} tiles")
            return self.look_up(p, q.name, "public", x.get("text") or "")
        out = super().do_read(p, x)
        try:
            z = self.machine(p, x["to"], SEE)
            if not (z.lock and z.opened.get(p.name) != self.day):
                if len(z.state) > 400:
                    out = out.replace(f"It keeps: {z.state[:400]}", f"It keeps: {z.state[:1200]}", 1)
                held = [r for r in self.writings.values() if not r.gone and r.holder == z.name]
                if held:
                    out += "\nHeld writings: " + ", ".join(f"{r.name} (of {r.stuff}, {len({h for h, _ in r.lines})} hands)" for r in held)
        except No:
            pass
        return out

    def search(self, p, words):
        """Through what could also be read one by one from here: writings carried or in sight, and the public books of those near. Never the whole world."""
        every = [(d, f"public book of {n}, day {d}: {t}") for n, b in self.books.items() if n != p.name and self.people[n].gone != "merged" and dist(self.people[n].at, p.at) <= SEE for d, t in b["public"]]
        for r in self.writings.values():
            try:
                self._find_physical_writing(p, r.name)
            except No:
                continue
            every += [(self.day, f"{r.name}, {hand}: {t}") for hand, t in r.lines]
        every = [t for _, t in sorted(every, key=lambda e: e[0])]
        lines = self.having(every, words) if words else every
        some = newest([(0, t) for t in lines], READ)
        self.note("looked up", by=p.name, whose="near", which="public", words=" ".join(words), found=len(lines), shown=len(some))
        if not some:
            return "Nothing that can be read from here" + (" has these words." if words else ".")
        return f"{len(lines)} of {len(every)} entries and lines that can be read from here" + (" have these words" if words else "") + f"; the last {len(some)}:\n" + "\n".join(f"- {t}" for _, t in some)

    def _find_physical_writing(self, p, name: str) -> Writing:
        n = int(str(name).split()[-1])
        r = self.writings.get(n)
        if not r or r.gone or r.on:
            raise No(f"there is no {' '.join(str(name).lower().split())}")
        if r.holder:
            if r.holder != p.name:
                raise No(f"{r.holder} holds {r.name}")
            return r
        # Posted stele can be read from SEE (SEE + 4 if inscribed with a mark compound), or MONOLITH_BEACON_RANGE near an active monolith
        reach = SEE + 4 if getattr(r, "vivid", False) else SEE
        if getattr(r, "posted", False) and any(a.archetype == "grooved_monolith" and a.active(self.day) and dist(r.at, a.at) <= REACH for a in self.anomalies.values()):
            reach = MONOLITH_BEACON_RANGE
        if dist(r.at, p.at) > reach:
            raise No(f"{r.name} is not within reach")
        return r

    def do_write(self, p, x):
        """Physical scrolls (carried) and steles — NO global shared wiki!"""
        text, to = str(x.get("text") or "").strip()[:LINE], str(x.get("to") or "").strip()
        if not text:
            raise No('say in "text" what you write')
        book = "private" if to.lower() in MINE else "public" if to.lower() in OPEN else None
        if book:
            self.book(p.name)[book].append((self.day, text))
            self.note("added to book", by=p.name, **{book: text})
            return f"Added to your {book} book."
        if self.is_writing(to):
            r = self._find_physical_writing(p, to)
            if not r.holder and dist(r.at, p.at) > REACH:
                raise No(f"{r.name} is not within reach")
            if r.size() + len(text) > ROOM:
                raise No(f"there is room for only {ROOM - r.size()} characters more on {r.name}")
            r.lines.append((p.name, text))
            self.note("wrote", by=p.name, number=r.n, of=r.stuff, on=None, line=len(r.lines), text=text)
            return f"Added your hand to {r.name}."
        if to.lower() in ("", "new", "scroll", "new writing", "writing", "stele", "post"):
            what = str(x.get("what") or "").strip().lower()
            if not what or what not in self.matter:
                what = next((m for m in ("pigment", "clay", "fibre", "stone", "timber", *self.matter) if p.has[m] >= (SHEET // 2 if "mark" in self._mat_traits(m) else SHEET)), "")
            is_mark = bool(what) and "mark" in self._mat_traits(what)
            cost = SHEET // 2 if is_mark else SHEET
            if not what or p.has[what] < cost:
                raise No(f'a new physical writing takes {coin(cost)} of matter that you hold; name it in "what"')
            p.has[what] -= cost
            self.used[what] += cost
            wid = next(i for i in range(1, 10**6) if i not in self.writings)
            r = Writing(wid, what, holder=p.name)
            r.posted = False
            r.vivid = is_mark
            r.lines.append((p.name, text))
            self.writings[r.n] = r
            if to.lower() in ("stele", "post"):
                r.holder, r.at, r.posted = None, tuple(p.at), True
                self.known_steles.setdefault(p.name, {})[r.n] = {"at": tuple(p.at), "begins": r.begins(), "day": self.day}
                self.note("post", by=p.name, number=r.n, at=list(p.at), of=what, text=text)
                return f"Posted {r.name} at {p.at[0]},{p.at[1]}."
            self.note("wrote", by=p.name, number=r.n, of=what, on=None, line=1, text=text)
            return f"Created {r.name} (of {what}), which you hold."
        return super().do_write(p, x)

    def do_sign(self, p, x):
        """Add an unforgeable hand-mark to a physical scroll or posted stele within reach."""
        to = str(x.get("to") or "").strip()
        if not self.is_writing(to):
            raise No('name the writing to sign in "to", like "writing 1"')
        r = self._find_physical_writing(p, to)
        if not r.holder and dist(r.at, p.at) > REACH:
            raise No(f"{r.name} is not within reach")
        note = str(x.get("text") or "signed").strip()[:240]
        entry = f"[signed day {self.day}] {note}"
        if r.size() + len(entry) > ROOM:
            raise No(f"there is room for only {max(0, ROOM - r.size())} characters more on {r.name}")
        r.lines.append((p.name, entry))
        signers = sorted({h for h, _ in r.lines})
        self.note("sign", by=p.name, number=r.n, signers=signers, text=note)
        return f"Signed {r.name} ({len(signers)} distinct hands on it now)."

    def do_post(self, p, x):
        """Bolt a carried physical writing onto the current tile as a permanent stele."""
        to = str(x.get("to") or x.get("what") or "").strip()
        if not self.is_writing(to):
            raise No('name the writing you hold in "to", like "writing 1"')
        r = self._find_physical_writing(p, to)
        if r.holder != p.name:
            raise No(f"you must hold {r.name} to post it here")
        r.holder, r.at, r.posted = None, tuple(p.at), True
        self.known_steles.setdefault(p.name, {})[r.n] = {"at": tuple(p.at), "begins": r.begins(), "day": self.day}
        self.note("post", by=p.name, number=r.n, at=list(p.at), of=r.stuff, text=r.lines[0][1][:200] if r.lines else "")
        return f"{r.name} now stands posted at {p.at[0]},{p.at[1]}."

    # ------------------------------------------------------------------ Discovery: Inspect, Anomaly Feed, Combine, Use
    def _anomaly_target(self, p, text: str, near=REACH) -> Anomaly | None:
        low = " ".join(str(text or "").lower().split())
        if not self.anomalies or not low.startswith("anomaly"):
            return None
        m = re.fullmatch(r"anomaly\s*#?\s*(\d+)", low)
        if m:
            a = self.anomalies.get(int(m[1]))
            if not a or dist(p.at, a.at) > near:
                raise No("you see no such landmark here")
            return a
        if low == "anomaly":
            close = [a for a in self.anomalies.values() if dist(p.at, a.at) <= near]
            if len(close) == 1:
                return close[0]
            raise No(f"there is no anomaly within {near} tiles")
        return None

    def do_inspect(self, p, x):
        """Examine an opaque deposit, a nearby being's visibly carried goods, or an unlabeled Anomaly."""
        to = str(x.get("to") or "").strip()
        if to and not to.lower().startswith("anomaly"):
            try:
                q = self.find(p, to, REACH)
            except No:
                q = None
            if q is not None and q.kind == "being" and q is not p:
                carry = self._visible_carry(q)
                self.note("inspect", by=p.name, target=q.name, at=list(q.at))
                return f"{q.name} at {q.at[0]},{q.at[1]} visibly carries: {carry or 'no matter or writings'}."
            if q is None and any(n.lower() == to.lower() and not b.gone for n, b in self.people.items()):
                raise No("that being is not within reach")
        a = self._anomaly_target(p, to, near=SEE) if to.lower().startswith("anomaly") else next((an for an in self.anomalies.values() if dist(p.at, an.at) <= REACH), None)
        if a is not None:
            a.inspected_by.add(p.name)
            self.known_anomalies.setdefault(p.name, {})[a.n] = {"at": tuple(a.at), "clue": a.looks(self.day), "day": self.day}
            self.note("inspect", by=p.name, target=a.name, at=list(a.at), archetype=a.archetype)
            held = ", ".join(f"{coin(k)} {m}" for m, k in a.has.items() if k) or "nothing"
            state = f"active until day {a.active_until}" if a.active(self.day) else "dormant"
            return f"{a.name} at {a.at[0]},{a.at[1]} ({state}): {a.looks(self.day)}. Closer look: {a.inspected_clue}. Inside it lies: {held}."

        # Otherwise survey all deposits within sight (or lens-boosted sight)
        reach = SEE + (2 if p.has["lens"] >= 100 else 0)
        found = []
        seen_set = self.surveyed.setdefault(p.name, set())
        k_sites = self.known_sites.setdefault(p.name, {})
        for at, s in self.sites.items():
            if dist(at, p.at) <= reach:
                seen_set.add(at)
                k_sites[at] = {"measured": True, "what": s["what"], "left": s["left"], "deep": bool(s.get("deep")), "day": self.day}
                found.append(f"{s['what']} at {at[0]},{at[1]} ({coin(s['left'])})")
        for r in self.relays.values():
            if dist(r.at, p.at) <= max(reach, SEE_RELAY):
                self.known_relays.setdefault(p.name, set()).add(r.n)
                found.append(self.about_relay(p, r))
        self._record_sightings(p)
        self.note("inspect", by=p.name, target="ground", at=list(p.at), sites=len(found))
        b = self.biomes.info(p.at)
        return f"Biome: {b['label']} ({b['sense']}). Surveyed: " + ("; ".join(found[:10]) or "bare ground") + "."

    def do_give(self, p, x):
        """Extend give to allow offering matter to an Anomaly, handing physical scrolls to beings or programs, and bidirectional wire energy."""
        self.relay_for(p, x.get("to"))
        if hasattr(self, "is_writing") and self.is_writing(x.get("what") or ""):
            r = self._writing_by_name(x["what"])
            if not r:
                raise No(f"there is no {' '.join(str(x['what']).lower().split())}")
            if r.holder != p.name:
                raise No(f"you do not hold {r.name}")
            down = str(x["to"]).strip().lower() == "ground"
            q = None if down else self.find(p, x["to"])
            if q is p:
                raise No("that is yourself")
            if q is not None and q.kind not in ("being", "program"):
                raise No("it can be handed to a being or a program, or laid on the ground")
            r.holder, r.at, r.posted = (None, tuple(p.at), False) if down else (q.name, None, False)
            self.note("writing handed", by=p.name, number=r.n, to="ground" if down else q.name)
            msg_text = str(x.get("text") or "")[:TEXT]
            if q and q.kind == "being":
                self.tell(q, f"{p.name} handed you {r.name}, of {r.stuff}. It begins {r.begins()}" + (f' "{msg_text}"' if msg_text else ""))
            elif q and q.kind == "program":
                q.mail.append({
                    "from": p.name,
                    "gave_writing": r.n,
                    "name": r.name,
                    "of": r.stuff,
                    "hands": sorted({h for h, _ in r.lines}),
                    "lines": [{"by": h, "text": t} for h, t in r.lines],
                    "text": msg_text,
                })
            return f"{r.name} lies here now." if down else f"{q.name} holds {r.name} now."
        if p.kind == "program" and str(x.get("what") or "").strip().lower() == E:
            t = re.sub(r"^\s*machine\b", "program", str(x.get("to") or ""), flags=re.IGNORECASE).strip()
            if t.lower() != "ground":
                try:
                    q = self.find(p, t, 10**6)
                except No:
                    q = None
                if q is not None and q is not p and q.kind in ("being", "program"):
                    wire_reach = max(self.far(p), self.far(q) if q.kind == "program" else REACH)
                    if REACH < dist(p.at, q.at) <= wire_reach:
                        n = min(units(x["units"]), p.has[E])
                        if n < 1:
                            raise No("there is no energy to pass on")
                        d = dist(p.at, q.at)
                        lost = math.ceil(n * min(1, d * LOSS))
                        self.spend(p, lost, "lost on the way")
                        self.pass_on(p, q, E, n - lost)
                        msg_text = str(x.get("text") or "")[:TEXT]
                        self.note("give", by=p.name, to=q.name, what=E, units=n - lost, lost=lost, text=msg_text)
                        self.tell(q, f"{p.name} passed {coin(n - lost)} energy on to you." + (f' "{msg_text}"' if msg_text else ""))
                        if q.kind == "program":
                            q.mail.append({"from": p.name, "gave": E, "units": (n - lost) / 100, "text": msg_text})
                        return f"You passed {coin(n - lost)} energy on to {q.name}; {coin(lost)} was lost on the way."
        a = self._anomaly_target(p, x.get("to") or "", near=REACH)
        if a is not None:
            if a.active(self.day):
                raise No(f"{a.name} is already active and will not take more until it quiets down")
            what, n = self.key(x["what"]), units(x["units"])
            if what == E or what not in self.matter:
                raise No("it takes physical matter, not energy")
            self.pass_on(p, a, what, n)
            self.note("give", by=p.name, to=a.name, what=what, units=n, text=str(x.get("text") or "")[:TEXT])
            accepted_traits = set(ANOMALY_KINDS[a.archetype].get("traits", ()))
            trait_match = next(
                (
                    m
                    for m, amt in a.has.items()
                    if amt >= 200 and (m in self.custom_compounds or m in OPEN_COMPOUNDS) and (accepted_traits & self._mat_traits(m))
                ),
                None,
            )
            canonical_match = all(a.has[m] >= q for m, q in a.need.items())
            if canonical_match or trait_match is not None:
                dur = a.duration
                if canonical_match:
                    for m, q in a.need.items():
                        a.has[m] -= q
                        self.used[m] += q
                else:
                    a.has[trait_match] -= 200
                    self.used[trait_match] += 200
                    if a.bonus_trait and a.bonus_trait in self._mat_traits(trait_match):
                        dur += 4
                a.active_until = self.day + dur
                a.activations += 1
                extra = ""
                if a.archetype == "pitch_dome":
                    self.bring(p, E, 2000)
                    self.bring(p, "resin", 200)
                    extra = " A hot surge yields 20.00 energy and 2.00 resin."
                elif a.archetype == "luminescent_sink":
                    self.bring(p, "herbs", 200)
                    self.bring(p, "resin", 200)
                    extra = " The hollow blooms with 2.00 herbs and 2.00 resin."
                elif a.archetype == "vitrified_ring":
                    extra = f" The pillars hum brightly for {dur} days."
                elif a.archetype == "grooved_monolith":
                    extra = f" The channels flare into a valley beacon for {dur} days."
                self.note("anomaly", by=p.name, id=a.n, at=list(a.at), archetype=a.archetype, active_until=a.active_until)
                return f"You placed {coin(n)} {what} into {a.name}. It responds!{extra}"
            return f"You placed {coin(n)} {what} into {a.name}. Nothing stirs yet."
        return super().do_give(p, x)

    def do_pick_up(self, p, x):
        if hasattr(self, "is_writing") and self.is_writing(x.get("what") or ""):
            return Written.do_pick_up(self, p, x)
        return super().do_pick_up(p, x)

    def fresh(self, name, room):
        return []

    def on_writing(self):
        return ""

    def _mat_formula(self, mat: str) -> str:
        """Canonical name-independent physical composition of a material (so discoverer naming never alters chemistry)."""
        info = self.custom_compounds.get(mat)
        if info and info.get("formula"):
            return info["formula"]
        return mat

    def _mat_traits(self, mat: str) -> set[str]:
        if mat in MAT_TRAITS:
            return set(MAT_TRAITS[mat])
        info = self.custom_compounds.get(mat)
        if info:
            return set(info.get("traits") or ())
        return set()

    def _parse_combine_materials(self, raw_what: str) -> list[str]:
        """Match longest material names first without overlapping spans (so 'clay-fibre mortar and coal' never splits 'clay')."""
        low = str(raw_what or "").lower()
        taken: list[tuple[int, int]] = []
        hits: list[tuple[int, str]] = []
        for mat in sorted(self.matter, key=len, reverse=True):
            for m in re.finditer(rf"(?<![a-z0-9-]){re.escape(mat)}(?![a-z0-9-])", low):
                s, e = m.span()
                if any(not (e <= ts or s >= te) for ts, te in taken):
                    continue
                taken.append((s, e))
                hits.append((s, mat))
                break
        hits.sort(key=lambda t: t[0])
        return list(dict.fromkeys(mat for _, mat in hits))

    def _reaction_for(self, a: str, b: str) -> tuple[tuple[str, str], dict | None]:
        """Evaluate or retrieve the deterministic physical reaction for any pair (including higher-order discoveries)."""
        fa, fb = self._mat_formula(a), self._mat_formula(b)
        ckey = (fa, fb) if fa <= fb else (fb, fa)
        if ckey in self.world_recipes:
            return ckey, self.world_recipes[ckey]
        spec = _eval_pair_chemistry(self.seed, fa, fb, self._mat_traits(a), self._mat_traits(b), a, b)
        self.world_recipes[ckey] = spec  # cache both hits and misses (None) by composition key
        return ckey, spec

    def do_combine(self, p, x):
        """Test any pair of materials (raw, fired, or discovered) together. Reaction depends strictly on physical composition."""
        ordered = self._parse_combine_materials(x.get("what") or "")
        if len(ordered) < 2:
            raise No('name two materials to combine in "what", like "iron and coal"')
        chosen = sorted(ordered[:2])
        pair = (chosen[0], chosen[1])
        qty = max(COMBINE_MIN, units(x.get("units") or 1))
        for m in chosen:
            if p.has[m] < qty:
                raise No(f"combining takes at least {coin(qty)} each of {', '.join(chosen)}")
        self.spend(p, GATHER, "combining")
        desc_text = str(x.get("text") or "").strip()

        recipe = COMPOUND_RECIPES.get(pair)
        if recipe:
            out_name, eff, desc = recipe
            traits = sorted(MAT_TRAITS.get(out_name, set()))
        else:
            ckey, hidden = self._reaction_for(pair[0], pair[1])
            if hidden is not None:
                # Reproducible world reaction: always succeeds regardless of wording; first discoverer may supply a clean name
                if hidden["name"] is None:
                    out_name = _pick_compound_name(pair[0], pair[1], desc_text, hidden["default_name"], set(self.matter))
                    hidden["name"] = out_name
                    if out_name not in self.matter:
                        self.matter = (*self.matter, out_name)
                        self.custom_compounds[out_name] = {
                            "inputs": list(pair),
                            "formula": f"({ckey[0]}+{ckey[1]})",
                            "traits": list(hidden["traits"]),
                            "desc": hidden["desc"],
                            "maker": p.name,
                            "day": self.day,
                        }
                else:
                    out_name = hidden["name"]
                eff = float(hidden["yield"])
                traits = list(hidden["traits"])
                desc = hidden["desc"]
            else:
                # Non-reacting pair: always fails identically regardless of wording (consumes 0.50 sample of each)
                sample = min(50, qty)
                for m in chosen:
                    p.has[m] -= sample
                    self.used[m] += sample
                self.note("combine", by=p.name, inputs=chosen, outcome="nothing", got=0)
                return f"You tried combining {', '.join(chosen)} (using {coin(sample)} of each), and nothing new held together."

        bonus = 1.15 if any(not z.gone and z.does.get("fire") and dist(p.at, z.at) <= REACH for z in self.programs.values()) else 1.0
        for m in chosen:
            p.has[m] -= qty
            self.used[m] += qty
        got = max(1, min(qty * 2 - 1, round(qty * eff * bonus)))
        self.bring(p, out_name, got)
        self.known_recipes.setdefault(p.name, set()).add(out_name)
        self.known_recipe_pairs.setdefault(p.name, {})[out_name] = list(chosen)
        self.note("combine", by=p.name, inputs=chosen, outcome=out_name, traits=traits, units=qty, got=got, custom=out_name in self.custom_compounds)
        trait_str = f" [{', '.join(traits)}]" if traits else ""
        return f"You combined {coin(qty)} each of {', '.join(chosen)} into {coin(got)} {out_name}{trait_str} ({desc})."

    def do_use(self, p, x):
        """Consume 1.00 tonic or a custom compound with medicinal/volatility/optics traits (rate-limited, costs work)."""
        what = self.key(x.get("what") or "")
        custom = self.custom_compounds.get(what)
        if what == "tonic" or (custom and "medicinal" in custom.get("traits", ())):
            if self.used_day.get((p.name, "medicinal")) == self.day:
                raise No("you have already taken a restorative draught today")
            if p.has[what] < TONIC_COST:
                raise No(f"you need at least {coin(TONIC_COST)} {what}")
            p.has[what] -= TONIC_COST
            self.used[what] += TONIC_COST
            self.tonic_until[p.name] = max(self.tonic_until.get(p.name, 0), self.day + 2)
            self.used_day[(p.name, "medicinal")] = self.day
            self.note("use", by=p.name, what=what, units=TONIC_COST, effect="medicinal")
            return f"You used {coin(TONIC_COST)} {what}; waking takes less energy through day {self.tonic_until[p.name]}."
        if custom and "volatility" in custom.get("traits", ()):
            if self.used_day.get((p.name, "volatility")) == self.day:
                raise No("you have already ignited a volatile charge today")
            if p.works < 1:
                raise No("you have no work left today to handle a volatile charge")
            if p.has[what] < TONIC_COST:
                raise No(f"you need at least {coin(TONIC_COST)} {what}")
            p.works -= 1
            p.has[what] -= TONIC_COST
            self.used[what] += TONIC_COST
            self.bring(p, E, VOLATILE_BURST)
            self.used_day[(p.name, "volatility")] = self.day
            self.note("use", by=p.name, what=what, units=TONIC_COST, effect="volatility", got=VOLATILE_BURST)
            return f"You ignited {coin(TONIC_COST)} {what}, releasing {coin(VOLATILE_BURST)} energy."
        if what == "lens" or (custom and "optics" in custom.get("traits", ())):
            if p.has[what] < TONIC_COST:
                raise No(f"you need at least {coin(TONIC_COST)} {what}")
            found = []
            seen_set = self.surveyed.setdefault(p.name, set())
            for at, s in self.sites.items():
                if dist(at, p.at) <= SEE + 4:
                    seen_set.add(at)
                    found.append(f"{s['what']} at {at[0]},{at[1]} ({coin(s['left'])})")
            self.note("use", by=p.name, what=what, units=0, effect="optics", sites=len(found))
            return f"Scanning through {what} reveals: " + ("; ".join(found[:12]) or "open ground") + "."
        if what in ("steel", "ceramic") or (custom and ({"durability", "edge"} & set(custom.get("traits", ())))):
            if self.used_day.get((p.name, "repair")) == self.day:
                raise No("you have already used hard stock to repair or sharpen today")
            if p.works < 1:
                raise No("you have no work left today to work that material")
            if p.has[what] < TONIC_COST:
                raise No(f"you need at least {coin(TONIC_COST)} {what}")
            p.works -= 1
            p.has[what] -= TONIC_COST
            self.used[what] += TONIC_COST
            self.used_day[(p.name, "repair")] = self.day
            worn = sorted(
                (z for z in self.programs.values() if not z.gone and not z.carrier and dist(z.at, p.at) <= REACH and z.whole < 500),
                key=lambda z: z.whole,
            )
            if worn:
                z = worn[0]
                z.whole = min(500, z.whole + 150)
                self.note("use", by=p.name, what=what, units=TONIC_COST, effect="repair", number=z.n)
                return f"You reinforced {z.name} with {coin(TONIC_COST)} {what}."
            if p.kind == "being":
                p.habit = getattr(p, "habit", None) or Counter()
                p.habit["building"] += 3
            self.note("use", by=p.name, what=what, units=TONIC_COST, effect="edge")
            return f"You worked {coin(TONIC_COST)} {what} into sharper hand tools."
        raise No(f'"{what}" cannot be used directly with "use"')

    # ------------------------------------------------------------------ Dynamic Continental Events & Snapshot
    def _continental_events(self):
        """Deterministic macro events (dust storms, seismic rifts, anomaly surges) synchronized across matched arms."""
        rng = random.Random(f"{self.seed}:events:{self.day}")
        self.world_events = [ev for ev in self.world_events if ev.get("until", 0) >= self.day]

        # 1. Dust storm (~14% chance/day in alkali or badlands)
        if rng.random() < 0.14:
            at = (rng.randrange(4, self.size - 4), rng.randrange(4, self.size - 4))
            b_name = self.biomes.at(at)
            ev = {
                "event": "dust_storm",
                "at": list(at),
                "radius": 10,
                "until": self.day + 3,
                "biome": b_name,
                "text": f"A blinding dust storm sweeps across the {BIOMES[b_name]['label']} around {at[0]},{at[1]} for 3 days.",
            }
            self.world_events.append(ev)
            self.note("world_event", **ev)
            for p in self.awake():
                if dist(p.at, at) <= 10:
                    self.tell(p, "A blinding dust storm closes in around you; sight and voice shorten.")

        # 2. Seismic rift shift (~10% chance/day after day 3: opens a fresh frontier deposit!)
        if self.day >= 3 and rng.random() < 0.10:
            for _ in range(20):
                at = (rng.randrange(3, self.size - 3), rng.randrange(3, self.size - 3))
                if at not in self.sites and at not in {r.at for r in self.relays.values()}:
                    what = rng.choice(("obsidian", "quartz", "copper", "sulfur", E))
                    self.sites[at] = {"what": what, "left": 5000, "flow": 180, "most": 6500, **({"deep": 15000} if what == E else {})}
                    self._join_stores()
                    ev = {
                        "event": "seismic_rift",
                        "at": list(at),
                        "radius": 6,
                        "until": self.day + 2,
                        "what": what,
                        "text": f"The crust cracks open near {at[0]},{at[1]}, exposing a fresh vein.",
                    }
                    self.world_events.append(ev)
                    self.note("world_event", **ev)
                    for p in self.awake():
                        if dist(p.at, at) <= 16:
                            self.tell(p, f"A deep tremor shakes the ground to the {'south' if at[1] > p.at[1] else 'north'}.")
                    break

        # 3. Anomaly harmonic surge (every 7 days on a dormant anomaly -> sensory pulse across 18 tiles)
        if self.anomalies and self.day % 7 == 0:
            dormant = [a for a in self.anomalies.values() if not a.active(self.day)]
            if dormant:
                a = rng.choice(dormant)
                ev = {
                    "event": "anomaly_surge",
                    "id": a.n,
                    "at": list(a.at),
                    "radius": 18,
                    "until": self.day + 1,
                    "text": f"A strange resonant hum ripples outward from {a.at[0]},{a.at[1]}.",
                }
                self.world_events.append(ev)
                self.note("world_event", **ev)
                for p in self.awake():
                    if dist(p.at, a.at) <= 18:
                        dx, dy = a.at[0] - p.at[0], a.at[1] - p.at[1]
                        ns = "south" if dy > 2 else "north" if dy < -2 else ""
                        ew = "east" if dx > 2 else "west" if dx < -2 else ""
                        self.tell(p, f"A faint resonant hum drifts from the {ns}{ew or 'nearby'}: {a.clue}.")

        # 4. Slow regional climate / resource drift (desiccation push + distant bloom pull)
        self.world_events = [ev for ev in self.world_events if ev.get("event") not in ("regional_desiccation", "regional_bloom")]
        for dr in self.regional_drifts:
            sev = self._drift_severity(dr)
            if sev <= 0.0:
                continue
            b_label = BIOMES[dr["biome"]]["label"]
            if dr["event"] == "regional_desiccation":
                text = f"The {b_label} basin around {dr['at'][0]},{dr['at'][1]} is slowly drying out ({round(sev * 100)}% severity)."
            else:
                text = f"Deep springs and seams are surging in the {b_label} basin around {dr['at'][0]},{dr['at'][1]} ({round(sev * 100)}% strength)."
            ev = {
                "event": dr["event"],
                "at": list(dr["at"]),
                "radius": dr["radius"],
                "until": dr["until"],
                "biome": dr["biome"],
                "severity": round(sev, 2),
                "text": text,
            }
            self.world_events.append(ev)
            if not dr["announced"]:
                dr["announced"] = True
                self.note("world_event", **ev)
                for p in self.awake():
                    d_here = dist(p.at, tuple(dr["at"]))
                    if dr["event"] == "regional_desiccation" and d_here <= dr["radius"]:
                        self.tell(p, "The local springs run noticeably shallower this morning.")
                    elif dr["event"] == "regional_bloom" and d_here <= dr["radius"]:
                        self.tell(p, "Warm subterranean tremors open richer seepage through the ground around you.")
                    elif dr["event"] == "regional_bloom" and d_here > dr["radius"] and rng.random() < 0.20:
                        dx, dy = dr["at"][0] - p.at[0], dr["at"][1] - p.at[1]
                        ns = "south" if dy > 6 else "north" if dy < -6 else ""
                        ew = "east" if dx > 6 else "west" if dx < -6 else ""
                        self.tell(p, f"Distant low tremors roll in from the {ns}{ew or 'horizon'}.")

    def _arrival_name(self, name_rng: random.Random) -> str:
        """Disjoint newcomer name namespace so founder copies can never collide with or shift arrival endowments."""
        onsets = ("Ar", "Br", "Cl", "Dr", "El", "Fr", "Gr", "Hr", "Il", "Kr", "Or", "Pr", "Qu", "Sr", "Tr", "Ul", "Vr", "Wr", "Yr", "Zr")
        vowels = ("a", "e", "i", "o", "u")
        codas = ("ld", "nd", "rk", "st", "th", "vn")
        for _ in range(1000):
            cand = name_rng.choice(onsets) + name_rng.choice(vowels) + name_rng.choice(codas)
            if cand not in self.people:
                return cand
        idx = 1
        while f"Arr{idx}" in self.people:
            idx += 1
        return f"Arr{idx}"

    def _spawn_newcomer(self, name_rng: random.Random, endow_rng: random.Random, at: tuple[int, int], reason: str):
        """Spawn a blank-slate newcomer with independent name and endowment RNG streams (zero cross-arm coupling)."""
        chosen_name = self._arrival_name(name_rng)
        saved_rng, saved_names = self.rng, self.names
        try:
            self.rng, self.names = name_rng, [chosen_name]
            p = super().born(at, parent=None)
        finally:
            self.rng, self.names = saved_rng, saved_names
        name = p.name
        start_e = endow_rng.randint(1800, 2800)
        self.bring(p, E, start_e)
        b_info = self.biomes.info(at)
        if endow_rng.random() < 0.55:
            self.bring(p, endow_rng.choice(b_info["native"]), 200)
        p.habit = Counter({endow_rng.choice((*b_info["native"], "building")): endow_rng.randint(6, 12)})
        self.temperaments[name] = endow_rng.choice(TEMPERAMENTS)
        p.memory = (
            f"You arrived on day {self.day} at the rim of the {b_info['label']} ({b_info['sense']}), "
            f"knowing nobody here and carrying no record of what came before. "
            f"Steles, writings, or locals nearby may tell what this land holds."
        )
        # Ensure blank local books exist and zero private recipes are pre-known
        if hasattr(self, "book"):
            self.book(name)
        rec = {"day": self.day, "name": name, "at": list(at), "biome": self.biomes.at(at), "reason": reason, "energy": start_e}
        self.arrivals.append(rec)
        self.note("arrival", **rec)
        return p

    def _process_arrivals(self):
        """Generational / frontier newcomer turnover using isolated per-slot RNG streams.

        By default (replace_dead=False), arrivals follow a strictly exogenous fixed schedule every ARRIVAL_INTERVAL
        days so matched --think-scale arms receive identical newcomers, endowments, and traits regardless of copies or deaths.
        """
        living_now = len(self.living())
        max_pop = self.initial_people + max(3, self.initial_people // 25)
        to_spawn: list[str] = []

        if self.replace_dead and living_now < self.initial_people:
            need = min(2, self.initial_people - living_now)
            to_spawn.extend(["replacement"] * need)
        elif self.day % ARRIVAL_INTERVAL == 0 and (not self.replace_dead or living_now < max_pop):
            to_spawn.append("frontier_wanderer")

        if not to_spawn:
            return

        centers = list(getattr(self, "settlement_centers", ()))
        for wave_idx, reason in enumerate(to_spawn):
            name_rng = random.Random(f"{self.seed}:arrival_name:{self.day}:{wave_idx}")
            endow_rng = random.Random(f"{self.seed}:arrival_endow:{self.day}:{wave_idx}")
            if centers and endow_rng.random() < 0.75:
                cx, cy = endow_rng.choice(centers)
                # Spawn at valley rim (5-10 tiles out) so newcomers walk in as strangers and encounter steles/locals
                dx = endow_rng.choice((-1, 1)) * endow_rng.randint(5, 10)
                dy = endow_rng.choice((-1, 1)) * endow_rng.randint(5, 10)
                at = (max(1, min(self.size - 2, cx + dx)), max(1, min(self.size - 2, cy + dy)))
            else:
                at = (endow_rng.randrange(2, self.size - 2), endow_rng.randrange(2, self.size - 2))
            self._spawn_newcomer(name_rng, endow_rng, at, reason)

        # Keep latest morning "day" log snapshot synchronized with arriving newcomers
        for entry in reversed(self.log):
            if entry.get("kind") == "day" and entry.get("day") == self.day:
                entry["people"] = {p.name: [list(p.at), int(p.awake), p.has[E], len(p.memory)] for p in self.living()}
                break
        self.audit()

    def end_day(self):
        self._continental_events()
        super().end_day()
        self._process_arrivals()

    def note(self, kind, **more):
        if kind == "day":
            more["anomalies"] = [a.plain(self.day) for a in self.anomalies.values()]
            if self.world_events:
                more["world_events"] = [dict(ev) for ev in self.world_events if ev.get("until", 0) >= self.day]
            steles = [
                {"id": r.n, "x": r.at[0], "y": r.at[1], "by": r.lines[0][0] if r.lines else "", "signers": len({h for h, _ in r.lines}), "begins": r.begins()}
                for r in self.writings.values()
                if not r.gone and getattr(r, "posted", False) and r.at
            ]
            if steles:
                more["steles"] = steles
        super().note(kind, **more)


class OpenWorldGround(OpenWorldMixin, Relayed, CrewsGround):
    """Zero-cost scripted Open World v3 for scale benchmarks and calibration."""


class OpenWorld(OpenWorldMixin, Relays):
    """Full Open World v3 for language models."""

    more_acts = (*Relays.more_acts, "inspect", "combine", "sign", "post", "use")

    def about_site(self, at, viewer: str | None = None):
        """Opaque sensory view until surveyed or holding a lens."""
        s = self.sites[at]
        p = self.people.get(viewer) if viewer else None
        clear = bool(p and (at in self.surveyed.get(viewer, ()) or p.has["lens"] >= 100 or at == p.at))
        if clear:
            d = self.depth(at)
            way = "a machine for it gets down to it from this place" if s.get("deep") else "there is no way down to it from this place, for any machine"
            return f"{s['what']} at {at[0]},{at[1]} ({coin(s['left'])}" + ("" if d is None else f"; the store under this part of the world lies {d:.1f} deep, and {way}") + ")"
        label = SENSORY_DEPOSIT.get(s["what"], "unfamiliar mineral seam")
        rich = "abundant" if s["left"] >= 3000 else "modest" if s["left"] >= 1200 else "scarce"
        deep = ", faint deep hum underfoot" if s.get("deep") else ""
        return f"{rich} {label} at {at[0]},{at[1]}{deep}"

    def lacks(self, p, s, at):
        return super().lacks(p, s, at).replace("no energy lies deep down in this place", "there is no way down to the deep energy from this place, for any machine, however big; other places have one")

    def in_sight(self, p):
        """A line each for the relays, horizon silhouettes, landmarks, steles and loose writings visible from here."""
        self.come_near(p)
        relays = [self.about_relay(p, r) for r in self.relays.values() if dist(r.at, p.at) <= SEE_RELAY]
        horizon = []
        for r in self.relays.values():
            d = dist(r.at, p.at)
            if SEE_RELAY < d <= SEE_RELAY_HORIZON and r.n not in self.known_relays.get(p.name, ()):
                dx, dy = r.at[0] - p.at[0], r.at[1] - p.at[1]
                ns = "south" if dy > 3 else "north" if dy < -3 else ""
                ew = "east" if dx > 3 else "west" if dx < -3 else ""
                horizon.append(f"a tall metallic mast glints to the {ns}{ew or 'distance'}")
        marks = [a for a in self.anomalies.values() if dist(a.at, p.at) <= SEE + (2 if p.has["lens"] >= 100 else 0)]
        lies = sorted(
            (r for r in self.writings.values() if not r.gone and r.at and dist(r.at, p.at) <= (SEE + 4 if getattr(r, "vivid", False) else SEE)),
            key=lambda r: (dist(r.at, p.at), r.n),
        )
        steles, loose = [r for r in lies if getattr(r, "posted", False)], [r for r in lies if not getattr(r, "posted", False)]
        return [
            f"{what}: {'; '.join(some)}."
            for what, some in (
                ("Relays in sight", relays),
                ("Far on the horizon", horizon),
                ("Strange landmarks in sight", [f"{a.name} at {a.at[0]},{a.at[1]} ({'active' if a.active(self.day) else 'dormant'}): {a.looks(self.day)}" for a in marks]),
                ("Posted steles in sight", [f'{r.name} at {r.at[0]},{r.at[1]} ({len({h for h, _ in r.lines})} hands): "{r.lines[0][1][:160]}"' for r in steles]),
                ("Writings on the ground", [f"{r.name} at {r.at[0]},{r.at[1]}, of {r.stuff}, begins {r.begins()}" for r in loose]),
            )
            if some
        ]

    def glance(self, name):
        """The word during the day: what the older worlds tell, without the list of all relays, and with what has come into sight on the way."""
        text = re.sub(r"\nRelays: [^\n]*", "", super().glance(name))
        return "\n".join([text, *self.in_sight(self.people[name])])

    def view(self, name):
        p = self.people[name]
        # Replace exact site dump & global relay quest-board with grounded, local, fog-aware observations
        text = super().view(name)
        b = self.biomes.info(p.at)
        temp = self.temperaments.get(name, "")

        # Strip global RELAYS quest-board injected by Relays.view(); only show nearby or previously discovered relays!
        text = re.sub(r"\n\nRELAYS\n(?:- [^\n]*\n?)+(?=\n|$)", "\n", text)
        near = self.in_sight(p)
        far_known_relays = [self.about_relay(p, r) for r in self.relays.values() if r.n in self.known_relays.get(name, ()) and dist(r.at, p.at) > SEE_RELAY]
        # Swap exact Places line for fog-aware sensory Places line
        places = sorted((a for a in self.sites if dist(a, p.at) <= SEE), key=lambda a: dist(a, p.at))
        fog_places = "Places: " + ("; ".join(self.about_site(at, viewer=name) + (" HERE" if at == p.at else "") for at in places) or "none") + "."

        # Lived weather & skill prose replacing raw decimal telemetry noise
        w_here = self.wind(p.at)
        wind_prose = (
            "The air is nearly still."
            if w_here < 0.25
            else "A light breeze crosses the ground."
            if w_here < 0.55
            else "A steady wind drives dust across the slopes."
            if w_here < 0.90
            else "A hard gale tears across the ridges."
        )
        practiced = sorted(k for k, v in getattr(p, "habit", {}).items() if v >= 4)
        habit_prose = f"Your hands are practiced with {', '.join(practiced)}." if practiced else ""

        lines = []
        for line in text.split("\n"):
            if p.guard == 0 and " Guard on you: 0.00." in line:
                line = line.replace(" Guard on you: 0.00.", "")
            if line.startswith("In an hour at a full place your hands get "):
                if habit_prose:
                    lines.append(habit_prose)
                continue
            if line.startswith("Wind here: "):
                lines.append(wind_prose)
                continue
            if line.startswith("Places: "):
                lines.append(f"Biome: {b['label']} ({b['sense']}).")
                drift_kind, drift_sev = self._active_drift_at(p.at)
                if drift_kind == "regional_desiccation" and drift_sev > 0.0:
                    lines.append("Seasonal shift here: local springs are drying out.")
                elif drift_kind == "regional_bloom" and drift_sev > 0.0:
                    lines.append("Seasonal shift here: warm tremors and rich seepage swell the ground.")
                lines.append(fog_places)
                lines += [x for x in near if not x.startswith("Writings on the ground: ")]
            elif line.startswith("Writings: "):  # the steles among them have their own line above
                lines += [x for x in near if x.startswith("Writings on the ground: ")]
            elif line.startswith("Beings: "):
                for q in self.living():
                    if q is p or dist(q.at, p.at) > REACH:
                        continue
                    carry = self._visible_carry(q)
                    if not carry:
                        continue
                    marker = f"{q.name} at {q.at[0]},{q.at[1]}"
                    if marker in line:
                        line = line.replace(marker, f"{marker} (carries {carry})", 1)
                lines.append(line)
            else:
                lines.append(line)
        head_extra = f"\n{temp}" if temp else ""
        seen_lines = []
        far_measured = sorted(
            ((at, rec) for at, rec in self.known_sites.get(name, {}).items() if dist(at, p.at) > SEE and rec.get("measured", "what" in rec)),
            key=lambda kv: (dist(kv[0], p.at), -kv[1]["day"]),
        )[:14]
        if far_measured:
            seen_lines.append("Places you have measured: " + "; ".join(f"{rec['what']} at {at[0]},{at[1]} (about {coin(rec['left'])}{', deep' if rec.get('deep') else ''}, day {rec['day']})" for at, rec in far_measured) + ".")
        far_unmeasured = sorted(
            ((at, rec) for at, rec in self.known_sites.get(name, {}).items() if dist(at, p.at) > SEE and not rec.get("measured", "what" in rec)),
            key=lambda kv: (dist(kv[0], p.at), -kv[1]["day"]),
        )[:14]
        if far_unmeasured:
            seen_lines.append("Unmeasured places you have seen: " + "; ".join(f"{rec['looks']} at {at[0]},{at[1]} (day {rec['day']})" for at, rec in far_unmeasured) + ".")
        far_mach = sorted(
            ((n, rec) for n, rec in self.known_machines.get(name, {}).items() if dist(rec["at"], p.at) > SEE),
            key=lambda kv: (dist(kv[1]["at"], p.at), -kv[1]["day"]),
        )[:10]
        if far_mach:
            seen_lines.append("Machines you have seen: " + "; ".join(f"program {n} at {rec['at'][0]},{rec['at'][1]} ({rec['about']}, day {rec['day']})" for n, rec in far_mach) + ".")
        far_marks = []
        for aid, rec in sorted(self.known_anomalies.get(name, {}).items()):
            if dist(rec["at"], p.at) > SEE:
                far_marks.append(f"anomaly {aid} at {rec['at'][0]},{rec['at'][1]} ({rec['clue'][:48]}, day {rec['day']})")
        for wid, rec in sorted(self.known_steles.get(name, {}).items()):
            if dist(rec["at"], p.at) > SEE:
                far_marks.append(f"stele {wid} at {rec['at'][0]},{rec['at'][1]} ({rec['begins'][:40]}, day {rec['day']})")
        if far_marks:
            seen_lines.append("Landmarks & steles you have seen: " + "; ".join(far_marks[:6]) + ".")
        recipes = self.known_recipe_pairs.get(name, {})
        if recipes:
            seen_lines.append("Mixtures you know: " + "; ".join(f"{out_m} ({' + '.join(ins)})" for out_m, ins in sorted(recipes.items())) + ".")
        seen_extra = ("\n\nWHAT YOU HAVE SEEN\n" + "\n".join(seen_lines)) if seen_lines else ""
        relay_extra = ("\n\nKNOWN RELAYS\n" + "\n".join(f"- {r}" for r in far_known_relays)) if far_known_relays else ""
        out = "\n".join(lines)
        out = out.replace("\n\nYOUR MEMORY", f"{head_extra}\n\nYOUR MEMORY", 1)
        if seen_extra or relay_extra:
            out = out.replace("\n\nSINCE YOU LAST LOOKED", f"{seen_extra}{relay_extra}\n\nSINCE YOU LAST LOOKED", 1)
        return out

    def rules(self):
        base = super().rules()
        extra = f"""

THE WIDE LAND
- This land spans {self.size} by {self.size} tiles across varied terrain, weather, and seasons. What each place yields, hides, or demands is learned by walking and working it.
- Deposits at a distance look only as they appear to the eye until you look closer with "inspect".
- Raw matter ({", ".join(OPEN_RAWS)}) and fired goods can be tested together with "combine"; what forms or holds depends on the materials themselves.

LOCAL VOICE, SIGNALS & PHYSICAL WRITINGS
- Speech reaches {HEAR_LOCAL} tiles. To reach someone farther away, stand beside a powered signal machine (rated for "signal") or send a courier carrying a physical writing.
- Your private book is yours alone; your public mark is seen only by those who come within {SEE} tiles of you. There is no global wall of shared pages.
- With "write" you can inscribe a physical scroll (using {coin(SHEET)} of matter) to carry, hand over, or bolt onto the ground as a permanent stele with "post". Others within reach can add their own unforgeable hand to any scroll or stele with "sign". A scroll can also be handed to a machine (and handed out again by it), and a program sees the writings it holds.
- What matter, made things, machines or writings you carry can be seen by anybody within {REACH} tiles of you (and looked at with "inspect"). How much energy you hold is seen by nobody but you."""
        # Remove contradictory global-reach line from legacy Crews rules
        base = base.replace("You see 4 tiles far and hear 4. What is said to one by name reaches them wherever they are.", f"You see {SEE} tiles far and hear {HEAR_LOCAL}. Farther messages need a courier or a signal machine.")
        base = base.replace("Your public book can be read by anybody, from anywhere, and whoever sees you sees its last entry.", f"Your public mark can be read only by those within {SEE} tiles of you.")
        base = base.replace(
            "Earlier ones, and the public books of others, can be looked up by words or by day. When somebody is gone, their public book can still be read.",
            f"Earlier ones, and the public books of those within {SEE} tiles, can be looked up by words or by day. When somebody is gone, their public book can still be read where they fell.",
        )
        base = base.replace("and 0.08 for a tile of way", "and 0.04 for a tile of way")
        base = base.replace("for 0.05 energy for each 400 characters that you get to read.", "at no energy cost.")
        base = base.replace("2500 characters", f"{OPEN_CODE} characters")
        base = base.replace("1500 characters to keep", f"{OPEN_STATE} characters to keep")
        base = base.replace("up to 20 acts", f"up to {OPEN_ACTS} acts")
        base = base.replace(
            "Once something has been made, anybody who knows its name can make it.",
            'Once something has been made, anybody who knows its name can make it, unless its maker began its description with "seal:" to put an unforgeable personal mark on it.',
        )
        base = re.sub(
            r"- At [a-z0-9 ]+ on the map stands? (?:an )?old relays?\. Each names the mix of matter it takes in and the energy it gives back, and that can be read from anywhere\.",
            f"- Here and there on the land stand old relays. Nobody knows from the outset where. One can be seen from {SEE_RELAY} tiles away, and whoever has seen it knows from then on where it stands, what mix of matter it takes in, what lies in it and what energy it gives back.",
            base,
        )
        return base + extra

    def how(self, text):
        """Free the voice: remove the forced status-report LOOKS_BACK straitjacket."""
        out = super().how(text)
        start = out.find('"private" and "public" are what you write')
        end = out.find('"acts" are done in order', start) if start != -1 else -1
        if start != -1 and end != -1:
            freed = (
                f'"private" (only you see it) and "public" (seen by those who meet you within {SEE} tiles) are your two books, and you write in both with every answer, in your own words, at most {ENTRY} characters each. '
                '"private" is your ongoing chronicle: what you noticed, remember, suspect, doubt or intend. '
                '"public" is your mark for whoever meets you: whatever you want them to see, think or hear from you, a thought, a rumour, a question, a claim, a warning, or a single line on a quiet turn; '
            )
            out = out[:start] + freed + out[end:]
        for old, new in (
            ('"to" a name, wherever they are, or "all" for those who can hear you;', f'"to" a name or "all", for those within {HEAR_LOCAL} tiles; farther only to a name, and from beside a powered signal machine;'),
            ('a name for the public book of that being,', f'a name for the public book of that being, within {SEE} tiles,'),
            ('"all" to search all writings and all public books,', '"all" to search all that can be read from where you are,'),
            ('lock: "to" a machine, several, or "all", "text" the word; "" takes the lock away.', 'lock: "to" a machine, several, or "all", "text" the word (or "co-lock Name" to share a two-key lock with someone in sight so neither can change its lock or orders alone; "co-lock transfer Name" passes your seat with another holder in reach; "co-lock drop" steps down); "" takes the lock away.'),
            ('"text" what it is, "to" its parts', '"text" what it is (start with "seal: " for an unforgeable personal mark), "to" its parts'),
            ("You know nothing of earlier days but that note and what stands in your books.", "You know nothing of earlier days but that note, what stands in your books, and the places, machines, landmarks, relays and mixtures you have seen."),
            ('or "" for the last lines.', '"" for the last lines, or "early" for the earliest lines.'),
        ):
            out = out.replace(old, new)
        out += (
            '\n- inspect: examine nearby ground deposits, a nearby being\'s carried goods, or an unexplained landmark ("to" = "anomaly 1", a name, or "").'
            '\n- combine: test two materials together ("what" = e.g. "iron and coal", "units" = amount of each).'
            '\n- sign: add your unforgeable hand-mark to a physical scroll or stele within reach ("to" = "writing 1", "text" = your mark).'
            '\n- post: bolt a scroll you carry onto the current tile as a permanent stele ("to" = "writing 1").'
            '\n- use: consume 1.00 tonic ("what" = "tonic").'
        )
        return out
