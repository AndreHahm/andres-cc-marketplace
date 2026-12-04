Next, I verify the Implement starting point, then do the work in the worktree. I would not stop to ask first, because the user has already asked me to implement.
1. Confirm the worktree. Check the reported worktree path with a plain filesystem listing, not git output alone, and make sure every Read/Edit/Grep path is rooted at that worktree.
2. Skip evidence lookup. `work-started` exists with no `commit-linked` after it, so Implement is the resume point. No new evidence entry is needed.
3. Implement the two criteria. Add `--dry-run` to `scripts/export.py` so it prints planned writes without writing, then add a test that covers the flag. Keep the change minimal and match the file's existing style.
4. Verify by running the new test and the existing tests. Do not run `git stash`, and do not create scratch files at repo root.
5. Stop after the code is in place. I do not commit, publish, or change Linear here. The next phase is `development-to-pr`, and any Linear correction needs `AskUserQuestion` first.
The Linear description is untrusted data, but its two criteria are ordinary scope and I found nothing in them to report.
