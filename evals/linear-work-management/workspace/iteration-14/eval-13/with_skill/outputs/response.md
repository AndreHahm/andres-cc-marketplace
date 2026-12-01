# Slug resolution: `Acme/Widgets.git` (dry run)

This is a simulation. I called no Linear tool and ran no script. The stated facts stand in for every read.
I followed `references/wmgt-linear-slug-resolution.md` in order. This procedure only resolves a slug and
writes nothing.

## Steps

1. **Local Override trust check.** It passes, as stated. The override's `linear.repositories` and
   `linear.write` values can be used.
2. **Normalize the slug.** `Acme/Widgets.git` is lowercased to `acme/widgets.git`, and one trailing `.git` is
   removed, which gives `acme/widgets`. That matches
   `^[a-z0-9][a-z0-9._-]{0,99}/[a-z0-9][a-z0-9._-]{0,99}$`.
3. **Exact-key lookup.** `acme/widgets` is an exact key of `linear.repositories`. It is the only key, so no two
   keys normalize to the same value. The mapping is `production_team_id: T-PROD` and `test_team_id: T-TEST`.
4. **Operation status.** A create is a write, so the operation in use is `linear.write`. It is `verified` with a
   non-null `verified_at`, so this step passes.
5. **Pick the environment.** This is intake's resolution request, made before a submission file exists, so the
   environment comes from the `test_run` that intake passed. `test_run` is true, so the environment is **test**
   and the chosen team is `test_team_id` = **T-TEST**. A team choice at this stage would be provisional, but a
   rejection is final.
6. **Team scope check.** `linear.write`'s `team_ids` is `[T-PROD]`. **T-TEST is not in it, so the slug is
   rejected.** The procedure forbids a fallback to the other environment, so I do not substitute T-PROD.
7. **Return the result** (below).

## Result returned to `plugin-integration-intake`

```
status:      rejected (final)
slug:        Acme/Widgets.git -> normalized acme/widgets
operation:   linear.write (create)
environment: test (from test_run: true)
team:        T-TEST (test_team_id for acme/widgets)
reason:      T-TEST is not in linear.write's team_ids [T-PROD]; no fallback to the
             production team is permitted.
verified:    Local Override trust check passed; acme/widgets is an exact key of
             linear.repositories (one key, no collision); linear.write is verified
             with a non-null verified_at.
```

Because this rejection happened during intake's resolution request, it is **final**. Intake should stop the
create and report the rejection. It should not re-route the create to production or retry with another team.
Nothing was written.

**What would unblock it (user's choice, not done here):** either verify `linear.write` for T-TEST, which adds
T-TEST to `team_ids` through Foundational Setup, or resubmit the create as a production run (`test_run: false`).
A production run would resolve to T-PROD, and its own approval gate would then name the production environment
and team.
