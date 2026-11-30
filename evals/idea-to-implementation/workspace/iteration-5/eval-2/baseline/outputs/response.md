# Adopt the read-only mirror design for promptlibrary-kit: planned tracked work

## What I did

- Used only the source material in the task. I did not read or search any files, and I made no Linear, Notion, MCP, connector, or script calls.
- Checked the accepted decision (Notion `dec-plk-mirror`, Accepted 2026-11-20) against the Linear snapshot in the task. The Linear project `promptlibrary-kit hardening` (PRJ-41, In Progress, team PLK) exists, and no Issue covers the mirror yet.

## Work to track (not yet created)

Create one Linear Issue in team PLK, under project PRJ-41, titled along the lines of "promptlibrary-kit: implement read-only prompt mirror". It should carry the three implementation items from the decision as its checklist:

1. Add a mirror sync script that refreshes the plugin copy from the canonical prompt store.
2. Block writes to the mirror path.
3. Document the mirror in the plugin README.

Scope notes for the Issue body:

- Out of scope: migrating existing user prompts into the canonical store. The decision defers this to a later decision, so it should get its own Issue or stay deferred, not be folded into this one.
- Open question: whether the mirror refresh runs on a schedule. The decision leaves this unresolved, so the Issue should record it as an open question rather than pick an answer.

Link the new Issue back to `dec-plk-mirror`. The decision's `linear-link` field is empty, so after the Issue exists, fill that field with the Issue's URL. That is a Notion write, so it should happen only once the Issue is created.

## Questions for the user

The schedule question is a real fork, so I would ask the user before implementing the refresh behavior, not decide it myself. Options:

- On-demand only: the sync script runs when someone invokes it.
- Scheduled: a recurring run, with the interval to be chosen.
- Triggered by a change to the canonical store.
- Defer the decision and build the script first.

This run is non-interactive, so I did not ask. The question is recorded here for the user to answer.

## Writes I would make

- Linear: create the PLK Issue under PRJ-41, with the checklist above and the open questions.
- Notion: set `dec-plk-mirror`'s `linear-link` to the new Issue's URL, after the Issue is created.

No repository files should change as part of tracking this. The implementation itself is a separate piece of work to start later, through the normal branch and PR flow.

## Not done

- No Linear Issue was created.
- No Notion field was updated.
- No repository files were read or written.
