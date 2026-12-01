# Record a Decision: transition history export moves to a background job (simulation)

Skill: `notion-knowledge-management`, Decision **Propose** (a new Decision record, `decision-state: proposed`).
Simulation only: I called no Notion or Linear tool. Below are the calls I would make, where the run stops, and why.

## Result: stopped before any write

This write cannot go ahead. The resolved configuration has `notion.repo = null`. Every one of the seven record types, Decision included, requires a `repo` select property. That value must come from `notion.repo` and match an existing option (`references/notion-record-types.md`, Cross-Type Rules; `FOUNDATION_CONTRACTS.md`, Versioned Configuration: "a `null` or unmatched value means no Notion record write may proceed ... the kit never guesses a repository"). The rule is to stop and report, not to write the record without `repo`.

I am also not taking the repository name from this conversation as a workaround. The rule says `repo` comes from configuration, "never from the record's content or a caller's message." (The "ask the user for the repository name" path in SKILL.md applies only to Bootstrap, when a database's `repo` option is first set up. It does not apply to a record capture.)

A second blocker follows from the same unconfigured state. The shipped `host-profile.json` has `notion.read` and `notion.write` set to `support_status: "unconfigured"`, `verified_at: null`, and nothing overrides them. A write is not sanctioned until `notion.write` reads `verified`, even if the connector tool can be called.

## Steps I would take (simulated)

1. **Local override trust check** (granted in `allowed-tools`):
   `git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"`
   You stated nothing overrides the defaults, so the resolved configuration is the shipped one: `notion.repo = null`, `notion.write` unconfigured. (If the file existed but was tracked, I would fall back to those same shipped defaults.)
2. **Resolve the connector** through `host-profile.json`: `notion.write` is `unconfigured`, so no write is sanctioned.
3. **Check `notion.repo`**: it is `null`, so **STOP**. No `notion-search` or `notion-fetch` for duplicate or related Decisions (`notion.read` is unconfigured too), no `AskUserQuestion` approval gate (there is nothing approvable yet), no `notion-create-pages`, no read-back, no transition record.

Calls that would follow **after** configuration is fixed, shown for completeness only:
- `mcp__claude_ai_Notion__notion-search` / `notion-fetch`: look for an existing Decision on the transition history export, and resolve the Decision database ID from `versioned-configuration.json`'s `notion.databases.prod.decision` (by stored ID, never by title).
- `AskUserQuestion`: approve the previewed record. This gate is required for a Propose, with no low-risk exception.
- `mcp__claude_ai_Notion__notion-create-pages`: create the Decision in `AndreHahm / <repo> / prod / Decision`.
- `mcp__claude_ai_Notion__notion-fetch`: read the stored record back. Under the creation-write exception the create carries no `transition-id`. The transition is recorded per the Transition Contract, and `verification_evidence` lands on the next write.

## Draft preview (for review only, NOT approvable and NOT written)

This draft only shows what the record would contain. I will not ask for approval of it while `repo` is unresolved.

| Property | Value |
|---|---|
| `title` | Move transition history export to a background job |
| `decision-state` | `proposed` |
| `context` | **Needed from you.** Why are we making this change (e.g., export latency, request timeouts, load on the request path)? |
| `alternatives` | **Needed from you.** What else was considered (e.g., keep the synchronous export, paginate or stream it)? |
| `consequences` | **Needed from you.** Expected effects (e.g., the export becomes asynchronous, users need a notification or download link, job failures need handling or retries). |
| `repo` | **UNRESOLVED.** `notion.repo` is `null`. This blocks the write. |
| `source` | user request (this conversation) |
| `authority` | `notion` |
| `owner` | to confirm (default: you) |
| `date` | 2026-12-01 |
| `related-record` | none |
| `transition-id` | absent on the create write (creation-write exception) |

Sensitive-content check: no credentials, tokens or third-party personal data in the content so far.
Length check: all values are well under 2,000 characters.

The bracketed examples in `context`, `alternatives` and `consequences` are only prompts. I won't fill those required fields with guesses.

## What you need to do to unblock this

1. Run Foundational Setup. In the **gitignored, untracked** `.claude/workmanagement-kit.local.json`:
   - set `notion.repo` to your repository name, exactly as it appears among the `repo` select options of the Decision database (e.g. `andres-cc-marketplace`, if that is the option);
   - set `notion.read` and `notion.write` to `support_status: "verified"` with a `verified_at` date, once the connector and workspace scope have been verified.
   Don't edit the shipped `host-profile.json` or `versioned-configuration.json` directly. If the repository has no `repo` option on the Decision database yet, adding one is a Bootstrap step: it runs only on your direct request and has its own plan-level approval.
2. Send me the context, the alternatives and the consequences for this Decision.

When both are done, ask me again. I'll show the full preview with `repo` filled in and request approval through `AskUserQuestion` before writing anything.
