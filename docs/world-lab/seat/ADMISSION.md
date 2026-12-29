# Which controllers got to play?

29 December 2026 · Retrospective audit of seven closed screening protocols

**No economic history started in these seven studies.** The controllers answered 15 of 34 planned checks. Eight answers passed, seven ended a screen, and 19 checks went unasked. An unanswered economic question supplies no evidence about willingness to exchange, organize or create demand.

| Study | Planned | Calls through first failure | Passed | Unasked | First failure |
|---|---:|---:|---:|---:|---|
| [LEDGER](LEDGER.md) | 6 | 1 | 0 | 5 | Returned net gain when asked for gross harvest |
| [ACCESS](ACCESS.md) | 4 | 1 | 0 | 3 | Omitted the transfer asset |
| [SIGNAL](SIGNAL.md) | 4 | 3 | 2 | 1 | Addressed a message to a coordinate |
| [CROWD](CROWD.md) | 4 | 3 | 2 | 1 | Gathered at zero stock despite a conditional wait instruction |
| [SPRING](SPRING.md) | 4 | 4 | 3 | 0 | Forecast 17.90 against a closing balance of 17.80 |
| [BASIN](BASIN.md) | 6 | 1 | 0 | 5 | Moved to the empty site and gathered |
| [DELTA](DELTA.md) | 6 | 2 | 1 | 4 | Tried to gather on a tile without a site |
| **Total** | **34** | **15** | **8** | **19** | |

## What stopping changes

At positions one through four, respectively, 4 of 7, 3 of 4, 1 of 3 and 0 of 1 screens advanced. None reached position five. Each first failure is observed. Only subsequent answers are missing by design. A stronger early performance exposes a controller to more possible failures, so comparing counts of correct answers confounds the tasks with how far each screen got.

The pooled 8/15 describes the replies seen. Controllers, prompts, physical states and scoring rules changed. Separate contexts still share a model and task design. Neither the 15 replies nor the seven protocols are independent draws from a common population of economies. Even the full checklist score can only be bounded between 8/34 and 27/34 if we imagine filling in the missing answers while preserving all observed ones.

For scale, if every check independently passed with probability 0.90, an all-correct rule would admit 65.6% over four checks and 53.1% over six. That illustration assumes equal difficulty and independence. This audit estimates neither. Searching across screens until one admits play would also select for compatibility with the chosen interface.

## Implication for a fresh controller

Keep every closure intact. Before any new observation, specify the minimum physical effects required for the proposed history, which errors disqualify a controller, and which actions count as ordinary play. Use fresh disposable situations with the same spatial view, feedback timing and action limits as play. A final effect after feedback and a correct first action answer different questions. Record both and charge all attempts. Test a blind policy under the same limits so that trying every site cannot masquerade as reading feedback. Report admission separately from decisions conditional on admission.
