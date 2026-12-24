# Firms run by AI agents: what we found, 23 and 24 December 2026

**Two studies here were fixed in advance: the hosted pilot and the staff test. Everything else is exploratory.** Those games suggest what to test and show nothing firmly. All of it ran on hosted models through OpenRouter, with no GPU.

| Step | What ran | Main result | Details |
|---|---|---|---|
| Hosted pilot | One AI buyer inside a scripted market; 5 models finished, 20 histories each | No model clearly beat the old ordering script; INTELLECT-4 did worse in 20 of 20 | [plan and results](firm_hosted.md) |
| First economy | 1 game, six firms, six models | Lively talk and bargaining; two firms ruined partly by unclear payment rules | [notes](firm_society.md) |
| Scale | 10 games, 6 or 18 firms, one agent or a staff | Shops gained most in all ten; a staff sent five to six times the messages for about the same profit | [results](firm_scale.md) |
| Paid thinking | 18 games | Once firms could open new lines, shops lost most of their edge and suppliers closed most; paying cut thinking by about half | [results](firm_thinking.md) |
| Bidding for thinking | 15 games | Thinking got a real price in 3 of the 6 one-agent games with limited supply; nobody resold any | [results](firm_bidding.md) |
| Staff test | 18 mirrored pairs, a staff of four against one agent on the same model and thinking | The staff ended 80 credits behind (interval 39 to 121, p = 0.001); an independent repeat must agree before we call it a finding | [plan and results](firm_teams.md) |

## What we take from it

- **Knowing the rules is not managing well.** INTELLECT-4 answered all 80 questions correctly and was the worst buyer.
- **The market's design decides more than the model does.** Shops won because they owned the customers. When that changed, so did the winners.
- **More agents in a firm have not paid.** Staffed firms did about the same or worse in the exploratory games, where thinking was unequal. In the staff test, with nearly equal thinking, they did clearly worse. They spent it talking to each other and settled a third fewer deals.
- **More thinking did not reliably earn more.** Within a game, the link between tokens used and gain ran from clearly negative to strongly positive.
- **Almost no self-dealing.** Kickbacks, dividends and shares were available and hardly used, so none of this tests loyalty.

## What not to conclude

- That any model is a better manager than another. In the economies, seats, hosts and luck differ too much.
- That thinking has a natural price. The auction's rules were changed twice after results were seen, and one rule still keeps firms silent too long.
- That teams of agents never help. The staff test tried one split into four fixed jobs, with three small models.
- That shops collude. They stay near 10.00 without talking, because prices start there.

## Next: does the staff result hold up?

Roberto runs [an independent repeat](firm_teams.md) on 42 new pairs. We call the result a finding only if both runs agree.

## Run these yourself

You need Python 3.10 or later and an OpenRouter account with credit. **On OpenRouter, turn auto top-up off and give the key its own spending limit** before you use it.

```bash
git clone https://github.com/mpoliks/agentworld && cd agentworld
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q engine/tests/test_firms_bidding.py engine/tests/test_firms_hosted.py   # free, no key needed

export OPENROUTER_API_KEY=...          # or save it in ~/.config/agentworld-openrouter-key; never in the repo
.venv/bin/python -m scripts.swarm.firms.bidding_run --run scarce-0 --spend-approved                  # one game
.venv/bin/python -m scripts.swarm.firms.bidding_run --report                                         # once all 15 have run
```

- **Cost:** a game of six agents over 25 days cost $0.05 to $0.33. The 15 bidding games took about half an hour side by side.
- **Spending stop:** each runner refuses any call that could take its folder past the limit written in its code (`CAP`). The count is kept in the folder's `ledger.jsonl`, so do not delete it.
- **Stopped runs resume.** Run the same command again; replies already paid for are read from disk.
- **Plan first.** A runner will not start while the plan or the code has uncommitted changes.
- **Hosts are pinned.** The same model can behave very differently at another host, so each stays with one provider and never switches silently.
- Replies are not reproducible: the same game run again gives different play.

Scores are in `outputs/firms/`. The staff test's [full transcripts](../../outputs/firms/teams/transcripts/README.md) are there too; those of the other games are not.
