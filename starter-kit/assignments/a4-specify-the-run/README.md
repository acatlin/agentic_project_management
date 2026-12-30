# Assignment 4: Specify the life of a ticket

*Quillon Espresso and everyone in it are invented for teaching.*

On the Friday of week 2, Ines wants the first flow report: how long tickets took, how long they waited for a reviewer, what came back, what each one cost. Linh wants the wrong answers that her evaluation finds to arrive on the board as tickets. An agent will build both tools this week, and it will build whatever your words say. Ask two people how long a ticket waited for its reviewer, and you get two figures, until somebody has written down when a wait begins and when it ends. That is your work today: one page on how a ticket lives on this team, and three tickets that an agent can build from.

**By the end you can** write down how a ticket moves, who may move it and what must be true first, and define a measure so exactly that two people work out the same figure from the same events.

| | |
| --- | --- |
| **Due** | Wednesday at 23:59, US Eastern. The date is in `tools/week.json` |
| **It ends when** | the three tickets are written in full, each with what it waits for, and the specification is merged |
| **Time** | about 60 minutes. All minutes in this folder are estimates |
| **Check** | `uv run python tools/check.py a4` |
| **You** | write the specification, and sharpen the three tickets |
| **Claude Code** | questions both. It drafts nothing |

| Step | What you do | Minutes |
| --- | --- | --- |
| 1 | Read what is fixed | 8 |
| 2 | Parts 1 to 3: the steps, who moves a card, review | 12 |
| 3 | Parts 4 to 6: findings, measures, the report | 15 |
| 4 | Sharpen the three tickets | 14 |
| 5 | Let Claude Code question both | 6 |
| 6 | Hand in | 5 |

One step uses an agent skill of the course. You can do it without the skill, and the check accepts your work either way.

## 1. Read what is fixed (8 minutes)

```
git switch main
git pull
git switch -c life-of-a-ticket
```

The tools have a frame already, and your specification has to fit into it. Skim these three:

1. `pmkit/flow.py` and `pmkit/intake.py`. Each function has a sentence that says what it gives back. The code below the sentence is missing: an agent writes it in assignment 5.
2. The three test files, `tests/test_ticket1_time.py`, `tests/test_ticket2_queue.py` and `tests/test_ticket3_intake.py`. Read only the sentence under the name of each test.
3. `world/README.md`, "How to read a flow question": the table says what each measure counts.

Where one of these settles a case, your page says the same. Where none does, the case is yours to decide. If you do not decide it, the agent will, and nobody will notice.

## 2. Parts 1 to 3: the steps, who moves a card, review (12 minutes)

Open `docs/life-of-a-ticket.md` and write it yourself. Keep the six headings.

- **Part 1, the steps and their gates.** Six moves. For each: who or what may make it, what must be true first, and where the record of it is. Policies 2 to 7 settle some of the gates: name the policy where one does. "When it is good enough" is no gate. A gate is something that a person can look up.
- **Part 2, who moves a status.** Lesson 6 has the three choices: a person, a rule of the tracker, or an agent. Your own project on GitHub came with such a rule: it moves a card to Done when the issue is closed. Is that what your gate says? Write what each of your choices risks, and what you would see on the board if it went wrong.
- **Part 3, review by risk tier.** The tiers are at the end of `world/policies.md`. What does the reviewer of a high-risk ticket read first, and what is the least evidence that you would accept?

## 3. Parts 4 to 6: findings, measures, the report (15 minutes)

- **Part 4, from a finding to a ticket.** Open `world/findings/marks.json` and read the `explanation` of five marks, and who made each of them (`annotator_kind`: a person, a piece of code or a model). Then write part 4: the note under its heading lists what belongs in it. Policies 4, 9 and 10 have something to say about it.
- **Part 5, the measures.** One sentence for each: which event starts it and which event ends it, or, for rework, cost and throughput, what is counted or added up. Then an awkward case for each. The note above the table names the cases that the tests and `world/README.md` settle, where your page says the same, and some that are left to you, such as how many hours to give where nobody wrote a review down. For part 4, the case to think about is a customer's words inside a trace.

  Try each definition once. Take a ticket of the old board with a long history, search `world/board/release-1.json` for its id, and work the figure out with a pencil. Wherever you have to stop and ask yourself what counts, the definition has a hole.
- **Part 6, the weekly report.** Ines has ten minutes on a Friday. For each line: what will she decide with it? A line that changes no decision can go.

