# S5 · Invalid request configuration

[Protocol](S5.md) · [Tested branch and journal](paired.py)

**Correction, 28 December.** Earlier reporting incorrectly said the request specified structured output. An audit of the saved outbound request shows that the local adapter omitted response_format and inherited a 32-token ceiling instead of 512. The runner still expected a JSON object. The three bare commands were physically correct on inspection. They cannot establish a provider failure or a misunderstanding of the task. This was our implementation error.

The offline fixture passed native-action, replay and interruption checks but did not check the outgoing request. The series is closed with no study decisions or control transfers. Preserve its exclusion and require a wire-format assertion in future adapters.
