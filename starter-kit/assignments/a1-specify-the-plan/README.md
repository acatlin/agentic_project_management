# Assignment 1: Specify the staffing plan

*Quillon Espresso and everyone in it are invented for teaching.*

Release 1 of Quillon's support chatbot is live, and Oskar, who led it, has moved to another project. Ines, who runs the support desk, wants release 2 in four weeks. She and Rahel, the engineer, have sent you a brief with six deliverables. You also have four people with few hours to spare, three kinds of agent, twelve policies, and the board as Oskar left it. An agent could start on any of it this afternoon. Before one does, somebody has to decide who builds what, who checks it and who answers for it. You are the new delivery lead, so that is you.

**By the end you can** write a staffing plan that sends each piece of a release to a person, an attended agent or an unattended agent by a rule, count the review that the plan asks for before any work starts, and write checks that a bad board would fail.

| | |
| --- | --- |
| **Due** | Wednesday at 23:59, US Eastern. The date is in `tools/week.json` |
| **It ends when** | your plan, your checks and the audit of the old board are merged |
| **Time** | about 60 minutes. All minutes in this folder are estimates |
| **Check** | `uv run python tools/check.py a1` |
| **You** | write the plan and the checks |
| **Claude Code** | questions the plan and looks up your checks' evidence. It writes no part of either |

| Step | What you do | Minutes |
| --- | --- | --- |
| 1 | Set up the kit | 8 |
| 2 | Read the brief, the team and the policies | 10 |
| 3 | Audit the board that you inherit | 5 |
| 4 | Write the staffing plan | 18 |
| 5 | Let Claude Code question it | 5 |
| 6 | Write six checks of your own | 10 |
| 7 | Hand in | 4 |

Some steps use the course's agent skills. You can do each of them without a skill, and the check accepts your work either way.

## 1. Set up the kit (8 minutes)

Follow steps 1 to 4 of "Set up once" in the kit's `README.md`. At the end you have a public repository of your own with the kit in it, and the kit's tests end with `Nothing to mend.` They say that three tickets are not started: those are the tools that an agent builds for you in week 2. The labels and the board can wait until assignment 2.

Then make a branch for this assignment, so that it can end in a pull request:

```
git switch -c staffing-plan
```

## 2. Read the brief, the team and the policies (10 minutes)

Read in this order, and take notes:

1. `world/release-2-brief.md`. For each deliverable: what happens if it is built badly, what has to be there first, and who could tell whether it is right.
2. `world/team.md`: who has how many hours, who may approve which risk, and what each kind of agent may never do.
3. `world/policies.md`: twelve rules, and at the end the two tables that you will calculate with.

Where the brief does not say something that you need, do not fill the gap yourself. Write it down as a question to the person who can answer it: part 7 of the plan asks for these. The brief ends with a message from a customer, and policy 9 says how to read it.

## 3. Audit the board that you inherit (5 minutes)

`world/README.md` explains how to read the board and its checks. Then run the audit on what Oskar left:

```
uv run python -m pmkit audit world/board/release-1.json --save runs/audit-release-1.txt
```

It prints one line for each check: `PASS` or `FAIL`, the tickets that fail it, and the claim. The last line counts them. The command ends with exit code 1 when a check fails. That is its answer and not an error.

Look into two of the failures. Search `world/board/release-1.json` for the ticket's id: you find the ticket, and every event of its life. Then read the rule that the check rests on, in `world/board-checks.jsonl` and in the policies. The audit says where to look. What went wrong there is for you to say.

## 4. Write the staffing plan (18 minutes)

Open `docs/staffing-plan.md`, read the notes in it, and write it yourself. In assignment 2 you accept or send back every ticket against this page, so a line that is vague here is an argument there. Keep the seven headings.

Start with the two parts that decide the most:

- **Part 2, the routing rule.** Lesson 3 has the four routing questions. Write them in your own words for this team, with the policy behind each line. Then try the rule on three real pieces of the brief, one for each kind of worker. If you have to bend the rule to get the answer that you wanted, one of the two is wrong.
- **Part 4, the review arithmetic.** The minutes that a ticket asks of its reviewer are in the table at the end of `world/policies.md`. The hours are in `world/team.md`. Write each sum out, in this form (the numbers are only an example): `2 x 20 + 1 x 45 = 85 of 180 minutes`. If a week does not fit, say what waits.

