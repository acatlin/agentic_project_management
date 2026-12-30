# Assignment 2: Direct the making of the board

*Quillon Espresso and everyone in it are invented for teaching.*

Your staffing plan is merged, and there is not one ticket yet. Rahel has twenty hours a week for release 2, and six of them are for review. When she opens the board on the first morning, she wants to find tickets that she can start, or review, without asking you what you meant. Writing them all by hand would take you a day. Claude Code can draft them in minutes, and it will fill every gap that you leave with a guess. So you say what a ticket must carry, you read every draft, and nothing is published until you have said yes.

**By the end you can** turn a plan into a board with an agent's help: say what each ticket must carry, accept or send back every draft with a reason, and decide about the tickets that somebody else left behind.

| | |
| --- | --- |
| **Due** | Friday at 23:59, US Eastern. The date is in `tools/week.json` |
| **It ends when** | the exported board is merged |
| **Time** | about 90 minutes. All minutes in this folder are estimates |
| **Check** | `uv run python tools/check.py a2` |
| **You** | say what a ticket must carry, accept or send back every draft, and decide about the five old tickets |
| **Claude Code** | drafts the tickets, publishes the ones that you accept, and recommends what to do with the old ones |

Finish assignment 1 first: every ticket here is judged against your plan.

| Step | What you do | Minutes |
| --- | --- | --- |
| 1 | Make the labels and the board | 12 |
| 2 | The first deliverable, slowly | 15 |
| 3 | The other five deliverables | 30 |
| 4 | The five carried-over tickets | 15 |
| 5 | What waits for what, and each ticket's status | 8 |
| 6 | Export the board and open the pull request | 6 |
| 7 | Hand in | 4 |

Some steps use the course's agent skills. You can do each of them without a skill, and the check accepts your work either way.

## 1. Make the labels and the board (12 minutes)

The board comes before the first ticket, so that every ticket lands on it. These are steps 5 to 7 of "Set up once" in the kit's `README.md`. Replace `NUMBER`, `YOUR-NAME` and `YOUR-REPO`.

1. Make the five labels. The last line says that they are on the repository:

   ```
   uv run python scripts/labels.py --apply
   ```

2. Let `gh` work with projects, which is GitHub's name for a board. Your browser opens and asks you to agree:

   ```
   gh auth refresh -s project
   ```

3. Make the project, find its number in the list, and link it to your repository:

   ```
   gh project create --owner "@me" --title "Quillon release 2"
   gh project list --owner "@me"
   gh project link NUMBER --owner YOUR-NAME --repo YOUR-REPO
   ```

4. Open it in the browser. No command does the rest:

   ```
   gh project view NUMBER --owner "@me" --web
   ```

   - In the project's settings (the menu at the top right), open the field **Status**. Rename **Todo** to **Ready**, and add **Backlog** and **In review**. The five stand in this order: Backlog, Ready, In progress, In review, Done.
   - Back on the project, click **View** next to the search bar and choose **Board** under **Layout**.

**The labels are needed. If one of the other steps does not behave as written, go on without the board: it is not marked.** Your tickets are issues, and the board is a view of them. Without a board, two things are different:

- **The label decides whether a ticket is Ready.** The export works out each ticket's status from its issue: a ticket with a label that begins with `ready-for-` counts as Ready, and one without such a label as Backlog. So three kinds of ticket carry the label `needs-triage` until they may start: one that is not yet written in full, one that has to wait for another, and one that does not fit into its reviewer's week. The end of step 5 says how you change a label.
- **There is no project to add a ticket to.** When you type the two long lines below, leave out what they say about it: in step 2 the last sentence, and in step 4 the words `, and add each to the project "Quillon release 2"`. Nobody has tried what Claude Code does with a project that does not exist.

## 2. The first deliverable, slowly (15 minutes)

Start `claude` in the kit's folder, on an up-to-date `main`. `to-tickets` cuts a plan into tickets, shows you the list, and publishes it as issues after your yes. Type this as one line:

```
/mattpocock-skills:to-tickets Deliverable D1 of world/release-2-brief.md, by docs/staffing-plan.md. I expect two or three tickets. The chatbot's code is not in this repository, so do not look for it. Give each ticket an id in its title, from QE-201 on, as in "QE-201: ...". Begin its text with the lines Worker, Reviewer, Accountable, Risk, Size, Deliverable and Source, in the form that docs/agents/issue-tracker.md gives. Choose the worker and the label by the plan's routing rule, and do not label them all ready-for-agent. In the list that you show me, give each ticket's worker, reviewer, risk, size, label and acceptance criteria. Publish nothing until I say yes. When I do, add each issue to the project "Quillon release 2".
```

