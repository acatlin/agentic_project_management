# The same board in ClickUp (optional)

> **You do not need this page for any assignment.** Nobody has tried these steps: they come from ClickUp's own help pages, read on 29 December 2026. The hand-in check reads your files, your git history and GitHub, and nothing in ClickUp, so keep your issues on GitHub and make this second board only to compare.

ClickUp is a tracker that many teams use for more than code. What this module calls a ticket is a **task** there, a board is one of the views of a **List**, and a List stands in a **Space** of your **Workspace**.

## Before you start

- **Make a Workspace of your own, never one of your employer's.** You are about to try things out, and on the free plan "everyone who joins your Workspace can only have full access to create and edit items" (help article of 9 December 2026).
- Put nothing real into it: Quillon is invented, and so should be everything on this board.

## The five statuses

A new Space starts with To Do and Complete. Make these five in this order, with the middle three in the group **Active** and the last one as the closing status:

| On GitHub | In ClickUp | Who acts next |
|---|---|---|
| Backlog | TO DO | somebody who specifies the ticket |
| Ready | SPEC READY | a worker, who takes it |
| In progress | IN AGENT BUILD | its worker |
| In review | HUMAN REVIEW | its reviewer |
| Done | DONE | nobody |

TO DO is the Backlog here and not Ready. The words are the same as GitHub's Todo and mean something else, and that is the first thing that goes wrong when a team moves from one tracker to another. Keep HUMAN REVIEW out of the group Done: a status in that group lifts a task's dependencies before a person has looked at the work.

## The fields

ClickUp has no field for a reviewer, an accountable person or a risk tier. You could make Custom Fields, but the free plan stops at 60 values for the whole life of a Workspace, and twelve tasks with five fields already use all of them. Tags are not counted, so use a tag for each: the field's name, a hyphen and the value.

`worker-agent-unattended`, `reviewer-linh`, `accountable-rahel`, `risk-low`, `size-s`, `deliverable-d1`, `source-brief`

The triage labels are tags too, such as `ready-for-agent`. What blocks what is a **dependency** of the task. The acceptance criteria stay in its description, as a list of tasks to tick under the heading Acceptance criteria.

## What the free plan stops

As the pricing page and the help pages had it on 29 December 2026. Look again before you rely on it.

| What | Free Forever |
|---|---|
| Members, statuses, tags, dependencies | included |
| Spaces | 5 |
| Storage | 60 MB |
| Custom Field values | 60, for good |
| Automations | 5 active, 100 actions a month |
| Calls from an agent through ClickUp's MCP server | 100 a person in 24 hours |
| How long a task stood in each status, and the cards for cycle time and lead time | not included: they begin with the Business plan |
| Super Agents | not included |

The line about time in status matters most here, because every measure of week 2 is worked out from a board's history. ClickUp adds that history up for you only from the Business plan. The moves themselves stand in each task's activity, for reading by eye, except quick changes of status, which it leaves out.

## What to compare

Put three of your tickets on both boards, one for each kind of worker, and answer these:

1. On which board can you see at a glance who acts next?
2. Where would you look to find out who answers for a ticket?
3. Which of the five statuses could an agent change by itself, and what would stop it?

`pmkit/trackers/clickup.py` turns ClickUp's tasks into the same board that the audit reads. Its first lines say which field comes from where. It was written from the examples in ClickUp's documentation, and no Workspace has answered it yet.