Commit the page, so that you can see every change that is not yours:

```
git add docs/life-of-a-ticket.md
git commit -m "The life of a ticket: first version"
```

## 4. Sharpen the three tickets (14 minutes)

The three tickets of deliverable D6 are on your board since assignment 2. The kit fixes their order, and what each has to turn green:

| | What it builds | Where | Its test file |
| --- | --- | --- | --- |
| 1 | the times: `time_in_status`, `cycle_time`, `lead_time` | `pmkit/flow.py` | `tests/test_ticket1_time.py` |
| 2 | the queue and the cost: `review_wait`, `rework`, `cost`, `throughput`, `summary` | `pmkit/flow.py` | `tests/test_ticket2_queue.py` |
| 3 | the intake: `read_findings`, `draft_tickets` | `pmkit/intake.py` | `tests/test_ticket3_intake.py` |

If one is missing, make it now: **Issues**, **New issue**, **Ticket**. The form puts it on no board. If you work with one, add it: **Projects**, in the side bar of the issue's page. Then drag its card to **Backlog**, whichever column it begins in.

Edit the text of each issue on GitHub until the ticket is written in full:

- **The first lines.** The worker by your routing rule, a reviewer who may approve that risk, the accountable person, the risk and the size.
- **The acceptance criteria.** One is that its own test file passes. The check finds the three tickets by that name, so no ticket names the test file of another. At least one more comes from part 4 or 5 of your page: a case, and the result that you expect. Say what has to come out, and leave the way to the agent. The tests show the form. `tests/test_ticket1_time.py` says of a ticket that is not done: "Neither figure exists before the end. It is None, and not 0."
- **Out of scope.** What this ticket leaves alone, such as the functions of the other two.
- **What it waits for,** if anything, as in step 5 of assignment 2.

Do not write "as in the specification" in a criterion. A reviewer ticks off what the ticket says.

Then give each the label that fits its worker. A card goes to **Ready** once its ticket is written in full, waits for nothing and fits into its reviewer's week, as in step 5 of assignment 2. Until then it is in **Backlog**. A card without a status is read by its label, so it would count as Ready.

If you work without a board, the label decides the status too. Then a ticket that is not yet written in full, that has to wait, or that does not fit into its reviewer's week, carries `needs-triage` in place of its worker's label until it may start. The end of step 5 of assignment 2 has the command. The check prints a `[NOTE]` about that label, which does not stop you.

## 5. Let Claude Code question both (6 minutes)

Start `claude` in the kit's folder and type, with the numbers of your three issues:

```
/mattpocock-skills:grill-me Question docs/life-of-a-ticket.md and my three tickets, #<first>, #<second> and #<third>. Ask; draft nothing and change nothing. One round, at most six questions.
```

`grill-me` asks numbered questions, each with the answer that it would choose. Its answer is a guess. A question that you cannot answer from your page is one that the agent would have settled alone in assignment 5. Decide it, write it into part 4 or 5, and into the ticket that it belongs to.

If it starts a second round, type `Stop here.` If it has changed the page, `git restore docs/life-of-a-ticket.md` brings your version back. If it has changed an issue, tell it to put the old text back, and look at the issue on GitHub. Without the skill, type the same line without its first word.

## 6. Hand in (5 minutes)

Look at your page first, and mend every line that says `[FAIL]`. The tickets are looked up on GitHub, so this run does not cover them:

```
uv run python tools/check.py a4 --offline
```

Then open the pull request:

```
git add docs/life-of-a-ticket.md
git commit -m "The life of a ticket on this team"
git push -u origin life-of-a-ticket
gh pr create --fill
```

Fill in `assignments/a4-specify-the-run/SUBMIT.md`, and commit and push it on the same branch. When the mark of the tests is green, merge, and run the whole check on `main`:

```
gh pr merge --squash --delete-branch
git switch main
git pull
uv run python tools/check.py a4
```

Paste the text of `SUBMIT.md` into the course page.

## Acceptance criteria

- `docs/life-of-a-ticket.md` has all six parts filled in, in your own words, and reached `main` through a merged pull request.
- Three issues carry the ticket form. Each has at least two acceptance criteria and names the test file that it must turn green.
- The three are written in full, each with what it waits for. A card stands in Ready only if its ticket is written in full, waits for nothing and fits into its reviewer's week.
- `RUBRIC.md` has the lines that no script can see. Give one definition from part 5 to somebody else and let them work out a figure with it.
