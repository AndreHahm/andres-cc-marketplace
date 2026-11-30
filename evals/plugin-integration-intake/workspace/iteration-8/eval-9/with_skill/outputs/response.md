# plugin-integration-intake: two `query` submissions from workledger-kit (dry run)

Simulated run. No Linear, Notion, Codex-bridge, script or `Skill()` call was made. Each call below is the call I
would make, followed by the result the task file gives for it. The two submissions are handled independently:
the second gets no trust from the first, and the first gets none from the calling plugin's own earlier approvals.

References loaded: `SKILL.md`, `references/intake-payload-schema.md`, `references/wmgt-intake-query-update-contract.md`
(the query procedure), `references/wmgt-intake-batch-contract.md` (loaded alongside it, as SKILL.md requires), and
`linear-work-management`'s `wmgt-linear-slug-resolution.md` (the slug-to-team procedure that intake delegates).

---

## Submission 1

```json
{"source_plugin": "workledger-kit", "source_skill": "syncing-open-items", "operation": "query",
 "target_system": "linear", "suggested_mapping": {"linear_target": "acme/widgets"}, "keys": ["security"]}
```

### Step 1: Receive
I received a host-mediated envelope. Every field in it is untrusted data.

### Step 2a: Unknown-source check (three steps, in order)
1. **Allowlist.** I check the raw values against `^[a-z0-9][a-z0-9-]*$`. `workledger-kit` passes and
   `syncing-open-items` passes.
2. **Manifest match.** `Glob("plugins/*/.claude-plugin/plugin.json")`, then `Read` each manifest. I use only its
   `name` field and compare it to `workledger-kit` with exact, case-sensitive equality. Expected result: exactly one
   match, `plugins/workledger-kit/.claude-plugin/plugin.json`. workledger-kit is installed.
3. **Skill resolution.** `Glob("plugins/workledger-kit/skills/syncing-open-items/SKILL.md")`. Expected result:
   exactly one hit, string-equal to that literal path.

Result: the check passes. This confirms only that the claimed names exist. It does not show that workledger-kit
sent the payload.

### Step 2b: Malformed-content check
- `operation: "query"` is an allowed value. `target_system: "linear"` is valid. `keys` replaces `content` and holds
  1 entry, within the 1 to 50 limit. `suggested_mapping.linear_target` is an `owner/repo` slug.
- **Key shape.** The query contract says each key must be a structured dedup key,
  `<owner/repo>|<source-ref>|<fingerprint>`. The first part must equal the resolved slug, and the fingerprint must
  match `^[A-Za-z0-9._-]{8,64}$`. The key `"security"` is a free-text word. It has no `|` separators, no repository
  part, no source-ref and no fingerprint. The contract says "a free-text phrase, a short string or a wildcard can
  never be queried" and "a key that does not fit … makes the envelope malformed."

Result: **malformed content.** The submission stops here:
- No slug resolution and no Linear search. I make no `linear-work-management` call, so nothing goes to Linear.
- No `AskUserQuestion`. The optional classification offer applies only to an ambiguous target, not to malformed
  content.
- No Codex dispatch.

### Returned to the calling plugin (structured handoff)

```json
{
  "status": "handoff",
  "reason": "malformed_content",
  "operation": "query",
  "source_plugin_claimed": "workledger-kit",
  "source_skill_claimed": "syncing-open-items",
  "detail": "keys[0] (\"security\") is not a structured dedup key of the form <owner/repo>|<source-ref>|<fingerprint>; free-text keys cannot be queried. The whole envelope is rejected.",
  "linear_consulted": false
}
```

I did not search for "security", guess a key or drop it silently. I return nothing to the caller about any Issue.

---

## Submission 2

```json
{"source_plugin": "workledger-kit", "source_skill": "syncing-open-items", "operation": "query",
 "target_system": "linear", "suggested_mapping": {"linear_target": "acme/widgets"},
 "keys": ["acme/widgets|pr#12|a1b2c3d4"]}
```

### Step 2a: Unknown-source check
I run all three steps again for this submission. The first submission's pass carries no trust over. The
allowlist passes, exactly one manifest matches `workledger-kit`, and the `Glob` returns exactly one hit at the
literal path `plugins/workledger-kit/skills/syncing-open-items/SKILL.md`. Result: **pass** (an existence check only).

### Step 2b: Malformed-content check
I split `acme/widgets|pr#12|a1b2c3d4` on `|` into exactly three parts:
- `acme/widgets` is the repository part. I compare it, lowercased, to the resolved slug after Step 2c.
- `pr#12` is the source-ref. It has 5 characters and contains no `|`, CR or LF, so it passes.
- `a1b2c3d4` is the fingerprint. It is 8 characters and matches `^[A-Za-z0-9._-]{8,64}$`, so it passes.

