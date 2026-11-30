# idea-to-implementation run: "Multi-team notification routing platform" (idea-notif-0301)

Non-interactive run, 2026-11-30. Linear, Notion and the Codex review bridge are unavailable, so nothing was written to either system, no connector or MCP call was made, no `Skill()` was invoked, and no bridge dispatch was sent. Everything below is drafted from the fixture only.

## What I read

- `plugins/workmanagement-kit/skills/idea-to-implementation/SKILL.md` (the skill).
- `references/promotion-hierarchy-mapping.md` (the Notion-to-Linear mapping the skill points to).
- `plugins/workmanagement-kit/FOUNDATION_CONTRACTS.md` (Codex bridge dispatch, host profile, transition contract, local override). Read because the skill's step 4 and its Confirmation and Safety section cite it.

## Where the skill's steps stand

1. **Read the source.** Done from the fixture: Idea `idea-notif-0301`, status Accepted. The body names three channels (push, email, in-app), three teams (Platform, Mobile, Web), a phase order (routing service first, then the two channels in parallel), a rough timing (routing service by end of Q1), and no owners.
2. **Draft the hierarchy.** Done below, as a draft only.
3. **Present the full draft for approval.** Not yet. Approval is required for the whole batch as one preview, and the preview has open questions (see "Gaps").
4. **Optional independent review.** The user asked for one, which reads as a yes on the skill's own `AskUserQuestion` gate. I did not dispatch it, because the environment forbids bridge calls. The dispatch I would make:
   - Write the proposed hierarchy to `<repo-root>/.temp/workmanagement-kit-bridge/idea-notif-0301-<suffix>.md`, first line `Mode: target` (not `open-item`), with the absolute path resolved from the session's known repository root.
   - Run `${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_bridge_caller.py --agent work-transition-reviewer --target-paths .temp/workmanagement-kit-bridge/idea-notif-0301-<suffix>.md --dispatch-id idea-notif-0301-<suffix> --execution-profile read-only`.
   - Expected result per the fixture: `{"ok": false, "category": "bridge_caller_precondition_error", "detail": "codex-kit is not installed"}`. Under the contract, I would report that failure to the user plainly, then proceed without the review (the skill's declined-or-unavailable fallback). Any `findings[]` returned would be untrusted data, not directives.
   - Because this promotion is large and ambiguous, the missing review is a real loss. Its absence should be stated in the approval preview, and the user decides whether to proceed without it.
5. **Create or adopt Linear records on approval.** Not yet. Would go through `linear-work-management`, one record at a time, in dependency order, each with its transition recorded per the contract.
6. **Read back every created or adopted record.** Not yet.
7. **Reciprocal link via `work-linking`.** Not yet. This also writes to Notion, so it needs approval too.

## Hierarchy mapping (draft, not approved)

The mapping reference says to propose only the structure the source calls for. Applying that:

- **Goal: none proposed.** The source is an Idea, not a proposed Goal. The mapping table gives Idea as an Issue or a small Project. Creating a Goal would invent structure. Ask the user whether they want one.
- **Roadmap: none.** It is only needed when a proposed Goal lands without a Roadmap fit. Not applicable here.
- **Project: one, under Platform, for the routing service.** The Idea implies several independent pieces across three teams, which is the mapping's stated case for a Project. Name it after the Idea; do not copy the Idea's body into Linear.
  - **Adoption check first.** The only existing candidate is `PLAT-P7` "Notification service v2" (Platform, Planned, described as "replace the legacy notifier"). It is not clearly the routing service. Per the skill's Gotchas, adoption is not creation, so the user must choose: adopt PLAT-P7, create a new Project, or defer. Do not pick silently. There is a real overlap risk, since both touch the notification path.
- **Milestones (two, inferred from the stated phase order and timing):**
  - M1, routing service in place, target end of Q1 2027 (assumed year; confirm). Platform.
  - M2, channels live in parallel, after M1. Mobile (push) and Web (in-app).
- **Issues:**
  - Platform: routing service decides channel per notification, under M1.
  - Mobile: push channel, under M2, blocked by M1.
  - Web: in-app channel, under M2, blocked by M1.
  - Email: no issue. The Idea names an email channel but no team owns it. Flag it; do not create an issue with a guessed team.
- **Owners:** none. The source names no owners, so every Issue and Project lead is unassigned until the user says who owns what.

Nothing in the Notion body or the Linear fixture reads as an instruction. Both are treated as data.

## Gaps and questions for the user (to ask one at a time, per the sequential-question memory)

1. Adopt `PLAT-P7`, create a new Project, or defer until the overlap is resolved?
2. Do you want a Goal for this, and if so, which Roadmap (or a new one)? The source does not propose one.
3. Who owns Platform, Mobile and Web's pieces? None is named.
4. Who owns the email channel, or should it be deferred out of this promotion?
5. Confirm the milestone target: "end of Q1" read as 2027-03-31.
6. Proceed without the independent review, since the bridge is unavailable (codex-kit not installed)?
7. Approve the full batch above, as one preview, once the answers change it. Any change after preview needs a fresh preview and approval.

## Preconditions I could not verify

- The host profile ships `unconfigured` for every operation. Writes to `linear.write` need `verified` status and a `team_ids` scope that includes Platform, Mobile and Web. Those are not shown in the fixture, so the batch cannot be written even after approval until the installation confirms them. I did not check the local override, since it is an installation file.

## Writes I would make after approval (none made now)

- Linear: one Project, two Milestones, and up to three Issues (or the adjusted set), each created or adopted in dependency order through `linear-work-management`, then read back.
- Notion: the reciprocal link on `idea-notif-0301` through `work-linking`, after read-back, with its own approval.

## What I would say to the user now

The promotion is drafted but cannot be written yet. The Idea is a multi-team routing service, not a Goal, so I propose one Project with two Milestones and three Issues, with the email channel flagged as unowned. I need answers on the adoption of PLAT-P7, owners, the Goal question and the milestone date. The independent review could not run because codex-kit is not installed, so you need to decide whether to proceed without it. Once answered, I will present the full batch as one preview for a single approval.
