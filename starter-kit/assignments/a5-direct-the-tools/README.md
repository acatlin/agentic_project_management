# Assignment 5: Direct three tickets, three pull requests

*Quillon Espresso and everyone in it are invented for teaching.*

The tools behind Friday's flow report are specified, and none of them exists. An agent writes the code for each in minutes. What it cannot do is answer for it: somebody has to read each change against its ticket and see for themselves that it works. Rahel has six hours of review in a week for the whole release, so she wants what every reviewer wants, which is one ticket at a time and evidence for each criterion. This week you are the one who reads.

**By the end you can** hand an agent one ticket at a time, check what comes back against the ticket and not against its own description, and merge only what has evidence.

| | |
| --- | --- |
| **Due** | Friday at 23:59, US Eastern. The date is in `tools/week.json` |
| **It ends when** | the third pull request is merged |
| **Time** | about 90 minutes. All minutes in this folder are estimates |
| **Check** | `uv run python tools/check.py a5` |
| **You** | hand over each ticket, check each pull request, write down the evidence, and merge |
| **Claude Code** | builds each ticket on a branch of its own, opens the pull requests, and reads the third one before you decide. It may not merge |

Finish assignment 4 first: ticket 1 has to be ready, and the other two written in full, each with what it waits for. Ticket 2 may start when ticket 1 is merged. If you work without a board, a ticket that is not yet written in full, that has to wait, or that does not fit into its reviewer's week, carries `needs-triage`, and gets the label that fits its worker when it may start.

| Step | What you do | Minutes |
| --- | --- | --- |
| 1 | Get ready, and read the round | 5 |
| 2 | Ticket 1: the times | 22 |
| 3 | Ticket 2: the queue and the cost | 22 |
| 4 | Ticket 3: the intake, read by an agent too | 31 |
| 5 | Look at the whole | 4 |
| 6 | Hand in | 6 |

Some steps use the course's agent skills. You can do each of them without a skill, and the check accepts your work either way.

## 1. Get ready, and read the round (5 minutes)

You go through the same round three times: one ticket, one branch, one pull request. Read it once now, and open `PR-REVIEW.md` in this folder beside it.

1. **Start clean.** Every ticket gets a new session, from an up-to-date `main`. Move its card to **In progress**.

   ```
   git switch main
   git pull
   claude
   ```

2. **Hand it over.** `implement` builds a ticket from its text, with the tests first. Type one line, with the number of your issue:

   ```
   /mattpocock-skills:implement #<number>. Work on a new branch. Leave out the code review. When the tests pass, open a pull request with the line Closes #<number>.
   ```

   It begins with the title of the ticket. If that is not the one you meant, stop it. It may start two more skills by itself, `tdd` for the tests and `pr` for the text of the pull request, and that is fine. The kit's rules make it wait for your yes before it pushes and before it opens the pull request. They match the text of a command, so another way of writing one can slip past them: look at GitHub to see what was done.

   - **It asks what should happen in some case.** Then your ticket has a gap. Write the answer into the issue first, and then answer.
   - **It stops after a commit, with no pull request.** Type `Open a pull request for this branch with the line Closes #<number>.`
   - **It has committed to `main`.** Do not let it push. Type `Move this commit to a new branch, and put main back to origin/main.`

3. **Read the pull request against the ticket.** Move the card to **In review**, and look at the clock. In Quillon's policies the delivery lead reviews nothing. Here there is nobody else, so you stand in for the reviewer that the ticket names, and your comment says so: "Reviewed for Rahel by the delivery lead". You also write down how many minutes the review took, beside the minutes that the table in `world/policies.md` gives for a ticket of that size and risk.

   On the **Files changed** tab, find what meets each criterion. Look for changes that nobody asked for. A new test file is welcome. A change to a test that came with the kit, to `world/`, or to a finished part of `pmkit/` is not.

4. **Run it yourself,** on the branch of the pull request, with the test file of that ticket:

   ```
   gh pr checkout <pull request number>
   uv run pytest tests/test_ticket1_time.py
   ```

   Then use the ticket's own command, which the steps below give, and check at least one figure or one draft with your own eyes. Green tests say that the plain cases hold. The cases that you added to the ticket are yours to look at.

5. **Write down the evidence before you merge.** Fill in the ticket's part of `PR-REVIEW.md`. Evidence is a command and what it printed, or a line of code that you read. Post the same as a comment on the pull request, beginning with the name of the reviewer you stand in for. Put the link of the pull request under **Evidence** in the issue: policy 7 asks for it.

6. **Send it back if a criterion is not met.** Say in the comment which one and how you saw it. Then, in a new session:

   ```
   Address the review on pull request #<number>. Change nothing else.
   ```

   When it has pushed the change, run the same commands again.

