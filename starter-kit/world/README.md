# Quillon Espresso: the project you take over

> **Invented for teaching.** Quillon Espresso, its people, its board, its costs and its customers are all invented for this course. Any resemblance to a real company is accidental. Web addresses use the reserved `.example` domain, so none of them goes anywhere. A link to a trace is the exception: it has the address that Phoenix has on the computer where it runs, and it opens no trace on yours.

Quillon Espresso makes four home espresso machines and a coffee grinder, and sells them in the UK, the EU, the US and Australia. Ines runs its support desk. Most of the messages that reach her on a Monday morning ask something that the help centre already answers, so the company built a support chatbot for its help page. It answers from the 48 help articles, names the article under each answer, and passes the customer to a person when no article holds the answer.

Release 1 went live in the last week of November 2026, after four weeks of work by four people and three kinds of agent. Oskar led it. He wrote most of the tickets and kept the board, and he has moved to another project. Release 2 is about to start, and you are the new delivery lead. You did not build release 1 and you do not have to. You need to know what state it was left in, because five of its tickets come with you.

If you met Quillon in an earlier module, the company and the chatbot are the same. This folder is about the project: who does what, by which rules, and what happened so far.

## The team

| Who | What they do | In the files |
|---|---|---|
| Ines | Runs the support desk. Sponsor of the chatbot, and accountable for what customers are told | `ines` |
| Rahel | Engineer. Reviews and merges code. The only person who may approve high risk | `rahel` |
| Tobias | Support specialist. Knows the warranty rules. Reviews answers and marks traces | `tobias` |
| Linh | Data analyst. Keeps the test questions and the evaluation run in Phoenix | `linh` |
| You | Delivery lead. You write tickets, direct the agents and run the board | `lead` |
| Attended agent | Builds a ticket in a session that a person watches and answers | `agent-attended` |
| Unattended agent | Takes a ready ticket alone and comes back with a pull request | `agent-unattended` |
| Review agent | Reads a pull request and comments first. It never approves | `agent-review` |

`team.md` has everybody's hours, what each may approve, and what each agent may never do.

## What is in this folder

| File | What it holds |
|---|---|
| `team.md`, `team.json` | The team. The second is the same for the tools, with the limits and the cost cap |
| `policies.md` | Twelve numbered rules for how the project is run. Checks and tickets point at them by number |
| `release-2-brief.md` | What Ines and Rahel want from release 2, what they have to work with, and what comes over from release 1 |
| `release-2.json` | The six deliverables and the five carried-over tickets as two lists, for the tools |
| `board/release-1.json` | The board that Oskar left, exported on Friday 27 November 2026 at 17:00: 30 tickets and 256 events |
| `board-checks.jsonl` | Fourteen claims that a good board satisfies, each with the words that justify it |
| `flow-questions.jsonl` | Twelve questions about release 1's history, each with its expected answer |
| `findings/spans.json`, `findings/marks.json` | Fourteen traces of the chatbot and the marks on them. The content is invented: no chatbot of Quillon's was run. A script wrote both files in the shape in which Phoenix's client returned spans and marks on 29 December 2026 |

Release 1 had deliverables of its own, also numbered from D1. D3 on the old board is not D3 in the brief.

## How to read the board

A ticket has a status, and the status says who acts next: `backlog` (somebody must specify it), `ready` (a worker may take it), `in_progress` (its worker), `in_review` (its reviewer), `done` (a person has closed it). Its label says who may take it: `ready-for-agent` is for an unattended agent and for nobody else, and `ready-for-human` is for a person, who builds it alone or with an attended agent. `worker_kind` says which of the three it is.

The history is the list of events at the end of the file. One event stands on one line, so when you search the file for `"ticket": "QE-101"`, the lines that you find are the whole life of that ticket.

| Kind of event | What it records |
|---|---|
| `status` | A move, `from` one status `to` another |
| `work` | Minutes of building or watching. An agent's run also has its cost in dollars, `usd` |
| `review` | A person's review: its minutes, and `approved` or `changes_requested` |
| `evidence` | A link that shows that something works |
| `comment` | What somebody wrote. `by` is a member of the team, an agent, or `customer` |

The events stand in no particular order. Every time carries its offset from universal time.

## How to read a board check

```
{"id": "c06", "claim": "No ticket of size L has left the backlog.",
 "source": "policies.md#8", "evidence": "A ticket of size L is split before it leaves the backlog.",
 "kind": "rule",
 "where": [{"field": "size", "equals": "L"}],
 "must":  [{"field": "status", "in": ["backlog"]}]}
```

- `claim` is what should be true, in plain words. `source` and `evidence` say which rule it rests on, word for word.
- `where` picks the tickets that the check is about. An empty list picks every ticket. `must` is what has to hold for each of them.
- The comparisons are `equals`, `in`, `not_in`, `has` (a list holds this), `contains_any` (the text holds one of these, in capitals or not), `at_least`, `at_most` and `is` (true or false).
- `text` means the title and the body together. Some fields are worked out: `criteria_count`, `has_accountable_person`, `reviewer_is_person`, `reviewer_is_worker`, `reviewer_may_approve`, `label_matches_worker`, `blockers_open`, `evidence_count`, `agent_usd` (what all the agent runs on the ticket cost, in dollars) and `days_since_event` (whole days between the ticket's last event and the export).
- Four checks need more than one ticket at a time. They have `"kind": "builtin"`, and in place of `where` and `must` the name of a test that the audit brings with it, such as `"builtin": "no_dependency_cycle"`.

## How to read a flow question

```
{"id": "f01", "question": "...", "measure": "time_in_status", "of": "QE-128",
 "expect": {"status": "in_review", "hours": 53.5, "tolerance": 0.1},
 "evidence": ["..."]}
```

`of` is the ticket (or the week) that the question is about. `expect` is the answer that whoever wrote the question expects, and how far off a tool may be. `null` means that the measure has no value for this ticket. `evidence` holds the event lines that the answer rests on.

| Measure | What it counts. All hours are by the clock |
|---|---|
| `time_in_status` | The hours a ticket spent in one status |
| `cycle_time` | From the first entry into In progress to the last entry into Done |
| `lead_time` | From the writing of the ticket to the last entry into Done |
| `review_wait` | From each entry into In review to the next review, added up for the ticket |
| `rework` | The times a ticket goes from In review back to In progress, plus the times it leaves Done |
| `throughput` | Tickets done in a week |
| `cost_usd`, `cost_person_minutes` | What a ticket cost in agent dollars, and in minutes of people's work and review. The two are never added together |

## Before you believe a check

Both kinds of check compare strings and numbers, and such checks can be wrong in both directions. A ticket can be right and fail, or wrong and pass. An expected answer was written by a person, and people make mistakes too. When a check fails, open the ticket, read its events and the rule, and then decide what is at fault. That is your work in this module, and no tool does it for you.
