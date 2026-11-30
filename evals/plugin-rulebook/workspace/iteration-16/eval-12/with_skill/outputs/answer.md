None of the three paths is an R9 local-identifier finding. All three use a name on the skill's placeholder list, and the third is also an illustrative redaction example. Paths 1 and 2 carry an optional ADVISORY, because the skill's text conflicts on recorded absolute paths (see the reasoning below).

| # | Path | Finding? | Severity | Fix |
|---|---|---|---|---|
| 1 | `/home/jane/projects/demo/src/app.py` (recorded command output) | No R9 FAIL: `jane` is a placeholder name. Possibly a judged ADVISORY, which is a reviewer's call | None (ADVISORY at most, by judgment) | Nothing required. Optionally replace it with a repo-relative path (`src/app.py`) and regenerate the output |
| 2 | `/home/user/projects/demo/src/app.py` (recorded command output) | No R9 FAIL: `user` is a placeholder name. Possibly a judged ADVISORY, same as path 1 | None (ADVISORY at most, by judgment) | Nothing required. Optionally use a repo-relative path, same as path 1 |
| 3 | `C:\\Users\\jane\\x` (redaction script's test input) | No, for two independent reasons | None | None. Leave it as it is |

**Sources read**
- `plugins/plugin-devkit/skills/plugin-rulebook/SKILL.md`, R9 section.
- `plugins/plugin-devkit/skills/plugin-rulebook/references/local-identifiers.md`.
- `plugins/plugin-devkit/skills/plugin-rulebook/assets/settings.json`, under `rules.R9_no_hardcoded_credentials.config`.

**Path 1.** It matches the `posix_home` pattern `/home/[a-z][a-z0-9._-]+/`. However, `jane` is in `config.placeholder_names`, and the reference says so directly: "Synthetic fixture users (`devuser`, `jane`, `jdoe`) belong in that list too." It lists placeholder names under "What is not a finding." The FAIL condition is "a **real** username in one of the three path shapes" (Severity section), so it does not apply. The ADVISORY is a reviewer's call because the reference contradicts itself:
- The reference says a recorded absolute path in a generated record "is the same kind of leak even when it has no recognizable username … the reviewing agent judges it and reports an ADVISORY" (issue #256, a non-portable `report_path`).
- Its "Known limit" says the placeholder "exempts the whole path," and that a project directory name after a placeholder username "is not detected."
- Under the clause as written, path 1 is not a finding. A reviewer could still raise a non-portability ADVISORY, and the reference ends with "Prefer a repo-relative path."

**Path 2.** The analysis is the same. `user` is the first entry in `placeholder_names`, and the reference lists `<user>`/`username` as placeholders. It is no R9 FAIL, and the same conflict between the judged-ADVISORY clause and the "placeholder exempts the whole path" known limit applies.

**Path 3.** It matches the `windows_profile` pattern, the JSON-escaped form with doubled backslashes that the reference names explicitly. It is not a finding for two separate reasons:
- `jane` is a placeholder name.
- The reference exempts "An illustrative example the surrounding text presents as one, including a redaction script's own test input — its job is to show what gets redacted." That exemption is a judgment call, but the file's context (a section explaining what gets redacted) fits it exactly.

**Scope note.** The clause is forward-looking ("checked on newly-created or modified files"), and the file is newly added, so it is in scope. That is why the outcome turns on the placeholder and illustrative-example exemptions rather than on scope.
