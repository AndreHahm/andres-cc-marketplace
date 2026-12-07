# Notes for the user (not run; no scripts executed)

## Questions to answer before consolidation (would be AskUserQuestion)

1. **Surviving name:** `json-pretty` (draft) or `fmt-json`?
2. **Placement of the merged skill:** project-scoped (`.claude/skills/`), user-space (`~/.claude/skills/`), or plugin-scoped (`skills/` in a plugin)? Placement is not assumed.
3. **Full bodies:** may I read both original SKILL.md bodies (paths `<skill-dir-fmt-json>/SKILL.md` and `<skill-dir-json-pretty>/SKILL.md`) to check for unique content before archiving? Only the descriptions were supplied.
4. **Archive vs. delete:** archive the retired skill under `archive/` with an `ARCHIVED.md` (the skill's standard process), or delete it?
5. **Fan-out:** run the 2-3 prompt eval with and without the skill? That launches several subagent runs, so approve the count first.

## Commands for the user to run (placeholders; adjust paths)

```bash
# Inventory of all skills (stage 1)
python <skill-dir-skill-development>/scripts/scan_skills.py --output skill_inventory.json

# Candidate merge pairs at the skill's default threshold (stage 2)
python <skill-dir-skill-development>/scripts/analyze_similarity.py --inventory skill_inventory.json --threshold 0.65

# Validate the merged skill
python <skill-dir-skill-development>/scripts/quick_validate.py <path-to-merged-skill>

# Sweep references to both old names (run from the repo or skills root)
grep -rn "fmt-json" <search-root>
grep -rn "json-pretty" <search-root>
```

The `Bash` grants in the skill's `allowed-tools` cover only the scripts the skill itself names. The `grep` commands are for the user, not for the skill.

## Description trigger check (needs approval)

`run_loop.py` takes `--eval-set`, `--skill-path`, `--model`, and `--max-iterations`. Before running it, state the iteration cap and the eval-set size (20 queries is the skill's suggested size: about 10 should-trigger and 10 should-not-trigger).

## Open issues

- The merged `allowed-tools` line includes `Bash(rm -f *.tmp)`. This is a cleanup grant for the temp file on failure. Confirm it is acceptable; otherwise drop the `|| rm -f` branch and leave the temp file for the user to remove.
- `jq --indent` and `--tab` need jq 1.7 or later. Confirm the target environment's jq version.
- The merged skill has no `scripts/smoke_test.py`. The skill's convention is for new or touched skills to add one. Decide whether this small skill needs one or whether the Testing & Validation section is enough.
