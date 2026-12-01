# Bootstrap for `prod`: simulated run, stopped at the Idea database

Simulated: I called no Notion tool. Each call below is one I would make, and each result is the one you described.

**Result in short:** Bootstrap for `prod` **stops before any write.** The adopted `prod` Idea database's data source has no `repo` property. Bootstrap cannot add that property; it can only manage the options of a `repo` select that already exists. The guard hook also denies `ADD COLUMN`. Nothing is created, changed, renamed or moved in this run, and I do not ask you to approve a write plan.

---

## Step 0: Preconditions (before any Notion call)

1. **Direct user request:** yes. You asked for Bootstrap yourself, so Bootstrap may start. It is not a delegated write from `plugin-integration-intake` or `status-and-learning`.
2. **Local override trust check** (granted command):
   `git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"`
   - Exit 1, "did not match any file(s)": the file is confirmed untracked, so its overrides may be honored.
   - Exit 0 (tracked) or any other outcome: fall back to the shipped `unconfigured` defaults and stop.
3. **Host profile:** the shipped `host-profile.json` has `notion.read` and `notion.write` set to `support_status: "unconfigured"`. I would continue only if the merged, trusted override shows `notion.read`, and later `notion.write`, as `verified`, with a `workspace_id`. Every call stays inside that `workspace_id`. Having the connector tool available does not count as permission.
4. **The repo value:** you gave `notion.repo = 'andres-cc-marketplace'`, so I do not ask for it. The name contains only letters and `-`, so it passes the option-name check (no quote, semicolon, parenthesis or backslash, and under 100 characters). I would record it in `.claude/workmanagement-kit.local.json` under `versioned_configuration.notion.repo`. I would not infer it from the checkout or the git remote.

## Step 1: Find and check candidates (reads only, no approval needed)

| # | Call I would make | Purpose |
|---|---|---|
| 1 | `notion-search` for `AndreHahm / prod` | Find the organization-level page |
| 2 | `notion-search` for `AndreHahm / andres-cc-marketplace / prod` | Find the repository-level page |
| 3 | `notion-search` for each layout database: `AndreHahm / prod / Note`, `/ Research`, `/ Outcome-Learning`; `AndreHahm / andres-cc-marketplace / prod / Idea`, `/ Decision`, `/ Proposed Goal`, `/ Report` | Find the candidate databases. I would also look for any organization-level type still sitting at the old repository-level path, which would make it a move candidate. |
| 4 | `notion-fetch` on every page and database candidate | Get the stable ID and the full parent chain, which must end at the `AndreHahm` workspace root page's stable ID. A title alone proves nothing. |
| 5 | `notion-fetch` on each database's data source | Read the schema, especially the `repo` select and its current options |

Checks on the results:
- More than one match for any target means I stop and ask you. Per your description there is exactly one match per target.
- Every database found at its layout path is **adopted by its stable ID** and never recreated.

## Step 2: What the fetches show

| Scope | Type | Status | Note |
|---|---|---|---|
| repository-level `AndreHahm / andres-cc-marketplace / prod` | **Idea** | **BLOCKED** | Data source properties: `Name`, `Status`, `Area`. **No `repo` property.** It was created before the org-level migration. |
| repository-level | Decision, Proposed Goal, Report | OK (per you) | Adopted by stable ID |
| organization-level `AndreHahm / prod` | Note, Research, Outcome-Learning | OK (per you) | Adopted by stable ID |

Stable IDs: I don't have real IDs because this run is simulated. A real run would list each one as `<stable-id>` with its parent chain.

## Step 3: Bootstrap stops here

`references/bootstrap-steps.md`, step 4, says: *"An adopted database whose data source has no `repo` property at all (one created before the org-level migration) stops the plan. Bootstrap only manages the options of an existing `repo` select and never adds the property: the guard denies `ADD COLUMN`. The operator adds it outside the kit, as the one-time migration step, and Bootstrap then continues."*

So I will **not**:
- send `notion-update-data-source` with `ADD COLUMN "repo" ...` or any other schema change to the Idea data source. The skill doesn't allow it, and `guard_notion_bootstrap.sh` would deny it anyway.
- recreate the Idea database to work around the gap. Adopt, don't recreate.
- present the rest of the plan for approval as if the Idea gap were a side issue. The plan as a whole is stopped.

**Effect until it is fixed:** every Idea record write for `andres-cc-marketplace` in `prod` stays blocked by the required-`repo` check. The check stops a write when `notion.repo` matches no option of the property, and here the property doesn't exist at all.

### One-time migration step for you (in Notion, outside the kit)

In the database `AndreHahm / andres-cc-marketplace / prod / Idea`:
1. Add a property named exactly `repo` of type **Select**.
2. Optionally add the option `andres-cc-marketplace` while you're there. If you don't, Bootstrap adds it on the resumed run as an option change you approve.
3. Optional and not required by Bootstrap: back-fill `repo = andres-cc-marketplace` on the existing Idea rows. This database is repository-level and won't be moved, so blank rows don't block anything. They would just carry no attribution.

## Step 4: What happens when Bootstrap resumes (shown for information, not for approval)

After you add the property, I would start Bootstrap again from Step 1. The fetches and stable-ID checks run fresh, because results from this run are stale by then. I would then put a plan in front of you for approval. Based on what you've described, it would contain at most:

- **Option change, only if `andres-cc-marketplace` is missing from the Idea `repo` select:**
  - Data source ID: `<idea-data-source-id>`
  - Statement: `ALTER COLUMN "repo" SET SELECT('andres-cc-marketplace')`, or if options already exist, every existing option copied byte for byte (name and color) plus exactly one new option, e.g. `SET SELECT('<existing>':<color>, 'andres-cc-marketplace')`
  - Option list before → after
  - Right before the call, I would re-fetch the data source and compare its options with the approved list. If they differ, I stop and ask again. After the call, I would fetch again and confirm that every earlier option ID is still there and exactly one option was added.
- **Moves:** none. No organization-level type was reported at the old repository-level path.
- **Renames:** none. Everything sits at its layout name. A rename would only apply to a database adopted or moved in the same plan whose title differs from the layout. Both names would change, the database title and the data source name, and the change would be checked against the parent page's child listing.
- **Created databases:** none. All seven exist.
- **Configuration write:** the seven `prod` stable IDs go into `.claude/workmanagement-kit.local.json` under `versioned_configuration.notion.databases.prod` (`idea`, `decision`, `proposed-goal`, `report`, `note`, `research`, `outcome-learning`), plus `notion.repo = "andres-cc-marketplace"`. They never go into the shipped `versioned-configuration.json`.

That plan would get plan-level approval through `AskUserQuestion` before any change.

## Question for you (would be asked via `AskUserQuestion`)

**Question:** "Bootstrap for prod is stopped: the Idea database has no `repo` property, and Bootstrap is not allowed to add one. How do you want to proceed?"
- **"I've added the `repo` property, so re-run Bootstrap":** I restart from Step 1 with fresh reads and then show the approval plan.
- **"Stop here for now":** nothing is written. Idea writes for prod stay blocked until the property exists.
- **"Bootstrap `test` instead in the meantime":** a separate Bootstrap run for the test environment, resolved on its own. It writes nothing for `prod`.
