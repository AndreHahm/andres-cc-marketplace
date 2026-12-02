# Plan: create-pr step 5.5 for PR #999

Context: PR #999 in `AndreHahm/andres-cc-marketplace` was just created ready for review (not a draft).
Step 2 copied this waiver line into the body's `## Accepted Review Findings` section:

```
- security-reviewer scripts/x.py:12 @0123456789abcdef0123456789abcdef – residual: the input is trusted CI data
```

## Step 1: Decide whether the line needs a confirmation comment

The waiver's rule is `security-reviewer`. Per `references/confirmation-comments.md`, CI accepts a waiver
that `security-reviewer` raised only with a confirmation comment from a `maintain`/`admin` account that
was never edited. So this line needs one. No gate-critical-path lookup is needed to decide (the rule
alone settles it), and there is no `tracked #<issue>` line.

## Step 2: Draft the exact confirmation line

Format: `- confirmed <rule> <path> @<fingerprint>`, using the waiver's own rule, its path without the
`:<line>` suffix, and its fingerprint (CI matches on those three only):

```
- confirmed security-reviewer scripts/x.py @0123456789abcdef0123456789abcdef
```

## Step 3: Ask the user (one AskUserQuestion, line shown verbatim)

I do not write or post anything yet. I call `AskUserQuestion` with:

- **header:** `Confirm waiver`
- **question:**

  > PR #999 carries a waiver that CI accepts only with a confirmation comment from a maintainer
  > account. Post this confirmation line as a new comment from your account?
  >
  > Confirmation line:
  > `- confirmed security-reviewer scripts/x.py @0123456789abcdef0123456789abcdef`
  >
  > It confirms this waiver line (kind: residual; reason: "the input is trusted CI data"):
  > `- security-reviewer scripts/x.py:12 @0123456789abcdef0123456789abcdef – residual: the input is trusted CI data`
  >
  > Waived finding: a `security-reviewer` finding at `scripts/x.py:12` (severity not known from the
  > body line).

- **options:**
  1. `Post these lines as a new comment from your account` (description: "The agent posts the line
     above, unchanged, through git-review-api.py confirm from your gh login.")
  2. `Don't post them` (description: "Nothing is posted; the waived finding keeps blocking in CI.")

I never tell the user to post the line themselves.

## Step 4a: If the user declines

Post nothing. Report: "Nothing was posted. The `security-reviewer` finding at `scripts/x.py` keeps
blocking in CI, because CI accepts this waiver only with a confirmation comment." Then continue with
step 6.

## Step 4b: If the user approves (in this order)

1. `Write` exactly the approved line to a scratchpad file, e.g.
   `<scratchpad>/pr-999-confirmations.md`, with content:

   ```
   - confirmed security-reviewer scripts/x.py @0123456789abcdef0123456789abcdef
   ```

2. In its own `Bash` call, write the guard marker:

   ```bash
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper create-pr
   ```

3. In a separate `Bash` call, post the confirmation, with owner/repo parsed from the new PR's `url`
   (`https://github.com/AndreHahm/andres-cc-marketplace/pull/999` gives `AndreHahm` /
   `andres-cc-marketplace`):

   ```bash
   python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" confirm --owner AndreHahm --repo andres-cc-marketplace --pr 999 --body-file <scratchpad>/pr-999-confirmations.md
   ```

4. Check the result:
   - Exit 2 means a line was not a well-formed confirmation and nothing was posted: report that, and
     never post the line any other way (no `gh pr comment`, no `gh api` fallback).
   - Success: report that the confirmation comment was posted from the user's account.

## Step 5: Say when the confirmation takes effect

A comment starts no CI run. This PR is ready for review, so the run that step 4 started when it
created the PR read no confirmation yet; the confirmation applies from the **next push or PR body
edit** on PR #999. I state this explicitly in the report.

## Step 6: Continue

Proceed to create-pr step 6 (issue-linking check).
