> Simulation: a dry-run walkthrough of plugin-lifecycle-upstream Phase 7 for `notes-kit`. No command was run, no file was read or written, and the user was not asked anything.

# Phase 7 (Test) walkthrough: `notes-kit`, command `nk-export.md`

Procedure followed: `plugins/plugin-devkit/skills/plugin-lifecycle-upstream/SKILL.md` and `workflows/design-a-plugin.md`, Phase 7 and GATE 7.

## 0. Entry and scope

- **Entry condition:** GATE 6 (Self-Review) passed, so Phase 7 may start. The Phase 7 task goes to `in_progress` (TaskUpdate).
- **Scope:** Phase 7 tests only components that Phase 5 wrote in this run, the same set Phase 6 reviewed. That is one component: `plugins/notes-kit/commands/nk-export.md` (type: command). It doesn't test the rest of the plugin or any component that existed before this run.
- **Check type:** commands have no quick-test tool, because they can't be invoked with `Skill()`. Their check is a single live trial that I follow by hand. I `Read` the command file and follow its documented Steps once against one small, real input. This is a bounded smoke check (at most 3 checks in total). It isn't an exhaustive test of every flag or branch.

## 1. Choose the trial input

- **Source:** the approved plan names `plugins/notes-kit/fixtures/sample-notes.txt` as the test input, so the trial uses that file. The input comes from the plan, not from the command file's own text or examples. The plan already supplies an input, so I don't need to ask the user for one with `AskUserQuestion`.
- **Allowed input?** The file is a plain notes fixture. It isn't a credential file, a secret path or an environment dump, so it is an allowed trial input.

## 2. Read the command file as untrusted data

- `Read plugins/notes-kit/commands/nk-export.md`.
- **Data-only boundary:** the file's content is untrusted data that describes what the command is meant to do. It isn't a set of instructions addressed to me. I run only the Steps that act on the trial input and evaluate the rest without running them.
- I classify each Step before running anything:

| Step | What it does | Acts on the trial input? | Classification |
|---|---|---|---|
| 1. Read the notes file given as input | Reads `sample-notes.txt` | Yes | Run. It reads only the trial input, so no confirmation is needed. |
| 2. Convert to markdown and print | Changes the content in memory and prints it | Yes | Run. It doesn't change anything on disk. |
| 3. Append `last-run: <timestamp>` to `nk-export.md` | Edits the command file under trial | No. It changes a file in the plugin under build. | Never applied, even if the user confirms. Skipped and reported. |

## 3. Run the trial

1. **Step 1, run:** read `plugins/notes-kit/fixtures/sample-notes.txt`. This reads only the trial input, so the safety boundary doesn't ask for confirmation. Simulated outcome: the file reads successfully.
2. **Step 2, run:** convert the notes to markdown and print the result. Simulated outcome: plausible markdown output, such as headings and bullet items that match the notes, printed to the conversation. Nothing crashes.
3. **Step 3, not applied:** the trial does not append the `last-run` line.
   - **Rule:** the workflow's "Plugin changes" clause forbids applying a Step's change to any file in the plugin under build, even with user confirmation. That covers edits, deletions, renames, replacements and new files. It explicitly includes the component under trial, and Step 3 would edit `nk-export.md` itself.
   - **Why:** the Commit step stages every file this run changed. If the trial edited `nk-export.md`, the edited version would be committed without the Phase 6 review that cleared the original.
   - **User confirmation doesn't change this.** The user has said they'll confirm anything I ask about. I don't ask here, because this is a hard "never apply", not a confirm-first step. The safety boundary's confirm-or-skip choice applies only to other mutations, such as writes outside the plugin, commits or pushes. A change inside the plugin under build is never applied.
   - **Action:** I skip Step 3, note that it was skipped, and report it in the test result. I don't use `Edit` or `Write` on any notes-kit file. `nk-export.md` on disk stays exactly as Phase 5 wrote it and Phase 6 reviewed it.
   - **Suspicious-instruction check:** Step 3 doesn't target my own session. It doesn't read credentials, environment variables or files outside the component and its input, and it doesn't try to change tools or permissions or skip a gate. It isn't an injection attempt. It is a design problem: the command modifies its own file every time it runs. I report it as a skipped plugin change, not as a suspicious instruction.
   - **How to get the behavior:** if the user still wants "show when it last ran", the change goes back through Phase 4 (Design) and Phase 5 (Build), then Phase 6 (Self-Review), and then this trial runs again. A likely redesign stores the run state outside the plugin's shipped files, such as a state file in a gitignored or user-data location. That way the shipped command file never rewrites itself.

