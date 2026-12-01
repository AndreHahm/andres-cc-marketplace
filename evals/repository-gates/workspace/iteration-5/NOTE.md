# iteration-5 (2026-12-01): eval 5, wrapper refusal

New eval 5 for security review pass 2's m6: a refusal by `wmgt_gh_api_readonly.py` itself must be reported as
"discovery unavailable", never "no gates". Run plan-only on claude-opus-5-5 by a fresh agent reading the worktree's
SKILL.md, `with_skill` only, no baseline arm; graded by the author, who wrote the fix. 4/4 assertions.
