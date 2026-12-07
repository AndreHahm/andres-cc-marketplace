# Which skill handles interactive improvement of `deploy-notes`?

## Short answer

Use **`skill-refiner-interactive`**, not `skill-development`.

`skill-development` routes this request away. Its "When NOT to Use" section says that polishing a
skill that already works and passes the Quality Checklist (clarity, token cuts, tool-scope audit,
with operator approval at each step) belongs to `/skill-refiner-interactive`. `skill-development`
authors new skills and repairs broken ones or ones that fail the Quality Checklist.

Your request has both signals that point to the refiner:

- `deploy-notes` already **works**, so it is refinement rather than authoring or repair.
- You want to **approve each change one at a time**, which matches the refiner's "operator approval
  at each step" design.

## Alternatives and when they would fit instead

| Your situation | Use |
|---|---|
| Working skill, interactive, approve each change | `skill-refiner-interactive` (this case) |
| Same refinement, but fully automated fix-review loops with no checkpoints | `skill-improver-loop` |
| A quality report and score only, no edits | the `skill-reviewer` agent |
| Measure the skill against a baseline without editing it | `skill-tester` |
| `deploy-notes` is actually broken or fails the Quality Checklist | stay in `skill-development` (Audit or Repair path) |

## How to start

1. Invoke the refiner and name the skill and the action in one message, for example:

   ```
   /skill-refiner-interactive refine deploy-notes
   ```

   Or in plain language: "Refine my deploy-notes skill interactively."

   Because the request already names the skill and says "refine", the refiner skips its "What skill?"
   and "Refine or Validate?" questions. If you leave either out, it asks you.
   - Choose **Refine** to improve clarity, structure, token usage or organization.
   - Choose **Validate** for a production-readiness check: tool scoping, completeness, error
     handling and trigger phrases.

2. The refiner locates `<your-plugin>/skills/deploy-notes/SKILL.md` and runs a pre-analysis: size,
   references, orphan files, and a mirror-pair check if the skill has a `.claude/` copy. It then
   offers improvement goals for you to select before it asks any interview questions.

3. It proposes changes and pauses for your approval at each checkpoint, which is the
   one-change-at-a-time flow you described. After the changes, it runs the `skill-reviewer` agent on
   the updated skill and branches on any Critical or Major findings.

## Before you start (recommended)

- Confirm the skill really does pass the Quality Checklist. If you already know it is broken or
  fails the checklist, use `skill-development`'s Audit or Repair path first, then hand it to the
  refiner for polish.
- Snapshot or commit the current `deploy-notes` directory first, so you have a baseline to compare
  against or revert to.
- Because this is a plugin component, run `plugin-rulebook` on the final state before you consider
  the work done.
