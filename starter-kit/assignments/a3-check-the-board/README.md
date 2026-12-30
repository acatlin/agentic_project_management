# Assignment 3: Check the board

*Quillon Espresso and everyone in it are invented for teaching.*

The board is made, and on Monday people and agents start to pull tickets from it. Ines has two hours a week for this project, and part of them goes to the weekly review. She will look at your board once and ask one question: how do you know that it is right? "I read it" is no answer that she can check. So you run the kit's checks and your own on the board, you find out what is really at fault wherever one fails, and you have one fault mended in such a way that the same check shows it.

**By the end you can** tell a fault of the board from a fault of the plan, of the record or of the check itself, and show with the same check, before and after, that a finding was mended.

| | |
| --- | --- |
| **Due** | Sunday at 23:59, US Eastern. The date is in `tools/week.json` |
| **It ends when** | the second pass is merged and the video is handed in |
| **Time** | about 120 minutes, 30 of them for the video. All minutes in this folder are estimates |
| **Check** | `uv run python tools/check.py a3` |
| **You** | sort every failure, choose the finding, judge the second pass, and record the video |
| **Claude Code** | mends the one finding through a pull request |

| Step | What you do | Minutes |
| --- | --- | --- |
| 1 | Audit your board | 8 |
| 2 | Sort every failure | 30 |
| 3 | Write one finding as a ticket | 10 |
| 4 | The second pass | 24 |
| 5 | What the audit cannot see | 10 |
| 6 | Record the video explainer | 30 |
| 7 | Hand in | 8 |

No step here needs an agent skill. If you use one, the check accepts your work either way.

## 1. Audit your board (8 minutes)

```
git switch main
git pull
git switch -c findings
uv run python -m pmkit audit board/export.json --save runs/audit-before.txt
```

This is the audit that you know from assignment 1, now on your own board: the kit's fourteen checks and yours, one line each, with the tickets that fail. Use the board as you merged it, and do not export it again first. This printout is your "before".

- **Fewer than three checks fail.** The remaining rows of your table come from the audit of the old board, `runs/audit-release-1.txt`. `docs/findings.md` says how to mark them.
- **None fails.** Read six of your tickets as the person who has to build them, until you find something wrong that no check saw. Write the check that sees it, as a new line in `board/my-checks.jsonl`, and run the audit again. The agent's branch will not have this check, so in step 4 you see its result only after the merge.

## 2. Sort every failure (30 minutes)

Open `docs/findings.md`, "Week 1: the audit of my board". Each check that failed gets a row. A failing check tells you that two things do not agree. It does not tell you which of them is wrong, so for each one put four things side by side:

1. the ticket on GitHub, as it stands there
2. the same ticket in `board/export.json`
3. the line of your plan that it follows
4. the check itself, with its `source` and its `evidence`: `world/board-checks.jsonl`, or your own file

Then ask the four questions that stand above the table, in their order, and stop at the first yes. Under **Kind**, write one of the four names exactly as it is given there. Under **Evidence**, copy the words that settle it: the ticket's own, a line of your plan, a policy.

- If one check names several tickets, look at each of them. When they fail for different reasons, give each reason a row.
- "Wrong check" needs the most evidence of the four, because you have to show that the ticket, the plan and the export are all right.
- You sort. Claude Code may fetch things for you (`Show me issue #<number> beside check <id>. Do not say which of them is wrong.`).

## 3. Write one finding as a ticket (10 minutes)

Choose one failure of your own board to send back: the one that would have cost the team the most if nobody had seen it, and not the one that is quickest to mend. What can be changed depends on its kind:

| Kind | What the pull request changes |
| --- | --- |
| board fault | the ticket on GitHub, and `board/export.json`, exported again |
| plan fault | the line of `docs/staffing-plan.md`, in words that you give in the issue; the tickets that followed that line; and the new export |
| record fault | whatever makes the export show what is true, often the first lines of the issue; and the new export |
| wrong check | a check of your own, in `board/my-checks.jsonl`. The kit's fourteen are fixed: for one of those, write in your table what you would change, and send back another failure |

On GitHub, open **Issues**, **New issue**, **Finding**, and fill in the form for somebody who has not seen the audit. Two things decide whether the second pass can be judged:

- **It is a ticket like any other.** Its title begins with the next free id, and its first lines name a worker, a reviewer, an accountable person, a risk and a size. The next export counts it, and so does the next audit. If it quotes a word that a check looks for, the check will read your finding too. When it is complete, change its label to the one that fits the worker.
- **One criterion names the same check.** For example: "`uv run python -m pmkit audit board/export.json` passes `<id>`."

