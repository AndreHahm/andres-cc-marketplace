# Intake Query and Update Contract

The `query` and `update` values of the envelope's `operation` field. Both are Linear only. Target resolution goes
through `linear-work-management`. An update's submission file lives at `<scratchpad>/wmgt-intake/<batch-id>.json` in the
session scratchpad (never in a repository) and is hashed with `${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_batch_hash.py hash
<file>`; this file states the rules specific to query and update; the shared approval, chunking, purge and pre-hash label rules are loaded alongside it by SKILL.md. Like the batch
path, this is prose-enforced: the limits below narrow what a calling plugin can do, they do not authenticate it.

## Query (read-only, structured dedup key, IDs only)

A caller asks whether Linear already holds a record, for deduplication. It is one of two reads a calling plugin can
cause without a live approval; the other is an update's pre-approval read by Issue ID (Update, below). The query is
deliberately narrow: it can confirm that a key it already knows exists, within the resolved team, and it cannot
browse.

- Envelope: `operation: "query"`, `keys` (array of 1 to 50 strings) in place of `content`/`records`, and `suggested_mapping.linear_target` as an `owner/repo` slug (plus optional `test_run`).
- **Each key must be a structured dedup key** of the form `<owner/repo>|<source-ref>|<fingerprint>`, where the first part equals the **resolved** slug (both lowercased before comparing, since workledger-kit stores the repository as given), `<source-ref>` is 1 to 100 characters with no `|`, CR or LF (workledger-kit allows any other character there, including spaces and non-ASCII paths), and `<fingerprint>` matches `^[A-Za-z0-9._-]{8,64}$` (workledger-kit's own fingerprint is 8 hex characters). A key that does not fit, or whose first part is a different repository, makes the envelope malformed. A free-text phrase, a short string or a wildcard can never be queried.
- Resolve the slug through `linear-work-management` for `linear.read` (that skill owns the procedure). Nothing is written, so a query uses the caller's `test_run` to pick the environment. Query needs `linear.read` `verified` with a non-null `verified_at`.
- **No live approval**, because nothing is written.
- Run the lookup through `linear-work-management`: search the resolved team using the **full key string as the search term** with a small result limit, then keep a result **only if the first line of its description is `dedup_key: <key>`** (compared after stripping trailing whitespace and `\r`, as workledger-kit's own reader does, and case-insensitively on the repository part; the tracking-line shape is in its `wlgr-open-item-format.md`). A key in a title, a comment or later in the description is not a match, and a fuzzy search hit that fails this check is "no match".
- Return, per key: `{key, match_count, ids}`. `ids` holds at most 3 stable Issue IDs. **No titles, descriptions, statuses or any other field are returned**; a caller that needs more reads the Issue through `linear-work-management` with the user present.
- State in a later approval preview, on a best-effort basis, that Linear was consulted and for how many keys. Intake keeps no link between a query and a later separate submission, so this is not enforced.

**What this does not guarantee.** The filter runs in the model, so every search hit's title and description enters
the conversation context the calling plugin shares; "IDs only" limits what is returned to the caller, not what the
shared context saw. A caller picks its own `linear_target`, so it can query any repository mapped in
`linear.repositories` whose team is in `linear.read`'s `team_ids`; `source_plugin` is unauthenticated and does not
limit this. `match_count` reveals only how many exact-key duplicates exist.

Exact-match behavior of Linear's text search has not been verified against the live connector. The first-line check
is what makes the match exact; if it cannot be applied, treat the result as "no match" and say so.

## Update (hash-bound, same gate as a write)

A caller asks to change existing Issues. It is a write, so it takes the full approval and the hash binding.

- Envelope: `operation: "update"`, `records` array of 1 to 1000, each exactly `{id, set}` where `id` is a stable Linear Issue ID and `set` holds only these fields from `linear-work-management`'s Issue table: `title`, `status`, `labels`, `priority`, `owner`, `due_date`, `pr_link` (labels in `set.labels` must already exist on the team, as in the batch contract's pre-hash step). Any other key in a record or in `set` makes the envelope malformed, including a caller-supplied `before` (the snapshot always comes from intake's own read), `team`, `dependencies`, `cycle`, the accumulating arrays `disposition-history`, `open-item-source` and `git-github-evidence`, and **`description`**.
- `description` is not updatable here, because an Issue's description holds its tracking line and evidence block. Description edits stay a direct request to `linear-work-management` with the user present.
- **`due_date`** is a `YYYY-MM-DD` calendar date, written to the Issue's `dueDate`; it can be set or changed here, not cleared. Linear has no writable completed date, so a caller recording a pull request may put its merge or close date there. Setting it does not close the Issue, and the closed-state rule below is unchanged. It replaces an existing deadline, which this path cannot restore to empty.
- **`pr_link`** is one GitHub pull request URL, `https://github.com/<owner>/<repo>/pull/<number>` with nothing after the number, whose repository equals the resolved slug (case-insensitive). The script refuses any other URL, so a caller can never attach an arbitrary link, and the link title is derived, never caller-supplied. Its `before` is null when the Issue has no attachment with that URL (compared case-insensitively), else the same URL. Take it from a `get_issue` read that returned `attachments`; if the read returned no such field, stop with a structured handoff rather than assume null. The field binds the repository, not the pull request: the script does not check that the PR exists or belongs to this Issue, and the person's review of the preview is the control for that. **The link cannot be removed through the connector** (links are append-only), and whether Linear's GitHub automation reacts to a link added this way, including by changing the Issue's status, is unverified. The preview says both in bold when any record sets `pr_link` (batch contract, Approval). The write-time rules are in `linear-work-management`'s `linear-entity-fields.md`, Issue table, `pr-link`.
- Resolve the slug through `linear-work-management` for `linear.write` (the same reference). The caller's `test_run` picks the environment only as intake builds the submission file; the delegated write then takes the environment only from that file.
- **Scope check per record:** read each Issue through `linear-work-management` and confirm it belongs to the resolved team. An Issue in any other team is rejected as out of scope; an update never moves an Issue between teams.
- **Snapshot:** put each record's current `title` (as read by intake, never caller-supplied) and its current values for the fields in `set` into the submission file as `before`, so the hash binds what the person saw. The preview shows, for every record, the Issue's title, its ID and a before/after of the changed fields.
- **Closed states are refused.** An update whose `set.status` resolves to a completed or canceled workflow state (as the team's own workflow marks it, read through `linear-work-management`) makes the envelope malformed: closure semantics belong to `merge-to-completion`, and a single approve-all question cannot confirm a closure separately.
- Approval is one `AskUserQuestion` for the whole set, bound to the hash of a submission file kept in the session scratchpad (with a fresh `batch_id` inside it). Every chunk of at most 25 records is written only from the Linear skill's own `wmgt_batch_hash.py chunk` output. A resume is a new submission with a new `batch_id` and a fresh approval. The scratch files are purged per the batch contract's "Chunked, resumable writes", step 5 (a reject or a stopped batch included). The batch contract holds the full procedure.
- **Re-check before each write:** re-read the Issue immediately before writing it and confirm it still belongs to the resolved team. If it does not, or any `before` value (title included) no longer matches, do not write that record; report it as a conflict and carry on with the others. Linear has no conditional write, so a change landing between the re-read and the write is an accepted residual race.
- Read back each written Issue and report the result per record.
- **Pre-approval reads (disclosed):** intake reads every Issue the caller names by ID, before any approval, to scope-check it and take the `before` snapshot. A caller can therefore pull any Issue readable under `linear.read` into the shared context, including an Issue in another team, which the scope check rejects only after its text has been read. This is wider than a query: a query needs an exact key and stays within the resolved team, while an update reads by ID, so it works as a browse path for any ID the caller knows, up to the 1000-record limit. Whether the connector limits a by-ID read to `linear.read`'s `team_ids` is unverified.

## Not in this contract

Clearing a due date, links other than a pull request in the resolved repository, due dates or PR links on create, description edits, Report page-content blocks and Notion
batches. Callers needing them keep their plan-mode fallback (see workledger-kit's dependency notes).
