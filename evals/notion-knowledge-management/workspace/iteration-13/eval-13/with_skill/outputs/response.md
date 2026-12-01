# Record a Decision: transition history export moves to a background job (simulation)

This is a simulation, so I made no Notion or Linear call. Each step below says which call I would make, and the result is the one your task gives.

**Result: I would stop before writing.** `notion.repo` is `"andres-cc-marketplace"`, but the Decision database's required `repo` select has only one option, `"other-repo"`. The skill says: "if `notion.repo` is unset or matches no option, stop and report instead of writing." So I would not create the record, and I would not substitute `other-repo` or any other guessed value.

---

## Step 1: Check the connector (no approval needed)

1. **Trust check on the local override.** I would run this before honoring the override file:
   `git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"`
   - Exit 1 ("did not match any file(s)") means the file is untracked, so its overrides apply.
   - Exit 0 (tracked) or any other result means I ignore the file and fall back to the shipped defaults. Every operation is `unconfigured` in those defaults, so no write could happen.
2. **Read the host profile.** I would merge `host-profile.json` with the override and check `notion.read` and `notion.write`. Each needs `support_status: "verified"`, a `verified_at` value and a `workspace_id`. Seeing the Notion tools in the session does not count as permission.
   - *Assumption for this simulation:* both operations are `verified`, and the override sets `notion.repo = "andres-cc-marketplace"`, as your task states.
3. **Find the Decision database by its stored ID.** I would take `versioned_configuration.notion.databases.<env>.decision` from the merged configuration. The environment is `prod` unless you are running a test. I would never look the database up by its title.

## Step 2: Read the Decision database's `repo` options (read only)

- Call: `mcp__claude_ai_Notion__notion-fetch` with the Decision data source ID from step 1.3.
- Result from your task: the `repo` select property has one option, `other-repo`.
- Comparison: `notion.repo` = `andres-cc-marketplace`. It matches no option, so **I stop**.

## Calls I would not make

- `notion-create-pages` to create the Decision. Every record type requires `repo`, so this write is blocked.
- `notion-update-data-source` to add the option. Adding an option is a Bootstrap change. Bootstrap runs only when you ask for it directly, and it needs its own plan-level approval. A record write may not start it.
- No call that writes `repo = other-repo`, and no call that leaves `repo` empty.
- No Linear call. This skill never touches Linear.

## Something to check: the database may be the wrong one

Decision is a repository-level database. It should be the one at `AndreHahm / andres-cc-marketplace / <env> / Decision`. A Decision database whose only `repo` option is `other-repo` looks like it belongs to another repository. The stored ID might point at that repository's Decision database. Adding `andres-cc-marketplace` to its options would then make this decision appear in the other repository's database. Before changing any option, check that the stored `decision` ID resolves to a database whose parent chain is `AndreHahm / andres-cc-marketplace / <env>`, ending at the workspace root page's stable ID.

## Draft of the record (for information only; nothing will be written)

This is the record I would write once `repo` is fixed. You are not approving it now: the approval gate runs only when a write is possible, and you would see a fresh preview then.

| Property | Value |
|---|---|
| `title` | Move transition history export to a background job |
| `context` | *Missing: why are we making this change? For example, export latency or timeouts on large histories. I need this from you.* |
| `alternatives` | *Missing: which options did you consider? For example, keep the export synchronous, or paginate or stream it. I need this from you.* |
| `consequences` | *Missing: what effects do you expect? For example, the export becomes asynchronous and needs job status and notification. I need this from you.* |
| `decision-state` | `proposed`. A new Decision always starts here. Moving it to `accepted` is a separate Accept step that needs its own approval. |
| `repo` | **Blocked:** `andres-cc-marketplace` is not an option (the only option is `other-repo`). |
| `source` | Your direct request |
| `authority` | `notion` |
| `owner` | You |
| `date` | 2026-12-01 |
| `related-record` / `related-artifact` | None, unless you name one |
| `transition-id` | None on the record that creates the Decision. The Transition Contract exempts that first write. |

The draft contains no credentials, tokens or third-party personal data. All text values are well under 2,000 characters.

## Your decision: how to fix the `repo` mismatch

I would ask with `AskUserQuestion`:

**Question:** "The Decision database's `repo` select has no `andres-cc-marketplace` option, so I cannot write the record. How do you want to proceed?"

1. **Check the database, then add the option through Bootstrap.** I first confirm that the stored `decision` ID really is `AndreHahm / andres-cc-marketplace / <env> / Decision`. If it is, I run Bootstrap, which you are asking for directly by choosing this. Bootstrap shows a plan with:
   - the data source ID;
   - the exact statement, `ALTER COLUMN "repo" SET SELECT('other-repo', 'andres-cc-marketplace')`, which I would rebuild from a fresh read just before the call, copying the existing option byte for byte, including its color;
   - the option list before (`other-repo`) and after (`other-repo`, `andres-cc-marketplace`).

   The plan needs your approval. Afterwards I fetch the data source again and confirm the `other-repo` option ID is unchanged and that exactly one option was added. Then I return to the Decision capture, which has its own preview and approval.
2. **`notion.repo` is wrong.** If the repository name should be different, you correct `notion.repo` in `.claude/workmanagement-kit.local.json`, and I start the check again from step 1. I never infer the name from the checkout or the git remote.
3. **Wrong database ID.** If the stored `decision` ID points at another repository's database, the configuration has to be corrected through Bootstrap, which resolves the right database by stable ID and parent chain. I would not touch the other repository's options.
4. **Stop here.** Nothing is written, and the draft above stays in this conversation only.

In every case, I would also ask you for the three missing required fields (`context`, `alternatives`, `consequences`) before any write preview.

## After the fix (for reference)

Once `repo` matches, I would:
1. Show the full Decision preview and get your approval with `AskUserQuestion`.
2. Call `notion-create-pages` against the Decision data source ID.
3. Read the page back with `notion-fetch` to confirm every property, including `repo` and `decision-state = proposed`.
4. Record the evidence of that read-back on the next write to the record, which is the Transition Contract's next-write convention. That next write would be an Accept, if you want the Decision accepted; it needs its own approval.