The form puts the issue on no board. If you work with one, add it: **Projects**, in the side bar of the issue's page.

Write the number of the issue and the id of the check into "The finding I sent back", and why you chose this one.

## 4. The second pass (24 minutes)

Commit your page, and go back to `main`, so that the agent starts from there and leaves your page alone:

```
git add docs/findings.md runs/audit-before.txt board/my-checks.jsonl
git commit -m "The audit of my board, sorted"
git switch main
```

Start `claude` in a new session and type:

```
Fix issue #<number> on a new branch and open a pull request with the line Closes #<number>. Change nothing that the issue does not ask for. If a ticket on GitHub has to change, change it there, then run uv run python scripts/export_board.py and put the new board/export.json into the pull request.
```

It stops and asks before it pushes and before it opens the pull request: the kit's rules say so. They match the text of a command, so another way of writing one can slip past them. When the pull request is there:

1. **Read it against the issue,** on the **Files changed** tab. If the board was exported again, more has changed in that file than one ticket: the finding itself is on it now, and whatever else has happened since. Look for a change that nobody asked for.
2. **Run the same audit on its branch:**

   ```
   gh pr checkout <pull request number>
   uv run python -m pmkit audit board/export.json
   ```

   Does your check pass now? Does another one fail that passed before?
3. **Write what you ran and what it showed** as a comment on the pull request, before you merge.
4. **If a criterion is not met,** say in the comment which one and how you saw it. Then, in a new session: `Address the review on pull request #<number>. Change nothing else.` Run the audit again when it has pushed.
5. **Merge it,** bring the change into your own branch, and save the second printout:

   ```
   gh pr merge <pull request number> --squash --delete-branch
   git switch main
   git pull
   git switch findings
   git merge main --no-edit
   uv run python -m pmkit audit board/export.json --save runs/audit-after.txt
   ```

Fill in the rest of "The finding I sent back". If a check that passed before fails now, that is a result too: write it down, and leave it for the next pass.

## 5. What the audit cannot see (10 minutes)

A check compares fields and words. It cannot tell whether they are true, or whether they are enough. Take one of your tickets that passes every check, and read it twice: as the person who has to build it, and as the customer who is hurt if it goes wrong. What would you want to know that no field answers?

Write two such things under "What the audit cannot see". One of them comes from your own board, with the ticket's id.

## 6. Record the video explainer (30 minutes)

Three to seven minutes, for somebody who has not seen your board: your screen, and your voice. Your instructor marks three things in it, and they are in `RUBRIC.md`:

1. **The finding and its cause.** The failing check beside the ticket that fails it. Which of the four kinds is it, and what settles that?
2. **The second pass.** The same check before and after, and what the pull request between them changed.
3. **What the audit cannot see.** One thing on your own board that no check sees, and how a person would notice it.

Loom and ScreenPal both record a screen with a voice. Before you start, look at what the free plan allows today: how long a recording may be, and who can open the link. Another tool is fine if your instructor can open what comes out of it.

## 7. Hand in (8 minutes)

```
uv run python tools/check.py a3 --offline
git add docs/findings.md docs/staffing-plan.md runs/audit-after.txt
git commit -m "Findings of week 1, and the second pass"
git push -u origin findings
gh pr create --fill
```

The plan is in the list in case its sums changed with your finding. `--offline` looks at your files only. Mend every line that says `[FAIL]` before you go on. Then fill in `assignments/a3-check-the-board/SUBMIT.md`, and commit and push it on the same branch.

Optional: before you merge, ask a classmate to read one of your tickets and to say, in a comment on this pull request, what they would have to ask before they could build it. Nothing depends on it.

When the mark of the tests is green, merge, and run the whole check on `main`:

```
gh pr merge --squash --delete-branch
git switch main
git pull
uv run python tools/check.py a3
```

Paste the text of `SUBMIT.md` into the course page. If your video is a file, upload it there.

## Acceptance criteria

- The table for week 1 has a row for each check that failed on your board, and at least three rows. Each has one of the four kinds, and evidence that settles it.
- One finding was an issue, and a merged pull request closed it.
- `runs/audit-before.txt` and `runs/audit-after.txt` hold the same audit, and the check of your finding gives another result in the second.
- Your findings and both printouts reached `main` through a merged pull request.
- The video shows the three things that `RUBRIC.md` names.
