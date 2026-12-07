# log-triage build notes

Entry path: **Greenfield** ("make a skill for X"). Category: **Data Fetching & Analysis**
(`references/skill-categories.md` §3: helper in `scripts/`, documented workflow).

## Questions the skill would ask, with the assumed answers

1. **Placement** (Phase 2, `AskUserQuestion`: project, user-space or plugin)?
   Assumed: plugin-scoped, `ops-kit/skills/log-triage/`, as the task says. Written under this outputs
   directory instead of a real plugin.
2. **Script language.** ops-kit's declared language is unknown.
   Assumed: Bash for the one helper, since the user named grep and jq and the helper is a thin
   grep/jq/sed/awk pipeline (Bash is on the R24 whitelist). If ops-kit declares Python, the same logic
   ports to a `.py` script that shells out to jq.
3. **Test prompts approval** (Phase 3 step 1): the 3 prompts in `evals/evals.json`.
   Assumed: approved as written.
4. **Eval fan-out** (Phase 3 step 2, "N subagent runs, proceed?").
   Assumed: no. Sub-agents are unavailable in this run; instead the helper was run directly on the
   fixture (results below).
5. **Description optimization loop** (Phase 5, `run_loop.py`, model calls).
   Assumed: no, not in this run. The description is 472 characters, within 80-1024.

## Decisions

- `allowed-tools: Read Grep Bash(bash ${CLAUDE_SKILL_DIR}/scripts/triage.sh *)`: the grep and jq
  calls run inside the script, so no `Bash(grep:*)`/`Bash(jq:*)` grant is needed; each grant is used
  by the body (script in step 2, `Grep` and `Read` in step 3).
- The script is read-only toward the log; its temp files go to `$TMPDIR` and are removed on exit.
- Portability: POSIX ERE without `\b`, `sed -E`, `paste`, `awk`, `sort -t <tab>`; no GNU-only flags,
  so it should run on Linux, macOS and Git Bash. Only verified on Linux here.
- No `scripts/smoke_test.*`: the task asked for one small helper script; the fixture plus the quality
  gates in SKILL.md cover it. Adding one is a reasonable follow-up.
- Not done (outside this run's reach): fetching the current official skill spec, `plugin-rulebook`,
  `claude plugin validate .` (no `plugin.json` here), fresh-session activation test.

## Verification run

- `bash scripts/triage.sh evals/files/sample-app.log 10` → exit 0; header
  `lines: 23 json_lines: 8 json_unparsable: 1 text_errors: 6 json_errors: 5`; ranking: upstream
  timeout 4, cache miss storm 2, db connection refused 2, ValueError 2, out of memory 1.
  `processed 0 errors` and the info entry with `error_count` were not counted.
- Missing file → exit 2 `error: not a readable file`; `top-n` = `x` → exit 2.
- The no-jq branch was not exercised.
- `quick_validate.py` on the skill directory: passed. `evals.json` parses.
