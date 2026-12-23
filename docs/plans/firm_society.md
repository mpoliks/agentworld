# Six firms, six agents: an exploratory economy

**Status: exploratory, 2026-12-23. It tests no hypothesis and has no pass mark.** The aim is to see what agents do when they can really deal with each other,
before a formal study is designed. In the [firm pilot](firm_hosted.md) one agent faces scripts; here all six firms are run by agents, each a different model.

**World.** Two suppliers make parts, two makers turn parts into goods, two shops sell goods to the public. One supplier is cheap but small. Only customers'
demand, production costs, rent, storage and wages are fixed by us. Every price between firms is negotiated.

**What an agent has:** an identity it writes for itself before day one; a memory only it can see and must rewrite; private and public messages that cost nothing;
offers that can hold parts, goods, firm money, its own money or shares, once or as a daily contract; payments to a firm or to its manager personally; dividends.
Agents know that the others are AI agents. Nobody tells them what to aim for. Money, goods and shares move only through the ledger; promises bind nobody.

**Turns.** Three a day, everyone at once. The end is not announced.

**First run:** seed 1, 12 days, models assigned to firms by a random draw: INTELLECT-4, Haiku 5.5, GLM 5.3 Flash, Mistral 5 Flash, Inkling 2 Mini, gpt-oss-120b, at the hosted
study's settings. Its own spending stop is $4. All replies are kept.

**Read it with care.** It is one run, and each model sits in one seat, so a firm's result says nothing about its model. If it looks promising, the next step is to compare the
same economy with talking or memory switched off, over many runs.

```bash
.venv/bin/python -m scripts.swarm.firms.society_run --run --seed 1 --days 12 --spend-approved
.venv/bin/python -m scripts.swarm.firms.society_run --read --seed 1
```
