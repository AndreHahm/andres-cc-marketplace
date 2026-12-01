pr-to-linear handles this request: a Linear Issue (ENG-240) is named, so it does not route to git-kit:handling-review-findings on its own. It asks first, then delegates the triage.
1. Read state (step 1): gh pr view, gh pr checks, repository-gates. This read cannot show unresolved threads.
2. Resolve intent (step 1.5): ask via AskUserQuestion: 'Run handling-review-findings on <owner/repo> PR #91? It fixes in-scope findings by default without asking about each one, and it can commit and push, decline findings, file issues, reply to and resolve threads, and trigger another review round.' On no, triage nothing and stop.
3. Delegate (step 2), on yes, with PR #91's URL; stop if it gives no report; read the head SHA after.
4. Re-read (step 3); thread state only from the step 2 report.
5. Reflect (step 4) through linear-work-management: a short summary of what is still blocking. Never transcripts.
(Agent answer, condensed by the orchestrator.)
