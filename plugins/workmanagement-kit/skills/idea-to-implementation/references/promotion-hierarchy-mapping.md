# Promotion Hierarchy Mapping

How Notion knowledge types typically map onto Linear hierarchy levels when promoted via
`idea-to-implementation`. These are starting points, not fixed rules — the actual proposed
hierarchy always depends on what the source record and the user's own answers imply, never a
mechanical lookup from this table.

## Typical Mappings

| Notion source | Typical Linear target | Notes |
|---|---|---|
| Idea | A single Issue, or a small Project with a few Issues | Most Ideas are scoped narrowly enough for one Issue; propose a Project only when the Idea clearly implies multiple independent pieces of work |
| Accepted Decision | Usually an Issue (the decision's follow-through action) | A Decision that itself doesn't imply new work (e.g. "we will not pursue X") produces no Linear promotion at all |
| Proposed Goal | A structured handoff for the Linear Goal (and any Roadmap placement), plus the Projects/Issues its initiatives imply | `linear-work-management` has no connector tool for Goal or Roadmap, so the preview lists them for the user to create in Linear; never substitute a Project for the Goal. A Roadmap placement still needs the user to say which Roadmap (or a new one) — never guess |

## Worked Examples of Ambiguous Cases

**An Idea that implies ongoing work, not a bounded task.** ("We should regularly review X.") This
doesn't map cleanly to a single Issue — present this ambiguity to the user directly and ask
whether they want a recurring-review Issue, a standing Project, or to defer promotion until the
idea is more concrete.

**A Decision that supersedes an already-promoted Idea's Linear work.** If the Decision reverses or
supersedes an Idea that already has linked Linear Issues, the promotion preview must show the
existing linked work and ask explicitly whether to close/cancel it, not silently leave it running
alongside the new Decision's own implications.

**A proposed Goal with no clear Roadmap fit.** Ask which Roadmap it belongs to, or whether it needs a
new one, rather than picking the most-recently-created one by default — a Roadmap placement is a
material scope decision, not a formality. The answer goes into the structured handoff; neither the
Goal nor the Roadmap is written by this skill.
