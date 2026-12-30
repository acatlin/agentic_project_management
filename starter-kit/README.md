# Quillon Espresso, release 2: the project that you run

*Quillon Espresso, its people, its board and its customers are invented for teaching.*

Quillon Espresso makes home espresso machines and has a support chatbot. Release 1 of it is live, release 2 is about to start, and you are its new delivery lead: people and coding agents build it, and you decide who builds what, who checks it and what counts as done.

This folder becomes your own repository. In week 1 you write a staffing plan, direct Claude Code in making a board of tickets from it, and audit that board. In week 2 you specify how a ticket moves, direct Claude Code through three tickets that build the team's own reporting tools, and report on release 1's history with them.

You write no code. You write the plan, the tickets' criteria, the findings and the report, and you read everything that an agent hands you. Nothing here needs a key, costs money or calls a model, apart from your own Claude Code sessions.

## What you need first

- **git**, and **`gh`**, GitHub's command line. `gh --version` should say 2.97.0 or later.
  - With 2.94.0 to 2.96 everything in the assignments works. Only setting a card's status from the command line does not: drag the card instead.
  - With an older one the board cannot be exported. Update it: `winget upgrade --id GitHub.cli` on Windows, `brew upgrade gh` on macOS.
- **A free GitHub account.** `gh auth status` shows its name. If it does not, run `gh auth login`, choose GitHub.com and HTTPS, and sign in in the browser.
- **Claude Code**, signed in with your plan, with Matt Pocock's skills. `claude plugin list` shows `mattpocock-skills` as enabled. If not: `claude plugin install mattpocock-skills@claude-plugins-official`. Type the prefix every time, as in `/mattpocock-skills:triage`. Their set-up came with this kit, in `docs/agents/`, so nobody runs their set-up skill here.

The commands are the same in PowerShell, in Git Bash and in a Mac's terminal, except where two are given. The kit was tested on Windows 11. On macOS it was not.

## Set up once

**Steps 1 to 4 come before assignment 1.** They take about eight minutes.

