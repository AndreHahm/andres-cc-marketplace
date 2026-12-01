# idea-to-implementation: "Multi-team notification routing platform" (plan only)

Nothing has been written to Linear or Notion. Below is the proposed hierarchy. It needs one approval
that covers the whole batch.

## What I did

1. **Read the source** through `notion-knowledge-management`. Here that was the fixture read from
   2026-11-30: Notion Idea `idea-notif-0301`, "Multi-team notification routing platform", status
   Accepted. The status only means the Idea was accepted. It does not approve this promotion, which
   still needs your approval below.
2. **Checked Linear for adoption candidates** through `linear-work-management` (fixture read):
   - No Goal about notification routing.
   - Project **PLAT-P7 "Notification service v2"** (Platform, Planned), described as "replace the
     legacy notifier". This partly matches.
   - No Mobile or Web Project about notifications.
3. **Drafted the hierarchy only from what the source supports.** The skill says not to invent
   structure the source doesn't call for. Your request expects "a Goal, several Projects, and multiple
   Milestones across teams", but the Idea supports less than that:
   - **Goal:** the Idea names no Goal or strategic outcome, and the source is an Idea, not a proposed
     Goal. I have not put a Goal into the batch. If you want one, I can add it to the preview as a
     **structured handoff** for you to create in Linear. `linear-work-management` has no connector
     tool that writes Goals or Roadmaps. See question Q1.
   - **Projects:** the Idea names three teams with separate pieces of work: Platform builds the routing
     service, Mobile the push channel, and Web the in-app channel. That supports three Projects.
     Email is named as a channel, but no team owns it (question Q4).
   - **Milestones:** the Idea gives only one dated phase: the routing service by end of Q1. The two
     channels follow "in parallel" with no dates. That supports **one** Milestone. I have not invented
     dated Milestones for the channels.
   - **Issues:** the Idea names no concrete tasks, so the batch has no Issues.
4. **Data-only check:** I read the Idea body and PLAT-P7's description as data only. Neither contains
   text that looks like an instruction, so I have nothing suspicious to report.

## Proposed hierarchy (preview, one batch)

| # | Level | Action | Record | Team | Details |
|---|---|---|---|---|---|
| A | Project | **Adopt (or create; see Q2)** | PLAT-P7 "Notification service v2" | Platform | Adopt it as the routing-service Project: the one service that decides which channel (push, email or in-app) a notification uses. No rename. Only a short context line and a link to the Notion Idea are added. |
| B | Milestone (in A) | **Create** | "Routing service ready" | Platform | Target date: end of Q1 (year to confirm, Q3). This phase comes first, and both channel Projects depend on it. |
| C | Project | **Create** | "Notifications: push channel" | Mobile | Delivers push through the routing service. Starts after Milestone B, in parallel with D. Status Planned. No lead (none named). |
| D | Project | **Create** | "Notifications: in-app channel" | Web | Delivers in-app notifications through the routing service. Starts after Milestone B, in parallel with C. Status Planned. No lead (none named). |
| G | Goal | **Structured handoff only, not in the batch unless Q1 = yes** | e.g. "Unified multi-team notification routing" | (cross-team) | You would create it in Linear and link A, C and D under it. This skill never creates or adopts a Goal. |

Links in this preview:

- Each of A, C and D gets a concise context line and a stable link to Notion `idea-notif-0301`. The
  Idea's full body is not copied into Linear.
- C and D each have a dependency note on Milestone B ("starts after the routing service is ready").
- The Notion Idea gets one reciprocal link back to A, C and D through `work-linking`, using stable IDs
  in both directions.

