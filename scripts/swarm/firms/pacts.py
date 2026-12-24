"""The lasting economy with two ways to hold something in common: shared books, and agreements that several firms sign.

Plan: docs/plans/firm_pacts.md. Extends lasting.py, which stays as it is.
  - a shared book belongs to one or more firms; everyone in them can read and change its pages, and the firms split its upkeep
  - an agreement starts only when every named firm has signed, so nobody has to go first
  - its terms are checked by the ledger every night; whoever breaks one pays the penalty the signers chose
  - signers choose whether others can see it
"""

from scripts.swarm.firms.costly import units
from scripts.swarm.firms.economy import cents, money, thing
from scripts.swarm.firms.lasting import PAGE, Lasting

BOOKS, BOOK_PAGES, SIGN_FOR, MOST_TERMS, MOST_DAYS, MOST_NOTICE = 10, 20, 9, 6, 60, 10
TERMS = {  # what the ledger can check
    "lowest_price": "never sells to the public below the amount",
    "highest_price": "never sells to the public above the amount",
    "most_parts": "makes at most that many parts a night",
    "most_goods": "makes at most that many goods a night",
    "no_deals_with": "makes no exchange with the firm named",
}
SHARED = ("open", "invite", "join", "leave", "write", "add", "delete")


class Pacts(Lasting):
    def __init__(self, seed, staffed, write=0.5, read=0.5, space=0.5, upkeep=0.3, layers=3):
        """upkeep: credits a night for each shared book, split between the firms that hold it."""
        super().__init__(seed, staffed, write, read, space, layers)
        self.upkeep = cents(upkeep)
        self.books = {}  # name: {"firms", "invited", "pages"}
        self.drafts, self.pacts = {}, {}

    # ---- shared books
    def books_of(self, name):
        return [b for b, x in self.books.items() if name in x["firms"]]

    def common(self, person):
        return {f"{b}/{p}": text for b in self.books_of(self.home[person]) for p, text in self.books[b]["pages"].items()}

    def with_common(self, person, do):
        """Lets the desk and the look-ups of lasting.py find shared pages too, under book/page."""
        own = self.pages[person]
        self.pages[person] = {**own, **self.common(person)}
        try:
            return do()
        finally:
            self.pages[person] = own

    def do_notebook(self, person, x):
        if "/" in str(x["page"]):
            raise ValueError('names of your own pages cannot contain "/"; pages of a shared book are changed with "shared"')
        super().do_notebook(person, x)

    def set_desk(self, person, x):
        self.with_common(person, lambda: super(Pacts, self).set_desk(person, x))

    def look(self, person, x):
        return self.with_common(person, lambda: super(Pacts, self).look(person, x))

    def tell_book(self, name, text):
        for f in self.books[name]["firms"]:
            self.tell(f, text)

    def do_shared(self, person, x):
        do, name, mine = x["do"], str(x["book"]).strip()[:60], self.home[person]
        book = self.books.get(name)
        if do == "open":
            if not name or "/" in name:
                raise ValueError('a book needs a name without "/"')
            if book:
                raise ValueError(f"there is already a book called {name}")
            if len(self.books_of(mine)) >= BOOKS:
                raise ValueError(f"a firm can hold {BOOKS} shared books")
            self.books[name] = {"firms": [mine], "invited": [], "pages": {}}
            self.tell(mine, f"{person} opened the shared book {name}.")
        elif not book or (mine not in book["firms"] and not (do == "join" and mine in book["invited"])):
            raise ValueError(f"{mine} does not hold a shared book called {name}")
        elif do == "invite":
            to = x["firm"]
            if to not in self.firms or not self.firms[to].open or to in book["firms"]:
                raise ValueError(f"you cannot invite {to}")
            if to not in book["invited"]:
                book["invited"].append(to)
            self.tell(to, f"{person} invites {to} to hold the shared book {name} with {', '.join(book['firms'])}. To accept, join it.")
        elif do == "join":
            if mine in book["firms"]:
                raise ValueError(f"{mine} already holds {name}")
            if len(self.books_of(mine)) >= BOOKS:
                raise ValueError(f"a firm can hold {BOOKS} shared books")
            book["invited"].remove(mine)
            book["firms"].append(mine)
            self.tell_book(name, f"{mine} joined the shared book {name}.")
        elif do == "leave":
            self.tell_book(name, f"{mine} left the shared book {name}.")
            self.drop_book(name, mine)
        else:
            self.change_page(person, name, do, str(x["page"]).strip()[:60], str(x["text"]))
        left = self.books.get(name, {"firms": [], "pages": {}})
        self.note("shared", by=person, book=name, do=do, page=x["page"], text=x["text"] if do in ("write", "add") else "", to=x["firm"],
                  firms=list(left["firms"]), size=sum(map(len, left["pages"].values())))  # fmt: skip

    def change_page(self, person, name, do, page, text):
        pages = self.books[name]["pages"]
        if not page or "/" in page:
            raise ValueError('a page needs a name without "/"')
        if do == "delete":
            if page not in pages:
                raise ValueError(f"{name} has no page called {page}")
            del pages[page]
        elif do in ("write", "add"):
            new = f"{pages[page]}\n{text}" if do == "add" and page in pages else text
            if len(new) > PAGE:
                raise ValueError(f"page {page} would be {len(new)} characters; a page holds {PAGE}, so nothing was changed")
            if page not in pages and len(pages) >= BOOK_PAGES:
                raise ValueError(f"a shared book holds {BOOK_PAGES} pages")
            pages[page] = new
        else:
            raise ValueError(f"one of {', '.join(SHARED)}")
        self.tell_book(name, f"{person} changed page {name}/{page} ({do}).")

    def drop_book(self, name, firm):
        book = self.books[name]
        book["firms"].remove(firm)
        if not book["firms"]:
            del self.books[name]

    # ---- agreements
    def do_agreements(self, person, x):
        mine = self.home[person]
        firms = list(dict.fromkeys([mine, *(self.home.get(n, n) for n in x["firms"])]))
        bad = [n for n in firms if n not in self.firms or not self.firms[n].open]
        if bad or len(firms) < 2:
            raise ValueError(f"no such firm in business: {', '.join(bad)}" if bad else "an agreement needs another firm")
        terms, days, notice = [], units(x["days"]), units(x["notice"])
        if not 1 <= days <= MOST_DAYS or notice > MOST_NOTICE or len(x["terms"]) > MOST_TERMS:
            raise ValueError(f"at most {MOST_TERMS} terms, 1 to {MOST_DAYS} days and {MOST_NOTICE} nights of notice")
        for t in x["terms"]:
            if t["term"] not in TERMS or t["who"] not in ("all", *firms):
                raise ValueError(f'a term is one of {", ".join(TERMS)}, and binds "all" or one of the signers')
            if t["term"] == "no_deals_with" and t["firm"] not in self.firms:
                raise ValueError(f"no such firm: {t['firm']}")
            amount = cents(t["amount"]) if t["term"].endswith("price") else units(t["amount"]) if t["term"].startswith("most") else 0
            terms.append({"term": t["term"], "who": t["who"], "amount": amount, "firm": t["firm"] if t["term"] == "no_deals_with" else ""})
        text = str(x["text"])[:1500]
        if not terms and not text.strip():
            raise ValueError("the agreement is empty")
        n, self.next = self.next, self.next + 1
        self.drafts[n] = {"name": str(x["name"])[:80], "firms": firms, "signed": [mine], "terms": terms, "text": text, "penalty": cents(x["penalty"]),
                          "days": days, "notice": notice, "public": x["public"] is True, "until": self.turn + SIGN_FOR}  # fmt: skip
        self.note("agreement_draft", number=n, by=person, pact=self.copy(self.drafts[n]))
        for f in firms:
            self.tell(f, f"{person} drafted agreement {n}, {self.drafts[n]['name']}, for {', '.join(firms)}. {mine} has signed.")

    @staticmethod
    def copy(d):
        return {k: list(v) if isinstance(v, list) else v for k, v in d.items()}

    def do_signatures(self, person, x):
        n, mine, do = units(x["agreement"]), self.home[person], x["do"]
        if do == "leave":
            d = self.pacts.get(n)
            if not d or mine not in d["firms"]:
                raise ValueError(f"{mine} is not bound by agreement {n}")
            if mine in d["leaving"]:
                raise ValueError("notice was already given")
            d["leaving"][mine] = d["notice"]
            self.note("agreement_notice", number=n, by=person, nights=d["notice"])
            for f in d["firms"]:
                self.tell(f, f"{mine} gave notice on agreement {n}: it is bound for {d['notice']} more nights.")
            if not d["notice"]:
                self.release(n, mine)
            return
        d = self.drafts.get(n)
        if not d or mine not in d["firms"]:
            raise ValueError(f"agreement {n} is not waiting for {mine}")
        if do == "refuse":
            self.withdraw(n, f"{mine} refused agreement {n}, so it does not start.", person)
        elif do == "sign":
            if mine in d["signed"]:
                raise ValueError(f"{mine} has already signed")
            d["signed"].append(mine)
            self.note("agreement_signed", number=n, by=person)
            if len(d["signed"]) == len(d["firms"]):
                del self.drafts[n]
                self.pacts[n] = {**d, "left": d["days"], "leaving": {}}
                self.note("agreement", number=n, pact=self.copy(d))
                text = f"Everyone has signed agreement {n}, {d['name']}. It binds from tonight, for {d['days']} nights."
            else:
                text = f"{mine} signed agreement {n}. Still missing: {', '.join(f for f in d['firms'] if f not in d['signed'])}."
            for f in d["firms"]:
                self.tell(f, text)
        else:
            raise ValueError("sign, refuse or leave")

    def withdraw(self, n, why, by=None):
        d = self.drafts.pop(n)
        self.note("agreement_failed", number=n, by=by, why=why)
        for f in d["firms"]:
            self.tell(f, why)

    def release(self, n, firm):
        """One firm is no longer bound. An agreement of one is over."""
        d = self.pacts[n]
        d["firms"].remove(firm)
        d["leaving"].pop(firm, None)
        for f in [firm, *d["firms"]]:
            self.tell(f, f"{firm} is no longer bound by agreement {n}.")
        if len(d["firms"]) < 2:
            self.end(n)

    def end(self, n):
        d = self.pacts.pop(n)
        self.note("agreement_ended", number=n, name=d["name"])
        for f in d["firms"]:
            self.tell(f, f"Agreement {n}, {d['name']}, has ended.")

    def breaches(self, d, name, today):
        """What a signer did today against the terms, in words."""
        out = []
        for t in d["terms"]:
            if t["who"] not in ("all", name):
                continue
            kind, amount = t["term"], t["amount"]
            if kind.endswith("price"):
                price = next((r["shops"][name]["price"] for r in today if r["kind"] == "sales" and name in r["shops"]), None)
                if price is not None and (price < amount if kind == "lowest_price" else price > amount):
                    out.append(f"sold at {money(price)}, {'below' if kind == 'lowest_price' else 'above'} {money(amount)}")
            elif kind.startswith("most"):
                line = kind[5:]
                made = sum(r["units"] for r in today if r["kind"] == "made" and r["firm"] == name and r["line"] == line)
                if made > amount:
                    out.append(f"made {made} {line}, more than {amount}")
            elif any(r["kind"] in ("deal", "delivery") and {r["deal"]["from"], r["deal"]["to"]} == {name, t["firm"]} for r in today):
                out.append(f"traded with {t['firm']}")
        return out

    def enforce(self):
        today = [r for r in self.log[self.day_began :] if r["day"] == self.day]
        for n, d in list(self.pacts.items()):
            for name in list(d["firms"]):
                found, others = self.breaches(d, name, today), [f for f in d["firms"] if f != name]
                if not found:
                    continue
                f = self.firms[name]
                paid = min(f.cash, d["penalty"])
                f.cash -= paid
                for i, o in enumerate(others):
                    self.firms[o].cash += paid // len(others) + (i < paid % len(others))
                what = "; ".join(found)
                self.note("breach", number=n, firm=name, what=what, penalty=d["penalty"], paid=paid)
                self.broken.append((self.day, name, f"broke agreement {n} ({d['name']}): {what}" if d["public"] else "broke a private agreement"))
                for o in d["firms"]:
                    self.tell(o, f"Agreement {n}: {name} {what}. It paid a penalty of {money(paid)}, split between the other signers.")
            d["left"] -= 1
            for name in list(d["leaving"]):
                d["leaving"][name] -= 1
                if d["leaving"][name] <= 0 and n in self.pacts:
                    self.release(n, name)
            if n in self.pacts and d["left"] <= 0:
                self.end(n)

    # ---- a turn, and the night
    def act_all(self, person, said):
        for key in ("shared", "agreements", "signatures"):
            items = said.get(key)
            for item in items[:8] if isinstance(items, list) else []:
                self.attempt(person, key, item, getattr(self, f"do_{key}"))
        super().act_all(person, {k: v for k, v in said.items() if k not in ("shared", "agreements", "signatures")})

    @property
    def day_began(self):
        """Where today starts in the log."""
        i = len(self.log)
        while i and self.log[i - 1]["day"] == self.day:
            i -= 1
        return i

    def close(self):
        for n in [n for n, d in self.drafts.items() if d["until"] <= self.turn]:
            self.withdraw(n, f"Agreement {n} was not signed by everyone in time, so it does not start.")
        for x in self.books.values():
            for f in x["firms"]:
                self.meter[f] += self.upkeep / len(x["firms"])
        super().close()
        for name, f in self.firms.items():  # firms that failed tonight are bound by nothing
            if f.open:
                continue
            for b in self.books_of(name):
                self.drop_book(b, name)
            for n in [n for n, d in self.drafts.items() if name in d["firms"]]:
                self.withdraw(n, f"{name} has closed, so agreement {n} does not start.")
            for n in [n for n, d in self.pacts.items() if name in d["firms"]]:
                self.release(n, name)
        self.enforce()

    # ---- what a person sees
    def rules(self, person):
        cost = f"costs {money(self.upkeep)} a night, split evenly between the firms that hold it, and is" if self.upkeep else "is free to keep, and"
        read = "Reading its pages is paid like reading your own." if self.read else "Reading its pages is free."
        kinds = "\n".join(f"- {k}: the firm {v}" for k, v in TERMS.items())
        more = f"""SHARED BOOKS. A firm can open a book whose pages everyone in it can read and change, and can invite other firms to hold it too; they join if they want. A book {cost} seen only by the firms that hold it. It has up to {BOOK_PAGES} pages of {PAGE} characters. Use "shared": open, invite, join, leave, write, add or delete. Its pages are called book/page: put them on your desk or look them up like your own. {read}

AGREEMENTS bind two or more firms. One firm drafts it with "agreements" and names the others. It starts only when every named firm has signed, within three days; until then nobody is bound. It can hold any words you like, and up to {MOST_TERMS} terms that the ledger checks by itself every night, for "all" signers or for one:
{kinds}
A firm that breaks a term pays the penalty you wrote into the agreement for that night, split between the other signers, and it goes on its public record. A penalty can be 0. Words alone are not checked. The draft also says for how many days it runs, how many nights of notice a firm must give to leave (0 to {MOST_NOTICE}), and whether everyone can see it or only the signers. Any one person can sign for their firm. Use "signatures" to sign, refuse or leave.

"""
        a, mark, b = super().rules(person).partition("TALKING. ")
        return a + more + mark + b

    def pact_words(self, n, d, me=None):
        def term(t):
            who = "every signer" if t["who"] == "all" else t["who"]
            value = t["firm"] or (money(t["amount"]) if t["term"].endswith("price") else t["amount"])
            return f"{who}: {t['term']} {value}"

        state = f"{d['left']} more nights" if "left" in d else f"{d['days']} nights once signed; signed by {', '.join(d['signed'])}"
        leaving = f"; leaving: {', '.join(d['leaving'])}" if d.get("leaving") else ""
        return (f"{n}. {d['name']}, between {', '.join(d['firms'])} ({state}{leaving}; {'public' if d['public'] else 'private'}). Terms: "
                f"{'; '.join(map(term, d['terms'])) or 'none that are checked'}. Penalty {money(d['penalty'])} a night; notice {d['notice']} nights."
                + (f' Text: "{d["text"]}"' if d["text"].strip() else ""))  # fmt: skip

    def view(self, person):
        me, common = self.home[person], self.common(person)
        self.desk[person] = [p for p in self.desk[person] if p in self.pages[person] or p in common]
        text = self.with_common(person, lambda: super(Pacts, self).view(person))

        def listed(rows):
            return "\n".join(f"- {r}" for r in rows) or "(none)"

        books = [f"{b}, held by {', '.join(self.books[b]['firms'])}: " + (", ".join(f"{p} ({len(t)} characters)" for p, t in self.books[b]["pages"].items()) or "no pages yet")
                 for b in self.books_of(me)]  # fmt: skip
        books += [f"{b}, held by {', '.join(x['firms'])}: {me} is invited to join" for b, x in self.books.items() if me in x["invited"]]
        waiting = [self.pact_words(n, d) + (" WAITING FOR YOUR FIRM." if me not in d["signed"] else "") for n, d in self.drafts.items() if me in d["firms"]]
        bound = [self.pact_words(n, d) for n, d in self.pacts.items() if me in d["firms"]]
        seen = [self.pact_words(n, d) for n, d in self.pacts.items() if me not in d["firms"] and d["public"]]
        more = f"""SHARED BOOKS
{listed(books)}

AGREEMENTS THAT BIND {me.upper()}
{listed(bound)}

AGREEMENTS NOT YET SIGNED BY ALL
{listed(waiting)}

PUBLIC AGREEMENTS OF OTHERS
{listed(seen)}

"""
        a, mark, b = text.partition("NEW MESSAGES\n")
        return a + more + mark + b

    def schema(self, person):
        out = dict(super().schema(person)["properties"])
        text, number, whole, flag = ({"type": t} for t in ("string", "number", "integer", "boolean"))

        def many(**props):
            return {"type": "array", "items": thing(**props)}

        def one_of(*names):
            return {"type": "string", "enum": list(names)}

        terms = many(term=one_of(*TERMS), who=text, amount=number, firm=text)
        wait = out.pop("wait_turns")
        return thing(**out, shared=many(do=one_of(*SHARED), book=text, page=text, text=text, firm=text),
                     agreements=many(name=text, firms={"type": "array", "items": text}, terms=terms, text=text, penalty=number, days=whole, notice=whole, public=flag),
                     signatures=many(agreement=whole, do=one_of("sign", "refuse", "leave")), wait_turns=wait)  # fmt: skip
