# Work converges before meals do

**Scripted simulations — no LLM decisions.** [Frozen comparison and exploratory follow-up](h6_switch80.md) on 46d083c. Same 16 scripted seeds as the [earlier study](https://github.com/mpoliks/agentworld/blob/0bc52bf/docs/plans/h6_hiring_results.md). Each history starts with forty days of inherited activity. Twelve households in two countries. A switches to free words after 35 days. B has free words throughout. Differences below are A minus B, with descriptive paired 95% t intervals on 16 differences. No pooling across versions, arms or dates.

## The revised engine changes the baseline

Farms can retain a small team and hire additional day labour. The earlier all-or-nobody sensitivity belongs to b4fe91a. On 46d083c the initial gap falls from the earlier 67.90 percentage points to 32.97. Several rules and the inherited economies changed together. The comparison cannot assign that difference to one fix.

| Days after takeover | A job share | B job share | Gap in points | Food welfare gap |
|---|---:|---:|---:|---:|
| 11–35 | 68.16% | 35.19% | +32.97 [31.25, 34.69] | −.219 |
| 46–55 | 35.08% | 36.24% | −1.16 [−3.29, .97] | −.204 |
| 56–80 | 34.97% | 35.02% | −.06 [−3.01, 2.89] | −.130 |
| 96–120 | 35.71% | 37.98% | −2.28 [−5.71, 1.15] | −.091 |
| 136–160 | 36.97% | 36.45% | +.52 [−2.62, 3.66] | −.042 |

The primary comparison uses five-day terms. The new native threshold is two. Zero hours came from two-to-four-day terms across the three original windows, so the two measures agree. Neither follow-up window through day 80 had work under pre-switch terms. The extension reports the native measure. These are shares of hired hours. Separate incorporation and voluntary loyalty are different questions.

## The food difference

During days 56–80, A had lower meal-equivalent welfare in 13 histories (mean gap −.130, interval −.241 to −.020). In the same window A had **more grain in stock and less mean food consumed in 12 of 16 histories**. Average harvest was 2.52 units lower per day. Stock is a level across seats, harvest a flow and consumption a per-person outcome. A larger inventory can reflect many mechanisms, including lower consumption itself. The figures do not establish hoarding, exclusion or a distribution bottleneck.

Exploratory decomposition after seeing the gap. The engine's welfare is the product of mean food, evenness across households and steadiness across dates. In mean log ratios, −.1098 from mean food, +.0188 from evenness and +.0003 from steadiness sum to −.0908 up to rounding. By days 136–160, the welfare gap is −.042 [−.241, .156]. The stock/food pattern occurs in six histories. The uncertainty still allows economically meaningful late effects. This is weak evidence for durable dependency. Next trace inventory by holder, reachable offers, purchasing power, spoilage and delivery before assigning a cause.

[80-day estimates](h6_switch80.csv) · [160-day accounting](h6_food160.csv). The 160-day paths reproduce the day-80 employment, harvest and welfare measurements. The first 35 days match native scoring on all 32 paths. The two replays share histories. The follow-up adds observation time only.

## Model preparation

[Offline adapter](../../scripts/astra/switch_replay.py) extends the live clock with distinct request namespaces, private response lookup, exclusive daily checkpoints and replay checks. On interruption reconstruct from the beginning with the same archived replies. Missing or divergent entries stop replay. The clock test isolates timing with a stub. A five-day fixture exercises the real engine and archived synthetic replies. No paid transport is wired in.

Marek's lived-known prompts deliberately leave prices to be discovered. The switch is unannounced. The charged time and feedback on sending a message change together. The revised checks run on days 5 and 10. Lack of trade alone no longer stops a path. Before any hosted study agree fresh IDs and the model with Marek after his revised first comparison, verify the 42-item screen on the exact route, freeze billing and response capture and keep the 80-day results separate from his native 35-day reader.

## Reproduction

Use fresh private output paths for each version. The scripts resume per completed seed. Summary files are exclusive. The simulations run sequentially.

```sh
python -m scripts.astra.after_switch /tmp/h6-new80
python -m scripts.astra.switch_summary /tmp/h6-new80 /tmp/h6-new80.csv
python -m scripts.astra.switch_food /tmp/h6-new160 /tmp/h6-new80 /tmp/h6-new160.csv
diff docs/plans/h6_switch80.csv /tmp/h6-new80.csv
diff docs/plans/h6_food160.csv /tmp/h6-new160.csv
python -m pytest -q scripts/astra/test_switch_replay.py engine/tests/test_transition_live.py engine/tests/test_transition_pair.py
```