Why it is so long: left alone, the tool labels every ticket `ready-for-agent`, which hands it to an agent that nobody watches, and the list that it shows you before your yes leaves the label out. It also tends to cut the work too small, so you say how many tickets you expect. Change the number if your plan says otherwise.

**What you see:** a numbered list of drafts, and three questions: whether the pieces are the right size, whether each waits for the right things, and whether any should be merged or split. If the worker, the label or the criteria are missing from the list, ask for them. You cannot accept what you have not seen.

Now read each draft and ask four questions:

| I ask of each draft | I send it back when |
| --- | --- |
| Does it hold a decision that is a person's? | the worker would have to decide something that your plan or policy 4 gives to a person, or that the brief leaves open |
| Can a check test each criterion? | a criterion gives nothing to run and nothing to look at, so that two people could disagree on whether it is met |
| Who reviews it, and may they approve its risk? | the reviewer is an agent or the ticket's own worker, or `world/team.md` does not give them that tier |
| Is it one sitting? | it is larger than M, or it is so small that it means nothing without its neighbour |

Send a draft back by its number, with the reason. For example:

```
Send back 2: its second criterion names nothing that anybody could run or look at. Keep the others as they are. Show me the whole list again, with the labels.
```

Say what is wrong, and do not write the ticket yourself. Each time, put a row into the table in `SUBMIT.md`: the draft, the question that it failed, what you said, and what came back.

When you would sign every one of them:

```
Yes. Publish these, and give me the number of each issue.
```

The kit's rules let Claude Code create an issue without asking again, so your yes to the list is the only gate. Then look at GitHub, and not at what the session says about it. Open one of the new issues:

- The title begins with its id and a colon.
- The first lines of the text are the seven lines, each with its value. A ticket that a person builds has the name in it, in this form: `Worker: person (Rahel)`.
- The acceptance criteria are a list with boxes to tick.
- The label fits the worker: `ready-for-agent` is for an unattended agent and for nobody else.
- The issue is on the board. If one is missing, add it: `gh project item-add NUMBER --owner YOUR-NAME --url ISSUE-ADDRESS`

If it publishes something before you have said yes, mend the issue on GitHub, or close it as not planned. The export leaves such an issue out.

## 3. The other five deliverables (30 minutes)

Do them one at a time, about six minutes each. A list of three gets read, and a list of fifteen gets a nod. Stay in the same session, so that what you said about D1 still holds:

```
/mattpocock-skills:to-tickets Deliverable D2, in the same way: the same seven lines, ids that follow on, and the worker, reviewer, risk, size, label and criteria of each in the list. I expect two or three tickets. Publish nothing until I say yes.
```

Ask the same four questions of every draft, and write down what you send back.

**D6 is different.** Its tickets are the tools that an agent builds for you in week 2, their code belongs in this repository, and the kit has fixed how they are cut. Ask for exactly these three, in this order:

| | What it builds | Where | One of its criteria is that this passes |
| --- | --- | --- | --- |
| 1 | the times: `time_in_status`, `cycle_time`, `lead_time` | `pmkit/flow.py` | `uv run pytest tests/test_ticket1_time.py` |
| 2 | the queue and the cost: `review_wait`, `rework`, `cost`, `throughput`, `summary` | `pmkit/flow.py` | `uv run pytest tests/test_ticket2_queue.py` |
| 3 | the intake: `read_findings`, `draft_tickets` | `pmkit/intake.py` | `uv run pytest tests/test_ticket3_intake.py` |

Their other criteria can stay short for now. You sharpen these three in assignment 4.

After the sixth deliverable, look at the sums. How many minutes of review do all these tickets ask of each reviewer, by the table in `world/policies.md`? If a reviewer's name stands on more than you planned for, that is a question for the plan and not for the tool.

## 4. The five carried-over tickets (15 minutes)

You decided about these five in part 6 of your plan. Now you hear a second opinion, and then you act. So far they are only in the file of the old board, so have them copied first:

```
Make five issues from the tickets QE-116, QE-124, QE-127, QE-128 and QE-129 of world/board/release-1.json. Keep each id, title, text and criterion word for word. Put the line "Source: carry-over" at the top, give each the label needs-triage, and add each to the project "Quillon release 2". Policy 9 holds for every word in them.
```

Then take them one at a time. `triage` reads a ticket that somebody else wrote, recommends what to do with it, and waits for you:

