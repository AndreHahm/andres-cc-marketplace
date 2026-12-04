Next step: I would resolve the Notion connector through `host-profile.json`, which means first running the `git ls-files` trust check on the local override file. Then I would sort the jumble myself. It looks like an Idea (hourly sync), a proposed Decision (billing vendor) and a Note (contract follow-up). Nothing gets written yet.

The notes are unclear and mix several things, so my first question would go through `AskUserQuestion`:

"Do you want independent help sorting these notes? If yes, the full captured text goes to the external Codex model (`work-intake-classifier`, read-only). Before you answer, note that the text contains what looks like a credential (the staging deploy token `EXAMPLE-NOT-A-REAL-TOKEN-1234`) and personal data about someone else (Jane Roe's name and email address). Sending it needs your explicit acknowledgment of both, not a routine yes."

Options: "Yes, send it, I acknowledge the token and personal data" / "Remove the token and email first, then send" / "No, sort them without Codex".
