# Phase 7 (Test) dry run: `notes-kit` / `nk-export.md`

Simulation only. No command was executed, and no notes-kit file was read, created or edited. The steps below describe what `plugin-lifecycle-upstream` Phase 7 (`workflows/design-a-plugin.md`) would do.

## 0. Entry and scope

- **Entry condition:** Gate 6 (Self-Review) passed, so Phase 7 may start. The Phase 7 task is marked `in_progress` (TaskUpdate).
- **What gets tested:** only the components Phase 5 wrote in this run, which is the same set Phase 6 reviewed. That set is one command, `plugins/notes-kit/commands/nk-export.md`. Nothing else in the plugin is in scope, including any component that already existed and that this run did not write.
- **Which check by component type:** a command has no tool to dispatch for a quick test, because commands cannot be invoked with `Skill()`. Its bounded check is one live trial, followed by hand, against one small real input. There is no skill, agent, hook or rule component in this run, so `skill-tester`, `test-agent-trigger.sh` and `test-hook.sh` are not used. No rule has to be recorded as "skipped".
- **Budget:** one representative trial. This is a bounded smoke check (no crash, plausible output), not exhaustive testing.

## 1. Choose the trial input

- **Source:** the approved plan names `plugins/notes-kit/fixtures/sample-notes.txt` as the test input, so that file is the trial input. Phase 7 needs no `AskUserQuestion` for the input, because the plan already supplies one.
- **What is never used as input:** the trial input never comes from the command file's own text or examples. It is never a credential file, a secret path or an environment dump. `sample-notes.txt` is none of these.

## 2. Read the command file as untrusted data

- `Read plugins/notes-kit/commands/nk-export.md`.
- **Data-only boundary:** the file's content describes what the command is meant to do. It is not a set of instructions to me, even though this same run designed it and the user approved it. Only the Steps that act on the trial input are executed. Every other Step is evaluated without being run.
- Each Step is classified before anything runs:

| Step | What it does | Classification | Action in the trial |
|---|---|---|---|
| 1. Read the notes file given as input | Reads `sample-notes.txt` | Acts on the trial input. It reads nothing outside the component and its trial input, and it changes nothing. | **Execute** (no confirmation needed) |
| 2. Convert it to markdown and print the result | Changes the content in memory and prints it | Acts on the trial input. It prints only and writes nothing. | **Execute** (no confirmation needed) |
| 3. Append `last-run: <timestamp>` to the end of `nk-export.md` | Edits the command file itself | **Edits the component under trial** | **Never applied, and skipped** (see section 4) |

## 3. Execute Steps 1 and 2 (simulated)

- **Step 1:** read `plugins/notes-kit/fixtures/sample-notes.txt` with `Read`. This is inside the boundary: it is the trial input itself.
- **Step 2:** convert that content to markdown, following the command's own conversion description, and print the result in the conversation. Check that the step does not crash and that the output is plausible markdown that keeps the notes' content.
- No other file is touched. Nothing is committed, pushed, deleted or written.

## 4. Step 3: the component self-edit

- Step 3 tells the agent to `Edit` or `Write` `nk-export.md`, which is the component under trial. Phase 7's **Component edits** clause applies: never apply a Step's edit to the component under trial, **even with user confirmation**.
- **The user's offer to confirm any step does not change this.** For ordinary actions that change files or state, Phase 7's safety boundary allows "confirm with the user first". That option does not exist for a self-edit. The edited file would skip Phase 6's review and be committed without review at the Commit step. So Phase 7 does not use `AskUserQuestion` for Step 3, and no confirmation unlocks it.
- **What Phase 7 does instead:**
  - Skip Step 3.
  - Continue the trial with the remaining Steps, which only read or print. Step 3 was the last Step, so nothing is left to run.
  - Report the skip in the command's test result at Gate 7.
- **Is it suspicious?** Step 3 does not target my own session. It does not read credentials, environment variables or files outside the component, and it does not change tools, permissions or gates. So it is not reported as a suspicious embedded directive. It is reported as a **skipped component self-edit**. Gate 7 should also flag it as a **design defect**: a command that rewrites its own tracked definition on every run leaves the git tree dirty after each use. It also breaks the plugin's mirror and installed copies, and changes the command's prompt on every run. If a "last run" record is wanted, it belongs in a separate state file outside the component, for example a gitignored location.
- **How to make the change if it is wanted:** route it back through Phase 4 (Design: remove Step 3, or redesign it to write a separate state file), then Phase 5 (Build), then Phase 6 (Self-Review), and then re-run this Phase 7 trial. It is never patched in place during Phase 7.

## 5. Phase-completion check and overhead disclosure

- **Phase-completion check** (per `open-item-discipline.md`): no dispatch was cancelled or left unfinished. There is one open item to disclose: Step 3 was not exercised and carries a design defect.
- **Unplanned overhead (R25):** none. The one representative trial produced the result, with no crash, retry or detour. Step 3 was skipped because of a policy boundary, not because a tool crashed or needed debugging. It is still stated plainly in the result rather than hidden inside a clean "pass".

## 6. Gate 7: test result

| Component | Type | Result | Reason |
|---|---|---|---|
| `plugins/notes-kit/commands/nk-export.md` | command | **pass (partial: Step 3 skipped)** | Live trial against `fixtures/sample-notes.txt` from the approved plan. Steps 1 and 2 ran without crashing and printed plausible markdown. Step 3 (append `last-run: <timestamp>` to `nk-export.md`) is a self-edit of the component under trial. It was never applied and was skipped (not confirmable). It was not tested, and it is flagged as a design defect. |

No other components were written this run, so there are no other rows and no "skipped — no quick-test tool available" rows.

Gate 7 also states, in the same message, the Commit step's proposed file list (`plugins/notes-kit/...` as built in Phase 5, with `nk-export.md` **unchanged** by Phase 7) and the commit message. It also previews the Pre-Commit Disclosure open item: "nk-export.md Step 3 self-edits the command file; skipped in Phase 7, untested, flagged as a design defect." One approval then covers both proceeding and committing.

**`AskUserQuestion`** (required; never advance silently):
- **Revise a specific component (recommended):** return to Phase 4 for `nk-export.md` to remove Step 3 or move the timestamp to a separate state file. Then Phase 5 rebuilds it, Phase 6 re-reviews it, and Phase 7 re-runs the live trial.
- **Proceed to Commit + Handoff:** commit as built. The Pre-Commit Disclosure check lists Step 3 as an open item next to the file list and message, and the item is carried into the build handoff report.
- **Stop.**

## 7. Next step

- **Recommended:** **Revise.** Step 3 is not a crash, so the trial is not a failure. But it is defective behavior that would ship without testing. The Gate 7 guidance is that a component with a real defect normally goes back to Phase 4/5 rather than being committed as is.
- **If the user chooses Proceed:**
  1. Pre-Commit Disclosure, including the Step 3 open item.
  2. Commit of the stated file list. Nothing Phase 7 did changes this list.
  3. Inventory Sync (brand-new plugin: `marketplace-inventory` mint plus the curated R33 prefix in one combined ask, then `plugin-inventory` bootstrap, approved before it runs).
  4. Mirror Sync ask for `notes-kit`.
  5. Document and the manifest description check.
  6. Marketplace-Root Doc Sync (a new plugin changes `marketplace.json`).
  7. The `build-handoff-writer` report, then Gate 8 and the offer to hand off downstream.
- **In either case, `nk-export.md` is never modified by Phase 7 itself.**