1. **Install uv.** It fetches the right Python and the one package that the tests need. On Windows:

   ```
   winget install --id=astral-sh.uv -e
   ```

   On macOS:

   ```
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   Open a new terminal, where `uv --version` prints a number. If the command is not found there, sign out of the computer and in again.

2. **Unpack the kit** and rename the folder `apm-kit` that comes out of it to `quillon-release-2`. The right folder has this `README.md` in it: Windows may put it inside a second folder of the same name. Keep it out of OneDrive, iCloud and Dropbox, which hold on to files while they copy them.

3. **Make it your repository.** From inside that folder:

   ```
   git init -b main
   git add .
   git commit -m "The starter kit"
   gh repo create quillon-release-2 --public --source . --push
   ```

   It is public, so that whoever marks your work can open your links. Put nothing private in it.
   - `Author identity unknown`: git wants a name first. It prints the two commands that set it.
   - `Name already exists on this account`: use another name in the last command.
   - A line about the `workflow` scope: run `gh auth refresh -s workflow`, then `git push -u origin main`.

4. **Install, and look once.**

   ```
   uv sync
   uv run python tools/check.py tests
   ```

   The last line says `Nothing to mend.` The three tickets of week 2 are not started, so their tests were left out. A plain `uv run pytest` runs them too, and stays red until the end of assignment 5.

**Steps 5 to 7 are the first step of assignment 2.** Put your account's name in place of `YOUR-NAME`, your repository's in place of `YOUR-REPO`, and the board's number in place of `NUMBER`. These steps were read in GitHub's documentation on 29 December 2026, and nobody has tried them on a new account. The labels of step 5 are needed. If step 6 or 7 does not behave as written, go on without the board: it is not marked.

5. **Make the five triage labels.** The first command shows what the second will do:

   ```
   uv run python scripts/labels.py
   uv run python scripts/labels.py --apply
   ```

   A new repository has `wontfix` already, so the script makes the other four and brings that one up to date. You may run it twice.

6. **Make the board.** `gh` needs your permission for projects, once, in the browser:

   ```
   gh auth refresh -s project
   gh project create --owner "@me" --title "Quillon release 2"
   gh project list --owner "@me"
   gh project link NUMBER --owner YOUR-NAME --repo YOUR-REPO
   ```

   The list shows the number. If `gh` says that a scope is missing, the first command was not finished in the browser: run it again.

7. **Visit the board's page once,** because no command does this part: `gh project view NUMBER --owner "@me" --web`
   - In the project's settings, open the field **Status**. Rename **Todo** to **Ready**, and add **Backlog** and **In review**. The order is Backlog, Ready, In progress, In review, Done.
   - Back on the project, open **View** and choose the **Board** layout.

A new issue lands on the board when it is made with `--project "Quillon release 2"`. If one is missing, add it: `gh project item-add NUMBER --owner YOUR-NAME --url ISSUE-ADDRESS`

The board is only the view of your issues, and nothing in the hand-in check depends on it: the export reads a ticket's status from the board where it can, and otherwise works it out from what happened to the issue.

## The commands

Run them from the top folder. None of them costs anything, and only the two that say so ask GitHub.

| Command | What it reads | What you get |
|---|---|---|
| `uv run python -m pmkit audit BOARD` | a board, the team, the kit's checks and `board/my-checks.jsonl` | one line for each board check, with the tickets that fail it |
| `uv run python -m pmkit flow BOARD` | a board | time, waiting, rework and cost for each ticket. `--ticket ID` shows one ticket with its history |
| `uv run python -m pmkit answers BOARD` | a board and the flow questions | the tool's answer beside the expected one |
| `uv run python -m pmkit intake --findings world/findings --board BOARD` | the evaluation's findings and a board | draft tickets. It publishes nothing |
| `uv run python -m pmkit report BOARD --findings world/findings` | a board, the team, the policies and the findings | the status report, in Markdown |
| `uv run python scripts/export_board.py` | your issues and pull requests on GitHub | your own board, in `board/export.json` |
| `uv run python tools/check.py a1` | your files, your git history and GitHub | what is still to be mended before you hand in assignment 1. The same for `a2` to `a6` |
| `uv run pytest` | the code | the tests |

- `BOARD` is `world/board/release-1.json`, the board that you inherit, or `board/export.json`, your own.
- `--save FILE` keeps what a command prints, for example in `runs/audit-release-1.txt`. The assignments name the files.
- Only `audit` works from the start. The other four need the tickets of week 2, and say so in one line until those are built.
- The exit code is 0 when all is well, 1 when a check or a question failed, and 2 when the command could not run. A failed check is an answer and not an error. Where code that the agent wrote breaks, the command ends in a Python traceback, and exits with 1 as well: that is an error, and nothing was answered.

**What your own export can show.** From the labels, the pull requests and the closing of your issues it gives lead time, the wait for a review, and which ticket waits on whom. It gives no cycle time: GitHub records when you move a card, and the export does not read that. One figure can still appear, after a pull request was closed without a merge: a cycle time that starts with that pull request, and not when the work began. Leave it out. A pull request that began as a draft counts as in review from the day it was opened, so its wait for a review comes out too long. The export gives no dollars and no minutes either: nothing on GitHub records what a session of Claude Code on your own computer cost, or how long a person took. So every measure of week 2 is worked on the history of release 1, in `world/board/release-1.json`.

## The six assignments

| | Folder in `assignments/` | Due at 23:59, US Eastern | It ends when | Time, about |
|---|---|---|---|---|
| 1 | `a1-specify-the-plan/` | Wednesday, week 1 | the plan, your checks and the first audit are merged | 60 minutes |
| 2 | `a2-direct-the-board/` | Friday, week 1 | the exported board is merged | 90 minutes |
| 3 | `a3-check-the-board/` | Sunday, week 1 | the second pass is merged and your video is handed in | 120 minutes |
| 4 | `a4-specify-the-run/` | Wednesday, week 2 | the three tickets are written in full, each with what it waits for, and the specification is merged | 60 minutes |
| 5 | `a5-direct-the-tools/` | Friday, week 2 | the third pull request is merged | 90 minutes |
| 6 | `a6-check-the-run/` | Sunday, week 2 | the second pass and the report are merged and your video is handed in | 120 minutes |

Each folder has a `README.md` with the steps, a `RUBRIC.md` and a `SUBMIT.md`, the text that you post. The times are estimates. The dates are in `tools/week.json`. Do them in order: each needs the one before it.

`tools/check.py` prints one line for each thing that it looks at. Mend every `[FAIL]`; a `[NOTE]` does not stop you. With `--offline` it reads only your files and asks nothing of GitHub. It cannot tell whether your work is good.

## What Claude Code does, and what you do

| Claude Code | You |
|---|---|
| questions your plan and your specification | write them |
| proposes tickets, and publishes those that you accept | accept each ticket or send it back, with a reason |
| builds a ticket on a branch and opens a pull request | read it against the ticket's criteria, record the review, merge |
| runs the audit and the tests | say what each failure means |

**What a ticket looks like.** The title starts with the ticket's id, and the first lines are its fields. The issue forms in `.github/ISSUE_TEMPLATE/` have them ready, and the tools read them:

```
QE-298: Say on the page when the help centre was last read

