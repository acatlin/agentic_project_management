# Domain docs

This file came with the kit. It tells Matt Pocock's skills where this repository keeps its words, its decisions and its facts.

- **The words** are in the table below and in `world/README.md`. There is no `GLOSSARY.md`: do not create one.
- **The decisions** are in `docs/staffing-plan.md` (who builds what, and what ready and done mean), in `docs/life-of-a-ticket.md` (who moves a status, and what each measure means) and in the issues. There is no `docs/adr/`: do not create it.
- **The facts** about the company, its team and its numbered policies are only in `world/`.

Use these words, and the student's own from the two documents. Where two sources disagree, say so and ask the student.

| Word | What it means here |
|---|---|
| worker | Whoever builds a ticket: a person (`person`), an agent in a session that a person watches and answers (`agent-attended`), or an agent that comes back with a pull request and that nobody watches (`agent-unattended`) |
| accountable person | The one person who answers for a ticket's result. Never an agent |
| reviewer | The person who checks the result against the acceptance criteria. Never the ticket's worker |
| routing | Deciding a ticket's worker and reviewer |
| risk tier | Low, medium or high: what breaks if the ticket is wrong, and what it costs to undo |
| size | S or M. An L ticket is split before it leaves the backlog |
| status | Backlog, Ready, In progress, In review or Done. It says who acts next |
| the frontier | The ready tickets with no open blocker |
| evidence | What shows that a criterion is met: a run, a test, a file, a trace |
| board check, audit | One claim that a board must satisfy, and the run of all of them |
| flow question, answers run | One question about a board's history with its expected answer, and the run of all of them |
| finding | Something that a check turns up and that the work or the specification does not handle yet |
| second pass | One finding goes back as an issue, and the same check is run again |
| trace, mark | The record of one request through the chatbot, and a judgement on one step of it (a span), made by a person, by a check in code or by a model. The record says which |

Say ticket and not task, accountable person and not owner, finding and not bug.