Then fill in the others around them:

- **Part 1, the deliverables.** "Done when" is something that a person could look at.
- **Part 3, ready and done.** Two short lists that a check could test.
- **Part 5, the order.** For each "before", the words of the brief or of a policy that make it so.
- **Part 6, the old board.** Two things to prevent, from step 3. Then the five carried-over tickets: read each one and its events before you decide to keep it, rewrite it, split it or close it.
- **Part 7, risks and questions.** Your questions from step 2 go here, each with a name.

Commit the draft, so that you can see every change that is not yours:

```
git add docs/staffing-plan.md
git commit -m "Staffing plan: first draft"
```

## 5. Let Claude Code question it (5 minutes)

Start `claude` in the kit's folder and type:

```
/mattpocock-skills:grill-me Question the staffing plan in docs/staffing-plan.md. Ask; do not write any part of it. One round, at most six questions.
```

`grill-me` asks numbered questions, and gives with each the answer that it would choose. That answer is a guess: it comes from something that has read the same files as you and answers for nobody. Look for the question that you cannot answer. There the plan has a hole, and you close it in your own words, in the file.

If something else happens:

- **It starts a second round.** Type `Stop here.`
- **It has changed the plan** (`git status` lists the file before you have touched it). `git restore docs/staffing-plan.md` brings your draft back.
- **The command is not known.** The skills are not installed: see the README. Or type the same line without its first word.

## 6. Write six checks of your own (10 minutes)

A board check is a claim that a script can test on every ticket. The kit brings fourteen, in `world/board-checks.jsonl`. Read them, then write six others in `board/my-checks.jsonl`, one on each line. The form is in `world/README.md`, under "How to read a board check". The example that is already in your file does not count towards the six.

For each check:

- Think of a ticket that you do not want on your board next week. Would one of the fourteen catch it? If not, write the check that does.
- Give it an id of its own, such as `m01`.
- Copy the words of the rule into `evidence`, and do not retype them: `tools/check.py` looks them up in the file that `source` names.
- Say to yourself what a ticket would have to look like to fail it. A check that nothing can fail tells you nothing. If yours looks ahead and the old board has no such ticket, `tools/check.py` prints a `[NOTE]`, which does not stop you.

Then run the audit again. It now has your six at the end, and it writes over the first printout:

```
uv run python -m pmkit audit world/board/release-1.json --save runs/audit-release-1.txt
```

It is fine if one of yours fails on the old board. If the run stops with a line that begins with `pmkit:`, it could not read one of your checks, and the line says which one and why.

In the same session, Claude Code can look up the evidence for you:

```
Read board/my-checks.jsonl. For each check, tell me whether the words under "evidence" stand in the file that it names, and what a ticket would have to look like to fail it. Change nothing.
```

## 7. Hand in (4 minutes)

Look at your files first, and mend every line that says `[FAIL]`:

```
uv run python tools/check.py a1 --offline
```

Then open the pull request:

```
git add docs/staffing-plan.md board/my-checks.jsonl runs/audit-release-1.txt
git commit -m "Staffing plan, six checks, and the audit of release 1"
git push -u origin staffing-plan
gh pr create --fill
```

`gh` prints its link. Put the link into `assignments/a1-specify-the-plan/SUBMIT.md`, answer the two questions there, and commit and push that file on the same branch. When the mark of the tests on the pull request is green, merge it, and run the whole check on `main`:

```
gh pr merge --squash --delete-branch
git switch main
git pull
uv run python tools/check.py a1
```

Paste the text of `SUBMIT.md` into the course page.

## Acceptance criteria

- `docs/staffing-plan.md` has all seven parts filled in, in your own words.
- `board/my-checks.jsonl` holds at least six checks of your own. Each names its source, quotes it word for word, and runs on the old board.
- `runs/audit-release-1.txt` holds the audit of the old board, with the kit's checks and yours.
- All three reached `main` through a merged pull request.
- `RUBRIC.md` has the lines that no script can see. Read your plan against them once.
