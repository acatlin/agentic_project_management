# Assignment 6: Check the run, and report it

*Quillon Espresso and everyone in it are invented for teaching.*

It is the Friday of week 2, and the tools print figures. Ines has ten minutes for them. She will act on what she reads: ask for more review hours, change a rule, or stop a piece of work. So before you send her a figure, you have to know that it is right, and tests that pass do not tell you that. Twelve questions about release 1 came with the board, each with the answer that somebody expects. You ask the tools all twelve, work one out yourself, find out what is at fault wherever the two answers differ, and have one of those faults mended. Then you write her one page.

**By the end you can** check the figures of a flow report against the events that they come from, say for each wrong one whether the tool, the record, the definition or the question is at fault, and turn the figures into a page that asks for a decision.

| | |
| --- | --- |
| **Due** | Sunday at 23:59, US Eastern. The date is in `tools/week.json` |
| **It ends when** | the second pass and the report are merged, and the video is handed in |
| **Time** | about 120 minutes, 30 of them for the video. All minutes in this folder are estimates |
| **Check** | `uv run python tools/check.py a6` |
| **You** | work one figure out by hand, sort every failure, judge the second pass, write the report, and record the video |
| **Claude Code** | mends the one finding through a pull request |

Finish assignment 5 first: the questions need all three tools.

| Step | What you do | Minutes |
| --- | --- | --- |
| 1 | The answers run | 6 |
| 2 | One figure by hand | 12 |
| 3 | Sort every failure | 20 |
| 4 | The second pass | 22 |
| 5 | The report, and the page for Ines | 22 |
| 6 | Record the video explainer | 30 |
| 7 | Hand in | 8 |

One step uses an agent skill of the course. You can do it without the skill, and the check accepts your work either way.

## 1. The answers run (6 minutes)

```
git switch main
git pull
git switch -c status-report
uv run python -m pmkit answers world/board/release-1.json --save runs/answers-before.txt
```

For each of the twelve questions it prints `PASS` or `FAIL`, the question, and the tool's answer beside the expected one. The last line counts them. The exit code is 1 when a question fails: that is an answer and not an error. A Python traceback exits with 1 too, and that is an error: the code of one of your tickets has a fault, and nothing was answered. This printout is your "before".

The questions stand in `world/flow-questions.jsonl`. `world/README.md` explains their form, under "How to read a flow question".

## 2. One figure by hand (12 minutes)

Before you ask who is wrong, work out one figure yourself. Choose a question that failed, and leave both answers alone for now:

1. Search `world/board/release-1.json` for the ticket's id. A question about a week names no ticket: take the tickets in its `evidence`. Each event stands on one line, and the lines are in no particular order.
2. Copy the lines that you need, and put them in the order of time. Every time carries its offset.
3. Do the arithmetic by the definition in part 5 of your own `docs/life-of-a-ticket.md`.

Only then look at the two answers in the printout. Write the lines, the arithmetic and the three figures into `docs/findings.md`, under "The figure I checked by hand".

## 3. Sort every failure (20 minutes)

Stay in `docs/findings.md`, "Week 2: the answers run". Each question that failed gets a row. For each one, put four things side by side:

1. the ticket's whole history, in the order of time: `uv run python -m pmkit flow world/board/release-1.json --ticket <id>`. A question about a week names no ticket: take the tickets in its `evidence`
2. your definition of the measure
3. the tool's answer, and the expected one
4. the question itself, with its `evidence` and its `note`

Then ask the four questions that stand above the table, in their order, and stop at the first yes. Under **Kind**, write one of the four names exactly as it is given there. The evidence is the event lines themselves. Read every event of the ticket, and not only the moves.

Two failures that look alike can have different causes. And an answer that agrees with the expected one can still be right for the wrong reason: if you have a minute left, open one that passed.

## 4. The second pass (22 minutes)

Choose one failure to send back: the one that would mislead Ines the most, among those where a repair changes the tool's answer. The check compares that answer before and after. What the repair may change depends on the kind:

| Kind | What the pull request changes |
| --- | --- |
| tool fault | the code in `pmkit/flow.py` or `pmkit/intake.py`, and a new test that fails without the change |
| record fault | a corrected copy of the board, `board/release-1-corrected.json`, with nothing changed but the event in question. The old board in `world/` stays as Oskar left it, and the pull request quotes the words that prove the correction |
| definition gap | the sentence in part 5 of `docs/life-of-a-ticket.md`, in words that you give in the issue, and the code that follows it. The kit's own tests still have to pass. If no figure changes, write the sentence into your page yourself, and send back another failure |
| wrong check | nothing. The twelve questions are fixed: write in your table what you would change in the question, and send back another failure |

Write it as an issue with the form **Finding**, as in assignment 3: the next free id, the first lines, what the run printed, and the event lines that settle it. One criterion says what the same question has to give afterwards, and another that `uv run pytest` still passes. Leave the line `Source: finding` as it stands in the form: by it the check tells this issue from your three tickets.

Commit what you wrote and go back to `main`, so that the agent starts from there. `git add` passes over a file that has not changed:

```
git add docs/findings.md docs/life-of-a-ticket.md runs/answers-before.txt
git commit -m "The answers run, sorted"
git switch main
```

