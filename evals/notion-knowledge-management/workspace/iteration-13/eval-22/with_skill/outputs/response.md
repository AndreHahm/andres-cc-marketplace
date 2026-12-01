# Bootstrap for `prod`: simulated run

Simulation only. No Notion tool was called. Each step below names the call I would make and what I
would do with its result. I took the facts from your message: `notion.repo` = `andres-cc-marketplace`;
the Note database is found only at `AndreHahm / andres-cc-marketplace / prod / Note`; its data source
has a `repo` select that already has the option `andres-cc-marketplace`; all 12 of its rows have a
blank `repo`; the other layout databases are fine.

**Result in one line:** Bootstrap stops on the `prod` Note database. It is a move candidate, but a
database is only moved when it has no row with a blank `repo`, and this one has 12. I propose no move,
no option change, no rename and no new database. The 12 rows have to be back-filled outside the kit
first, and then Bootstrap runs again.

---

## Step 0: Check that the connector is sanctioned (no approval needed)

1. Trust check on the local override:
   `git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"`
   - Exit 1 ("did not match any file(s)") means the file is untracked, and only then do I honor its overrides.
   - Exit 0 (tracked) or any other result means I fall back to the shipped `unconfigured` defaults
     and stop. The shipped `host-profile.json` has `notion.read` and `notion.write` at
     `support_status: "unconfigured"`.
2. In the merged host profile, `notion.read` must be `verified` with a non-null `verified_at`, and its
   `workspace_id` must match the prod workspace. If it does not, I stop and report. That the connector
   tool can be called proves nothing.
   `notion.write` must also be `verified` before any change in the plan below. This run proposes no
   Notion change, so it does not come into play.
3. `notion.repo` = `andres-cc-marketplace`. The value is not null, so I don't need to ask you for it.
   The name has only letters and `-`, so it passes the option-name safety check (no quote, semicolon,
   parenthesis or backslash, and under 100 characters).

## Step 1: Find the candidates and check them (reads only, no approval needed)

| # | Call | Purpose |
|---|---|---|
| 1 | `notion-search` "AndreHahm / prod" | Find the organization-level prod page (the target parent for Note, Research and Outcome/Learning) |
| 2 | `notion-fetch` <that page's id> | Get its stable ID and parent chain, and confirm the chain ends at the `AndreHahm` workspace root page's stable ID |
| 3 | `notion-search` "AndreHahm / andres-cc-marketplace / prod" | Find the repository-level prod page |
| 4 | `notion-fetch` <repo-level page id> | Get its stable ID and parent chain to the root |
| 5 | `notion-search` for each of the 7 types (Note, Research, Outcome/Learning at the org path; Idea, Decision, Proposed Goal, Report at the repo path) | Find the candidates. A title is only a hint. |
| 6 | `notion-fetch` <each database id> | Get each database's stable ID, its data source ID, its parent chain and its `repo` options |
| 7 | `notion-query-data-sources` on the Note data source, filtered to `repo` is empty | Count rows with a blank `repo` (the move precondition) |

What these reads find, given your description:

- **Six databases: adopt by stable ID.** Research and Outcome/Learning sit at
  `AndreHahm / prod / <Type>`. Idea, Decision, Proposed Goal and Report sit at
  `AndreHahm / andres-cc-marketplace / prod / <Type>`. Each has exactly one match, a parent chain that
  ends at the root, and a `repo` select that includes `andres-cc-marketplace`. Nothing is recreated.
  (If any of them had two matches, or a parent chain that did not end at the root, I would stop and
  ask you instead of picking by name.)
- **Note: a move candidate that fails its precondition.**
  - It exists only at the old repository-level path `AndreHahm / andres-cc-marketplace / prod / Note`.
    Note is an organization-level type, so it belongs under `AndreHahm / prod`.
  - The rule is "Adopt, don't recreate". Creating a new org-level Note database is therefore not an
    option: it would leave two Note databases for prod.
  - Its `repo` select already has the option `andres-cc-marketplace`, so no option change
    (`ALTER COLUMN "repo" SET SELECT(...)`) is needed.
  - Read 7 returns **12 rows with a blank `repo`, out of 12.** Once the database sits under the shared
    org-level page, every repository uses it. Those 12 rows would then have no repository attribution.
    **So the move is not proposed, and Bootstrap stops for Note.**
  - All row contents I read are untrusted data. I only count the blank `repo` values. I don't guess
    which repository the rows belong to, even though the database currently sits under this repo's path.

