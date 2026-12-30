# Issue tracker: GitHub

This file came with the kit, so the set-up skill is not needed here. Most of it is the GitHub template of Matt Pocock's skills, version 1.3.1 (MIT License, Copyright (c) 2026 Matt Pocock, in `LICENSE-mattpocock-skills.txt` beside this file). The part "Tickets in this repository" is the kit's own, and wins where the two differ.

## Tickets in this repository

The title is the ticket's id, a colon and what will be different when it is done. The id is the next free number after the highest one on the board. The first lines of the body are the fields, one to a line, and then come the need and three headings:

```
QE-298: Say on the page when the help centre was last read

Worker: person (Rahel)
Reviewer: Linh
Accountable: Ines
Risk: low
Size: S
Deliverable: D1
Source: brief

What is needed and for whom, in a few sentences.

## Acceptance criteria
- [ ] ...
- [ ] ...

## Out of scope

## Evidence
```

- **Worker** is `agent-unattended`, `agent-attended`, or `person` with the name, as in `person (Rahel)`. Without the name nobody can tell whether the reviewer is also the worker.
- **Reviewer** and **Accountable** are people of `world/team.md`, by first name. **Risk** is low, medium or high. **Size** is S or M: an L ticket is split before it leaves the backlog.
- **Source** is `brief`, `carry-over`, `finding` or `customer`. A ticket with another source than the brief may leave **Deliverable** empty.
- **Blocked by** is optional, a line such as `Blocked by: QE-296, QE-297` after **Source**. GitHub's own blockers say the same and count first: set them as under **Blocking** below, with issue numbers.
- **The label follows the worker**: `ready-for-agent` for `agent-unattended`, `ready-for-human` for the other two. See `triage-labels.md`.
- **Without a project board the label also decides whether a ticket is Ready.** A ticket that may not start yet then carries `needs-triage` in place of its worker's label, until it may start: one that is not yet written in full, one that has to wait for another, and one that does not fit into its reviewer's week.
- No sub-issues: a ticket names its deliverable in its line. Nobody here uses the issue status that GitHub is trying out: a ticket's status is where its card stands on the project's board. An issue without a card, or with a card that has no status, is read by its label.
- The person who runs this repository decides who builds a ticket and when it is ready. Show the label and the worker of each ticket in any list that you ask them to accept.
- **One ticket, one branch, one pull request.** A ticket that was built is closed by its pull request's line `Closes #<number>`, when a person merges it. Never close such a ticket and never merge.

Issues and specs for this repo live as GitHub issues. Use the `gh` CLI for all operations.

## Conventions

- **Create an issue**: `gh issue create --title "..." --body "..."`. Use a heredoc for multi-line bodies.
- **Read an issue**: `gh issue view <number> --json number,title,body,labels,comments`.
- **List issues**: `gh issue list --state open --json number,title,body,labels,comments --jq '[.[] | {number, title, body, labels: [.labels[].name], comments: [.comments[].body]}]'` with appropriate `--label` and `--state` filters.
- **Make an issue a sub-issue of a parent**: `gh issue create --parent <parent> ...`, or `gh issue edit <parent> --add-sub-issue <child>` afterwards (`gh` 2.94+). Older `gh`: `gh api --method POST repos/<owner>/<repo>/issues/<parent>/sub_issues -F sub_issue_id=<child-db-id>` (database id, as in **Blocking** below). Without sub-issues, put `Part of #<parent>` at the top of the child body.
- **Comment on an issue**: `gh issue comment <number> --body "..."`
- **Apply / remove labels**: `gh issue edit <number> --add-label "..."` / `--remove-label "..."`
- **Close**: a ticket that was built is closed by the merge of its pull request, never by you. Put `Closes #<number>` on a line of its own in the pull request's body, one ticket for each pull request. Close by hand only a ticket that will not be done, with the reason in the comment: `gh issue close <number> --reason "not planned" --comment "..."`, or `--reason duplicate` where another ticket does the same. Without that reason the export counts the ticket as done.

Infer the repo from `git remote -v`; `gh` does this automatically when run inside a clone.

## Pull requests as a triage surface

**PRs as a request surface: no.** _(Set to `yes` if this repo treats external PRs as feature requests; `/triage` reads this flag.)_

When set to `yes`, PRs run through the same labels and states as issues, using the `gh pr` equivalents:

- **Read a PR**: `gh pr view <number> --comments` and `gh pr diff <number>` for the diff.
- **List external PRs for triage**: `gh api --paginate 'repos/{owner}/{repo}/pulls?state=open' --jq '.[] | select(.author_association | IN("OWNER","MEMBER","COLLABORATOR") | not) | {number, title, author: .user.login, author_association, labels: [.labels[].name]}'`.
- **Comment / label / close**: `gh pr comment`, `gh pr edit --add-label`/`--remove-label`, `gh pr close`.

GitHub shares one number space across issues and PRs, so a bare `#42` may be either: resolve with `gh pr view 42` and fall back to `gh issue view 42`.

## When a skill says "publish to the issue tracker"

Create a GitHub issue.

## When a skill says "fetch the relevant ticket"

Read it as in **Read an issue** above.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a single issue with **child** issues as tickets.

- **Map**: a single issue labelled `wayfinder:map`, holding the Notes / Decisions-so-far / Fog body. `gh issue create --label wayfinder:map`.
- **Child ticket**: an issue linked to the map as a GitHub sub-issue (see **Make an issue a sub-issue of a parent**). Where sub-issues aren't enabled, add the child to a task list in the map body and put `Part of #<map>` at the top of the child body. Labels: `wayfinder:<type>` (`research`/`prototype`/`grilling`/`task`). Once claimed, the ticket is assigned to the driving dev.
- **Blocking**: GitHub's **native issue dependencies**, the canonical, UI-visible representation. Add an edge with `gh issue create --blocked-by <blocker>` when the ticket is made, or `gh issue edit <child> --add-blocked-by <blocker>` afterwards; both take issue numbers. Read the edges with `gh issue view <child> --json blockedBy`. If this `gh` has no such option, use the older call: `gh api --method POST repos/<owner>/<repo>/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>`, where `<blocker-db-id>` is the blocker's numeric **database id** (`gh api repos/<owner>/<repo>/issues/<n> --jq .id`, _not_ the `#number` or `node_id`). GitHub reports `issue_dependencies_summary.blocked_by` (open blockers only, the live gate). Where dependencies aren't available, fall back to a `Blocked by: #<n>, #<n>` line at the top of the child body. A ticket is unblocked when every blocker is closed.
- **Frontier query**: list the map's open children (`gh issue list --state open`, scoped to the map's sub-issues / task list), drop any with an open blocker (`issue_dependencies_summary.blocked_by > 0`, or an open issue in the `Blocked by` line) or an assignee; first in map order wins.
- **Claim**: `gh issue edit <n> --add-assignee @me`, the session's first write.
- **Resolve**: `gh issue comment <n> --body "<answer>"`, then `gh issue close <n>`, then append a context pointer (gist + link) to the map's Decisions-so-far.