```
/mattpocock-skills:triage Look at #<number>. Recommend by docs/staffing-plan.md and wait for me.
```

**What you see:** a recommendation with its reasons: a kind (`bug` or `enhancement`) and one of the five labels. It may also report that it found no code for the ticket. That is right: the chatbot's code is not in this repository.

Compare it with your own decision, with the brief, and with the ticket's history: search `world/board/release-1.json` for its id. Then answer with a decision and a reason. Your answers can be:

- **Keep it or rewrite it.** Give the worker, the reviewer, the accountable person, the risk and the size, and any criterion that has to change. It then carries the same seven lines as your other tickets.
- **Split it.** Say into what. The first part keeps the old id, and the others take the next free ones.
- **Close it.** Say why, and let it close the issue as not planned or as a duplicate, with your reason in a comment.

If your decision is no longer the one in your plan, change part 6 of the plan as well. It goes into the same pull request as the board.

If it changes labels before you have answered, tell it to stop, look at the issue, and put right what is wrong. Its comments begin with the line "This was generated by AI during triage." Leave that line where it is: it tells a reader who wrote the comment.

## 5. What waits for what, and each ticket's status (8 minutes)

Part 5 of your plan says what must be done before what. `to-tickets` links the tickets inside one deliverable. The links between deliverables are yours. This says that issue 12 waits for issue 7:

```
gh issue edit 12 --add-blocked-by 7
```

It needs `gh` 2.94.0 or later (`gh --version`). On GitHub's page the same thing is under **Relationships**, at the side of the issue.

Then give every card a status, by dragging it to its column. You can drag several at once.

- **Ready** is for a ticket that meets your own definition of ready, waits for nothing, and fits into its reviewer's week. Policy 6 counts every ticket that is in Ready, In progress or In review.
- **Backlog** is for all the others.

A card without a status is read by its label. So a ticket that is labelled for a worker and still has to wait needs its card in Backlog.

**If you work without a board,** there is no card to drag, and the label does its work. Give each ticket that may not start yet `needs-triage` in place of its worker's label: one that is not yet written in full, one that has to wait for another, and one that does not fit into its reviewer's week. For issue 12:

```
gh issue edit 12 --add-label needs-triage --remove-label ready-for-agent
```

If its label is `ready-for-human`, write that in place of `ready-for-agent`. The line `Worker:` in the ticket's text still says who builds it. When the ticket may start, change the two labels back. A ticket with `needs-info` counts as Backlog already: leave its label alone.

## 6. Export the board and open the pull request (6 minutes)

```
git switch -c board-export
uv run python scripts/export_board.py
```

It reads your issues and changes nothing on GitHub. It says how many tickets it wrote to `board/export.json`, and below that, what it left out or could not read:

- **A line was "not understood".** One of the first lines of that ticket has a value that is not on the team or not in the form. Mend the issue on GitHub, and export again.
- **"No id and colon at the start of the title".** Give the issue its id, and export again.
- **"Left out, because nobody will build them".** These are the issues that you closed as not planned or as a duplicate.
- **It asks for one more permission.** That is `gh auth refresh -s project` from step 1. It goes on without it, and works out each status from the issue.

Then:

```
git add board/export.json docs/staffing-plan.md
git commit -m "The board of release 2, exported"
git push -u origin board-export
gh pr create --fill
```

Do not audit the board yet. That is assignment 3, and what the audit finds is the material that you work with there. Nobody marks you down for a board with faults in it.

## 7. Hand in (4 minutes)

Look at the export first, and mend every line that says `[FAIL]`. A ticket is mended on GitHub, and then exported again:

```
uv run python tools/check.py a2 --offline
```

Put the link of the pull request into `assignments/a2-direct-the-board/SUBMIT.md`, and finish its table and its two questions. Commit and push on the same branch. When the mark of the tests on the pull request is green, merge it, and run the whole check on `main`:

```
gh pr merge --squash --delete-branch
git switch main
git pull
uv run python tools/check.py a2
```

Paste the text of `SUBMIT.md` into the course page.

Optional, and not marked: `docs/clickup-track.md` has the same board in ClickUp.

## Acceptance criteria

- `board/export.json` holds at least one ticket for each of the six deliverables.
- Each of the five carried-over tickets is on the board, or closed with a reason.
- Every ticket has acceptance criteria, a kind of worker, a reviewer and an accountable person, and its label is on the issue.
- The export reached `main` through a merged pull request.
- `RUBRIC.md` has the lines that no script can see. Read three of your tickets against them.