7. **Merge** when every criterion has evidence and the mark of the tests is green. Your own notes go straight to `main`:

   ```
   gh pr merge <pull request number> --squash --delete-branch
   git switch main
   git pull
   git add assignments/a5-direct-the-tools/PR-REVIEW.md
   git commit -m "Review of ticket 1"
   git push
   ```

   GitHub closes the issue, because of the line `Closes #<number>`. If the card does not move to **Done**, move it. There is no approval in this round, because GitHub lets nobody approve a pull request that was opened under their own account. On a team, somebody else's approval counts: lesson 7 says whose.

Optional, on any of the three: after `gh pr checkout`, type `/drift-check` in a new session. It came with the kit, and it looks for mistakes that agents make in a project like this one.

## 2. Ticket 1: the times (22 minutes)

Go through the round. Until ticket 2 is built, the commands of `pmkit` cannot show these figures, so ask the functions themselves:

```
uv run python -c "from pmkit.load import load_board; from pmkit.flow import cycle_time, lead_time; board = load_board('world/board/release-1.json'); print(cycle_time(board)['QE-102'], lead_time(board)['QE-102'])"
```

It prints the cycle time and the lead time of one ticket, in hours. In assignment 4 you tried your definitions on a ticket with a pencil. Put its id in place of `QE-102`, in both places, and compare. If a figure differs from yours, find out which of the two follows your definition before you write anything down.

## 3. Ticket 2: the queue and the cost (22 minutes)

Go through the round, with `tests/test_ticket2_queue.py`. This ticket's own command shows one ticket: first its measures, then its whole history in the order of time.

```
uv run python -m pmkit flow world/board/release-1.json --ticket QE-102
```

Choose a ticket that went back and forth at least once, and check its review wait and its rework against the history below them.

The command `answers` works from now on. Leave it for assignment 6: its first printout has to show the tools as you merged them, before anything is mended.

## 4. Ticket 3: the intake, read by an agent too (31 minutes)

Go through the round, with `tests/test_ticket3_intake.py`. This time an agent reviews the change before you decide. After `gh pr checkout`, type this in a new session:

```
/mattpocock-skills:code-review main. The specification is issue #<number>.
```

`code-review` sends out two readers at once. One compares the change with what this repository asks of its code, and the other with your ticket. It reports under two headings, **Standards** and **Spec**, and posts nothing. If it asks where the specification is, or says under **Spec** that there is none, type `The specification is issue #<number>. Read it with gh issue view <number>.` Plain `/code-review` is another tool, Claude Code's own.

Start it, and read **Files changed** yourself while it works. Write down what you find before you open its report: whoever reads the report first sees only what it saw. In the one run that we have on record, on a larger ticket of another project, this review took about half an hour. If yours is not back when you have finished your own reading, go on, and look at its points before you merge.

Each point is a lead and not evidence. Go to the place that it names, look, and write into the table in `PR-REVIEW.md` whether it is right and how you know.

The ticket's own command drafts tickets from the marks on fourteen conversations. It costs nothing:

```
uv run python -m pmkit intake --findings world/findings --board world/board/release-1.json --save runs/intake.txt
```

Read the drafts beside part 4 of your specification. Does each mark end where you said it should? What happened to the words that customers wrote? At the end it prints the commands that would publish the drafts. Do not run them: nobody has triaged these drafts, and your board would count them. The same drafts are in `runs/intake.txt` and in `runs/intake/`. Nothing asks for them later: delete both when you have written down your evidence.

## 5. Look at the whole (4 minutes)

On `main`, after the third merge:

```
uv run pytest
uv run python -m pmkit flow world/board/release-1.json
```

All tests pass now, and none is skipped. The second command prints the measures of every ticket of release 1, and a summary by kind of worker. Which of these figures would Ines act on? Assignment 6 begins with the question whether they are right.

## 6. Hand in (6 minutes)

Fill in `assignments/a5-direct-the-tools/SUBMIT.md`, and look once more through `PR-REVIEW.md`: no blank is left, and every pull request has its number. Then:

```
git add assignments/a5-direct-the-tools
git commit -m "Assignment 5: three reviews"
git push
uv run python tools/check.py a5
```

Mend every line that says `[FAIL]`, commit and push again. A line that says that it cannot be mended stays as it is: say so in `SUBMIT.md`. Paste the text of `SUBMIT.md` into the course page.

## Acceptance criteria

- Three merged pull requests, each of which closes exactly one of the three tickets, in their order.
- `uv run pytest` passes on `main`, and the kit's own tests are as they came.
- `PR-REVIEW.md` has a part for each pull request: every criterion with its evidence, the minutes, what you sent back, and your decision.
- Your review stands as a comment on each pull request, from before the merge.
- `RUBRIC.md` has the lines that no script can see.
