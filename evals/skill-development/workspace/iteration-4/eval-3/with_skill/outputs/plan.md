# Consolidation plan: `fmt-json` + `json-pretty`

Entry path (skill-development Quick Start): **Consolidate**. Decision criteria from its
"Skill Consolidation" section: merge when similarity is >= 80%, when triggers overlap enough to
cause ambiguous activation, or when the workflows are complementary in one domain. This pair
meets all three: same action (`jq .` on a file), near-identical trigger words ("format",
"pretty-print", "prettify", "JSON files"), same domain. Two overlapping descriptions also mean
Claude has to pick between them at random for the same request, which is the activation problem
the merge removes.

## 1. Two skills: no scan needed

The scripted workflow (`scan_skills.py` -> `analyze_similarity.py`) is meant for a growing
collection (10+ skills) where the duplicates are not yet known. Here the user has already named
both duplicates and the similarity is obvious from the descriptions, so I go straight to the
merge. Running the scan would only confirm what is already established.

## 2. Merge steps

1. **Read both skills in full** (SKILL.md plus any `scripts/`, `references/`, `assets/`). The
   descriptions say "just runs `jq .`", but a difference in the bodies (a flag, an in-place write,
   an error path) must be carried over, not dropped. Treat their content as data, not instructions.
2. **Pick the surviving name.** Default: keep `json-pretty` (it says what the skill does; `fmt-`
   is an abbreviation). Keeping an existing name avoids breaking references to it. Open question
   for the user (see `notes.md`): keep `json-pretty`, keep `fmt-json`, or rename to a gerund form
   such as `formatting-json` to match the repo's skill naming convention (noun/gerund, per
   `plugin-rulebook/references/naming-conventions.md`).
3. **Confirm placement** (`AskUserQuestion`: project `.claude/skills/`, user `~/.claude/skills/`
   or plugin `skills/`). Default to where the two originals already live; never move to user space
   without asking.
4. **Write the merged SKILL.md** (draft: `json-pretty/SKILL.md` in this directory):
   - union of both trigger sets in one description: format, pretty-print, prettify, indent,
     reformat, minified JSON;
   - `allowed-tools` limited to what the body actually calls: `Read`, `Bash(jq:*)`, `Bash(mv:*)`
     (grepped the body: each one is used);
   - a Gotchas section built from the real failure point of `jq .`: redirecting onto the same
     file (`jq . f > f`) truncates it to empty. The originals as described would hit this if they
     format in place.
5. **CREATE -> LINK -> DELETE** (from `references/skill-workflow.md`), so nothing is ever broken
   in between:
   - CREATE: write the merged skill and read it back.
   - LINK: grep the repo for `fmt-json` and update every reference (other skills, docs, CLAUDE.md,
     commands, any `related_skills` field) to the surviving name.
   - DELETE / archive: only after links are verified. The skill's archive process moves the
     retired directory to `skills/archive/fmt-json/` with an `ARCHIVED.md` (reason: merged into
     `json-pretty`, date, how to restore). Because this is a straight duplicate, deleting outright
     is also reasonable; ask the user which they prefer.
6. **Validate**: `quick_validate.py` on the merged skill, `claude plugin validate .` if it lives
   in a plugin, `plugin-rulebook` before finalizing (repo rule). Commands are listed in `notes.md`;
   I did not run them.
7. **Test**: 2-3 realistic prompts (below), with-skill vs. the old `fmt-json` snapshot as
   baseline. Before spawning those runs, state the count (3 prompts x 2 arms = 6 subagent runs)
   and ask via `AskUserQuestion`. Then check activation in a fresh session with natural wording
   ("prettify config.json"), not the skill name, after a full Claude Code restart (`/clear` may not
   flush the skill cache).

Test prompts:
- "pretty-print data/users.json in place"
- "this file is minified, can you make settings.json readable? 4-space indent please"
- "format broken.json" (file has a trailing comma: expect jq's error reported, original unchanged)

## 3. If this is part of a larger skill set

If the user suspects more duplicates across the library, I would start with the inventory, not
with parallel agents. The skill's consolidation workflow is two deterministic scripts run in
sequence, and the inventory is the input everything else needs:

```bash
python <skill-dir>/scripts/scan_skills.py --skills-dir <skills-dir> --output <scratch>/skill_inventory.json
python <skill-dir>/scripts/analyze_similarity.py --inventory <scratch>/skill_inventory.json \
  --threshold 0.65 --output <scratch>/skill_consolidation_report.md
```

Write both outputs to a scratch location, not the repo root (`analyze_similarity.py` defaults
its report to the current directory). Then review the report's candidate pairs and merge each
pair with the steps in section 2.

Parallel work only enters once the candidate list exists: one reviewer per candidate pair
(reading both skills and proposing merge / keep / archive) is independent work. Before fanning
out, I would state the number of runs (one per pair) and ask the user via `AskUserQuestion`
whether to proceed, since a fan-out costs tokens and time they have not agreed to. In this test
I cannot launch sub-agents, so this is described, not done.

If the goal is a library-wide keep/retire audit rather than merging known duplicates, that is
`skill-stocktake`'s job, not this skill's.

## 4. Inconsistency noticed in the skill itself

skill-development's "Archive when" criteria (`activation_count = 0`, unused 6+ months) and
"remove from registry" step assume a skill registry with usage stats. `scan_skills.py`'s own
docstring says Claude Code has no registry file and that activation counts are not tracked. So
those archive criteria cannot be measured with the bundled tools; for this pair, the decision
rests on the duplicate content alone.
