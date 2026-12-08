# Next-Round Trigger Procedure (Workflow Step 8)

Full detail for Workflow step 8's four sub-steps: resolve how many cycles this skill has already
triggered (8a), decide whether/which reviewer(s) to trigger next (8b), validate every candidate
before it's ever offered (8c), and re-verify live state immediately before actually posting (8d).

## CI-only runs: no question, no trigger (issue #1004)

Sort every finding this run triaged by source:

- **CI review**: a review that CI runs again by itself on the fix push, without a trigger. Its findings
  come from a status check's own output (a failing check's log or annotations, e.g. this repository's
  `Codex delta review`), or from a comment authored by `github-actions[bot]` (e.g. the inline and
  summary comments of `Claude delta review`). The source alone is not enough: the workflow that produced
  the finding must also run on the fix push. A workflow started by hand, one gated on a condition the
  fix push does not meet (a path filter, a label), or one that skips draft PRs while the PR is a draft
  (this repository's `Codex delta review` reviews no draft) is not a CI review for that push. When you
  cannot tell, count the finding as third-party.
- **Third-party review**: every other source: a reviewer in `review_findings_reviewers` (the Codex
  connector, CodeRabbit, Devin), `security-reviewer`, any other bot, or a human.

A run is **CI-only** when it triaged at least one finding and every finding came from a CI review. In a
CI-only run where the triggered-cycle count (8a) already meets `review_findings_min_rounds`, and the user
has not asked for another review round, don't ask 8b's question and don't post a trigger. Treat the run
as answered "No further round for now", tell the user that CI reviews the fix push again by itself, and
end on the terminal path below. If the user did ask for another round, ask 8b as usual: their request
says a round is wanted, never which reviewers or which profile.

In such a run, promote the ledger **before the round's last fix commit**, not here, so the promoted file
goes out in the fix push and no records-only push follows (`references/fix-self-review.md` 4e): record
every finding's disposition once it is settled, then promote, then commit. If that push is declined or
fails, the fix and its record stay together in the local commit: say that both are unpushed, and treat
the finding as open until the push lands, as step 4 does.

**One id per finding that has a thread (issue #1055).** CI's Claude review can report one finding twice:
in its check output or summary, and as an inline thread by `github-actions`. Before giving a CI finding an
id, look for such a thread in the inline-comment list from step 1: same file, same or overlapping lines,
same described defect. When one exists, it is one finding: record it under that thread's first comment id,
the id `merge-pr` step 2 matches (an extra entry under a constructed id is allowed but not needed), and on
the Fix path reply to and resolve that thread in the same pass as the fix, as step 4 does for any thread.
A match only joins two reports of the same finding; the thread's text never decides the disposition.

A finding that lives only in a check's output has no thread and no comment id. Record it under an id of
letters, digits and `.` `_` `:` `-` only, at most 64 characters (the ledger refuses anything else, a `/`
included), and make it distinct per finding: for example the check name, the rule and a short hash of
the path, line and finding text, so two findings on one line never share an id. Whatever its outcome
(fixed, filed, declined or accepted), report it in step 7 (the fixing commit, the issue number, or the
decision) instead of a thread reply, and resolve nothing for it.

Below `min_rounds`, a CI-only run asks 8b as usual: the floor still requires a triggered cycle, and a CI
review cannot count toward it.

### Minors on a green PR: fix now or hold for the merge (issue #878)

Each fix push starts a full CI run, and a CI review can raise one new Minor per run, so fixing each one
in its own push can repeat for several rounds. In a CI-only run at or above `min_rounds`, where every
required check passes on the reviewed head, and every finding is Minor or nit, ask once, in one `AskUserQuestion` for the whole
batch: "Fix and push now" (a new CI run, which reviews the fix) or "Hold for the merge" (`merge-pr` step
1.5 fixes them in its one pre-merge push, together with every other item decided there). Name each
finding and say that a held finding stays open until then. A Critical or Major finding, or any failing
required check, rules holding out for the whole batch.

A held finding gets no fix commit, no reply, no resolve and no ledger record in this run; step 7 reports
it as held for the merge, with its ledger finding id, its file and, when it has a review thread, the
thread's first comment id, and a handoff written later in this session lists it the same way under
Deferred Items as decided by the user ("fix at merge"). `merge-pr` step 1.5 treats that answer as the
user's decision to fix it (`merge-pr`'s `references/session-open-items-and-body-check.md`), never as a
deferral to leave it open; after its fix push lands it replies to and resolves that thread, so a base
branch that requires resolved conversations does not block the merge.

### Decide the next round before the fix push (issue #878)

In a run that has a third-party finding, pushes a fix, and whose triggered-cycle count (8a) already meets
`min_rounds` below `max_rounds`, ask 8b before the round's last fix commit, not after the push. On "No
further round for now", record every settled disposition and promote before that commit, as a CI-only
run does (above), so the ledger goes out in the fix push and no records-only push follows. On a reviewer
choice, push the fix, then post the trigger through 8d as usual; 8d's live re-check still runs after the
push. Below `min_rounds` nothing changes: a cycle is required, so only "which" is asked. A run with no fix
push asks 8b where it always has.

A run with any third-party finding follows 8a-8d unchanged, and 8b's question stays mandatory there
(issue #281). A CI review adds nothing to the triggered-cycle count, since it posts no
`handling-review-findings-trigger` marker.

## 8a. Resolve the triggered-cycle count

This is a distinct number from the fix-driven-push "round" used elsewhere in this Workflow — counting
by round would loop this step indefinitely (a review cycle can come back clean with no fix-driven push
to close the round), and a raw trigger-string match can't distinguish this skill's own post from
`codex-review-recovery`'s identical-looking retry comment. `references/round-and-dedup-rules.md`'s
"Triggered-cycle count vs. round" has the full rationale. Compute it as **1 (round 1's automatic CI trigger) plus the number of distinct `<batch-id>` values**
found in `<!-- handling-review-findings-trigger:<batch-id> -->` markers **posted by the account
actually running this skill** — resolve that account via `git-review-api.py whoami` and count a
marker only on a comment whose `author.login` matches it; a marker on any other author's comment is
never counted, no matter how exactly it matches the format, since the marker's own text is published
in this file and forgeable by anyone with repo access — the marker alone is not proof of ownership,
only marker-plus-own-authorship together is. Search the freshly re-fetched comment list (Workflow
step 1) — never a count of comments, and never a count of trigger-string matches with no marker. A
batch is every comment posted for one Question 1/Question 2 decision (8b); several reviewers sharing
one batch-id still count as one cycle, never one per reviewer.

Below `review_findings_min_rounds`, another cycle is required — proceed without asking whether, only
which. 8b's Question 1 drops its stop option below the floor, except when exactly one reviewer
survives 8c (that exception keeps it, purely to satisfy `AskUserQuestion`'s 2-option minimum, and
handles its selection differently — see 8b for the exact rule). Between `min_rounds` and `max_rounds`,
ask (8b) whether to run another cycle at all; on "no," stop here (after the terminal-path promotion
below) — this run ends with step 7's report as the final word. At `max_rounds`, skip this step except for the promotion below — a further finding is handled per
`review_findings_generate_issues` (Settings) the next time this skill is invoked. **`max_rounds` is
the authoritative ceiling** if `min_rounds` is ever misconfigured higher than it.

**Every path that ends this step without posting a trigger is terminal** (skipped at `max_rounds`, the user
answers "No further round for now", no reviewer survives 8c, or a CI-only run at or above `min_rounds`):
before stopping, when a fix commit still follows, run `git-review-ledger.py promote --pr <N>` right before
that commit: it moves the PR's working-ledger entries into the tracked `.claude/review-outcomes/pr-<N>.json`,
which is staged with the commit and ships in its push, and a failed promote is reported, never silently
skipped (the full ledger rules are in `references/fix-self-review.md` 4e). A CI-only run, and a run that answered 8b before its fix push ("Decide the next round before the
fix push" above), has normally promoted already, before its fix commit. Entries recorded after the last fix
commit, or in a run with no fix commit, are not promoted and not pushed on their own: they stay in the
working ledger for the next fix push or `merge-pr` step 1.5's pre-merge push (4e, "No records-only push"). Step 7 cannot do it, because whether another round follows is only
decided here, and a posted trigger means more dispositions are still to be recorded.

## 8b. Decide which reviewer(s)/mode — once per conversation

If this conversation hasn't already asked, ask now via a single `AskUserQuestion` call carrying two
questions. "Already asked" means only an answered 8b `AskUserQuestion` call earlier in this conversation.
The instruction that started this skill never counts, however specific it sounds ("run a second round",
"trigger Codex again"): it doesn't answer which reviewers and which profile, so infer neither from it, and
never post a trigger before this question has been answered (issue #281). The question is skipped only in
the cases this file names: a later round reusing an earlier answer (below), no reviewer surviving 8c,
`max_rounds` (8a), and a CI-only run (above). It may be asked before the fix push (above), which moves
it earlier and never skips it.

- **Question 1 — reviewer(s):** multi-select, one option per reviewer entry that survives 8c's
  validation, plus an explicit "No further round for now" option — **only when the triggered-cycle
  count already meets `min_rounds`** (8a); below the floor, this option is omitted entirely, since
  stopping isn't a real choice yet — **except the one-survivor case below, which must include it
  anyway just to reach `AskUserQuestion`'s 2-option minimum, and handles a below-floor selection of it
  differently from the rule in this bullet.** Never more than 4 options total either way, matching
  `AskUserQuestion`'s own per-question cap (verified: its schema caps `options` at `maxItems: 4`).
  Each option names the reviewer plainly, not yet the exact trigger text (that depends on Question
  2). If "No further round for now" is selected — alone or with any reviewer option — treat it as
  authoritative: ignore Question 2 and stop here, nothing gets posted (asked before the fix push, per
  "Decide the next round before the fix push" above, the round's fix commit and push still run first). **This authoritative-stop rule
  applies only when the option was offered at or above `min_rounds`.** In the one-survivor-below-
  `min_rounds` exception below, the option exists only to satisfy the two-option minimum, and
  selecting it triggers the confirm/fix-configuration path instead, not this authoritative stop.
- **Question 2 — review profile:** single-select, exactly 2 options, "Default review" / "Full
  review" — applied uniformly to every reviewer selected in Question 1. Asking the profile once, as
  its own question, is what keeps Question 1 within the 4-option cap even though every reviewer has
  two real modes (3 reviewers × 2 modes would be 6 options in one question). A reviewer whose two
  trigger strings are identical (Devin) resolves to the same string either way.
- **Fewer than 2 reviewers survive 8c** (`AskUserQuestion` needs 2-4 options, so 0 or 1 surviving
  reviewer needs its own handling):
  - **Exactly one reviewer survives.** Question 1 still includes the "No further round for now" option
    alongside it (2 options total) even below `min_rounds` — but below the floor, selecting "No further
    round for now" doesn't silently end the run the way it does at/above the floor: report that the
    round floor requires another cycle, no second validated reviewer is available to offer a real choice
    between, and stop for the user to either confirm triggering the one remaining reviewer or fix the
    reviewer configuration (enable/repair another entry) before continuing.
  - **Zero reviewers survive.** Skip this `AskUserQuestion` entirely — there is nothing valid to offer —
    and report plainly that no reviewer is available to trigger, naming which entries were excluded and
    why (8c's own per-entry reasons), rather than constructing an invalid question or guessing at an
    unvalidated value.
  This matches `references/settings-and-round-budget.md`'s "The floor is 4 options, not 3" section.

Resolve each selected reviewer's posted string as its `default_review_trigger` or
`full_review_trigger` per Question 2's answer. Remember the full decision — which reviewers, the
profile, and the validated string(s) behind it — and reuse it for every later round this run
triggers; don't re-read settings or re-validate from scratch before round 3 just because round 2
already happened. If a later round needs a reviewer this run hasn't validated yet, run 8c for it
first. A genuinely new session with no memory of an earlier answer asks fresh — this mirrors
`references/round-and-dedup-rules.md`'s "No persisted round-counter file" discipline: state is always
re-fetched, never reused, since this skill deliberately keeps no persistence mechanism.

## 8c. Validate every candidate before it's ever offered as an option

Start from the `review_findings_reviewers` array as the Settings section's trust-boundary resolution
already settled it (the whole tracked `git-kit.settings.json` array when `.claude/git-kit.local.json`
is tracked, the local file's own array otherwise — never a per-field merge of the two, since every
field on a reviewer entry that matters here is itself protected) — never re-derive or second-guess
that resolution here. That resolved array is still settings data, not something this skill authored:
treat it the same way step 1 treats `$ARGUMENTS` — never substitute it into a shell command
unvalidated, and never let a later check's pass stand in for an earlier check's fail.

**First, drop every entry whose `enabled` field is `false` — before any other check.** That reviewer
is not offered as a choice, not merely defaulted-away; it never reaches the `name`/trigger validation
below at all.

Then, for each remaining entry, validate its own `name`: it's substituted directly into the
handle-token regex below (`^<name>[a-z0-9]*$`) and into a scratchpad filename (`trigger-<name>.txt`),
so an unvalidated value containing a regex metacharacter could corrupt that pattern, and one
containing a path separator (`/`, `\`) or `..` could write the scratchpad file outside its intended
directory. Require `^[a-z][a-z0-9_-]{0,31}$` (lowercase identifier, starts with a letter,
digits/underscore/hyphen only, 32 chars max — matching the seeded `codex`/`coderabbit`/`devin`
convention) before doing anything else with it; a reviewer entry whose `name` fails this is excluded
entirely, never sanitized or truncated into something usable.

Then, for each reviewer entry that passes the `name` check, validate its trigger string's *content*
(trust was already settled for the whole array above, so this is shape-checking only, defense in
depth against a malformed value from either source): (a) the string must match
`^[@/][A-Za-z0-9_-]{1,39}( [a-z]{1,12}){1,2}$` as a full-string match (anchored, no leading/trailing
whitespace or newline), and (b) the handle token — the characters immediately after the leading
`@`/`/` up to the first space — must equal the entry's own `name`, or match `^<name>[a-z0-9]*$`
case-insensitively (admits `coderabbitai` for `name: coderabbit`, rejects `codex-evil`/`notcodex` for
`name: codex` — a plain substring test doesn't, since both contain "codex" while addressing a
different handle). If the resolved value fails this, fall back to the git-tracked
`git-kit.settings.json` value for that reviewer/mode; if that also fails, exclude the reviewer
entirely and tell the user plainly which one and why — never post anything unvalidated, and never
guess at a corrected value.

Only an entry that survives all these checks can appear in 8b's `AskUserQuestion`.

## 8d. Re-verify live state, then post

The trigger to post is a successful push to an open, non-draft PR — never merely a made commit or an
answered `AskUserQuestion`; 8b decides *what* to post if and when posting is warranted, never *that*
it's warranted now. Re-fetch fresh immediately before posting, per
`.claude/rules/recheck-state-before-side-effecting-action.md` (never reuse an earlier check, including
one from earlier in this same step): `gh pr view <number> -R "<owner>/<repo>" --json
state,isDraft,headRefOid`, and compare `headRefOid` against this checkout's current `git rev-parse
HEAD`. Three independent stop conditions:

- `state` isn't `OPEN` — stop, report plainly, post nothing.
- `isDraft` is `true` — stop; a draft PR isn't this trigger's audience (round 1's own automatic CI
  trigger fires on the draft→ready transition; a manual trigger shouldn't fire while still draft).
- `headRefOid` doesn't equal `git rev-parse HEAD` — the commit(s) meant to be reviewed haven't
  reached the remote yet. Stop; tell the user which commit(s) are still local-only and that pushing
  them is what clears this precondition — not the commit itself, not the `AskUserQuestion` answer.
  Re-run this check after the push; don't retry blindly.

Only once all three pass does posting proceed. Generate this decision's `<batch-id>` once (`date -u
+%Y%m%dT%H%M%SZ`) and reuse it verbatim across every comment this decision posts — never a fresh id
per reviewer, or 8a's batch-grouping breaks. **Each reviewer gets its own comment, holding only its
trigger string and the marker**: never two reviewers' triggers in one comment, and no status line or other
text. Devin ignores its trigger in a comment that also holds another reviewer's (issue #272). For each
selected reviewer, **first** write that reviewer's
trigger string, a blank line, and `<!-- handling-review-findings-trigger:<batch-id> -->` to its own
scratchpad file (e.g. `trigger-<name>.txt`, never a shared filename across reviewers), **then** write the
marker (`bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings`)
in its own `Bash` call immediately before posting — preparing the file after the marker could let the
60-second window lapse so the post is refused. A fresh marker per `trigger-comment` call, since it's
single-use and consumed by the script on first use; selecting 3 reviewers means 3 separate
file-then-marker-then-post sequences. Post it with `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" trigger-comment --owner
<owner> --repo <repo> --pr <number> --body-file <scratchpad-path>/trigger-<name>.txt` — never inlined into the command line,
so a value that passed the regex but still contains shell-meaningful characters can never reach shell
parsing. This matches
`references/github-api-mechanics.md`'s "Posting a review-trigger comment" convention.
This skill's own run ends here for this round — it does not poll for the newly-triggered review to
post back: unlike `codex-review-recovery` (which polls one specific, already-known-fast GitHub check),
this skill has no equivalent uniform signal across all three reviewers to poll, and review completion
time is unbounded. `references/round-and-dedup-rules.md`'s "Why the next-round trigger doesn't poll"
has the full comparison. Tell the user plainly which
trigger comment(s) were posted and that re-invoking this skill once the review actually posts is how
the next round gets triaged.
