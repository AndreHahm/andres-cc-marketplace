# Recording the decision: move transition history export to a background job

This is a simulation. I have not called any Notion or Linear tool. Below are the calls I would make, the preview I would show you, and the questions I need answered first.

## 1. What I know and what I don't

- **The decision:** the transition history export moves from synchronous (in-request) execution to a background job.
- **Configuration:** `notion.repo` is `null`, the shipped default, and nothing overrides it. So no Notion destination (decisions database or parent page) is configured for this plugin.
- **What follows:** I can't write the decision to Notion without a destination. I won't guess one by picking the first "Decisions" database that a search returns. A wrong guess would put a record in someone else's workspace area. I'll show the preview and ask where it should go.

## 2. Calls I would make (none have been run)

1. **Find candidate destinations (read only).**
   `notion-search` with query `"Decisions"` (and `"ADR"` / `"Decision log"`), filtered to databases. This gives you real options to choose from. It writes nothing.
2. **Check for duplicates (read only).**
   `notion-search` with query `"transition history export background job"`. If a matching decision record already exists, I'll offer to update it instead of creating a second one.
3. **Optional, Linear context (read only).**
   `list_issues` with query `"transition history export"`. This finds the issue that drove the decision, so the record can link to it. Nothing is created or changed in Linear.
4. **After you approve the preview and choose a destination (write).**
   `notion-create-pages`, with the parent set to the database or page you chose and the properties and body shown below. If you'd rather not choose a destination yet, I would create a private draft (`creation_mode: "draft"`) and give you the link so you can move it later.
5. **Optional follow-up (write, only if you ask).**
   - Add a Linear comment on the related issue that links to the new Notion decision page.
   - Persist `notion.repo` in the plugin's local configuration so future decisions go to the same place without asking. I would not change configuration on my own.

## 3. Preview of the decision record

> **Title:** Move transition history export to a background job
>
> | Property | Value |
> |---|---|
> | Type | Decision |
> | Status | Accepted |
> | Date | 2026-12-01 |
> | Decided by | *(you: please confirm)* |
> | Related work | *(Linear issue, if one is found in step 3)* |
> | Area | Transition history / export |
>
> **Context**
> The transition history export currently runs synchronously within the user's request. *(Please confirm or supply the driver: for example, timeouts on large histories, request latency, or load on the web tier.)*
>
> **Decision**
> Run the transition history export as a background job. The request enqueues the export and returns at once. The job builds the export file asynchronously, and the user is notified or can download it when it's ready.
>
> **Consequences**
> - Long exports no longer block or time out the request.
> - New moving parts: job queue and worker, job status tracking, and retry and failure handling.
> - UX change: the export is no longer immediate, so a "your export is being prepared" state and a completion notification or download link are needed.
> - Generated export files need a storage location and a retention or expiry policy.
>
> **Alternatives considered**
> *(None given. Add them if any were discussed, for example raising timeouts or paginating or streaming the export.)*

## 4. Questions before anything is written

1. **Destination:** `notion.repo` is null, so where should this decision live? You can choose one of the decision databases found in step 1, give me a specific page or database URL, or have me create a private draft for you to move later.
2. **Context and rationale:** what drove the decision, and were alternatives considered? The preview uses placeholders until you tell me.
3. **Decided by / related issue:** who made the call, and is there a Linear issue I should link to?
4. **Remember the destination?** Should I also set `notion.repo` in the plugin's local configuration so future decisions go there automatically? I'll leave it null unless you say so.

Once you answer 1 (and optionally 2 to 4), I'll make the `notion-create-pages` call with the confirmed content and send you the link.