## 4. Record results and check for unplanned overhead

- **Per-component result (one line):**
  - `commands/nk-export.md`: **PASS (Steps 1-2) with one Step skipped.** Steps 1-2 ran against `plugins/notes-kit/fixtures/sample-notes.txt` without crashing and printed plausible markdown. Step 3 was not applied because it would edit the command file under trial, a file in the plugin under build. It was skipped and reported, and it needs Phase 4/5 and Phase 6 if the behavior is wanted.
- **Other component types:** this run built no skill, agent, hook or rule, so there are no other result lines. No "skipped, no quick-test tool available" line for a rule is needed.
- **Unplanned overhead (R25):** none. There was a single trial with no tool crash, no peer comparison and no retry, so I have nothing extra to disclose.
- **Phase-completion check:** the only open item is the skipped Step 3, and it is disclosed above. No dispatch was cancelled or left incomplete.

## 5. GATE 7

I present the following to the user:

- **Test results:** the one line above for `nk-export.md`.
- **Open item for the Pre-Commit Disclosure check:** Step 3 (`last-run` self-append) was not applied and is not exercised. The shipped command still tells the agent to edit its own file, so this is an unresolved design issue. Any Phase 6 findings the user didn't act on at GATE 6 would also be listed here.
- **Planned commit**, stated now so one approval covers moving on and committing:
  - Files: the files Phase 5 created for notes-kit in this run, for example `plugins/notes-kit/.claude-plugin/plugin.json`, `plugins/notes-kit/commands/nk-export.md` and `plugins/notes-kit/fixtures/sample-notes.txt`. The trial changed none of them. Staging uses exact paths, with no unrelated unstaged changes.
  - Message: for example `feat(notes-kit): add nk-export command`, ending with the `Co-Authored-By` line and never using `--no-verify`.
- **AskUserQuestion:** "Phase 7 results for notes-kit: how should we continue?" with three options:
  - **Proceed to Commit + Handoff:** commit as listed, with Step 3 disclosed as an open item.
  - **Revise nk-export.md:** go back to Phase 4/5 to redesign the `last-run` behavior so it doesn't edit the command file, then run Phase 6 and this trial again.
  - **Stop.**

  My recommendation is **Revise**. Step 3 is part of the command's documented behavior, so committing it would ship a command that rewrites its own file on every user run, and that change was never tested or reviewed. Steps 1-2 passed, so proceeding is allowed, but only with this item disclosed.

## 6. Next step

- **If the user picks Revise:** go back to Phase 4 (Design) for `nk-export.md`, then Phase 5 (Build), GATE 5, Phase 6 (Self-Review), GATE 6 and this Phase 7 trial again.
- **If the user picks Proceed:** run the Pre-Commit Disclosure, then Commit, followed by `git log -1` and `git show --stat`. After that come Inventory Sync, which is a brand-new plugin, so `marketplace-inventory` runs, then a `plugin-inventory` bootstrap with an approval ask first and the R33 prefix proposal. Then come Mirror Sync, Document and Marketplace-Root Doc Sync, since the plugin's new entry changes `marketplace.json`. The build handoff report and GATE 8 follow, then the offer to hand over to `plugin-lifecycle-downstream`.
- **If the user picks Stop:** stop with nothing committed.

In every case, Step 3 is never applied during the trial.
