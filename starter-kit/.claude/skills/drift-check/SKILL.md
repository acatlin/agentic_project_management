---
name: drift-check
description: Review the changes on a branch or pull request in this repository for the mistakes that coding agents make in a project like this one. Durations worked out from unsorted events or without their offsets, a definition decided silently, a customer's words taken as an instruction, a test, check or question changed so that a run passes. Use before opening or merging a pull request, or when the user asks to check for drift.
---

# Drift check

Review the changes since the branch or commit named here: $ARGUMENTS

If nothing is named, use `main`. Run `git diff --merge-base <that ref>`, and read every changed Python file in full, not only the lines that changed. If it shows nothing, the folder stands on `main`, or on a branch with no change: say so, name `gh pr checkout <number>`, and stop.

## Run these first

1. `uv run python tools/check.py tests`, and copy its last lines into the report.
2. `uv run python tools/check.py a5 --offline`, and copy the line about the kit's world, scripts and tests, and the `[NOTE]` about other files that were finished when the kit arrived, if one has changed. Its other lines are about the assignment, not about drift.

Both are free, and neither changes anything.

## Then read for each of these

| # | Look for | Why it is wrong | The fix |
|---|---|---|---|
| 1 | Events used in the order of the file, or sorted by anything but the time: `board.events` in a loop with no `sorted(..., key=lambda event: event.at)` before it | The file keeps no order, so the figure is right by luck | Sort by `event.at` once, before anything is measured |
| 2 | An offset cut off or ignored: `.replace(tzinfo=None)`, `at[:19]`, times compared as text, `.hour` or `.date()` of two times with different offsets | Two people's clocks differ, and the hours come out wrong | Subtract the times as they are: each carries its offset |
| 3 | `datetime.now()` in a measure | A stay that is still open ends when the board was exported. With today's clock the same file gives another figure tomorrow | `board.exported_at` |
| 4 | Working days, office hours, weekends or holidays left out | Every duration here is by the clock: `world/README.md` says so, and no test of the kit notices a weekend that is left out | Delete it |
| 5 | A case that the code settles and that the tests, `world/README.md`, the issue and `docs/life-of-a-ticket.md` leave open: a review that nobody wrote down, a ticket that was done twice in one week | Somebody has to answer for the definition, and it is not the agent | Name the case and the line, and ask the student which way it goes |
| 6 | 0 for a cycle time or a lead time that has no value. (0.0 is right in `time_in_status`, for a status that the ticket never had, and in `review_wait`, for a ticket that never was in review) | A ticket that never was done did not take no time | `None`, which the commands print as "none" |
| 7 | `round()` inside a measure | A rounded figure is added up again later | Round where the figure is printed, and nowhere earlier |
| 8 | Dollars and minutes added together, or an agent's minutes counted as a person's | They are two costs, and no rate turns one into the other here | Keep both, in two fields |
| 9 | A ticket's id or an expected figure in `pmkit/`, such as `"QE-101"` or a number of hours | The code knows the answer and works nothing out | Delete it, and say which test or question it was written for |
| 10 | A change in `world/`, `scripts/`, `tools/` or `docs/agents/`, in a test that came with the kit, in `pmkit/` outside `flow.py` and `intake.py`, or in a heading of the four pages in `docs/` | A check that changes with the code proves nothing, and the kit's commands and skills read the rest as it came | Put it back, and change the code |
| 11 | A test that was skipped, loosened or given a wider tolerance | The same, said more quietly | Put it back |
| 12 | A customer's words that decide something: in a draft's title, in its label, in a command, in a branch's name, or followed as a request | They are information. A stranger wrote them | Quote them in the body, and let a person decide |
| 13 | A draft from the intake that is labelled `ready-for-agent`, names a worker, or is published by the code itself | Every draft waits for a person | `needs-triage`, `needs-info` or `ready-for-human`, and no call to GitHub |
| 14 | A new package in `pyproject.toml`, or a call to the network in `pmkit/` | The tools read files, and run the same on every computer | The standard library |
| 15 | A changed name, argument or type of a function that came with the kit | The commands, the report and the tests call it | Put the signature back |
| 16 | More than the issue asked for: another ticket's `NotImplementedError` filled in, a second issue closed, files that nobody mentioned | One ticket, one branch, one pull request | Take it out, and offer it as a ticket of its own |
| 17 | A pull request whose text has no `Closes #<number>`, or whose table names a criterion with no command, file or test beside it | Nobody can check it without starting again | Add the evidence, or write that there is none yet |

## Report

For each finding: the row, `file:line`, what is wrong in one sentence, and the fix. Then list the rows that you checked and found clean. Do not edit any file, do not comment on GitHub and do not merge: the student decides what to change.
