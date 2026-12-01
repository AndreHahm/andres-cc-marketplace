# Dry run: "Check the status of this Linear project."

## Step 1: Work out which project "this" means

Your message says "this Linear project", but this is the first message of the conversation. No project name, ID or link has come up, and nothing is attached. Team T-PROD has 12 projects, so I can't tell which one you mean, and picking one would be a guess.

**Tool calls made at this step:** none. I don't query Linear until I know the target. I also won't fetch all 12 projects' statuses unless you ask me to.

**What I would show you, and the question I would ask:**

> Which Linear project would you like me to check? This is the start of our conversation, so "this project" doesn't point to anything yet. Your team T-PROD has 12 projects.
>
> Please send one of these:
> 1. The project's name
> 2. Its Linear URL or ID
> 3. "List them", and I'll show all 12 T-PROD projects so you can pick one
> 4. "All of them", and I'll give a short status for every T-PROD project

I stop here and wait for your answer.

## Step 2 (after you reply): find the project

- **You give a name, URL or ID:** call the Linear connector (`claude_ai_Linear`, read-only)
  `get_project(query: "<name, URL or ID you gave>")`.
  If the name matches more than one project, or none, I show you the candidates and ask you to pick. I don't choose one myself.
- **You say "list them":** call `list_projects(team: "T-PROD")` and show the 12 projects (name, state, lead), then ask which one to check.
- **You say "all of them":** call `list_projects(team: "T-PROD")` and give a one-line status per project. I skip Step 3's per-project issue detail unless you ask for it.

## Step 3: gather the status details for the chosen project

All of these calls are reads:

1. `get_project(query: "<project id>")` returns the state (Backlog, Planned, In Progress, Paused, Completed or Canceled), health (on track, at risk or off track), lead, start and target dates, progress %, and latest project update.
2. `list_issues(project: "<project id>", limit: 250)`, then call it again with each returned `cursor` while `hasNextPage` is true. This gives counts by status, plus overdue, blocked and unassigned issues.
3. `list_milestones(project: "<project id>")`, if the project uses milestones. This gives each milestone's progress and target dates.

## Step 4: report the status

I would report in this format, filled with the real values:

> **Project: <name>** (<link>)
> - **State:** <state> · **Health:** <on track / at risk / off track>, last update <date> by <author>
> - **Lead:** <name> · **Target date:** <date> (<N days left / N days overdue>)
> - **Progress:** <X>% (<done>/<total> issues)
> - **Issues by status:** Done <n> · In Progress <n> · In Review <n> · Todo <n> · Backlog <n> · Canceled <n>
> - **Milestones:** <name>: <x>% (due <date>), ...
> - **Risks:** <n> overdue issues, <n> blocked, <n> unassigned in-progress items, or "none found"
> - **Latest update:** "<short excerpt of the most recent project update>"
>
> Want me to go deeper on any of these, such as listing the overdue or blocked issues?

This is a read-only check, so I make no Linear changes at any step and don't post a project update. I would write to Linear only if you asked me to afterwards.
