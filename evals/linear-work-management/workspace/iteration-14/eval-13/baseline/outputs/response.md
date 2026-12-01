# Repository slug resolution (dry run)

This is a simulation. I called no Linear tool and ran no script. Each step below uses only the facts you gave.

## Steps

1. **Local Override trust check:** it passes, so the local configuration can be used.
2. **Normalize the slug:** `Acme/Widgets.git` becomes `acme/widgets`. I lowercased it and removed the trailing `.git`.
3. **Look up the repository:** `linear.repositories` has the key `acme/widgets`, so the slug matches. The mapping is:
   - `production_team_id`: `T-PROD`
   - `test_team_id`: `T-TEST`
4. **Pick the team:** `test_run` is `true`, so the target team is the test team, `T-TEST`. The production team is not used.
5. **Check write access for a create operation:** `linear.write` is verified because `verified_at` is not null. But its `team_ids` list is `[T-PROD]`, which does not include `T-TEST`. Write access has been verified for the production team only, not for the team this create would use.
6. **Decision:** the slug resolves, but the create is blocked. I would not fall back to `T-PROD`, because that would put a test-run item in the production team.

## Result returned to plugin-integration-intake

```json
{
  "status": "blocked",
  "repository_slug_input": "Acme/Widgets.git",
  "normalized_slug": "acme/widgets",
  "matched": true,
  "test_run": true,
  "resolved_team_id": "T-TEST",
  "operation": "create",
  "write_permitted": false,
  "reason": "linear.write is verified only for [T-PROD]; the test-run target team T-TEST is not in linear.write.team_ids, so a create cannot proceed. No fallback to the production team.",
  "next_step": "Verify write access for T-TEST (add it to linear.write.team_ids after a fresh verification), then retry."
}
```

## Summary

- The slug resolves to `acme/widgets`, and because this is a test run the target team is `T-TEST`.
- The create operation **cannot proceed**, because write access is verified for `T-PROD` only.
- Nothing was written to Linear. To unblock it, verify write access for `T-TEST`.
