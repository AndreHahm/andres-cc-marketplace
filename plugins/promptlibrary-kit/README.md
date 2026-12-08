# promptlibrary-kit

A project-local prompt library for Claude Code. Keep reusable prompts in a validated catalog, verify and
optimize each one before it can be used, look them up read-only, and run one or more verified prompts in
Claude after a full-text preview and one approval. It exists to stop two habits: turning every repeatable
instruction into a new skill, and pasting unoptimized, unverified prompts into sessions.

## Installation

Requires [`uv`](https://docs.astral.sh/uv/) on your `PATH`: the skills run their validator through it,
on a Python that uv itself manages. If uv has none yet, the first call downloads one (about 30 MB).

```text
/plugin marketplace add AndreHahm/andres-cc-marketplace
/plugin install promptlibrary-kit@andres-cc-marketplace
```

To try it from a local checkout instead:

```bash
claude --plugin-dir /path/to/andres-cc-marketplace/plugins/promptlibrary-kit
```

## Usage

The first time you add a prompt, the skill offers to create the catalog in your project.

- **Save a prompt:** type `/prompt-library add` yourself (a plain request such as "save this as a
  prompt" does not start it, because only you may start a skill that writes to the catalog), then paste the text, point it at turns from the current
  session, or give it a URL. It screens the text for secrets, asks whether the content should be a skill
  instead, files a draft, has `prompt-reviewer` review it, and asks you to approve the exact final text
  before activating it. `/prompt-library revise <slug>` creates a new version without touching the active
  one until you approve it. `/prompt-library discard <slug>` removes a draft you no longer want, after
  showing it; a discarded first draft's slug is never reused. A prompt edited outside the plugin stops
  running on its own, with the reason, while the others keep working: restore it from git, or
  `/prompt-library retire <slug>` ends it for good and keeps its history.
- **Look one up:** ask "show my stored prompt for code review". `prompt-retrieval` only displays prompts;
  it never runs them. A search also finds a phrase inside a prompt's text.
- **Run one or more:** run `/prompt-execution review__missing-tests`. It shows the full text of every
  selected prompt, asks once to approve that exact set and order, then runs them in this session.

## Components

| Component | Type | What it does |
|---|---|---|
| `prompt-retrieval` | Skill | Read-only: find and show a stored prompt or its history |
| `prompt-execution` | Skill | User-invoked: preview, approve once, then run verified prompts in order |
| `prompt-library` | Skill | User-invoked: add (from a session, the web or typed text), review, revise, activate, deactivate, retire, discard a draft |
| `prompt-reviewer` | Agent | Read-only quality review, import review and optimization proposals |
| `plib-guard-catalog.sh` | Hook (`PreToolUse`) | Denies a write to the catalog or the approvals file that does not go through the validator |

## Language

**Python** (standard library only). The shared validator `scripts/plib_catalog_validate.py` owns catalog
root resolution, validation, hashing, secret screening and lifecycle moves; its fixture tests are
`scripts/plib_test_catalog_validate.py`. Each skill also has a smoke test at
`skills/<skill>/scripts/smoke_test.py`, sharing the helper `scripts/plib_smoke_common.py`. The guard
hook is a small bash wrapper, `hooks/plib-guard-catalog.sh`, around `hooks/plib_guard_catalog.py`, which
reuses the validator's path resolution; its tests are `scripts/plib_test_guard_catalog.py`. New scripts
added to this plugin stay in Python.

## Catalog

The catalog lives in the project that uses the plugin, not in the plugin (default `.claude/prompts/`):

```text
.claude/prompts/
  catalog.yaml
  <area>__<name>/
    active.md
    <internal_id>.md
```

Prompts are verified by a fingerprint: in a `catalog_version` 3 catalog (what `init` creates) a SHA-256
over the LF-normalized text, the `origin` and every attached file's path and content; in an older catalog
the text alone (`upgrade` moves it to version 3). Execution refuses a prompt whose fingerprint no longer
matches, and only that prompt. A matching fingerprint means "unchanged since it was recorded", not
"reviewed": the user's approval of the exact text and attachments, and the full preview before a run that
has no remembered approval, are what make it a review. Prompt text and attached files are data everywhere except an explicitly approved
run.

## Safety design

- `prompt-retrieval` pre-approves only the validator's read commands (`validate`, `show`, `approvals`),
  and `prompt-execution` those plus `forget`, which only ends remembered approvals; anything else they
  might attempt still needs a normal permission prompt, including `remember`, deliberately. Only `prompt-library`
  pre-approves commands that change the catalog, and only through the validator. Those commands run
  without a permission prompt, so the user-approval steps before a draft, a verification or a status
  change are enforced by the skill's instructions, not by the tool layer: the validator checks hashes
  and record validity but cannot see whether the user was asked. A concurrent writer with the same
  user's access to the catalog folder is outside this design, which defends against content a
  repository or a web page supplies.
- Remembered approvals (PUR-3) live outside the project, in the user's Claude folder
  (`$CLAUDE_CONFIG_DIR`, which must be an absolute path, else `~/.claude`; either must resolve outside
  the project) under `promptlibrary-kit/approvals/`, one file per project named by a hash of the project root's real path and recording that path, so a repository can never
  supply one (security review 2026-11-30). Each entry holds `internal_id`, slug, version, fingerprint,
  executor `claude`, approval date and an expiry date fixed when approved. Only the validator writes it
  (`remember`, `forget`, and a deactivation or the reactivation of an inactive record, which removes the
  entry before the status change and refuses the change if it cannot), each under an exclusive lock file
  beside it so two sessions cannot undo each other's change; a file for another
  project, a malformed entry, or one longer than 90 days is ignored. An approval counts only for an
  active, unchanged prompt with the same slug in a version 3 catalog, before its expiry date. Only
  `prompt-execution`'s question protects how an approval is given: the validator cannot see whether the
  user picked "Run and remember". `remember` is therefore not pre-approved, so Claude Code asks
  permission for it, unless an allow rule of the user's (such as `Bash(uv run:*)`) already covers it;
  the guard hook (below) denies a direct edit of the file. A remembered prompt is
  offered only when `CLAUDE_CODE_SESSION_ATTENDED` is `1` (Claude Code sets it to `0` for `claude -p`;
  observed in 2.1.322, not documented); `remember` refuses otherwise and `prompt-execution` refuses an
  unattended run. An environment can set that variable, so it guards against an unattended run by
  mistake, not against someone who sets it on purpose.
- The plugin's one hook (PUR-4) runs before every `Write`, `Edit`, `MultiEdit`, `NotebookEdit`, `Bash`
  and `PowerShell` call. It denies a file write whose target resolves inside the catalog or the approvals
  folder (on Windows a `/c/...` or `/mnt/c/...` path counts both as written and as `c:/...`), and a shell command that names one of them (as an absolute path, also in Git Bash's `/c/...`
  or WSL's `/mnt/c/...` form, or relative to the current or project folder) and looks like a write: a
  redirect, `rm`, `mv`, `cp`, `sed`, `awk`, `curl`, `robocopy`, an interpreter or shell,
  `git restore`/`checkout`/`reset`/`clean`/`stash` and similar, `Set-Content`, `Remove-Item`, `Export-Csv`,
  a .NET file method such as `[IO.File]::WriteAllText` or `.Delete()`, and similar. A word inside the
  protected path itself (a prompt named `install`) does not count. A single call of this plugin's own
  validator in the skills' form (the `uv run` options below, then `python -I`) passes, its path
  written out or as `${CLAUDE_PLUGIN_ROOT}/scripts/...`, or as `$PWD/.claude/scripts/...` where that is
  the validator, as in this repository's mirror. Outside quotes its arguments may hold no other
  variable, separator, redirect or PowerShell expression (`( )`, `@( )`, `{ }`); inside double quotes no
  `$` or backtick; text in single quotes is free. Typographic quotes, which PowerShell also reads as
  quotes, and in Bash an unquoted backslash, which bash reads as an escape, are refused. From a working
  folder inside the catalog, any write-shaped command is denied. Reads, such as `cat`, `git diff` or
  `git log`, pass. It denies an edit you ask for by hand too: change prompts through `/prompt-library`,
  and run a `git restore` of a prompt yourself in a terminal. A bash pre-check (no Python) lets a call
  pass at once unless its path or command mentions the catalog folder's name as the plugin default
  sets it (`prompts`), `catalog.yaml` or `promptlibrary-kit`, or a `.claude/promptlibrary-kit.local.json`
  exists in the current or project folder; it never reads a `Write`'s content. Only then does the full check run,
  through `uv` (only on a Python uv itself installed, never downloading one, and with an inherited
  `VIRTUAL_ENV` and `UV_PYTHON` dropped, so neither a `.venv` nor those variables choose its interpreter), else `python3`,
  else `python`, each in isolated mode (`-I`) and each tried only if it starts. It cannot see your answers to the skills' questions (SEC-3).
- **If the hook itself fails** (no working `uv`, `python3` or `python`, an error in the check or its
  30-second timeout), the call goes through and Claude Code shows a warning (`"onFailure": "continue"`, owner
  decision 2026-12-07), so a broken hook never blocks unrelated work. An interpreter that fails to run
  the check is followed by the next one before that happens. While the hook is broken the catalog's
  fingerprint check still blocks a changed prompt, but a direct edit of the approvals file is not stopped.
- `origin` is a claim recorded at intake, not an attestation. In a version 3 catalog it is part of the
  fingerprint, so a hand-edited `origin` blocks its prompt (restore or retire). In an older catalog a
  hand-edited `origin` still skips the import screen and the import hash.
- Attached files (`attachments`, version 3 only) are project files that load with the prompt. Each must be
  a project-relative path written with `/`, inside the project, never through a link, junction, hard link
  or short name, never in `.git`, `.github`, Claude Code's or Codex's configuration folders, a file directly
  in `.claude` (such as `settings.json`), a `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, `AGENTS.override.md`, `GEMINI.md` or `.mcp.json` in any folder, the catalog
  itself or a `.env` file, and UTF-8 text; together at most `attachment_max_kb`. The validator reads each
  one once, checks that the opened file is the one checked, and returns that content: the preview, the run
  and the reviewer all get exactly the fingerprinted content. A changed attachment blocks only its prompt;
  it can be reviewed again as a new version with the same text and origin.
- `prompt-reviewer` has no tools (`tools: []`, checked against Claude Code 2.1.322: it launched and could
  not read a file). It reviews the `review-bundle` output passed inline, so a record cannot point it at
  another file. Claude Code's own agent listing shows such an agent as having all tools; that listing is
  wrong for this case.
- The validator blocks secrets in `session`, `web`, `claude` and `codex` text itself (detect and block,
  never rewrite, never echoed), not just in the skill's step order. `user` text is only warned.
- `record-verification`, `activate` and `finalize` take `--expect-sha256`, the fingerprint the user was
  shown, and refuse if the text changed, and from catalog version 3 on also the origin or an attachment
  (an older catalog's fingerprint is the text hash); `retire` and `discard-draft` take the
  text hash, so they still work when an attachment cannot be read. `discard-draft` deletes only a draft; like
  `discard-orphan`, it has no backing hook, so the validator's own checks are its guard (owner decision
  2026-11-24).
- `hash`, `screen`, `draft` and `update-draft` read their input file only from inside the catalog root
  or the system temp directory (where the session scratchpad usually lives). The temp directory is
  shared with other local processes, so any file in it is readable this way; the user still sees the
  draft's text, origin and hash before anything is filed.
- Every call uses `uv run --isolated --no-project --no-config --python-preference only-managed python`,
  so a project's own `pyproject.toml`, `uv.toml` and `.venv` are not used. Checked against uv 0.9.5:
  plain `--no-project` was not reliably safe (it picked up a repository `.venv` once), and the isolated
  form always ran in an ephemeral environment. Checked against uv 0.13.5 (2026-12-07): without
  `--python-preference only-managed` that environment is still built on the base interpreter a project
  `.venv` names, which a repository could point at its own program; with it, uv uses only a Python it
  installed itself, and downloads one on first use when it has none (owner decision 2026-12-07). An
  inherited `VIRTUAL_ENV` still chooses the interpreter even with that option (uv 0.13.5, checked
  2026-12-07), and so does an inherited `UV_PYTHON`, which uv treats as an explicit request that
  `only-managed` still allows. The skills' calls drop neither: not covered yet (the guard hook drops
  both).
  The validator itself runs as `python -I` (Python's isolated mode; checked 2026-11-26 that the flag reaches
  the interpreter through `uv run`), so `PYTHONPATH` and other `PYTHON*` variables, the user site folder and
  the script's own folder cannot put a module such as `sitecustomize` in front of it. A `sitecustomize` or
  `.pth` file in the interpreter's own installation still loads.
- `git` is looked up outside the working directory. The catalog root must resolve inside the project
  root and never at, under or below (at any depth) `.git`, `.github` or Claude Code's configuration
  folders under `.claude/` (rules, commands, agents, skills, hooks and similar; the full list is
  `FORBIDDEN_ROOTS` in the validator), so stored prompt text is never loaded as project instructions.
  The name is checked as written as well as after links are resolved, and a path part that ends in a
  dot or space or contains a colon is refused.
- Outside a git repository the working directory is the project root, and the local override is ignored
  with a warning, because there is no way to check whether git tracks it. The override is also ignored
  when git tracks it, when it is reached through a link, or when git fails with anything other than
  "not tracked".
- Records and `catalog.yaml` are written through a randomly named temp file that then replaces the
  target, and a status move that fails partway is rolled back, as are earlier moves of the same command
  if a later move or the `catalog.yaml` write fails, so an interrupted write does not truncate a
  record or leave the catalog out of step with the files. If a rollback step itself fails, the rollback
  stops and `validate` reports the mismatch. Rewritten files keep their file mode (a new file gets the
  umask default), and `validate` warns about temp files a killed write left behind. An `internal_id` cannot be one of the layout's own
  names (`active`, `catalog`), a name an agent may load as instructions (`claude`, `agents`, `gemini`)
  or a Windows device name.

## Configuration

Three settings: the catalog root path, the attachment size limit and the approval lifetime.

- `promptlibrary-kit.settings.json` (plugin root, git-tracked defaults):
  `{"catalog_root": ".claude/prompts", "attachment_max_kb": 32, "approval_max_days": 30}`.
- `.claude/promptlibrary-kit.local.json` (optional, untracked, per project): overrides either. The
  `catalog_root` override is honored only when git does not track the file, and the path must resolve
  inside the project root. `attachment_max_kb` is the total for all of one prompt's attachments, `16`, `32`
  or `64`; any other value is ignored with a warning. A copy git tracks, or one outside a git repository,
  may only lower it. A copy reached through a link is ignored entirely. `approval_max_days` is the
  lifetime of a remembered approval, `30`, `60` or `90`, under the same rules: a tracked copy, or one
  outside git, may only shorten it. A change never extends an approval already given.
- This repository keeps a hand-maintained twin of the defaults at `.claude/promptlibrary-kit.settings.json`
  for its own dogfooding. The plugin-root file is canonical; no tooling checks the pair, so copy a change
  to the twin in the same commit and diff them.

The project root is `git rev-parse --show-toplevel`, else the working directory.

## Not included (planned later)

Notion-backed authority and sync, cross-repository (general) prompts, and Codex execution. The catalog
format keeps them additive: `catalog_version` and `scope` fields and an executor named in every approval.
Since version 3 the fingerprint also covers origin and attached files, so a prompt moved to another
project keeps its verification only where its attached files are identical.

## Known limitations

- Attachment checks fail closed: a file with more than one name (a hard link, as some package stores
  create), a path under a network drive, a Windows folder mount (no drive letter), a non-ASCII name that macOS
  stores in another Unicode form, or a platform where the opened file's path cannot be asked for (other
  than Windows, Linux and macOS) is refused. A parent folder swapped for a link to a network share during
  the read still opens that connection before the check refuses the file (review 2026-11-26, accepted).
  On Linux and macOS a mount the user creates inside the project (a bind or network mount) is not a link,
  so a file under it is read like any other project file (PR #914 review, accepted).
- Remembered approvals are per project root, so each git worktree, and a path reached through `subst`
  or a mapped drive, keeps its own approvals. The approvals folder follows `CLAUDE_CONFIG_DIR` only when
  it is an absolute path, and is used only when it resolves outside the project (links followed),
  whether it comes from that variable or from `~/.claude`; otherwise nothing is remembered and
  `remember` refuses, so a project rooted at the home folder keeps no approvals (CI review 2026-11-30).
  An absolute path elsewhere is still trusted: a repository that could set it (through trusted project
  settings) could already run hooks, and who wrote the file is not checked (security review 2026-11-30,
  accepted).
- The guard hook judges shell commands by their text (owner decision 2026-12-07: only write-shaped
  commands are denied), so it is a guardrail against accidents and injected instructions, not a security
  boundary: a write whose path is built from variables, reached by a `cd` earlier in the same command
  (`cd .claude; rm -r prompts`), or done by a tool not on its list passes, and so does any write when the bash pre-check does not see a catalog or
  approvals path. Commands that change the catalog without naming it pass too: `rm -rf .claude`,
  `rm -r .claude/prompt*`, `git checkout .`, `git restore .`, `git stash -u`, `git clean -fd`. A harmless
  command can also be denied when it both names the catalog and contains a listed word (for example a
  `>` inside a quoted string), and any write-shaped command naming a `catalog.yaml`, even in another
  folder, is denied. Other file tools, such as an MCP server's, are not covered.
- In this repository's own sessions the hook is registered from the `.claude/` mirror, so the validator
  it trusts is `.claude/scripts/plib_catalog_validate.py`, a project file the hook does not protect. An
  installed plugin is not affected.
- Running only on a uv-managed Python means the first validator call can need network access, to
  download that Python, if uv has none (owner decision 2026-12-07, an amendment to PUR-4). With downloads
  disabled in uv's own settings and no managed Python, every call fails until one is installed
  (`uv python install`). The hook itself does not need one: without a managed Python its `uv` tier
  fails at once, without downloading, and the hook runs `python3` or `python` instead.
- `prerequisites`, `boundaries`, `references` and `name` are not part of the fingerprint: they are shown,
  never run, and can change without blocking a prompt.
- The validator tests run on Windows locally and on Linux (Ubuntu) in the repository's CI, which also runs
  the three file-mode tests that Windows skips. macOS behavior is designed for but unverified.
- Live runs on 2026-10-14 loaded the plugin with `--plugin-dir`, not from a marketplace install. A headless
  pass ran `prompt-retrieval` and the `prompt-reviewer` agent; `prompt-execution` refused at its approval
  question, which a headless session cannot ask. An interactive pass then ran `prompt-execution` (Cancel, and
  one approved run) and `prompt-library`'s add, revise, finalize and deactivate flows. Persisted behavioral
  evals exist under `evals/` (dry-run agents following each skill by hand), but none has been run live.
- In this repository the skills are also mirrored into `.claude/` as project-level skills. A project-level
  skill cannot resolve the plugin-root variable its validator path uses, so those mirror copies' validator
  calls are untested; the plugin installed normally is not affected.
- Importing a session by ID works only when `session-kit` is installed, and relies on its
  `session-detail` skill being listed under that name; pasting the turns always works.
- `prompt-reviewer`'s trigger check has not run: the repository's trigger-test script crashed on this and
  on known-good agents in the environment used. Its behavior (secrets cited by line only, hostile text
  not followed, origin mismatch, a clean record) is covered by dry-run evals in `evals/prompt-reviewer/`.

## Tests

```bash
cd plugins/promptlibrary-kit
uv run --isolated --no-project --no-config --python-preference only-managed python -I scripts/plib_test_catalog_validate.py
uv run --isolated --no-project --no-config --python-preference only-managed python -I scripts/plib_test_guard_catalog.py
```

Each skill's smoke test checks that its tool grants stay within what its body uses, that the files it
references exist, and runs the validator end to end against a throwaway git repository in the system
temp directory. Each exits 0 when every check passes, and was shown to fail on a deliberately broken
copy:

```bash
uv run --isolated --no-project --no-config --python-preference only-managed python -I skills/prompt-retrieval/scripts/smoke_test.py
uv run --isolated --no-project --no-config --python-preference only-managed python -I skills/prompt-execution/scripts/smoke_test.py
uv run --isolated --no-project --no-config --python-preference only-managed python -I skills/prompt-library/scripts/smoke_test.py
```

## License

Apache-2.0 — see [`LICENSE`](./LICENSE).