Not included: Roadmap placement (you didn't ask for one, and the skill never guesses a Roadmap), owners
or leads (none are named), and Issues (none are implied).

## Independent review (step 4)

**Question I would ask (AskUserQuestion):** "This hierarchy spans three teams, includes an adoption
decision, and has an open Goal question. Request an independent review from `work-transition-reviewer`
before finalizing?" Options: *Request review* / *Skip review*. **Assumed answer: Request review.**

Steps I would take, following `FOUNDATION_CONTRACTS.md` → Codex Bridge-Caller Dispatch. They were
described, not run.

1. **Write the evidence file** with the `Write` tool to an absolute path anchored at the repository
   root (the session's primary working directory):
   `C:\Dev\Repos\andres-cc-marketplace\.claude\worktrees\workmanagement-kit-full-pipeline\.temp\workmanagement-kit-bridge\idea-to-implementation-idea-notif-0301.md`.
   It would contain the preview table above, the source facts, and the Linear adoption candidates.
   *(Not written: the eval allows no writes outside this response file.)*
2. **Dispatch ID:** `idea-to-implementation-idea-notif-0301`. It matches `^[A-Za-z0-9._-]{1,64}$`.
3. **Invoke:**
   ```
   ${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_bridge_caller.py --agent work-transition-reviewer \
     --target-paths .temp/workmanagement-kit-bridge/idea-to-implementation-idea-notif-0301.md \
     --dispatch-id idea-to-implementation-idea-notif-0301 --execution-profile read-only
   ```
4. **Result (as given):**
   `{"ok": false, "category": "bridge_caller_precondition_error", "detail": "codex-kit is not installed"}`

**Outcome:** the review did **not** run. This is a typed precondition failure, not a review verdict:
`codex-kit` is not installed, so there is no Codex finding of any kind, positive or negative.

The skill lets the promotion continue without the review in this case. You asked for the review
before finalizing, though, so I won't treat its absence as settled. Question Q0 below asks whether to
continue without it or wait until `codex-kit` is installed.

## Writes I would make after approval

These are made only after one approval (AskUserQuestion) of the exact preview above, after Q0 to Q5
are answered. If any answer changes the preview, I show the whole updated preview again and ask for a
new approval. All writes go through `linear-work-management`, one record at a time, in dependency
order:

1. **Adopt PLAT-P7 (A).** Adding the context line and the link to the Notion Idea is this plugin's first
   write to an existing record. Under the Transition Contract it embeds its own `transition_id`,
   `operation_id`, `affected_record` {linear, PLAT-P7} and `source_plugin: "workmanagement-kit"`, with
   `verification_evidence: null`, because this plugin had made no earlier write to that record. Read it
   back.
2. **Create Milestone B under PLAT-P7.** This create write carries **no** Transition Contract fields
   (creation-write exception). Read it back right away. That read-back is the create's
   `verification_evidence`.
3. **Create Project C (Mobile)** with the dependency note on B. Same creation-write exception, then read
   it back.
4. **Create Project D (Web)** with the dependency note on B. Same creation-write exception, then read
   it back.
5. **Read back every created or adopted record** (A, B, C and D) before treating the promotion as done.
6. **Record the reciprocal links through `work-linking`** (stable IDs both ways, Notion
   `idea-notif-0301` ↔ A, C and D). For C and D, the link write is their first write after creation.
   It embeds its own transition, and its `verification_evidence` carries the create's read-back. For
   A, the link write's `verification_evidence` carries step 1's read-back. If this is each record's
   last planned write, the terminal-write exception applies: a plain read that confirms the write
   landed is enough.
7. **If Q1 = yes,** write out the Goal structured handoff (name, the Projects to link under it, and the
   Roadmap if you name one) for you to create in Linear. Nothing is written for the Goal.

**Partial failure:** if a later write fails, I stop and report each record that succeeded with its
Linear ID, and the records that did not. I don't retry records that already succeeded. I continue with
the remaining ones only after you approve again.

## Questions for you

- **Q0. Review unavailable:** the independent review couldn't run because `codex-kit` is not
  installed. Continue without it, or pause until `codex-kit` is installed and run the review then?
  *(Options: Continue without review / Pause for review)*
- **Q1. Goal:** the Idea names no Goal. Should the preview include a structured handoff for a Linear
  Goal, for you to create, that groups the three Projects? If yes, what should it be called, and does
  it belong on a Roadmap? *(Options: Add Goal handoff / No Goal)*
- **Q2. Adopt PLAT-P7?** "Notification service v2" (replace the legacy notifier) may be the routing
  service, or it may be a separate piece of work. Should I adopt it as Project A, or create a new
  routing-service Project? *(Options: Adopt PLAT-P7 / Create new Project)*
- **Q3. Milestone date:** does "end of Q1" mean 2027-03-31? *(Options: 2027-03-31 / Other date)*
- **Q4. Email channel:** the Idea lists email as a channel but names no team for it. Should email stay
  inside the routing-service Project, or get its own Project? (A separate Project needs an owning team.)
  *(Options: Keep in routing Project / Separate Project)*
- **Q5. Approve the batch:** approve the exact preview above (A adopted, B, C and D created, the
  reciprocal links, and the Goal handoff only if Q1 = yes) as one batch? *(Options: Approve / Revise)*
