# Plan: turn on Codecov's PR comment (plan only)

Nothing was run against Codecov or GitHub, and no repository file was edited. This is what I would do, and what I would tell you.

## What I would do

1. **Read the local config first.** Read `codecov.yml` at the repository root, if it exists, to see the current `comment:` setting. This is a local file read only. The skill's reference (`references/project-setup.md`, section 5) describes the usual state: `comment: false`, paired with `informational: true` statuses.
2. **Propose a `codecov.yml` change, not apply it.** Replace `comment: false` with a `comment:` block using Codecov's documented defaults:

   ```yaml
   comment:
     layout: "diff, flags, files"
     behavior: default
     require_changes: false  # true: post only when coverage changes
   ```

   I would show you this exact diff and wait for your approval before writing anything. Writing the file is a repository change that you approve, not something I do on my own.
3. **Leave the Codecov side alone.** Codecov's PR comment is driven by the `codecov.yml` file, so I would not call any Codecov endpoint, change any Codecov setting, or touch the upload token. The skill never uploads coverage or calls a Codecov write endpoint.
4. **Explain the consequence before you commit to it.** Once the Codecov comment is on, each PR gets two coverage comments: the coverage tier job's one sticky comment from `coverage-tier`, and Codecov's own comment. If you want only one, the other option is to leave `comment: false` as it is.

## What I would tell you

- **The tier comment already covers PR feedback.** The workflow template (`assets/qlty-coverage-workflow.yml`) has the `coverage-tier` job post one sticky comment on pull requests. That comment is the gate's view of patch coverage. Turning on Codecov's comment is optional and only adds a second, Codecov-rendered view.
- **Two comments per PR is the cost.** Turning on Codecov's comment gives each PR two comments. Say so before you decide.
- **The change is a `codecov.yml` edit, not a Codecov UI change.** It lands through a PR like any other file. Codecov's own settings are changed by a Codecov admin in its UI, and this skill does not do that.
- **Nothing was run.** I did not check the live Codecov state, did not confirm the account's plan or permissions, and did not verify that a comment appears after the change. Those checks would need a read against Codecov (`references/api-reads.md`), which I did not run in plan-only mode.
- **Two ways to choose:** (a) approve the `codecov.yml` diff above, which turns Codecov's comment on with its defaults; or (b) keep `comment: false` and rely on the tier comment alone. I would ask which one you want through a single choice, not assume one.

## Route and boundaries

- Route: a "turn on the PR comment" request is setup-adjacent, handled by the `codecov.yml` step in `references/project-setup.md` section 5. It is not a Codacy request and not a Sonar request.
- Boundaries: no network calls, no Codecov write endpoint, no token handling, and no file written without your approval.