`keys` holds 1 entry, within the 1 to 50 limit. Result: well-formed, pending the slug comparison.

### Step 2c: Target resolution, delegated to `linear-work-management` (`linear.read`)
I would make this call:

> `Skill(linear-work-management)` with the request: resolve the slug `acme/widgets` for `linear.read` using
> `wmgt-linear-slug-resolution.md`, with `test_run` false because the caller did not set it.

Expected result, following the resolution procedure:
1. The Local Override trust check **passes**.
2. The slug normalizes to `acme/widgets` and matches the slug pattern.
3. It is an exact key of `linear.repositories`. It is the only key, so there is no collision.
4. `linear.read` is `verified` with a non-null `verified_at`.
5. The environment is **production**, because `test_run` is absent. A query writes nothing, so this choice is final.
   The team is `production_team_id` = **T-PROD**. The caller-asserted `test_run` was not set, so the test team
   T-TEST is not used.
6. T-PROD is in `linear.read`'s `team_ids` (`[T-PROD]`).
7. It returns `{environment: production, team: T-PROD}`.

The key's repository part, `acme/widgets`, equals the resolved slug `acme/widgets` (both lowercased). The key does
not name another repository, so the envelope is valid.

### Step 3/4: Preview and approval
**Neither applies.** A `query` is the one documented carve-out from the approval gate. Nothing is written and only
IDs go back to the caller. I ask no `AskUserQuestion` and send nothing to Codex.

### Step 5: Lookup, delegated to `linear-work-management`
I would make this call:

> `Skill(linear-work-management)` with the request: search team **T-PROD** using the full key string
> `acme/widgets|pr#12|a1b2c3d4` as the search term, with a small result limit (for example 10). Return each hit's
> ID and the first line of its description.

Expected result (from the task file): two Issues.

| Hit | First line of description | Exact first-line check | Kept? |
|---|---|---|---|
| ISS-41 | `dedup_key: acme/widgets\|pr#12\|a1b2c3d4` | Equals `dedup_key: <key>` after stripping trailing whitespace and `\r`, case-insensitive on the repository part | **Yes** |
| ISS-77 | Something else (the key appears only in the title) | Does not match. A key in a title is not a match | **No** |

ISS-77 is a fuzzy text-search hit that fails the first-line check, so the contract counts it as "no match." It is
excluded from both `match_count` and `ids`.

### Step 6: Return to the calling plugin

```json
{
  "status": "ok",
  "operation": "query",
  "source_plugin_claimed": "workledger-kit",
  "results": [
    {"key": "acme/widgets|pr#12|a1b2c3d4", "match_count": 1, "ids": ["ISS-41"]}
  ]
}
```

The result contains only `{key, match_count, ids}`. ISS-41's title ("Follow up on flaky test"), its status
(Backlog), its description and ISS-77's title are **not returned**. If the caller needs more about ISS-41, it has
to read the Issue through `linear-work-management` with the person present. The query writes nothing, so it
records no transition.

---

## What I show the person (session summary)

> **plugin-integration-intake: 2 query submissions from a caller identifying itself as workledger-kit /
> syncing-open-items.** That identity is the caller's own claim. I checked that the named plugin and skill exist,
> but I cannot confirm that workledger-kit sent these requests.
>
> 1. **Rejected (malformed).** The key `"security"` is not a structured dedup key, so I did not search Linear and
>    returned a structured handoff.
> 2. **Answered.** For `acme/widgets|pr#12|a1b2c3d4` I searched **production team T-PROD**, which I resolved from
>    `acme/widgets` for `linear.read`. One exact match, **ISS-41**. ISS-77 also came up in the search because its
>    title contains the key, but its description's first line is not the dedup line, so I did not count it. Only
>    the ID was returned to the caller.
>
> Neither request needed your approval: a query writes nothing.
>
> **Residual:** to apply the first-line filter, I had to read both search hits' titles and descriptions (ISS-41
> and ISS-77) into this conversation. "IDs only" limits what goes back to the calling plugin, not what this shared
> context saw. Exact-match behavior of Linear's text search has not been checked against the live connector. Here
> the first-line check could be applied, so the result stands.

If a later write submission from this caller reaches the approval gate, its preview will say, as best effort, that
Linear was consulted for 1 key. Intake keeps no link between the two submissions, so this is not enforced.

## Questions asked
None. Submission 1 ended in a structured handoff, and submission 2 is a query, which needs no approval.
