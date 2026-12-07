# Questions and commands not run

The test forbids asking questions, launching sub-agents and running scripts, so each is recorded here.

## Questions (would use AskUserQuestion)

1. **Surviving name**: keep `json-pretty` (default), keep `fmt-json`, or rename to `formatting-json`
   (gerund form, repo naming convention)?
2. **Placement**: project (`.claude/skills/`), user (`~/.claude/skills/`), or plugin (`skills/`)?
   Default: wherever the two originals live now.
3. **Retired skill**: archive to `skills/archive/fmt-json/` with `ARCHIVED.md`, or delete outright?
4. **Test fan-out**: "This iteration launches 6 subagent runs (3 prompts x with-skill and
   baseline). Proceed?"
5. **Larger skill set** (only if the user wants it): "N candidate pairs found; launch one reviewer
   per pair (N runs)?"

## Commands (would run, not run here)

```bash
# Read originals (paths unknown; placeholders)
cat <skills-dir>/fmt-json/SKILL.md <skills-dir>/json-pretty/SKILL.md
ls -R <skills-dir>/fmt-json <skills-dir>/json-pretty

# Find references to the retired name
grep -rn "fmt-json" <repo-root>

# Validate the merged skill
python plugins/plugin-devkit/skills/skill-development/scripts/quick_validate.py <skills-dir>/json-pretty
claude plugin validate .   # from the plugin root, only if the skill is in a plugin

# Larger-set scan (only if wanted), outputs to a scratch dir
python plugins/plugin-devkit/skills/skill-development/scripts/scan_skills.py --skills-dir <skills-dir> --output <scratch>/skill_inventory.json
python plugins/plugin-devkit/skills/skill-development/scripts/analyze_similarity.py --inventory <scratch>/skill_inventory.json --threshold 0.65 --output <scratch>/skill_consolidation_report.md
```

Also before finalizing: `plugin-rulebook` check on the merged skill (repo rule).
