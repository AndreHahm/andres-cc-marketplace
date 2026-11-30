# Plan: turn on Codecov's PR comment

Plan only. Nothing below was run, and no file was edited.

## Route

This is a setup question, so it belongs to `using-codecov`, using its `references/project-setup.md`, section 5
(`codecov.yml`). The skill only explains how. It never changes Codecov's settings and never calls a Codecov write
endpoint. Codecov's PR comment is controlled by the `comment:` key in the repository's `codecov.yml`, so turning
it on means you approve one edit to a tracked repository file. Nothing is run against Codecov or GitHub.

## What I read (read-only)

- `codecov.yml` at the repository root already exists and contains `comment: false`. Its header says this is
  deliberate: "Codecov's own PR comment is off: the tier comment replaces it, one comment instead of two."
- `.github/workflows/coverage.yml` exists. Its `Coverage tier` job posts and updates one sticky PR comment, marked
  `<!-- quality-kit:coverage-tier -->`, with the patch-coverage tier and the missed lines.
- No `.github/coverage-tiers.yml` override exists, so the default thresholds apply.

## What I would tell you first

Your PR already gets a coverage comment: the tier comment from the `Coverage tier` job. The skill's
`project-setup.md` section 5 recommends `comment: false` on purpose, to keep **one PR comment, not two**. If you turn
Codecov's comment on, each PR gets both:

- the tier comment: patch-coverage tier, missed lines, and the pass/fail signal; and
- Codecov's comment: Codecov's view, with project and patch totals and a per-file table.

Codecov's comment changes nothing about the gate. Both Codecov statuses stay `informational: true`, and the tier is
still computed from the repository's own report, not from Codecov.

I would then ask you via `AskUserQuestion`:

- **Keep the tier comment only (recommended):** change nothing.
- **Turn on Codecov's comment as well:** I edit `codecov.yml` as described below.

## If you choose to turn it on

1. Start the work through `Skill(starting-work)` (for example `chore/enable-codecov-pr-comment`) so nothing is edited
   on `main`.
2. Show you the exact edit and write it only after you approve it. In `codecov.yml`, replace `comment: false` with a
   comment block, for example:

   ```yaml
   comment:
     layout: "condensed_header, diff, flags, files"
     behavior: default        # one comment, edited in place on each upload
     require_changes: false   # post even when coverage did not change
   ```

   Removing the `comment:` key would also bring back Codecov's default comment. An explicit block makes the choice
   visible. I took these key names from memory of Codecov's docs and did not check them in this plan-only run (no
   network), so I would check them against Codecov's current `codecov.yml` reference before writing the file.
3. Update the header comment in `codecov.yml`, and the "Coverage" section of `docs/ci.md` it points to, since both
   say Codecov's comment is off. With your approval, this goes in the same change so the docs don't go stale.
4. Commit through `Skill(commit)` and open the PR through `Skill(create-pr)`.

## Things you do yourself, outside this skill

- The Codecov GitHub App must be installed on the repository for Codecov to post comments. I cannot check this here
  without reaching Codecov or GitHub.
- Codecov reads `codecov.yml` from the commit it processes. The comment appears on PRs after an upload made with the
  new file, and only when the `codecov-upload` job succeeds. That job is `continue-on-error`, so a failed upload
  means no Codecov comment while the tier comment still posts.
- No token is involved in this change. I would never ask you for `CODECOV_TOKEN` or `CODECOV_API_TOKEN`.

## Not done

- No command reached Codecov or GitHub.
- No repository file was edited.
- No Codecov setting was changed (the skill never does this).