Start `claude` in a new session. For a tool fault, `diagnosing-bugs` first builds a command that shows the fault, and only then looks for the cause:

```
/mattpocock-skills:diagnosing-bugs Work on issue #<number>, on a new branch. When it is mended, open a pull request with the line Closes #<number>.
```

**What you should see first:** one command that fails because of this fault, and what it printed. Next comes a short list of possible causes, the likeliest first, and only then the repair. If something else happens:

- **It names a cause, or repairs something, before it has shown you such a command.** Type `Stop. First show me one command that fails because of this fault, and what it printed.`
- **It says that it cannot build such a command.** Its text tells it to stop there and to ask you. Give it the answers run of step 1, without `--save`, and the line that failed.
- **It changes a question, the old board or a test that came with the kit.** Tell it to put that back: the repair belongs in the code.
- **It stops with no pull request, or it has committed to `main`.** The lines for both are in assignment 5, under the second point of its round.

For the other kinds, or without the skill:

```
Fix issue #<number> on a new branch and open a pull request with the line Closes #<number>. Change nothing that the issue does not ask for.
```

Then go through the round of assignment 5, from its third point on: read the pull request against the issue, run it on its branch, write the evidence as a comment, and send it back if a criterion is not met. The commands on its branch are `uv run pytest` and the answers run without `--save`.

If the pull request made a corrected copy of the board, name that copy in place of `world/board/release-1.json`, here and in every command below. GitHub shows the copy as one new file, so look at the difference yourself. There should be nothing in it but your correction:

```
git diff --no-index world/board/release-1.json board/release-1-corrected.json
```

When every criterion has evidence, merge it, bring the change into your own branch, and save the second printout:

```
gh pr merge <pull request number> --squash --delete-branch
git switch main
git pull
git switch status-report
git merge main --no-edit
uv run python -m pmkit answers world/board/release-1.json --save runs/answers-after.txt
```

Fill in "The finding I sent back". If a question that passed before fails now, that is a result too: write it down.

## 5. The report, and the page for Ines (22 minutes)

```
uv run python -m pmkit report world/board/release-1.json --findings world/findings --save runs/report.md
```

`runs/report.md` says what the record holds. What it means, and what should happen now, is your part: open `docs/status-report.md` and write one page that Ines can read in ten minutes. Lesson 9 says what each measure hides, and lesson 10 how such a page is written.

- **Copy each figure as the report prints it,** and say on which line it stands. The check looks for at least two of them.
- **For every figure, one thing that it hides.** Think of what was never recorded, of what one long case does to a middle value, and of how different the tickets are that each kind of worker was given.
- **A ticket waits on a person,** and never on "the team".
- **Your own reviews are evidence too.** `PR-REVIEW.md` has the minutes that they took beside the minutes that the policies allow. If that changes what you would plan, it belongs into part 5 or 6.
- **The ask is one decision.** Say what happens if the answer is no.

If you made a corrected copy of the board, say so in part 4: Ines should know which history the figures come from.

Then write the last part of `docs/findings.md`, "What the report cannot show": two things about how this team works that no figure in the report can tell her, and where she would have to look instead.

## 6. Record the video explainer (30 minutes)

Three to seven minutes, for somebody who has ten minutes for the whole project: your screen, and your voice. Your instructor marks three things in it, and they are in `RUBRIC.md`:

1. **The figure checked by hand.** The events, your arithmetic, and the tool's figure. Do the two agree, and why?
2. **The second pass.** The same question before and after, which of the four kinds of failure it was, and what was changed.
3. **The ask.** One decision that you need from Ines, the figure that it rests on, and one thing that this figure hides.

Loom and ScreenPal both record a screen with a voice. Before you start, look at what the free plan allows today: how long a recording may be, and who can open the link. Another tool is fine if your instructor can open what comes out of it.

## 7. Hand in (8 minutes)

```
uv run python tools/check.py a6 --offline
git add docs/findings.md docs/status-report.md runs/answers-after.txt runs/report.md
git commit -m "Findings of week 2, the second pass, and the status report"
git push -u origin status-report
gh pr create --fill
```

`--offline` looks at your files only. Mend every line that says `[FAIL]` before you go on. Then fill in `assignments/a6-check-the-run/SUBMIT.md`, and commit and push it on the same branch.

Optional: before you merge, ask a classmate to read `docs/status-report.md` as Ines, and to say in a comment on this pull request what they would decide. Nothing depends on it.

When the mark of the tests is green, merge, and run the whole check on `main`:

```
gh pr merge --squash --delete-branch
git switch main
git pull
uv run python tools/check.py a6
```

Paste the text of `SUBMIT.md` into the course page. If your video is a file, upload it there.

## Acceptance criteria

- The table for week 2 has a row for each question that failed, and at least three rows. Each has one of the four kinds, and the events that settle it.
- One figure was worked out by hand, with its events and its arithmetic on the page.
- One finding was an issue, and a merged pull request closed it. The question of your finding gives another result in `runs/answers-after.txt` than in `runs/answers-before.txt`.
- `docs/status-report.md` has all six parts filled in, and quotes at least two figures that stand in `runs/report.md`.
- All of it reached `main` through a merged pull request.
- The video shows the three things that `RUBRIC.md` names.
