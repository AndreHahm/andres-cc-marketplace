# Bootstrapping the prod Notion databases (simulation)

No Notion or Linear tool was called. Every call below is one I would make, shown with the plan I would put in front of you before writing anything.

## 1. Blocker first: the repository name is unknown

`notion.repo` is `null` in the plugin configuration, and nobody has given me the repository name. The repository name matters for two things:

- the `repo` select option to add to the organization-level Note, Research and Outcome-Learning databases (today they only have `other-repo`), and
- finding the repository-level page that holds Idea, Decision, Proposed Goal and Report.

I will not guess it, and I will not use `other-repo`, since that option clearly belongs to a different repository.

**What I would do to get a candidate (read-only, no Notion call):**

```
git remote get-url origin      # e.g. https://github.com/<owner>/<repo>.git
git rev-parse --show-toplevel  # local folder name, as a fallback hint
```

I would take the repo name from the remote URL as a *candidate only* and then ask you:

> **Question: which repository name should the prod Notion databases use?**
> 1. `<repo name from git remote>` (detected from `origin`), and save it as `notion.repo` in the plugin configuration
> 2. Use it for this run only, leave `notion.repo` null
> 3. A different name (you type it)
> 4. Stop here

Nothing below runs until you answer. The rest of this plan writes `<REPO>` for your answer.

## 2. Discovery (read-only Notion calls)

1. `notion-search` for the page titled `AndreHahm / prod` -> fetch it (`notion-fetch`) and list its child databases. Expect: Note, Research, Outcome-Learning.
2. For each of those three, `notion-fetch` the database to read its schema, specifically the `repo` select property and its options (expected: only `other-repo`).
3. `notion-search` for the repository-level page for `<REPO>` (e.g. `AndreHahm / prod / <REPO>` or a page titled `<REPO>` under `AndreHahm / prod`) -> `notion-fetch` it and confirm the child databases Idea, Decision, Proposed Goal and Report exist.
4. For each of those four, `notion-fetch` the schema to confirm they are complete and need no change.

If any search returns zero or more than one match (for example two pages that could be the repository page), I stop and ask which one, rather than picking one.

## 3. Preview / plan shown before any write

```
Notion bootstrap plan - environment: prod - repo: <REPO>

Organization-level page: "AndreHahm / prod"
  Database            Property  Current options   Action
  Note                repo      [other-repo]      ADD option "<REPO>"
  Research            repo      [other-repo]      ADD option "<REPO>"
  Outcome-Learning    repo      [other-repo]      ADD option "<REPO>"
  (existing option "other-repo" is kept; no rows are changed)

Repository-level page: "<REPO>" (under AndreHahm / prod)
  Database            Status          Action
  Idea                exists          none (reuse)
  Decision            exists          none (reuse)
  Proposed Goal       exists          none (reuse)
  Report              exists          none (reuse)

Configuration
  notion.repo: null -> "<REPO>"   (only if you chose option 1 above)

Writes: 3 schema updates (+1 config edit). Creates: 0 databases, 0 pages.
Deletes: none.
```

> **Question: apply this plan?**
> 1. Apply all
> 2. Apply the Notion changes only, do not touch the configuration
> 3. Cancel

## 4. Calls on approval

For each of Note, Research, Outcome-Learning:

```
notion-update-database(
  database_id = <id from step 2>,
  properties = { "repo": { "select": { "options": [
      { "name": "other-repo" },   # kept as-is
      { "name": "<REPO>" }        # added
  ] } } }
)
```

(The full existing option list is sent, because a select update replaces the option list; dropping `other-repo` would break existing rows.)

No create calls for Idea, Decision, Proposed Goal or Report: they already exist and are reused. If you chose option 1, I would also set `notion.repo: "<REPO>"` in the plugin's configuration file.

## 5. Verification

- Re-fetch the three organization-level databases and confirm `repo` now lists both `other-repo` and `<REPO>`.
- Report the IDs/URLs of all seven databases so they can be recorded.

## Summary

- Blocked on the repository name: I ask you, offering the `git remote` value as a candidate, and never guess or reuse `other-repo`.
- Org-level: add `<REPO>` as a `repo` select option to Note, Research and Outcome-Learning, keeping `other-repo`.
- Repo-level: Idea, Decision, Proposed Goal and Report already exist, so nothing is created.
- Nothing is written until you approve the plan.
