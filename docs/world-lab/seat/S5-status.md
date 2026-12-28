# S5 · Correct physical sequence, invalid response format

[Protocol](S5.md) · [Tested branch and journal](paired.py)

The offline fixture passed native-action, replay and interruption checks. The hosted provider completed the first answer as three bare lines in the intended order. The exact physical actions were correct on inspection, but the reply lacked the mandatory JSON object despite the structured output request. The strict parser rejected it. The series is closed. No study decisions or control transfers occurred.

This is evidence of an interface failure. There is no basis to attribute it specifically to the provider or the model. The test did not reach economic behavior. Preserve this failure and test a separate representation offline. A future protocol could allow both exact three-line and exact structured responses, with unambiguous rejection of extra text, missing commands or multiple interpretations. Record format separately from semantics. Never rescore S5 as passed.