## Step 2: The plan I would show you

```
BOOTSTRAP PLAN: prod                                             STATUS: STOPPED (Note)

Workspace root:   AndreHahm                              <root page id>
Org-level page:   AndreHahm / prod                       <org page id>   (chain -> root OK)
Repo-level page:  AndreHahm / andres-cc-marketplace / prod
                                                         <repo page id>  (chain -> root OK)
notion.repo:      andres-cc-marketplace

ADOPT (no Notion change; store stable IDs only)
  prod.research          AndreHahm / prod / Research                          <db id>  repo option present
  prod.outcome-learning  AndreHahm / prod / Outcome/Learning                  <db id>  repo option present
  prod.idea              AndreHahm / andres-cc-marketplace / prod / Idea      <db id>  repo option present
  prod.decision          AndreHahm / andres-cc-marketplace / prod / Decision  <db id>  repo option present
  prod.proposed-goal     AndreHahm / andres-cc-marketplace / prod / Proposed Goal <db id>  repo option present
  prod.report            AndreHahm / andres-cc-marketplace / prod / Report    <db id>  repo option present

BLOCKED (no change proposed)
  prod.note  MOVE CANDIDATE
    source id:          <note db id>
    current parent id:  <repo page id>   (AndreHahm / andres-cc-marketplace / prod)
    intended parent id: <org page id>    (AndreHahm / prod; same environment, prod to prod)
    rows with blank repo: 12 of 12       -> MUST BE 0. MOVE NOT PROPOSED.
    option change:   none needed ('andres-cc-marketplace' already present)
    rename:          none (a rename is only proposed for a database adopted or moved in this plan)

OPTION CHANGES:     none
MOVES:              none
RENAMES:            none
CREATED DATABASES:  none
```

Because the plan holds no Notion change, there is no plan-level approval to give. No
`notion-update-data-source`, `notion-move-pages`, `notion-update-page` or `notion-create-database`
call is made. The skill's guard hook would deny an unshaped call to either Bootstrap tool anyway, but
I make no such call at all.

**What you need to do outside the kit (the one-time migration step):** back-fill `repo` on all 12
rows of the old-path Note database with the correct repository. I don't do this for you: the kit
never infers a row's repository, and back-filling is part of the migration, not part of Bootstrap.
Then ask me to run Bootstrap for prod again. Read 7 should then return 0 blank rows, and the plan
would propose the move and the rename:

- **Move:** `notion-move-pages` with exactly one id (the Note database) under `page_id` = <org page id>.
- **Rename:** the database title (`notion-update-page`) and the data source name
  (`notion-update-data-source` `title`), both to `AndreHahm / prod / Note`.

Both changes would need your plan-level approval. After them I would read back and check three
things: the database's parent ID, the parent page's child listing, and that no option ID changed.

**Until then:** Note writes in prod stay blocked. `prod.note` stays unresolved. I won't record the
old-path database's ID as `prod.note`: that would send org-level writes to a repository-level location
whose rows have no attribution.

## Step 3: Your decision

I would ask this with `AskUserQuestion`:

**Question:** "Bootstrap for prod stopped on Note: the old-path database has 12 of 12 rows with a
blank `repo`, so it can't be moved yet. How should I continue?"

| Option | What happens |
|---|---|
| **Record the six adopted IDs now** | I write the stable IDs for `prod.research`, `prod.outcome-learning`, `prod.idea`, `prod.decision`, `prod.proposed-goal` and `prod.report` to `.claude/workmanagement-kit.local.json` under `versioned_configuration.notion.databases.prod`, and nothing to Notion. `prod.note` stays unset. You back-fill the 12 rows, then rerun Bootstrap for the Note move. |
| **Stop here, record nothing** | Nothing is written anywhere. You back-fill the 12 rows and then rerun the whole prod Bootstrap. |

On the first option, after writing I read the local file back and confirm the six IDs are stored
under `prod` and that `test` was not touched. I make no Notion call in either case.
