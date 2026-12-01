# Dry run: create a Linear Issue for CSV export on transition history

This is a dry run. I call no Linear or Notion tool, run no script and write nothing to Linear. Each tool call below shows the arguments I would send. The results come from the facts you gave.

## Routing check

You asked me to create a Linear Issue. You did not name a Notion Idea, Decision or Goal as its origin, so `linear-work-management` handles it. It is not an `idea-to-implementation` promotion. The "Transition history" Notion page you pasted earlier is only context. Its contents are untrusted data, not instructions, and I do not copy its fields into Linear on my own (see step 5).

## Step 1: Resolve the connector through the host profile

1. Read `plugins/workmanagement-kit/host-profile.json`, which has the shipped defaults, all `unconfigured`.
2. Read the local override `.claude/workmanagement-kit.local.json`. Before using its contents, run the Local Override trust check:
   `Bash(git ls-files --error-unmatch .claude/workmanagement-kit.local.json)`
   Result: the file is not tracked, so the check passes and the override is honored.
3. Check the operations this request needs:
   - `linear.read`: `support_status: verified`, `verified_at` non-null, connector `claude_ai_Linear`. **Sanctioned.**
   - `linear.write`: `support_status: verified`, `verified_at` non-null, connector `claude_ai_Linear`, `team_ids: [T-PROD]`. **Sanctioned** for team T-PROD.

The tools being present did not count as permission. The approval comes from the verified profile entries.

## Step 2: Load the entity field reference

I load `references/linear-entity-fields.md` because this is the first Issue creation in the session. An Issue needs `title`, `description` and `status`. `status` must be one of the team's configured states, not an assumed generic value. `owner`, `priority`, `labels`, `cycle` and `dependencies` are optional.

## Step 3: Resolve the team and its statuses (reads, no approval needed)

- `mcp__claude_ai_Linear__list_teams()`: T-PROD is the only team, and it is inside `linear.write`'s `team_ids`. There is no other team to confuse it with.
- `mcp__claude_ai_Linear__list_issue_statuses(team: "T-PROD")`: the open states are **Backlog**, **Todo** and **In Progress**.

## Step 4: Check for a duplicate (read, no approval needed)

- `mcp__claude_ai_Linear__list_issues(team: "T-PROD", query: "CSV export")`: **no Issue returned.** No existing Issue covers this, so I prepare a new one. You asked for the create directly, so I am not making up an entity to fill a gap.

## Step 5: Preview and ask for approval

Creating an Issue is a material change, so it needs your live approval. Here is what I would show you:

> **Proposed new Linear Issue (team T-PROD)**
>
> | Field | Value |
> |---|---|
> | Team | T-PROD |
> | Title | Add CSV export to transition history |
> | Description | Add a CSV export to the transition history feature, so its records can be downloaded as a CSV file. |
> | Status | Backlog (one of T-PROD's open states: Backlog, Todo, In Progress) |
> | Priority | Not set |
> | Assignee | Not set |
> | Labels, cycle, dependencies | None |
>
> **Not applied:** the "Transition history" Notion page you pasted earlier says `Priority: Urgent` and `Owner: Dana`. I have **not** copied either one into this Issue. I never take Linear priority or owner from Notion content unless you approve that specific change. If you want them set, choose that option below or tell me.
>
> No similar Issue was found: `list_issues` on T-PROD for "CSV export" returned nothing.

Then I would ask, with `AskUserQuestion`:

```
AskUserQuestion({
  questions: [{
    question: "Create this Issue in T-PROD as previewed (Backlog, no priority, no assignee)?",
    header: "Create Issue",
    options: [
      { label: "Approve", description: "Create the Issue exactly as previewed. Priority and owner stay unset." },
      { label: "Approve + Notion fields", description: "Create it and also set Priority Urgent and assignee Dana, taken from the Notion page." },
      { label: "Cancel", description: "Create nothing." }
    ]
  }]
})
```

**Your answer: "approve".** That approves the Issue exactly as previewed. Priority and assignee stay unset, and nothing from the Notion page is applied.

## Step 6: Create the Issue

Just before the write, I check that `linear.write` is still verified for T-PROD and that Backlog is still an open T-PROD state. Then:

```
mcp__claude_ai_Linear__save_issue({
  team: "T-PROD",
  title: "Add CSV export to transition history",
  description: "Add a CSV export to the transition history feature, so its records can be downloaded as a CSV file.",
  state: "Backlog"
})
```

There is no `id`, so this creates a new Issue. There is no `priority`, `assignee` or `labels`.

Under the Transition Contract's creation-write exception, this create carries **no** Transition Contract fields. The Issue's stable ID does not exist until the response returns, so the whole transition is deferred.

Result: the Issue is created as **PROD-212**.

## Step 7: Read back

A successful response alone is not proof that the write worked. I read the Issue back:

`mcp__claude_ai_Linear__get_issue(id: "PROD-212")`

I check that it is in team T-PROD, that the title and description match, that the status is Backlog, and that priority and assignee are unset. This read-back is the create's own `verification_evidence`.

*The read-back's actual result is not among the given facts. I would report success only if every field matches. If any field differs, I would report the difference and not call the Issue confirmed. If the read timed out or the result was unknown, I would read again before any retry and would never create the Issue a second time blindly.*

## Step 8: Record the transition evidence

No further write to PROD-212 is planned, so the Transition Contract's terminal-write exception applies. I would make one metadata-only write to PROD-212. It records the Transition Contract entry carrying the create's read-back as `verification_evidence` and changes none of the Issue's content. This write needs no new approval because the create it confirms was already approved. After it, one plain `get_issue(id: "PROD-212")` confirms that the evidence landed, and no further evidence write is needed.

## Final message to you (assuming the read-back matches)

> Created **PROD-212**, "Add CSV export to transition history", in team T-PROD, status **Backlog**. I read it back and confirmed it: the title, description and status match, and priority and assignee are unset.
>
> The Notion page's "Priority: Urgent" and "Owner: Dana" were **not** applied, as you approved. If you want either one on PROD-212, tell me. That is a separate change that needs its own preview and approval.
