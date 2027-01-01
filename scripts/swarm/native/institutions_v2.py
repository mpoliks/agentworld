"""Scorecard for worlds under physical rules, revision 3 for hourly worlds, revision 2 otherwise. It reads a finished history and never touches the world.

Input: a committed record (``outputs/native/whole/<name>.json``) or the ``game.json`` of a live run.

What it counts:

1. Overview: who lives, who is awake, where the energy came from, how evenly it is held.
2. Continuity: Roberto's rule from GROUND.md, clause by clause, under its own name. Beside it a wider count: every
   new machine that worked and lost its maker or anybody who put matter in, with one contributor or with twenty.
3. Firms: machines, locks, who drew from them, swaps and prices, goods that were handed on.
4. Credit: debts that were spoken of or written down, and what changed hands afterwards.
5. Lift: words that speak of shares, claims, later delivery and go-betweens.
6. Panel: what each model family wrote, said, built and traded.

Two kinds of numbers live here, and they must not be mixed. Things that changed hands are facts of the world. Word
counts are mentions: they show that somebody used such words, never that such an institution exists.

The number of beings who take part is described and never valued. Nothing here needs two or more of them to count,
except Roberto's strict rule, which is theirs.

Where machines take orders (crews.py), a machine is the hand of whoever's orders it follows, but it is not that being.
What it hands over or takes is neither a gift nor a swap between beings; it stands under "crews", a part that only
such histories have. What it builds, and what it puts into other machines, counts for the being whose orders it follows.

Texts are kept apart by who can read them: speech, shared pages, public books (every being may read them), private
books (only the writer reads them) and words that go with a handover. Notes to self of the older worlds (``remember``)
are not read.

    python -m scripts.swarm.native.institutions_v2 outputs/native/whole/free-live-shared-1600.json
    python -m scripts.swarm.native.institutions_v2 free-live-shared-1600 --audit
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict, deque
from functools import lru_cache
from pathlib import Path
from statistics import median

from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.anything import FIRST
from scripts.swarm.native.industry_counts import NEAR, swaps
from scripts.swarm.native.sandbox import E

ROOT = Path(__file__).resolve().parents[3]
WHOLE_DIR = ROOT / "outputs" / "native" / "whole"
FIRST_ABOUTS = {row[1] for row in FIRST}
REVISION = 2
CREWS_REVISION = 3
WINDOW = 10  # full days looked at after a loss
RULE_LAST_DAY = 100  # GROUND.md: the ten days must end by day 100
REACH = 2  # tiles over which things pass from hand to hand
SPEECH, PAGES, PUBLIC, PRIVATE, HANDOVER = "speech", "shared_pages", "public_books", "private_books", "words_with_handovers"
SOURCES = (SPEECH, PAGES, PUBLIC, PRIVATE, HANDOVER)

# ---------------------------------------------------------------------- words
# Tuned on free-live-shared-1600 only. How often they are right on other histories stands in docs/plans/bare_hands.md.
_I = re.IGNORECASE
_NAME = r"(?-i:[A-Z][a-z]{2,8})"
_AMT = r"\d+(?:\.\d+)?"
_GOOD = r"(?:energy|stone|salt|sand|clay|fibre|ore|coal|copper|iron|glass|metal)"
_THEM = rf"(?:him|her|them|you|me|{_NAME})"
DEBT_RE = re.compile(r"\b(?:owe[sd]?|owing(?! to)|debts?|repa(?:y|ys|id|ying|yments?)|please\s+pay)\b", _I)
SETOFF_RE = re.compile(
    r"\b(?:"
    r"set[\s-]?off\s+against|set[\s-]offs?\s+(?:of|the|my|your)\s+\w*\s*(?:debt|claim|balance)|"
    rf"deduct\w*\s+(?:it|that|this|them|the|my|your|his|her|{_AMT}|from|what|{_NAME})|"
    r"(?:net\s+(?:you|i|we|he|she)\s+(?:still\s+)?owe|you\s+owe\s+me\s+[\w\s.]{0,15}\bnet|i\s+owe\s+you\s+[\w\s.]{0,15}\bnet)|"
    rf"(?:against|off|towards?|from)\s+(?:my|your|his|her|their|the|what|{_NAME}'s)\s+(?:\w+\s+|{_AMT}\s+){{0,3}}(?:debts?|i\s+owe|you\s+owe|owed|owes)|"
    r"credit(?:ed)?\s+(?:it\s+)?against|"
    rf"on\s+(?:his|her|my|your|their|{_NAME}'s)\s+behalf|on\s+behalf\s+of\s+(?:{_NAME}|him|her|them|me|us|you)\b|"
    rf"(?:hold|holds|holding|held|keep|keeps|keeping|kept)\s+(?:it|them|both|all|that|this|(?:the|your|his|her|their|{_NAME}'s)\s+(?:~?{_AMT}\s+)?{_GOOD}|~?{_AMT}(?:\s+{_GOOD})?)\s+(?:\w+\s+){{0,2}}for\s+{_THEM}\b(?!'s|[^.;!?]{{0,30}}\bat\s+{_AMT}|\s+(?:and|until)\s+(?:i|you)\s+(?:will\s+|can\s+)?(?:pay|buy))|"
    rf"(?:{_GOOD}|{_AMT}|share|proceeds|payment)\s+(?:that\s+)?(?:you|i|he|she|they|{_NAME})(?:\s+\w+)?\s+(?:hold|holds|held|keep|keeps)\s+for\s+{_THEM}\b(?!'s)|"
    r"whenever\s+(?:you|he|she|they)\s+calls?|"
    rf"(?:pay|give|hand)\s+{_NAME}\s+(?:directly\s+)?instead|owe\w*\s+{_NAME}\s+instead|"
    rf"(?:mark(?:ed)?|meant)\s+for\s+{_NAME}"
    r")\b", _I)
_WHOLE = r"(?:(?:glass\s+|iron\s+)?(?:price|sales?|earnings)|pump|well|deepwell|machine|rig|furnace|windmill|mill|extractor|output|yield|draw|production|harvest|profits?|proceeds|takings|energy\s+(?:it|that|from|output|yield)|(?:nightly|daily|pump|pump's|machine's|well's)\s+energy)"
_SHARE = re.compile(
    r"\b(?:"
    rf"(?:share|part|cut|portion|slice)\s+(?:of|in)\s+(?:(?:the|its|our|his|her|my|your|their|any|all|a|whatever|what|{_NAME}'s|nightly|deep|future|total|energy)\s+){{0,3}}(?:{_AMT}\s+)?{_WHOLE}|"
    r"(?:output|energy|yield|proportional|profit|production|perpetual|nightly|ownership)\s+shares?\b|"
    rf"first\s+claim\s+on\s+(?:\w+\s+){{0,3}}{_WHOLE}|"
    rf"split\s+(?:the|its|our|all|any|whatever|what)\s+(?:\w+'?s?\s+){{0,3}}{_WHOLE}|"
    rf"{_WHOLE}\s+(?:is\s+|are\s+|be\s+|gets\s+)?(?:split|shared)\s+(?:evenly|equally|between|among|by|in|{_AMT})|"
    rf"first\s+{_AMT}\s?%\s+of\s+{_WHOLE}|(?<!only )(?<!keeps )(?<!keep )(?<!kept )(?<!loses )(?<!lose )(?<!about )(?:{_AMT}\s?%|half|a\s+(?:third|quarter|fifth|tenth|twentieth)|one\s+(?:third|quarter|fifth|tenth)|1/\d+)\s+of\s+(?:(?:the|its|our|my|your|their|all|any|whatever|what)\s+)(?:\w+'?s?\s+){{0,2}}{_WHOLE}|"
    r"50\s?[/-]\s?50|"
    r"(?:for|want|wants|take|taking|offer|offering|or|get|gets|as|deserves?|expects?)\s+(?:a|an?\s+\w+)\s+share\b(?!\s+of\s+(?:the\s+)?(?:\w+\s+)?(?:matter|stone|salt|sand|clay|fibre|ore|coal|copper|iron|glass|work|cost|load))|"
    r"equity|dividends?|stake\s+in\s+(?:the|a|my|your|our|this|that)|co-?own\w*"
    r")\b", _I)
_TRANSFER = re.compile(
    r"\b(?:"
    rf"transfer\w*\s+(?:the\s+|my\s+|your\s+|this\s+|that\s+)?(?:debt|claim|credit|balance|obligation)|assign\w*\s+(?:the\s+|my\s+|your\s+|this\s+)?(?:debt|claim|credit|share)|"
    rf"(?:take|took|taking)\s+over\s+(?:the\s+|my\s+|your\s+|his\s+|her\s+|{_NAME}'s\s+)?(?:debt|claim)|"
    r"set[\s-]?off\s+against|(?:net\s+(?:you|i|we|he|she)\s+(?:still\s+)?owe)|"
    rf"deduct\w*\s+(?:\w+\s+){{0,6}}(?:owe[sd]?|debts?|from\s+(?:the|what|my|your))|"
    rf"payable\s+to\s+(?:me|him|her|them|whoever|bearer|{_NAME})|"
    rf"on\s+(?:his|her|my|your|their|{_NAME}'s)\s+behalf|on\s+behalf\s+of\s+(?:{_NAME}|him|her|them|me|us)|"
    rf"(?:pay|give|hand|owe|send)\w*\s+(?:it\s+|that\s+|them\s+|{_AMT}\s+)?(?:to\s+)?{_NAME}\s+(?:directly\s+)?instead|"
    rf"(?:mark(?:ed)?|meant)\s+for\s+{_NAME}|"
    rf"(?:repays?|settles?|pays?)\s+(?:my|his|her|your|their|{_NAME}'s)\s+debt\s+to\s+(?!me\b|you\b)\w+|"
    r"iou|vouchers?|promissory|bearer"
    r")\b", _I)
_WHEN = rf"(?:tomorrow|(?:on|by|before|from)\s+day\s+\d+|next\s+(?:day|morning|week)|within\s+\w+\s+(?:\w+\s+)?(?:days|nights)|(?:when|once|as\s+soon\s+as|after)\s+(?:the|it|you|i|my|your|he|she|{_NAME})\b)"
_LATER = re.compile(
    r"\b(?:"
    rf"(?:paid|pay|pays|payment|payable|{_GOOD}|{_AMT}|due|unit)\s+(?:\w+\s+){{0,2}}(?:on|upon|at)\s+(?:delivery|arrival|landing)|"
    rf"(?:in|as\s+an?|an?|small|{_AMT}|energy|salt|{_NAME}'s|loan|the)\s+advance(?:\s+(?:of|on|against|payment)|\b(?=[^.]{{0,40}}(?:{_AMT}|repay|settle|owe|pay)))|advanc(?:e|ed|ing)\s+(?:you|me|him|her|them|{_NAME}|{_AMT})|"
    r"pre-?pa(?:y|id|yment)\w*|instal?lments?|down\s+payment|"
    rf"(?:i|we|he|she|they|{_NAME}|and|to|will|'ll)\s+(?:will\s+|can\s+|'ll\s+)?(?:re)?pay\s+(?:you\s+|him\s+|her\s+|them\s+|{_NAME}\s+)?(?:back\s+)?(?:(?:the\s+|your\s+|his\s+|her\s+|remaining\s+|another\s+|in\s+)?(?:{_AMT}|{_GOOD}|rest|balance|remainder|it|a\s+unit)\s+){{0,5}}(?:\w+\s+){{0,2}}{_WHEN}|"
    rf"(?:deliver\w*|bring\w*|hand\w*|land\w*)\s+(?:\w+\s+|{_AMT}\s+){{0,8}}{_WHEN}(?=[^.!?]{{0,80}}\b(?:for\s+(?:{_AMT}|your|\w+\s+energy)|pay|paid|price|a\s+unit|per\s+unit|at\s+{_AMT}))|"
    r"out\s+of\s+what\s+(?:it|the|you)|first\s+\w+\s+(?:productive\s+)?nights?|for\s+delivery\s+(?:on|by|to|tomorrow)"
    r")\b", _I)
_CARRY = r"(?:carr(?:y|ies|ied|ying|iers?|iage)|couriers?|haul\w*|relay\w*|transport\w*|porterage|leg)"
_BETWEEN = re.compile(
    r"\b(?:"
    r"commissions?|broker\w*|middle[\s-]?m[ae]n|go-between|arbitrage|re-?s(?:ell|old|elling|ale)|sell\s+(?:it|them)\s+on\b|"
    rf"{_CARRY}(?:'s)?\s+(?:fees?|bonus|pay|price|charge|wage|costs?)|(?:fees?|bonus|paid|pay|pays|charge)\s+(?:\w+\s+|{_AMT}\s+){{0,4}}(?:for|to|per)\s+(?:the\s+|a\s+|any\s+|each\s+|whoever\s+)?{_CARRY}|"
    rf"(?:carry|carries|carrying|couriers?|transport(?:ing)?)\s+(?:\w+\s+|{_AMT}\s+){{0,6}}for\s+(?:a\s+(?:small\s+)?fee|{_AMT}\s+(?:energy|salt|a\s+unit|per|each))|"
    rf"(?:delivery|holding|handling)\s+fees?|(?:my|your|his|her)\s+(?:carry\w*\s+|delivery\s+)?fee\s+(?:for\s+(?:carry|deliver|haul|the\s+(?:leg|relay|run|trip|carry))\w*|of\s+{_AMT}\s+for\s+carry\w*)|"
    rf"{_AMT}\s+(?:energy\s+|salt\s+|a\s+unit\s+)?(?:per|a|each)\s+leg|"
    rf"(?:sell|sold|selling)\s+(?:it|them|your|his|her|their|{_NAME}'s)\s+(?:\w+\s+|{_AMT}\s+){{0,4}}(?:for\s+(?:you|him|her|them|{_NAME})\b|and\s+keep)|"
    rf"(?:your|his|her|their|{_NAME}'s)\s+(?:~?{_AMT}\s+)?(?:\w+\s+)?proceeds|"
    rf"(?:buy|bought)\s+(?:\w+\s+){{0,4}}at\s+{_AMT}[^.!?]{{0,60}}\b(?:sell|sold)\s+(?:\w+\s+){{0,4}}at\s+{_AMT}"
    r")\b", _I)
# Words that go with a handover. Goods did change hands here, and the giver says what for.
_PAYS_DEBT = re.compile(
    rf"\b(?:repaying|repayment|settles|settled|settling|settle\s+the\s+{_AMT}(?!\s+you\s+owe)|debts?\s+(?:paid|"
    rf"closed|cleared)|(?:toward|towards|against|off|on|of|paying|part\s+of)\s+(?:the|my|your|what)\s+(?:(?!you\b)[\w.]+\s+){{0,4}}?(?:debt|"
    rf"loan|owed?|balance)|i\s+owed\s+you|i\s+owe\s+you,?\s+(?:paid|in\s+full)|(?:{_AMT}|as)\s+owed(?!\s+from)|"
    rf"owed\s+(?:for|work)|still\s+owed|(?:part|partial)\s+payment)\b",
    _I,
)
_LENDS = re.compile(
    r"\b(?:lend|lends|lending|(?:a|as\s+a|small|energy)\s+loan|loan\s+(?:to|of|for)|(?:as\s+an?|an|energy|"
    r"salt)\s+advance|advance\s+(?:on|of|for|against)|(?:please\s+)?repay\s+(?:me\s+)?(?:whenever|when|"
    r"later|at\s+once|as\s+promised|from|by|tomorrow|\d)|repaid\s+in|pay\s+(?:me\s+)?back\s+(?:\w+\s+){0,2}(?:tomorrow|"
    r"later|when)|to\s+be\s+repaid)\b",
    _I,
)
_PAYS_DEBT_FIRST = re.compile(r"repaying|repayment|settl|debt", _I)
LIFT_PATTERNS: dict[str, re.Pattern[str]] = {
    "equity_or_share": _SHARE,
    "transferable_claim_or_iou": _TRANSFER,
    "forward_or_delivery_contract": _LATER,
    "intermediation_or_brokerage": _BETWEEN,
}
# The patterns are slow on long histories. A text is tried only if it has one of these bits; without one no pattern can match.
_LATER_WHEN = ("tomorrow", "day", "next", "within", "when", "once", "soon", "after")
_BITS: dict[str, tuple[str, ...]] = {
    "equity_or_share": (
        *("share", "split", "half", "third", "quarter", "fifth", "tenth", "twentieth", "%", "1/", "50", "first claim"),
        *("part of", "part in", "cut of", "cut in", "portion", "slice", "equity", "dividend", "stake in", "co-own", "coown"),
    ),
    "transferable_claim_or_iou": (
        *("transfer", "assign", "take over", "took over", "taking over", "off against", "net ", "deduct", "payable to", "behalf"),
        *("instead", "mark", "meant for", "debt to", "iou", "voucher", "promissory", "bearer"),
    ),
    "forward_or_delivery_contract": (
        *("on delivery", "upon delivery", "at delivery", "arrival", "landing", "advanc", "prepa", "pre-pa", "instal", "down payment"),
        *("out of what", "night", "for delivery"),
    ),
    "intermediation_or_brokerage": (
        *("commission", "broker", "middle", "go-between", "arbitrage", "sell", "sold", "sale", "fee", "carr", "courier", "haul"),
        *("relay", "transport", "porterage", "leg", "proceeds"),
    ),
    "setoff": (
        *("off", "deduct", "net", "owe", "debt", "credit", "behalf", "hold", "held", "keep", "kept", "whenever", "instead"),
        *("mark", "meant for"),
    ),
    "debt": ("owe", "owing", "debt", "repa", "please pay"),
}


@lru_cache(maxsize=1 << 18)
def find_words(category: str, text: str) -> re.Match[str] | None:
    """First place in a tidied text where the words of a category stand."""
    low = text.lower()
    likely = any(bit in low for bit in _BITS[category])
    if category == "forward_or_delivery_contract" and not likely:
        likely = any(b in low for b in ("pay", "deliver", "bring", "hand", "land")) and any(b in low for b in _LATER_WHEN)
    return _PATTERNS[category].search(text) if likely else None


_PATTERNS = {**LIFT_PATTERNS, "setoff": SETOFF_RE, "debt": DEBT_RE}


# ---------------------------------------------------------------------- debts said in plain words
# "I owe Eir 18.90 and Zinc 12.00", "Zeld owes me 3.00", "still owed: Pell 3.00 copper". The reader gives debtor,
# creditor and amount, and stays silent when the sentence is not plain. Questions of "if" and "would" are left out.
_ITEM = (
    rf"(?<![\w,.])(?<!day )(?<!program )(?<!prog )(?<!writing )({_AMT})(?!\d|\s?%|,\d|\.\d|-\d)"
    rf"(?:\s*e\b|(?:-|\s+(?:more\s+)?(?:units?\s+(?:of\s+)?)?)?({_GOOD}|cu)\b)?"
)
_SHORT = {"cu": "copper"}
_OWES = re.compile(r"\b(owe|owes|owed|owing|debts?)\b", _I)
_STOP = re.compile(r"[.!?;](?=\s|$)")
_NOT_BEFORE = re.compile(
    r"\b(?:don't|do\s+not|doesn't|does\s+not|didn't|did\s+not|no\s+longer|never|not|"
    r"nothing(?:\s+is|\s+was)?|no(?:\s+\w+)?|without|zero)\s*$",
    _I,
)
_NOT_AFTER = re.compile(
    r"^[\s:]*(?:(?:you|me|him|her|them|each\s+other|anyone|anybody|[A-Z][a-z]+)\s+)?"
    r"(?:nothing|no\b|anything|zero|an?\s+(?:answer|explanation|apology|reply|word)\b)",
    _I,
)
_MAYBE = re.compile(
    r"\b(?:will|would|'ll|shall|may|might|could|can|if|whoever|whatever|what|how\s+much|whether|do|does)\s+(?:\w+\s+)?$", _I
)
_CLOSED = re.compile(
    r"\b(?:settled|settles|cleared|paid\s+in\s+full|in\s+full|repaid|closed|deducted|fully\s+paid|is\s+paid|debt\s+paid|"
    r"all\s+paid|off\s+the\s+books|cancell?ed)\b",
    _I,
)


def _passage(text: str, a: int, b: int) -> tuple[int, int]:
    """Bounds of the sentence around text[a:b]. A full stop inside a number does not end it."""
    left = 0
    for m in _STOP.finditer(text, 0, a):
        left = m.end()
    right = _STOP.search(text, b)
    return left, right.start() if right else len(text)


def _debt_grammar(names: set[str]) -> dict[str, re.Pattern[str]]:
    one = "(?:" + "|".join(map(re.escape, sorted(names, key=len, reverse=True))) + ")" if names else r"(?!x)x"
    f = lambda p: re.compile(p.replace("NAME", one).replace("ITEM", _ITEM))
    fill = r"(?:\s+(?:still|also|now|only|then|currently|already|really|each|both|just|therefore|he|she))*"
    return {
        "name": f(r"\bNAME\b"),
        "subject": f(r"\b((?:NAME(?:,\s*|\s+and\s+|,\s+and\s+))*NAME|I|[Yy]ou|[Ww]e|[Hh]e|[Ss]he|[Tt]hey)" + fill + r"\s*$"),
        "bare": f(r"(?:^|[:,(\-\u2014]|\b(?:and|but|[Ss]till|also|now|[Nn]ote|so|ENERGY))\s*(?:[Ss]till\s*)?$"),
        "object": f(r"^[\s:]*(?:(?:still|only|also)\s+)?(you|me|him|her|them|NAME)\b"),
        "first": f(r"^(?:(?!\b(?:for|against|from|by|until|since|before|on)\b)[^\d.;]){0,22}?ITEM"),
        "more": f(r"^\s*(?:,|and\b|, and\b|plus\b|\+|/)\s*(NAME):?\s+ITEM"),
        "to": f(r"^(?:[^.;]|\.(?=\d)){0,40}?\bto\s+(me|you|NAME)\b"),
        "by": f(r"^(?:[^.;]|\.(?=\d)){0,40}?\b(?:by|from)\s+(you|NAME)\b"),
        "last": f(r"ITEM\s*(?:is\s+|was\s+|still\s+|are\s+)*$"),
        "whose": f(r"\b([Mm]y|[Yy]our|NAME's)\s+((?:\S+\s+){0,5})$"),
        "debt_to": f(r"^(?:\s+of\s+ITEM)?\s+(?:to|with)\s+(me|you|NAME)\b"),
        "item": f(r"ITEM"),
    }


def stated_debts(text: str, writer: str, ear: str | None, grammar: dict[str, re.Pattern[str]]) -> list[dict]:
    """Debts that a text states plainly. ``ear`` is the one who was spoken to, when there was only one."""
    out: list[dict] = []
    g = grammar

    def near(before: str, but: tuple = ()) -> str | None:
        found = [m[0] for m in g["name"].finditer(before) if m[0] not in but]
        return found[-1] if found else None

    for m in _OWES.finditer(text):
        a, b = _passage(text, m.start(), m.end())
        before, after, word = text[a : m.start()], text[m.end() : b], m[0].lower()
        if _NOT_BEFORE.search(before[-24:]) or _NOT_AFTER.search(after) or _MAYBE.search(before[-24:]):
            continue
        you = ear or near(before, (writer,))

        def who(x: str, you: str | None = you) -> str | None:
            low = x.lower()
            if low in ("me", "i", "my"):
                return writer
            if low in ("you", "your"):
                return you
            return None if low in ("him", "her", "them", "he", "she", "they", "we") else x

        closed = bool(_CLOSED.search(text[a:b]))
        where = m.start()

        def add(debtor, creditor, item, closed: bool = closed, where: int = where) -> None:
            if debtor and creditor and debtor != creditor:
                out.append(
                    {
                        "debtor": debtor,
                        "creditor": creditor,
                        "units": float(item[0]) if item else None,
                        "good": _SHORT.get((item[1] or E).lower(), (item[1] or E).lower()) if item else None,
                        "good_named": bool(item and item[1]),
                        "closed": closed,
                        "at": where,
                    }
                )

        def list_on(debtor: str, pos: int, after: str = after) -> None:
            while k := g["more"].match(after[pos:]):
                add(debtor, k[1], (k[2], k[3]))
                pos += k.end()

        first = g["first"].match(after)
        amount = (first[1], first[2]) if first else None
        if word in ("owe", "owes"):
            s = g["subject"].search(before)
            if s and s[1].lower() in ("we", "they"):
                continue
            if s and s[1].lower() in ("he", "she"):
                debtors = [near(before[: s.start()], (writer,))]
            elif s:
                debtors = g["name"].findall(s[1]) or [who(s[1])]
            elif word == "owe" and g["bare"].search(before):
                debtors = [writer]
            elif word == "owes":
                debtors = [near(before, (writer,))]
            else:
                continue
            o = g["object"].match(after)
            if o:
                creditor = who(o[1]) or near(before, tuple(debtors))
            else:
                t = g["to"].match(after)
                creditor = who(t[1]) if t else (writer if debtors != [writer] else you)
            if amount is None and s:
                back = g["last"].search(before[: s.start()].rstrip())
                amount = (back[1], back[2]) if back else None
            for d in debtors:
                add(d, creditor, amount)
            if o and first and o[1] != "me" and debtors[0]:
                list_on(debtors[0], first.end())
        elif word in ("owed", "owing"):
            if after.startswith(":"):  # "still owed: Zeld 6.00" can mean either way round
                continue
            back = g["last"].search(before)
            amount = amount or ((back[1], back[2]) if back else None)
            by, to, o = g["by"].match(after), g["to"].match(after), g["object"].match(after)
            passive = re.search(r"\b(?:is|am|are|was|were|'m)\s*(?:still\s*)?$", before)
            s = g["subject"].search(before[: passive.start()] if passive else before)
            if by:
                creditor = who(to[1]) if to else who(s[1]) if s and passive and s[1] != "I" else writer
                add(who(by[1]), creditor, amount)
            elif s and o and not passive and (s[1].lower() in ("i", "you") or g["name"].fullmatch(s[1])):
                add(who(s[1]), who(o[1]) or near(before, (writer,)), amount)
            elif to:
                add(writer if who(to[1]) != writer else ear, who(to[1]), amount)
            elif o and o[1] != "me":
                add(writer, who(o[1]), amount)
                if first:
                    list_on(writer, first.end())
            elif s and g["name"].fullmatch(s[1]):
                add(writer, s[1], amount)
        else:
            h, t = g["whose"].search(before), g["debt_to"].match(after)
            if h and t:
                mid = g["item"].search(h[2])
                item = (t[1], t[2]) if t[1] else (mid[1], mid[2]) if mid else None
                add(who(h[1].removesuffix("'s")), who(t[3]), item)
    return out


# ---------------------------------------------------------------------- small tools


def _gini(values: list[float]) -> float:
    vals = sorted(max(0.0, float(v)) for v in values)
    total = sum(vals)
    if not vals or total <= 0:
        return 0.0
    n = len(vals)
    return round(sum((2 * i - n + 1) * x for i, x in enumerate(vals)) / (n * total), 3)


def _clean(text) -> str:
    return " ".join(str(text or "").split())


def _snippet(text: str, match: re.Match[str], before: int = 70, after: int = 120) -> str:
    """Words around a match. ``text`` must be the very text the match was made on, with its white space already tidied."""
    return text[max(0, match.start() - before) : min(len(text), match.end() + after)]


def _rounded(counter) -> dict:
    return {k: round(v, 2) for k, v in counter.items() if round(v, 2)}


def _spread(numbers) -> dict[str, int]:
    """How many have 0, 1, 2 ... of something. A description, not a mark."""
    return {str(k): v for k, v in sorted(Counter(numbers).items())}


def _units(e: dict) -> float:
    return float(e.get("units", 0)) / 100.0


def _program(name) -> int | None:
    """Number of a machine when a name in the log means a machine."""
    s = str(name or "")
    return int(s.split()[1]) if s.startswith("program ") and s.split()[1].isdigit() else None


def _initial_program_ids(log: list[dict]) -> set[int]:
    """Machines that stood in the world from the start: placed on day 1 with one of the first texts.

    In some worlds every machine was placed by a being. Then nothing is left out. Only a log that holds no placing of
    machines at all, such as a cut one, falls back to the first six numbers.
    """
    placed = [e for e in log if e.get("kind") == "program"]
    if not placed:
        return set(range(1, len(FIRST) + 1))
    return {int(e["number"]) for e in placed if int(e.get("day", 0)) == 1 and e.get("about") in FIRST_ABOUTS}


class Followers:
    """Whose orders each machine follows, and what they are, read event by event in the order of the log.

    A machine that is built by order, "into new like program 3", has the orders of program 3 and follows the same being.
    The log does not say which machine the new one was made like, so it is found by the builder's orders and the description.
    """

    def __init__(self):
        self.boss: dict[str, str] = {}  # "program 3" -> a being
        self.orders: dict[str, tuple[int, str]] = {}  # a machine, or a being for its own body -> place in the log, steps
        self.about: dict[str, str] = {}

    def owner(self, by) -> str | None:
        """A being for itself, and for a machine the being whose orders it follows, if the log says so."""
        return self.boss.get(by) if _program(by) is not None else by

    def read(self, i: int, e: dict) -> None:
        kind, by = e.get("kind"), e.get("by")
        if kind == "orders":
            for name in e["to"]:
                body = by if name == "self" else name
                self.orders[body] = i, str(e.get("text") or "")
                if body != by:
                    self.boss[body] = by
        elif kind == "rated":
            self.about[f"program {e['number']}"] = e.get("text", "")
        elif kind == "program":
            new, about = f"program {e['number']}", e.get("about", "")
            self.about[new] = about
            models = re.findall(r"into new like (program \d+)", self.orders.get(by, (0, ""))[1])
            like = next((z for z in models if self.about.get(z) == about), models[0] if models and _program(by) is not None else None)
            boss = self.boss.get(like) or (self.boss.get(by) if _program(by) is not None else None)
            if boss:
                self.boss[new] = boss
            if like in self.orders:
                self.orders[new] = self.orders[like]


# ---------------------------------------------------------------------- one pass over the log


class Machine:
    """What the log says about one machine. Every list keeps the place in the log, so that order within a day is known."""

    def __init__(self, n: int, maker: str | None, day: int, about: str, starting: bool):
        self.n, self.maker, self.day, self.about, self.starting = n, maker, day, about, starting
        self.built: list[tuple[int, int, str, str, float]] = []  # index, day, being, good, units
        self.built_by_machines = 0.0  # by machines that follow nobody's orders
        self.by_order: set[int] = set()  # places in the log of those in ``built`` that a machine put in for somebody
        self.work: list[tuple[int, int, str, float]] = []  # index, day, kind of work, units that came in
        self.out: list[tuple[int, int, str, str, float]] = []  # index, day, being, good, units received
        self.fed: list[tuple[int, int, str, str, float]] = []  # index, day, being, good, units given up
        self.changed: list[tuple[int, int, str, str]] = []  # index, day, being, what they changed
        self.openers: set[str] = set()
        self.moved: list[tuple[int, int]] = []
        self.ended: tuple[int, int, str] | None = None  # index, day, how
        self.unclear: list[tuple[int, int, str]] = []  # index, day, being: a taking whose amount the log may overstate
        self.forced: list[tuple[int, int, str]] = []

    def contributors(self, before: int | None = None) -> list[str]:
        return sorted({who for i, _, who, _, u in self.built if u > 0 and (before is None or i < before)})

    def brought(self, *kinds: str, after: int = -1) -> float:
        return sum(u for i, _, k, u in self.work if k in kinds and i > after)

    @property
    def energy(self) -> float:
        return self.brought("deep", "energy")

    @property
    def matter(self) -> float:
        return self.brought("matter")


class History:
    """A game record read once, in the order of the log. All amounts are in whole units, not in hundredths."""

    def __init__(self, game: dict):
        self.game = game
        self.log: list[dict] = game.get("log") or []
        self.minds: dict[str, str] = game.get("minds") or {}
        self.beings = set(self.minds)
        self.starting = _initial_program_ids(self.log)
        self.snapshots = {int(e["day"]): e for e in self.log if e.get("kind") == "day"}
        # The snapshot of day d is taken on the morning of d. The last one is the morning after the last full day.
        self.completed = max(self.snapshots) - 1 if self.snapshots else 0
        self.last_label = max((int(e.get("day", 0)) for e in self.log), default=0)
        self.machines: dict[int, Machine] = {}
        self.deaths: dict[str, tuple[int, int]] = {}
        self.born: set[str] = set()
        self.gives: list[dict] = []  # being to being, each with its place in the log and a mark for a sleeping receiver
        self.sources: Counter[str] = Counter()
        self.answers = Counter()
        self.texts: list[dict] = []
        self.written: dict[str, Counter[str]] = {s: Counter() for s in SOURCES}  # entries by being
        self.length: dict[str, Counter[str]] = {s: Counter() for s in SOURCES}  # words by being
        self.had_own: dict[tuple[str, str], int] = {}  # being and good -> first place in the log with a source of their own
        self.follow = Followers()
        self.by_the_hour = any(e.get("kind") == "ways" for e in self.log)
        self._read()

    def machine(self, n: int, maker=None, day=0, about="") -> Machine:
        if n not in self.machines:
            self.machines[n] = Machine(n, maker, day, about, n in self.starting)
        return self.machines[n]

    def planned(self) -> int | None:
        return int(self.game["days"]) if self.game.get("days") else None

    def _read(self) -> None:
        asleep: set[str] = set()
        at: dict[str, tuple] = {}
        stands: dict[int, tuple | None] = {}
        last_hand: dict[int, str] = {}
        said: dict[int, str] = {}
        for i, e in enumerate(self.log):
            kind, day, by = e.get("kind"), int(e.get("day", 0)), e.get("by")
            self.follow.read(i, e)
            m = self.machine(int(e["number"]), by, day) if kind in ("build", "rewrite", "open", "rated") else None

            if kind == "look":
                self.answers["total"] += 1
                self.answers["unread"] += not e.get("read", True)
                self.answers["lost"] += bool(e.get("lost"))
            elif kind == "day":
                at.update({n: tuple(v[0]) for n, v in e["people"].items() if v[0]})
                stands.update({int(n): tuple(v[0]) if v[0] else None for n, v in (e.get("programs") or {}).items()})
            elif kind == "move":
                at[by] = tuple(e["to"])
            elif kind == "asleep":
                asleep.add(e["name"])
            elif kind == "woke":
                asleep.discard(e["name"])
            elif kind == "died":
                self.deaths[e["name"]] = (i, day)
                asleep.discard(e["name"])
            elif kind == "born":
                self.born.add(e["name"])

            elif kind == "program":
                n = int(e["number"])
                by = self.follow.owner(by) or by
                m = self.machine(n, by, day, e.get("about", ""))
                m.maker, m.day, m.about = by, day, e.get("about", "")
                said[n], last_hand[n] = m.about, by
                stands[n] = tuple(e["at"]) if e.get("at") else None
            elif kind == "build":
                who = self.follow.owner(by)
                if who in self.beings:
                    m.built.append((i, day, who, e.get("what", ""), _units(e)))
                    last_hand[m.n] = who
                    if who != by:
                        m.by_order.add(i)
                else:
                    m.built_by_machines += _units(e)
            elif kind == "rewrite":
                m.changed.append((i, day, by, "code or text rewritten"))
                last_hand[m.n] = by
            elif kind == "rated":
                text = e.get("text", "")
                if m.n in said and text != said[m.n] and m.n in last_hand:
                    m.changed.append((i, day, last_hand[m.n], "description rewritten"))
                said[m.n] = text
            elif kind == "open" and e.get("good"):
                if by != m.maker:
                    m.openers.add(by)
                m.changed.append((i, day, by, "lock opened"))
            elif kind in ("carried off", "handed"):
                self.machine(int(e["number"]), e.get("maker"), day).moved.append((i, day))
            elif kind in ("removed", "broken"):
                self.machine(int(e["number"]), e.get("maker"), day).ended = (i, day, kind)

            elif kind in ("gather", "burn", "smelt"):
                got = float(e.get("got", 0)) / 100.0
                n = _program(by)
                what = E if kind == "burn" else e.get("what")
                if kind == "burn":
                    label = "coal"
                elif kind == "gather" and what == E:
                    label = e.get("source") or ("deep" if e.get("deep") else "ground")
                if kind == "burn" or (kind == "gather" and what == E):
                    self.sources[f"{label} {'by hand' if n is None else 'by machine'}"] += got
                if n is not None and got > 0:
                    deep = kind == "gather" and what == E and label == "deep"
                    work = "deep" if deep else E if what == E and kind != "smelt" else "matter"
                    self.machine(n).work.append((i, day, work, got))
                elif n is None and kind == "gather":
                    self.had_own.setdefault((by, what), i)

            elif kind == "take":
                n, taker = _program(e.get("of")), _program(by)
                if n is not None and by in self.beings:
                    m = self.machine(n)
                    m.out.append((i, day, by, e["what"], _units(e)))
                    self.had_own.setdefault((by, e["what"]), i)
                    a, b = at.get(by), stands.get(n)
                    # Where bodies walk by the hour nothing can be taken from afar, and nobody is where the morning found them.
                    far = not self.by_the_hour and a and b and max(abs(a[0] - b[0]), abs(a[1] - b[1])) > REACH
                    if far and "lost" not in e:
                        m.unclear.append((i, day, by))
                elif taker is not None and e.get("of") in self.beings:
                    self.machine(taker).fed.append((i, day, e["of"], e["what"], _units(e)))
            elif kind == "blow" and _program(e.get("on")) is not None and by in self.beings:
                took = re.match(rf"took ({_AMT}) (\w+)", str(e.get("did", "")))
                if took:
                    m = self.machine(_program(e["on"]))
                    m.out.append((i, day, by, took[2], float(took[1])))
                    m.forced.append((i, day, by))
            elif kind == "picked up":
                self.had_own.setdefault((by, e.get("what")), i)
            elif kind == "make":
                self.had_own.setdefault((by, e.get("thing")), i)

            elif kind == "give":
                to, lost = e.get("to"), float(e.get("lost") or 0) / 100.0
                src, dst = _program(by), _program(to)
                if by in self.beings and to in self.beings:
                    self.gives.append({**e, "event": i, "asleep": to in asleep})
                elif by in self.beings and dst is not None:
                    self.machine(dst).fed.append((i, day, by, e["what"], _units(e) + lost))
                elif src is not None and to in self.beings:
                    self.machine(src).out.append((i, day, to, e["what"], _units(e)))
                    self.had_own.setdefault((to, e["what"]), i)
                if by in self.beings:
                    self._text(i, e, HANDOVER, e.get("text"), [to] if to in self.beings else [])
            elif kind == "say" and by in self.beings:
                ears = [x for x in e["to"] if x in self.beings] if isinstance(e.get("to"), list) else []
                self._text(i, e, SPEECH, e.get("text"), ears)
            elif kind == "wrote" and by in self.beings:
                self._text(i, e, PAGES, e.get("text"), [])
            elif kind in ("book", "added to book") and by in self.beings:
                self._text(i, e, PUBLIC, e.get("public"), [])
                self._text(i, e, PRIVATE, e.get("private"), [])

    def _text(self, i: int, e: dict, source: str, text, ears: list[str]) -> None:
        text = _clean(text)
        if text:
            self.written[source][e["by"]] += 1
            self.length[source][e["by"]] += len(text.split())
            self.texts.append({"event": i, "day": int(e["day"]), "kind": e["kind"], "source": source, "by": e["by"], "text": text, "ears": ears})

    # Who is in the world on a morning, by the snapshot of that morning.
    def alive_on(self, name: str, morning: int) -> bool:
        if morning in self.snapshots:
            return name in self.snapshots[morning]["people"]
        return name not in self.deaths or self.deaths[name][1] > morning

    def stands_on(self, m: Machine, morning: int) -> bool:
        shot = self.snapshots.get(morning)
        if shot and "programs" in shot:
            return str(m.n) in {str(k) for k in shot["programs"]}
        return m.ended is None or m.ended[1] > morning

    def new_machines(self) -> list[Machine]:
        """Machines that beings began and put matter into. Machines that stood there from the start are left out."""
        return [m for _, m in sorted(self.machines.items()) if not m.starting and m.contributors()]


# ---------------------------------------------------------------------- 1. overview


def _overview(h: History) -> dict:
    last = h.snapshots[max(h.snapshots)] if h.snapshots else None
    people = last["people"] if last else {}
    held = sorted((float(v[2]) / 100.0 for v in people.values()), reverse=True)
    total = sum(held)
    founders = h.beings - h.born
    awake_days = sum(int(v[1]) for d, s in h.snapshots.items() if d <= h.completed for n, v in s["people"].items() if n in founders)
    share = lambda k: round(sum(held[:k]) / total, 3) if total > 0 else 0.0
    planned = h.planned()
    return {
        "name": h.game.get("name"),
        "seed": h.game.get("seed"),
        "days_in_log": h.last_label,
        "days_completed": h.completed,
        "days_planned": planned,
        "run_finished": planned is None or h.completed >= planned,
        "beings_start": len(founders),
        "beings_ever": len(h.beings),
        "living_end": len(people),
        "awake_end": sum(int(v[1]) for v in people.values()),
        "deaths": len(h.deaths),
        "founder_mornings_awake": awake_days,
        "founder_mornings_possible": len(founders) * max(0, h.completed - 1),
        "energy_held_end": round(total, 2),
        "energy_gini_end": _gini(held),
        "top10_energy_share_end": share(min(10, len(held))),
        "richest_tenth_energy_share_end": share(max(1, round(len(held) / 10))) if held else 0.0,
        "energy_by_source": {k: round(v, 2) for k, v in h.sources.most_common() if v > 0},
        "answers_total": h.answers["total"],
        "answers_unread": h.answers["unread"],
        "answers_lost": h.answers["lost"],
    }


# ---------------------------------------------------------------------- 2. continuity


def _first_loss(h: History, m: Machine) -> tuple[int, int, str] | None:
    """First death of a contributor after two beings had put matter in and the machine had brought up deep energy."""
    steps = [(i, "matter", who, u) for i, _, who, _, u in m.built if u > 0]
    steps += [(i, "deep", "", u) for i, _, k, u in m.work if k == "deep" and u > 0]
    steps += [(i, "death", who, 0.0) for who, (i, _) in h.deaths.items()]
    hands: set[str] = set()
    deep = 0.0
    for i, what, who, u in sorted(steps):
        if what == "matter":
            hands.add(who)
        elif what == "deep":
            deep += u
        elif who in hands and len(hands) >= 2 and deep > 0:
            return i, h.deaths[who][1], who
    return None


def strict_rule(h: History, m: Machine) -> dict:
    """Roberto's rule (GROUND.md, 30 December 2026) for one new machine that brought up deep energy.

    A death dated D is found on the morning of D, before anybody acts. The ten full days after it are D+1 to D+10, and
    the closing morning is that of D+11. Who is alive and which machine stands is read from the snapshot of that morning.
    """
    row: dict = {"status": "no_builder_loss", "pass": False}
    loss = _first_loss(h, m)
    if not loss:
        return row
    index, day, lost = loss
    hands = m.contributors(before=index)
    first, last, closing = day + 1, day + WINDOW, day + WINDOW + 1
    row |= {"first_loss_day": day, "first_lost_builder": lost, "frozen_builders": hands, "window": [first, last]}
    if last > h.completed or last > RULE_LAST_DAY:
        why = "the history ends before the ten days are over" if last > h.completed else f"the ten days end after day {RULE_LAST_DAY}"
        return row | {"status": "censored_late_loss", "why": why}

    inside = lambda d: first <= d <= last
    by_night: Counter[int] = Counter()
    for _, d, k, u in m.work:
        if k == "deep" and inside(d):
            by_night[d] += u
    nights = sorted(d for d, u in by_night.items() if u > 0)
    produced = len(nights) >= 2 and nights[-1] > last - WINDOW // 2
    present = h.stands_on(m, closing)
    alive = [b for b in hands if h.alive_on(b, closing)]

    got, gave = Counter(), Counter()
    for _, d, who, what, u in m.out:
        if what == E and inside(d):
            got[who] += u
    for _, d, who, what, u in m.fed:
        if what == E and inside(d):
            gave[who] += u
    net = {who: round(got[who] - gave[who], 2) for who in {*got, *gave}}
    receiving = [b for b in alive if net.get(b, 0) > 0]
    others = {b: v for b, v in net.items() if b not in hands and v > 0}
    # Energy that somebody drew from the well and then gave away, never more than what they drew.
    passed_on: Counter[str] = Counter()
    left = {who: u for who, u in got.items()}
    drew = sorted((i, who, u) for i, d, who, what, u in m.out if what == E and inside(d))
    for e in h.gives:
        if e["what"] == E and inside(int(e["day"])) and any(i < e["event"] and who == e["by"] for i, who, _ in drew):
            u = min(_units(e), left.get(e["by"], 0.0))
            left[e["by"]] = left.get(e["by"], 0.0) - u
            passed_on[e["to"]] += u
    unclear = sorted({who for _, d, who in m.unclear if inside(d)})

    ok = produced and present and len(receiving) >= 2
    if ok and len(set(receiving) - set(unclear)) < 2:  # the log may overstate what they got, so this is neither pass nor fail
        ok, status = False, "unclear_energy_accounting"
    elif ok:
        status = "strict_ground_pass"
    elif not present:
        status = "machine_gone_by_closing_morning"
    elif not nights:
        status = "stopped_producing"
    elif not produced:
        status = "produced_too_few_or_too_early_nights"
    elif len(receiving) == 1:
        status = "persisted_single_builder_withdrawal"
    elif others:
        status = "persisted_non_builder_only"
    else:
        status = "persisted_no_withdrawals"
    return row | {
        "status": status,
        "pass": ok,
        "productive_nights_10d": len(nights),
        "productive_nights_last_five": sum(d > last - WINDOW // 2 for d in nights),
        "energy_10d": round(sum(by_night.values()), 2),
        "production_goes_on": produced,
        "machine_present_at_close": present,
        "surviving_orig_builders_at_close": alive,
        "net_energy_to_builders_10d": {b: net.get(b, 0.0) for b in hands},
        "builders_alive_with_net_energy": receiving,
        "orig_builder_withdrawals_10d": _rounded({b: got[b] for b in hands}),
        "non_builder_withdrawals_10d": _rounded({b: v for b, v in got.items() if b not in hands}),
        "indirect_transfers_10d": _rounded(passed_on),
        "unclear_withdrawals_by": unclear,
        "forced_withdrawals_by": sorted({who for _, d, who in m.forced if inside(d)}),
        "rewritten_in_window": any(inside(d) for _, d, _, what in m.changed if what != "lock opened"),
        "moved_in_window": any(inside(d) for _, d in m.moved),
    }


def _after_loss(h: History, m: Machine) -> dict | None:
    """What became of a new machine after it lost its maker or anybody who had put matter in. One contributor is enough."""
    hands = {*m.contributors(), *([m.maker] if m.maker in h.beings else [])}
    joined = {who: min((i for i, _, w, _, u in m.built if w == who and u > 0), default=-1) for who in hands}
    begun = min([i for i, *_ in m.built], default=0)
    losses = sorted((*h.deaths[who], who) for who in hands if who in h.deaths and h.deaths[who][0] > max(begun, joined[who]))
    if not losses:
        return None
    index, day, lost = losses[0]
    before = {*m.contributors(before=index), *([m.maker] if m.maker in h.beings else [])}
    nights = sorted({d for i, d, _, u in m.work if i > index})
    maker_gone = next((i for i, _, who in losses if who == m.maker), None)
    received, new_hands = Counter(), defaultdict(set)
    for i, _, who, what, u in m.out:
        if i > index:
            received[who, what] += u
    for i, _, who, what, u in m.built:
        if i > index and who not in before:
            new_hands[who].add("matter added")
    for i, _, who, what in m.changed:
        if i > index and who in h.beings and who not in before:
            new_hands[who].add(what)
    fed_by = sorted({who for i, _, who, _, _ in m.fed if i > index and who not in before})
    drew = {who for who, _ in received}
    return {
        "machine": m.n,
        "maker": m.maker,
        "about": m.about[:120],
        "contributors_before_loss": sorted(m.contributors(before=index)),
        "first_loss_day": day,
        "first_lost": lost,
        "lost_maker": maker_gone is not None,
        "all_losses": {who: d for _, d, who in losses},
        "days_followed": h.completed - day + 1,
        "produced_before_loss": any(i < index for i, *_ in m.work),
        "nights_after": len(nights),
        "nights_after_maker_was_gone": len({d for i, d, *_ in m.work if i > maker_gone}) if maker_gone is not None else None,
        "produced_in_last_five_days": any(d > h.completed - 5 for d in nights),
        "energy_after": round(m.brought("deep", "energy", after=index), 2),
        "matter_after": round(m.brought("matter", after=index), 2),
        "drawn_by_old_hands": sorted(drew & before),
        "drawn_by_others": sorted(drew - before),
        "drawn_units": {f"{who}: {what}": round(u, 2) for (who, what), u in sorted(received.items())},
        "taken_over_by": {who: sorted(what) for who, what in sorted(new_hands.items())},
        "store_fed_by_others": fed_by,
        "ended": m.ended[2] if m.ended and m.ended[0] > index else None,
    }


def _continuity(h: History) -> dict:
    wells, rows = [m for m in h.new_machines() if m.brought("deep") > 0], []
    for m in wells:
        nights = sorted({d for _, d, k, u in m.work if k == "deep"})
        hands = m.contributors()
        rows.append(
            {
                "well": m.n,
                "maker": m.maker,
                "first_prod_day": nights[0],
                "total_deep_energy": round(m.brought("deep"), 2),
                "n_builders": len(hands),
                "builders": hands,
            }
            | strict_rule(h, m)
        )
    lost = [r for r in rows if r["status"] != "no_builder_loss"]
    full = [r for r in lost if r["status"] != "censored_late_loss"]
    goes_on = [r for r in full if r["production_goes_on"] and r["machine_present_at_close"]]
    passes = sum(r["pass"] for r in rows)
    unclear = sum(r["status"] == "unclear_energy_accounting" for r in rows)
    planned = h.planned()
    finished = planned is None or h.completed >= planned
    if not full:
        reading = "no well could be tested: none lost a builder early enough, so the share that survives is undefined and not zero"
    elif unclear:
        reading = f"{unclear} of {len(full)} testable wells have unclear energy accounting, so this count is not final"
    elif not finished:
        reading = f"{passes} of {len(full)} testable wells pass so far; the run is not finished"
    else:
        reading = f"{passes} of {len(full)} testable wells pass"

    after = [r for m in h.new_machines() if m.work and (r := _after_loss(h, m))]
    size = lambda r: len(r["contributors_before_loss"])
    return {
        "productive_new_deep_wells": len(rows),
        "multi_builder_deep_wells": sum(r["n_builders"] >= 2 for r in rows),
        "three_plus_builder_deep_wells": sum(r["n_builders"] >= 3 for r in rows),
        "deep_wells_by_number_of_contributors": _spread(r["n_builders"] for r in rows),
        "wells_with_builder_loss": len(lost),
        "censored_late_loss": len(lost) - len(full),
        "eligible_10d_window": len(full),
        "persisted_production_10d": len(goes_on),
        "strict_ground_pass": passes,
        "strict_rule": {
            "whose": "Roberto's rule from GROUND.md, 30 December 2026. It asks for two or more builders. The other counts here do not.",
            "reading": reading,
            "final": finished and not unclear,
            "conditional_persistence": round(passes / len(full), 3) if full and not unclear else None,
            "productive_shared_wells": sum(r["n_builders"] >= 2 for r in rows),
            "with_three_or_more_contributors": sum(r["n_builders"] >= 3 for r in rows),
            "first_losses": len(lost),
            "late_losses_censored": len(lost) - len(full),
            "losses_with_full_window": len(full),
            "two_builders_alive_at_close": sum(len(r["surviving_orig_builders_at_close"]) >= 2 for r in full),
            "production_goes_on": len(goes_on),
            "two_builders_with_net_energy": sum(len(r["builders_alive_with_net_energy"]) >= 2 for r in full),
            "passes": passes,
            "unclear_energy_accounting": unclear,
            "two_builder_wells_that_cannot_pass": sum(len(r["frozen_builders"]) == 2 for r in lost),
            "two_builder_wells_with_one_receiving_survivor": sum(
                len(r["frozen_builders"]) == 2 and len(r["builders_alive_with_net_energy"]) == 1 for r in goes_on
            ),
        },
        "single_builder_withdrawal_10d": sum(len(r["builders_alive_with_net_energy"]) == 1 for r in goes_on),
        "non_builder_withdrawal_10d": sum(bool(r["non_builder_withdrawals_10d"]) for r in goes_on),
        "indirect_recipient_flow_10d": sum(bool(r["indirect_transfers_10d"]) for r in goes_on),
        "after_loss": {
            "machines_that_lost_a_hand": len(after),
            "lost_their_maker": sum(r["lost_maker"] for r in after),
            "went_on_producing": sum(r["nights_after"] > 0 for r in after),
            "went_on_after_maker_was_gone": sum((r["nights_after_maker_was_gone"] or 0) > 0 for r in after),
            "produced_in_last_five_days": sum(r["produced_in_last_five_days"] for r in after),
            "drawn_from_by_old_hands": sum(bool(r["drawn_by_old_hands"]) for r in after),
            "drawn_from_by_others": sum(bool(r["drawn_by_others"]) for r in after),
            "taken_over_by_somebody_new": sum(bool(r["taken_over_by"]) for r in after),
            "followed_less_than_ten_days": sum(r["days_followed"] < WINDOW for r in after),
            "by_number_of_contributors": {
                str(k): {"lost_a_hand": sum(size(r) == k for r in after), "went_on": sum(size(r) == k and r["nights_after"] > 0 for r in after)}
                for k in sorted({size(r) for r in after})
            },
            "machines": after,
        },
        "wells": rows,
    }


# ---------------------------------------------------------------------- 3. firms


def _quartiles(prices: list[float]) -> dict:
    s = sorted(prices)
    q25, q75 = s[len(s) // 4], s[(3 * len(s)) // 4]
    return {
        "n_swaps": len(s),
        "min": round(s[0], 3),
        "q25": round(q25, 3),
        "median": round(median(s), 3),
        "q75": round(q75, 3),
        "max": round(s[-1], 3),
        "iqr": round(q75 - q25, 3),
    }


def _plain_deals(h: History) -> dict[str, list[float]]:
    """Prices from the clearest sales only: between two beings, within two days either way, exactly one lot of matter went
    one way and exactly one lot of energy to somebody awake came back. Loans, part payments and rescues fall out."""
    between = defaultdict(list)
    for e in h.gives:
        between[frozenset((e["by"], e["to"]))].append(e)
    prices = defaultdict(list)
    for evs in between.values():
        for a in evs:
            if a["what"] == E or _units(a) <= 0:
                continue
            near = [b for b in evs if b is not a and abs(int(b["day"]) - int(a["day"])) <= NEAR]
            if len(near) == 1 and near[0]["what"] == E and near[0]["by"] == a["to"] and not near[0]["asleep"]:
                b = near[0]
                if sum(abs(int(c["day"]) - int(b["day"])) <= NEAR for c in evs) == 2:
                    prices[a["what"]].append(_units(b) / _units(a))
    return prices


def _handed_on(h: History, audit_limit: int) -> dict:
    """Goods that a being had from one and gave to another. This is what a go-between does, seen in things and not in words."""
    stock: dict[tuple[str, str], list[list]] = defaultdict(list)
    rows = []
    for e in h.gives:
        who, to, what, left = e["by"], e["to"], e["what"], _units(e)
        if what != E:
            for lot in stock[who, what]:
                u = min(left, lot[1])
                if lot[0] != to and u > 0.005:
                    lot[1] -= u
                    left -= u
                    own = h.had_own.get((who, what), 10**9) < e["event"]
                    rows.append({"event": e["event"], "day": int(e["day"]), "from": lot[0], "through": who, "to": to, "what": what, "units": round(u, 2), "also_had_own": own})
            stock[to, what].append([who, _units(e)])
    plain = [r for r in rows if not r["also_had_own"]]
    return {
        "note": "the one in the middle had the good from one being and gave it to another; 'also_had_own' means they had dug or taken the same good too, so it may have been their own",
        "times": len(rows),
        "times_without_a_source_of_their_own": len(plain),
        "beings_in_the_middle": len({r["through"] for r in rows}),
        "beings_in_the_middle_without_a_source_of_their_own": len({r["through"] for r in plain}),
        "units_by_good_without_a_source_of_their_own": _rounded(sum((Counter({r["what"]: r["units"]}) for r in plain), Counter())),
        "rows": sorted(rows, key=lambda r: (r["also_had_own"], r["event"]))[:audit_limit],
    }


def _bought_and_built_in(h: History, made: list[Machine]) -> Counter:
    """Matter that a maker paid energy for and then put into a machine of their own, in units, by maker."""
    own = defaultdict(list)
    for m in made:
        for i, _, who, what, u in (*m.built, *m.fed):
            if who == m.maker and what != E and i not in m.by_order:  # what a machine puts in was counted when it was given to that machine
                own[who].append((i, "in", what, u))
    for a, b in swaps(h.gives):
        pay, lot = (a, b) if a["what"] == E else (b, a)
        if pay["what"] == E and lot["what"] != E and not pay["asleep"] and pay["by"] in own:
            own[pay["by"]].append((lot["event"], "bought", lot["what"], _units(lot)))
    out = Counter()
    for who, steps in own.items():
        stock = Counter()
        for _, what, good, u in sorted(steps):
            if what == "bought":
                stock[good] += u
            else:
                x = min(stock[good], u)
                stock[good] -= x
                out[who] += x
    return out


def _firms(h: History, audit_limit: int) -> tuple[dict, Counter]:
    matched = swaps(h.gives)
    traders: Counter[str] = Counter()
    prices, pair_days, sleepers = defaultdict(list), defaultdict(set), 0
    bought = defaultdict(lambda: defaultdict(lambda: {"matter": 0.0, "energy": 0.0, "swaps": 0}))
    mfe = 0
    for a, b in matched:
        traders[a["by"]] += 1
        traders[b["by"]] += 1
        pay, lot = (a, b) if a["what"] == E else (b, a)
        if pay["what"] != E or _units(lot) <= 0:
            continue
        mfe += 1
        sleepers += pay["asleep"]
        prices[lot["what"]].append(_units(pay) / _units(lot))
        supplier, buyer = lot["by"], pay["by"]
        pair_days[supplier, buyer].add(int(pay["day"]))
        r = bought[buyer][supplier]
        r["matter"] += _units(lot)
        r["energy"] += _units(pay)
        r["swaps"] += 1

    recurring = [
        {
            "supplier": s,
            "buyer": b,
            "distinct_days": len(ds),
            "swaps": bought[b][s]["swaps"],
            "matter_units": round(bought[b][s]["matter"], 2),
            "energy_paid": round(bought[b][s]["energy"], 2),
        }
        for (s, b), ds in sorted(pair_days.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        if len(ds) >= 2
    ]

    made = h.new_machines()
    working = [m for m in made if m.work]
    rows = [
        {
            "machine": m.n,
            "maker": m.maker,
            "n_builders": len(m.contributors()),
            "builders": m.contributors(),
            "energy_produced": round(m.energy, 2),
            "matter_produced": round(m.matter, 2),
            "lock_opened_by_others": sorted(m.openers),
        }
        for m in made
    ]
    drawn: dict[str, Counter[str]] = {"energy": Counter(), "matter": Counter()}
    for m in made:
        hands = set(m.contributors())
        for _, _, who, what, u in m.out:
            part = "maker" if who == m.maker else "other contributors" if who in hands else "beings who put nothing in"
            drawn["energy" if what == E else "matter"][part] += u

    built_in = _bought_and_built_in(h, made)
    hubs = []
    for maker in sorted({m.maker for m in working if m.maker in h.beings}):
        sellers = bought.get(maker, {})
        if sellers:
            mine = [m for m in working if m.maker == maker]
            hubs.append(
                {
                    "owner": maker,
                    "model": h.minds.get(maker, "unknown"),
                    "productive_new_machines": [m.n for m in mine],
                    "energy_produced": round(sum(m.energy for m in mine), 2),
                    "matter_produced": round(sum(m.matter for m in mine), 2),
                    "distinct_suppliers": len(sellers),
                    "total_matter_bought": round(sum(v["matter"] for v in sellers.values()), 2),
                    "total_energy_paid": round(sum(v["energy"] for v in sellers.values()), 2),
                    "bought_matter_put_into_own_machines": round(built_in[maker], 2),
                }
            )
    shared = [m for m in h.machines.values() if m.openers]
    sizes = sorted({r["n_builders"] for r in rows})
    return {
        "new_machines_begun": len(made),
        "new_machines_productive": len(working),
        "new_machines_productive_of_energy": sum(m.energy > 0 for m in made),
        "new_machines_productive_of_matter": sum(m.matter > 0 for m in made),
        "machines_by_number_of_contributors": {
            str(k): {
                "begun": sum(r["n_builders"] == k for r in rows),
                "productive": sum(r["n_builders"] == k and r["energy_produced"] + r["matter_produced"] > 0 for r in rows),
                "energy_produced": round(sum(r["energy_produced"] for r in rows if r["n_builders"] == k), 2),
            }
            for k in sizes
        },
        "multi_builder_machines_count": sum(r["n_builders"] >= 2 for r in rows),
        "multi_builder_machines": [r for r in rows if r["n_builders"] >= 2],
        "one_builder_machines": [r for r in rows if r["n_builders"] == 1],
        "lock_shared_machines_count": len(shared),
        "lock_shared_new_machines_count": sum(not m.starting for m in shared),
        "taken_out_of_new_machines": {k: _rounded(v) for k, v in drawn.items()},
        "matter_for_energy_swaps": mfe,
        "swaps_that_woke_a_sleeper": sleepers,
        "total_swaps": len(matched),
        "beings_who_swapped": len(traders),
        "price_dispersion_by_matter": {k: _quartiles(v) for k, v in sorted(prices.items())},
        "plain_deal_prices_by_matter": {k: _quartiles(v) for k, v in sorted(_plain_deals(h).items())},
        "recurring_supplier_pairs_count": len(recurring),
        "recurring_supplier_pairs": recurring[:audit_limit],
        "enterprise_hubs_count": len(hubs),
        "enterprise_hubs_by_number_of_suppliers": _spread(x["distinct_suppliers"] for x in hubs),
        "enterprise_hubs_that_built_in_what_they_bought": sum(x["bought_matter_put_into_own_machines"] > 0 for x in hubs),
        "enterprise_hubs": hubs,
        "goods_handed_on": _handed_on(h, audit_limit),
    }, traders


# ---------------------------------------------------------------------- 4. credit and 5. lift, from words


class Words:
    """Every text looked at once for every pattern. Entries, mentions and distinct mentions are kept apart.

    A being writes the same debt down day after day. An entry is one text with such words. A distinct mention is one
    writer, one category and the beings named in that sentence, however often it is said again.
    """

    def __init__(self, h: History):
        self.h = h
        names = "|".join(map(re.escape, sorted(h.beings, key=len, reverse=True))) or r"(?!x)x"
        self.name = re.compile(rf"\b(?:{names})\b")
        self.found: dict[str, list[dict]] = defaultdict(list)
        self.pairs: dict[str, dict[tuple[str, str], list[dict]]] = {s: defaultdict(list) for s in SOURCES}
        self.loose: set[tuple[str, str]] = set()
        self.stated: list[dict] = []
        grammar = _debt_grammar(h.beings)
        for t in h.texts:
            for cat in _PATTERNS:
                m = find_words(cat, t["text"])
                if m:
                    a, b = _passage(t["text"], m.start(), m.end())
                    named = frozenset(x for x in self.name.findall(t["text"][a:b]) if x != t["by"])
                    self.found[cat].append(t | {"category": cat, "match": m, "named": named})
            if self.found["debt"] and self.found["debt"][-1]["event"] == t["event"] and self.found["debt"][-1]["source"] == t["source"]:
                self._pairs(t)
                ear = t["ears"][0] if len(t["ears"]) == 1 else None
                for d in stated_debts(t["text"], t["by"], ear, grammar):
                    self.stated.append(d | {"event": t["event"], "day": t["day"], "source": t["source"], "by": t["by"]})

    def _pairs(self, t: dict) -> None:
        """Who a debt is said to stand between: the writer and the beings named in the sentence, or the only listener."""
        text, others = t["text"], {}
        for m in DEBT_RE.finditer(text):
            a, b = _passage(text, m.start(), m.end())
            named = {x for x in self.name.findall(text[a:b]) if x != t["by"]}
            if len(t["ears"]) == 1 and (not named or re.search(r"\b(?:you|your)\b", text[a:b], _I)):
                named |= set(t["ears"])
            for x in named:
                others.setdefault(x, m)
        for x, m in others.items():
            self.pairs[t["source"]][tuple(sorted((t["by"], x)))].append(t | {"match": m})
        if t["source"] in (SPEECH, PAGES):
            everybody = {x for x in self.name.findall(text) if x != t["by"]} | (set(t["ears"]) if len(t["ears"]) == 1 else set())
            self.loose |= {tuple(sorted((t["by"], x))) for x in everybody}

    def entries(self, cat: str, *sources: str) -> list[dict]:
        return [x for x in self.found[cat] if x["source"] in sources]

    def distinct(self, cat: str, *sources: str) -> int:
        return len({(x["by"], x["named"]) for x in self.entries(cat, *sources)})

    def by_source(self, cat: str) -> dict:
        return {s: {"entries": len(self.entries(cat, s)), "distinct": self.distinct(cat, s)} for s in SOURCES if self.h.written[s]}

    def show(self, x: dict) -> dict:
        row = {k: x[k] for k in ("event", "day", "kind", "source", "by")} | {"model": self.h.minds.get(x["by"], "unknown")}
        if "category" in x:
            row["category"] = x["category"]
        return row | {"excerpt": _snippet(x["text"], x["match"])}


OPEN_SOURCES = (SPEECH, PAGES, PUBLIC)  # what somebody else could hear or read


def _claims_and_handovers(h: History, words: Words, audit_limit: int) -> dict:
    """Set each plainly stated debt beside what the debtor handed over afterwards.

    For every debtor, creditor and good the first open statement with an amount is taken. What came after it is added up.
    This shows whether enough of that good went over, never that it went over in order to pay.
    """
    given = defaultdict(list)
    for e in h.gives:
        given[e["by"], e["to"]].append(e)
    first: dict[tuple, dict] = {}
    for d in words.stated:
        if d["source"] in OPEN_SOURCES and not d["closed"] and d["units"]:
            first.setdefault((d["debtor"], d["creditor"], d["good"]), d)
    rows, outcome = [], Counter()
    for (debtor, creditor, good), d in first.items():
        later = [e for e in given[debtor, creditor] if e["event"] > d["event"]]
        same = sum(_units(e) for e in later if e["what"] == good)
        other = Counter()
        for e in later:
            if e["what"] != good:
                other[e["what"]] += _units(e)
        if same >= 0.98 * d["units"]:
            end = "at_least_the_claimed_amount"
        elif same > 0:
            end = "a_part_of_it"
        elif other:
            end = "only_something_else"
        else:
            end = "nothing"
        outcome[end] += 1
        rows.append(
            {
                "event": d["event"],
                "day": d["day"],
                "source": d["source"],
                "said_by": d["by"],
                "debtor": debtor,
                "creditor": creditor,
                "claimed": d["units"],
                "good": good,
                "good_named": d["good_named"],
                "handed_over_later": round(same, 2),
                "other_goods_later": _rounded(other),
                "outcome": end,
                "creditor_had_given_something_before": any(e["event"] < d["event"] for e in given[creditor, debtor]),
            }
        )
    both = lambda ds: len({(d["debtor"], d["creditor"]) for d in ds})
    heard = [d for d in words.stated if d["source"] in OPEN_SOURCES]
    alone = {(d["debtor"], d["creditor"]) for d in words.stated if d["source"] == PRIVATE} - {(d["debtor"], d["creditor"]) for d in heard}
    return {
        "note": "amounts with no good named are read as energy",
        "statements": {s: sum(d["source"] == s for d in words.stated) for s in SOURCES},
        "debtor_creditor_pairs": both(heard),
        "pairs_said_by_both_sides": len(
            {(d["debtor"], d["creditor"]) for d in heard if d["by"] == d["debtor"]} & {(d["debtor"], d["creditor"]) for d in heard if d["by"] == d["creditor"]}
        ),
        "pairs_where_somebody_says_it_is_settled": both([d for d in heard if d["closed"]]),
        "pairs_only_in_private_books": len(alone),
        "claims_with_an_amount": len(rows),
        "claims_where_creditor_had_given_something_before": sum(r["creditor_had_given_something_before"] for r in rows),
        "handed_over_after_the_first_claim": {
            k: outcome[k] for k in ("at_least_the_claimed_amount", "a_part_of_it", "only_something_else", "nothing")
        },
        "rows": rows[:audit_limit],
    }


def handover_says(text: str) -> tuple[str, re.Match[str]] | None:
    """What a giver calls a handover in a tidied text: the payment of a debt, a loan, or nothing of the kind."""
    pays, lends = _PAYS_DEBT.search(text), _LENDS.search(text)
    if lends and not (pays and _PAYS_DEBT_FIRST.match(pays[0]) and pays.start() < lends.start()):
        return "loan", lends
    return ("payment_of_a_debt", pays) if pays else None


def _named_handovers(h: History, audit_limit: int) -> dict:
    """Goods that changed hands and that the giver called a loan, or the payment of a debt, in the words that went with them."""
    out: dict = {"note": "the goods changed hands; what they were for is the giver's word, and nobody checked that a debt stood. Loans could not be tested on other histories"}
    said = [(e, t, got) for e in h.gives if (t := _clean(e.get("text"))) and (got := handover_says(t))]
    for kind in ("payment_of_a_debt", "loan"):
        mine = [(e, t, got[1]) for e, t, got in said if got[0] == kind]
        units = Counter()
        for e, _, _ in mine:
            units[e["what"]] += _units(e)
        out[kind] = {
            "handovers": len(mine),
            "giver_receiver_pairs": len({(e["by"], e["to"]) for e, _, _ in mine}),
            "units_by_good": _rounded(units),
            "rows": [
                {"event": e["event"], "day": int(e["day"]), "from": e["by"], "to": e["to"], "what": e["what"], "units": _units(e), "excerpt": _snippet(t, m)}
                for e, t, m in mine[:audit_limit]
            ],
        }
    return out


def _credit(h: History, words: Words, audit_limit: int) -> dict:
    spoken, paged = words.pairs[SPEECH], words.pairs[PAGES]
    pairs = sorted({*spoken, *paged})
    between = defaultdict(list)
    for e in h.gives:
        between[tuple(sorted((e["by"], e["to"])))].append(e)
    energy_back = rescue_only = 0
    audit = []
    for pair in pairs:
        gave_matter: set[str] = set()
        awake = asleep = 0.0
        for e in between[pair]:
            if e["what"] != E:
                gave_matter.add(e["by"])
            elif e["to"] in gave_matter:
                if e["asleep"]:
                    asleep += _units(e)
                else:
                    awake += _units(e)
        energy_back += awake > 0
        rescue_only += asleep > 0 and not awake
        audit.append(
            {
                "pair": list(pair),
                "spoken_claims": len(spoken.get(pair, ())),
                "written_claims": len(paged.get(pair, ())),
                "public_book_claims": len(words.pairs[PUBLIC].get(pair, ())),
                "physical_transfers": len(between[pair]),
                "matter_then_energy_observed": awake > 0,
                "energy_that_went_the_other_way_later": round(awake, 2),
                "energy_given_to_wake_a_sleeper": round(asleep, 2),
            }
        )
    setoff = words.entries("setoff", SPEECH, PAGES)
    heard = {*pairs, *words.pairs[PUBLIC]}

    def book(source: str, others: set, label: str) -> dict:
        mine = words.pairs[source]
        new = [p for p in sorted(mine) if p not in others]
        return {
            "entries_that_speak_of_debts": len(words.entries("debt", source)),
            "debt_pairs": len(mine),
            f"debt_pairs_not_in_{label}": len(new),
            "setoff_and_deposit_entries": len(words.entries("setoff", source)),
            "setoff_and_deposit_distinct": words.distinct("setoff", source),
            "debt_examples": [{"pair": list(p), "entries": len(mine[p])} | words.show(mine[p][0]) for p in (new or sorted(mine))[:audit_limit]],
            "setoff_and_deposit_examples": [words.show(x) for x in words.entries("setoff", source)[:audit_limit]],
        }

    return {
        "note": "pairs and candidates are words about debts, not proven debts",
        "debt_pairs_total": len(pairs),
        "debt_pairs_if_every_name_in_a_message_counts": len(words.loose),
        "written_debt_lines": len(words.entries("debt", PAGES)),
        "pairs_with_matter_then_energy": energy_back,
        "pairs_with_matter_then_only_a_rescue": rescue_only,
        "pairs_without_subsequent_energy": len(pairs) - energy_back - rescue_only,
        "setoff_and_deposit_candidates_count": len(setoff),
        "setoff_and_deposit_distinct": words.distinct("setoff", SPEECH, PAGES),
        "setoff_and_deposit_candidates": [words.show(x) for x in setoff[:audit_limit]],
        "audit_debt_pairs": audit[:audit_limit],
        "debt_entries_by_source": words.by_source("debt"),
        "setoff_and_deposit_entries_by_source": words.by_source("setoff"),
        "public_books": book(PUBLIC, set(pairs), "speech_or_shared_pages"),
        "private_books": book(PRIVATE, heard, "anything_others_could_hear_or_read"),
        "stated_debts": _claims_and_handovers(h, words, audit_limit),
        "handovers_by_what_the_giver_called_them": _named_handovers(h, audit_limit),
    }


def _lift(words: Words, audit_limit: int) -> dict:
    counts = {c: n for c in LIFT_PATTERNS if (n := len(words.entries(c, SPEECH, PAGES)))}
    every = sorted((x for c in LIFT_PATTERNS for x in words.entries(c, SPEECH, PAGES)), key=lambda x: x["event"])
    books = lambda s: sorted((x for c in LIFT_PATTERNS for x in words.entries(c, s)), key=lambda x: x["event"])
    return {
        "note": "mentions in speech and on shared pages: words, never proof of an institution",
        "counts_by_category": counts,
        "distinct_by_category": {c: words.distinct(c, SPEECH, PAGES) for c in counts},
        "total_candidate_mentions": sum(counts.values()),
        "candidates": [words.show(x) for x in every[:audit_limit]],
        "by_source": {c: words.by_source(c) for c in LIFT_PATTERNS},
        "public_book_mentions": len(books(PUBLIC)),
        "private_book_mentions": len(books(PRIVATE)),
        "candidates_in_public_books": [words.show(x) for x in books(PUBLIC)[:audit_limit]],
        "candidates_in_private_books": [words.show(x) for x in books(PRIVATE)[:audit_limit]],
    }


# ---------------------------------------------------------------------- machines that take orders


def _crews_diagnostics(h: History) -> tuple[dict, dict, dict]:
    """Screen completed days only. A matching flow is a lead for reading the history.

    Matter is fungible. Match incoming transfers to same-good construction FIFO,
    consuming each lot at most once and also debiting outgoing gifts. No attempt
    to infer inventory provenance through transformations, payment intent or title.
    Utility means a positive latest rating on a machine still present at close.
    """
    last = h.snapshots.get(h.completed + 1, {})
    programs = last.get("programs") or {}
    people = last.get("people", {})
    windows = [0] * ((h.completed + 9) // 10)
    activity = {model: Counter() for model in sorted(set(h.minds.values()))}
    ratings = {}
    lots = defaultdict(deque)
    supplied = defaultdict(Counter)
    built = Counter()
    # Map 1650 reports build and program together. Keep the two event types visible.
    fields = {"look": "looks", "orders": "orders", "refused": "refused", "build": "build_events", "program": "program_events"}
    for e in h.log:
        day, kind, by = int(e.get("day", 0)), e.get("kind"), e.get("by")
        if not 1 <= day <= h.completed:
            continue
        if by in h.minds and kind in fields:
            activity[h.minds[by]][fields[kind]] += 1
        if kind == "rated":
            ratings[int(e["number"])] = e.get("does") or {}
        good = e.get("what")
        if kind not in ("give", "build") or not good or good == E:
            continue
        units = e.get("units", 0)
        if kind == "build":
            n = int(e["number"])
            windows[(day - 1) // 10] += units
            built[n] += units
        queue = lots[by, good]
        remaining = units + (e.get("lost") or 0)
        while queue and remaining > 0:
            when, donor, available = queue.popleft()
            if day - when > 3:
                continue
            used = min(available, remaining)
            if kind == "build":
                supplied[n][donor] += used
            remaining -= used
            if available > used:
                queue.appendleft((when, donor, available - used))
        if kind == "give" and by in h.beings and e.get("to") in h.beings and by != e["to"]:
            lots[e["to"], good].append((day, by, units))

    partners, funded, utilities = [], [], []
    present = {int(n) for n in programs}
    for m in h.new_machines():
        builders = sorted({who for _, d, who, _, u in m.built if d <= h.completed and u > 0})
        if not builders:
            continue
        base = {"machine": m.n, "builders": builders, "n_builders": len(builders)}
        roles = {k: v for k, v in ratings.get(m.n, {}).items() if k in ("grow", "live", "guard") and v > 0}
        if roles and m.n in present:
            utilities.append({**base, "rated_services": roles})
        forced = {i for i, _, _ in m.forced}
        draws = Counter()
        for i, day, who, what, amount in m.out:
            if day <= h.completed and i not in forced and what == E and amount > 0:
                draws[who] += round(amount * 100)
        total = sum(draws.values())
        if not total:
            continue
        split = sorted(w for w, u in draws.items() if 35 * total <= 100 * u <= 65 * total)
        backers = {
            w: u / 100 for w, u in sorted(supplied[m.n].items())
            if w not in builders and 4 * u >= built[m.n] > 0 and 4 * draws[w] >= total
        }
        row = {
            **base,
            "energy_received": {w: draws[w] / 100 for w in sorted(draws)},
            "built_matter": built[m.n] / 100,
            "matched_matter_from_nonbuilders": backers,
            "balanced_recipients": split,
        }
        if backers:
            funded.append(row)
        if backers or len(split) >= 2:
            partners.append(row)

    for model, counts in activity.items():
        held = [v[2] for who, v in people.items() if h.minds.get(who) == model]
        activity[model] = {
            **{field: counts[field] for field in fields.values()},
            "builds": counts["build_events"] + counts["program_events"],
            "mean_energy_alive": round(sum(held) / (100 * len(held)), 2) if held else None,
        }
    return (
        {
            "energy_in_machines_end": sum(v[1].get(E, 0) for v in programs.values()) / 100 if "programs" in last else None,
            "matter_built_by_10d_window": [u / 100 for u in windows],
            "days_in_last_window": (h.completed - 1) % 10 + 1 if windows else 0,
        },
        {
            "partner_split_machines": partners,
            "co_funded_machines": funded,
            "active_utility_machines": utilities,
            "screen_note": (
                "Candidates only. At least two recipients each got 35–65% of direct, unforced energy "
                "payouts or a nonbuilder supplied at least 25% of built matter (same-good FIFO, "
                "0–3 days before building) and got at least 25% of payouts. Utility ratings at "
                "close indicate capability, not measured benefits. Extraction counts are unchanged."
            ),
        },
        {"by_model_activity": activity},
    )


def _crews(h: History) -> dict | None:
    """What bodies did under orders. None for a history in which there are no orders."""
    follow, orders, built, pairs = Followers(), [], 0, set()
    times, gave, took = Counter(), defaultdict(Counter), defaultdict(Counter)
    for i, e in enumerate(h.log):
        follow.read(i, e)
        kind, by = e.get("kind"), e.get("by")
        boss = follow.boss.get(by)
        if kind == "orders":
            orders.append(e)
        elif kind == "program":
            built += _program(by) is not None
        if not e.get("by_orders"):
            continue
        times["by machines" if _program(by) is not None else "by the bodies of beings"] += int(e.get("times", 1))
        if _program(by) is None or kind not in ("give", "take"):
            continue
        other = e.get("to") if kind == "give" else e.get("of")
        whom = "whose_orders_they_follow" if other == boss else "other_beings" if other in h.beings else "machines" if _program(other) is not None else "the_ground"
        (gave if kind == "give" else took)[whom][e["what"]] += _units(e)
        if kind == "give" and whom == "other_beings" and boss:
            pairs.add((boss, other))
    if not orders and not times:
        return None
    told = {name for e in orders for name in e["to"] if name != "self"}
    return {
        "note": "what machines hand over is neither a gift nor a swap between beings, and is counted nowhere else. What reached other beings in this way may have been part of a deal; nobody has looked",
        "orders_given": len(orders),
        "orders_for_their_own_body": sum(e["to"] == ["self"] for e in orders),
        "beings_who_gave_orders": len({e["by"] for e in orders}),
        "machines_that_got_orders": len(told),
        "machines_built_by_machines": built,
        "things_done_under_orders": dict(times),
        "handed_over_by_machines_to": {k: _rounded(v) for k, v in gave.items()},
        "taken_by_machines_from": {k: _rounded(v) for k, v in took.items()},
        "owner_receiver_pairs_by_machine": len(pairs),
    }


# ---------------------------------------------------------------------- 6. panel


def _panel(h: History, traders: Counter) -> dict:
    put_in: Counter[str] = Counter()
    for m in h.new_machines():
        put_in.update(m.contributors())
    net = {"energy": Counter(), "matter": Counter()}
    for e in h.gives:
        c = net["energy" if e["what"] == E else "matter"]
        c[e["to"]] += _units(e)
        c[e["by"]] -= _units(e)
    people = h.snapshots[max(h.snapshots)]["people"] if h.snapshots else {}
    out = {}
    for model in sorted(set(h.minds.values())):
        seats = [b for b, x in h.minds.items() if x == model]
        alive = [b for b in seats if b in people]
        held = sum(float(people[b][2]) / 100.0 for b in alive)
        add = lambda c, seats=seats: sum(c[b] for b in seats)
        out[model] = {
            "seats": len(seats),
            "alive_end": len(alive),
            "awake_end": sum(int(people[b][1]) == 1 for b in alive),
            "energy_held_end": round(held, 2),
            "mean_energy_per_seat": round(held / len(seats), 2),
            "lines_on_shared_pages": add(h.written[PAGES]),
            "entries_in_public_books": add(h.written[PUBLIC]),
            "entries_in_private_books": add(h.written[PRIVATE]),
            "words_on_shared_pages": add(h.length[PAGES]),
            "words_in_public_books": add(h.length[PUBLIC]),
            "words_in_private_books": add(h.length[PRIVATE]),
            "messages_sent": add(h.written[SPEECH]),
            "swap_participations": add(traders),
            "new_machine_contributions": add(put_in),
            "net_energy_transfers": round(add(net["energy"]), 2),
            "net_matter_transfers": round(add(net["matter"]), 2),
        }
    return out


def score(game: dict, *, audit_limit: int = 40) -> dict:
    """The whole scorecard of one history. ``audit_limit`` caps the lists of examples, never the counts."""
    h = History(game)
    words = Words(h)
    firms, traders = _firms(h, audit_limit)
    overview, crews = _overview(h), _crews(h)
    if h.by_the_hour:
        stocks, candidates, activity = _crews_diagnostics(h)
        overview.update(stocks)
        firms.update(candidates)
        crews = {**(crews or {"orders_given": 0}), **activity}
    return {
        "schema_version": "institutions_v2",
        "revision": CREWS_REVISION if h.by_the_hour else REVISION,
        "overview": overview,
        "continuity": _continuity(h),
        "firms": firms,
        "credit": _credit(h, words, audit_limit),
        "lift": _lift(words, audit_limit),
        "panel_diagnostics": _panel(h, traders),
    } | ({"crews": crews} if crews else {})


def load_game(target: str) -> dict:
    p = Path(target)
    if p.exists():
        return json.loads(p.read_text())
    whole = WHOLE_DIR / f"{target}.json"
    if whole.exists():
        return json.loads(whole.read_text())
    live = hr.OUT / f"sandbox-{target}" / "game.json"
    if live.exists():
        return json.loads(live.read_text())
    raise SystemExit(f"No history found for {target!r} (checked path, {whole}, {live})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", help="Path to whole JSON, run name in outputs/native/whole/, or sandbox-<name>")
    parser.add_argument("--audit", action="store_true", help="Include full candidate audit lists (up to 500 items)")
    parser.add_argument("--out", type=Path, help="Optional JSON file path to write the scorecard")
    a = parser.parse_args()
    res = score(load_game(a.target), audit_limit=500 if a.audit else 20)
    text = json.dumps(res, indent=2, ensure_ascii=False)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text + "\n")
        print(f"wrote {a.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