Worker: person (Rahel)
Reviewer: Linh
Accountable: Ines
Risk: low
Size: S
Deliverable: D1
Source: brief

A customer sees at the foot of the page from which day the answers are.

## Acceptance criteria
- [ ] The foot of the page shows the date of the last reading, in words.
- [ ] With no date on record the line is missing, and the page shows no error.

## Out of scope
The date of each article.

## Evidence
```

`Worker` is `agent-unattended`, `agent-attended`, or a person with the name in brackets, as here. Without the name nobody can tell that somebody reviews their own work.

**One ticket, one branch, one pull request.** Read the pull request against the acceptance criteria, one by one, and look at the evidence for each. Record the review as a comment on the pull request, and in assignment 5 also in `assignments/a5-direct-the-tools/PR-REVIEW.md`. Then merge it yourself: `gh pr merge --squash --delete-branch`

**What the tests check shows.** On every pull request GitHub runs the kit's tests, and leaves out those of a ticket that nobody has started, so your pull requests of week 1 are green. In week 2 a ticket's tests count from the moment when its first function is built.

**What stops the agent is a rule and not its manners.** `.claude/settings.json` lets Claude Code read, write and edit issues without asking, their labels included. A label makes a ticket Ready wherever it has no card on a project board, or a card without a status, so the agent can do that by itself. Without a board that is every ticket. The agent can also put an issue on the board, or take it off, without asking you. It has to ask you before a push, before it opens, reviews or comments on a pull request, before it closes an issue or makes a label, and before `gh project` and `gh api`. Two commands are denied: `gh pr merge`, and a review that approves (`gh pr review --approve`). These rules hold in every mode, and they match the text of a command, so another way of writing one can slip past them: look at GitHub to see what was done, and not at what the session says about it.

`CLAUDE.md` tells Claude Code how to work here. Read it too. Two skills came with the kit: `/tutor` teaches by asking you questions, and `/drift-check` looks through a branch for the mistakes that agents make in a project like this one.

## Where things are

| Path | What it holds |
|---|---|
| `world/` | The company: the brief, the team, the policies, the board you inherit, its checks and questions, and the evaluation's findings. Start with its `README.md` |
| `docs/` | Your four pages: `staffing-plan.md`, `findings.md`, `life-of-a-ticket.md`, `status-report.md` |
| `docs/agents/` | What Matt Pocock's skills need to know about this repository. Leave it as it is |
| `board/` | `my-checks.jsonl`, your board checks after one worked example, and `export.json`, empty until you export your board |
| `runs/` | What the commands printed, where an assignment asks you to keep it |
| `pmkit/` | The tools. `flow.py` and `intake.py` are the three tickets of week 2, and everything else in it is finished |
| `scripts/`, `tests/`, `tools/` | The export and the labels, the tests, the hand-in check. Finished: leave them as they are |
| `.github/` | The forms for a ticket and a finding, the pull request's text, and the tests that GitHub runs |

`docs/clickup-track.md` shows the same board in ClickUp. It is optional, and no assignment needs it.

## When you are stuck

1. Read what was printed. In the hand-in check, each line marked `[FAIL]` says what is wrong and what to change, and the last line counts them. A command of `pmkit` that cannot run says why in one line, which begins with `pmkit:`. If it prints a Python traceback, there is a fault in the code, most likely in `pmkit/flow.py` or `pmkit/intake.py`, which the agent wrote. That is an error, although it exits with 1 like a failed check.
2. Type `/tutor` in Claude Code for a concept, and see the lesson that the assignment names.
3. Ask a classmate or your instructor. Send the command that you typed, all that it printed, and the link to your repository.
