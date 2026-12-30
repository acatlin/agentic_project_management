# Findings

<!--
Assignments 3 and 6. Replace every TODO in the week you are in. The file names and check ids are read by tools/check.py,
so copy them exactly. Quillon Espresso is invented.
-->

## Week 1: the audit of my board

<!--
Assignment 3. One row for each check that failed on board/export.json, the kit's checks and your own.
If fewer than three failed, take the remaining rows from the audit of world/board/release-1.json and say so under Board.

Sort each failure. Ask in this order, and stop at the first yes:

1. Is the ticket wrong?                                              board fault
2. Is the ticket what my plan says, and the plan is wrong or silent? plan fault
3. Is the ticket right on GitHub, and the export shows it wrong?     record fault
4. Are ticket, plan and export right, and the check is wrong?        wrong check

Write one of those four under Kind. The evidence is what settles it: the ticket's own words, a line of your plan, a policy.
x01 is an example. Leave it or delete it.
-->

| Check | Board | Ticket | Kind | Evidence | What would mend it |
|---|---|---|---|---|---|
| x01 | mine | QE-299 | board fault | The ticket has one acceptance criterion, "works well", and policy 2 asks for two that a check can test. | Two criteria that name what to run |
| TODO | TODO | TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO | TODO | TODO |

### The finding I sent back

- Why this one, and not another: TODO
- The check it failed: TODO (an id such as `c06`)
- The issue: #TODO
- The pull request: #TODO
- Before: `runs/audit-before.txt`. After: `runs/audit-after.txt`
- What changed, in one sentence: TODO

### What the audit cannot see

<!-- Two things that are wrong, or could be, on a board that passes every check. One must come from your own board. -->

TODO

## Week 2: the answers run

<!--
Assignment 6. One row for each flow question that failed in runs/answers-before.txt.

Sort each failure. Ask in this order, and stop at the first yes:

1. Does the code work the figure out wrongly, by the definition you wrote?   tool fault
2. Is the code right, and the board's history wrong or incomplete?           record fault
3. Does your definition not say what to do in this case?                     definition gap
4. Are the code, the history and the definition right, and the question's
   expected answer wrong?                                                    wrong check

Write one of those four under Kind. The evidence is the event lines themselves.
y01 is an example. Leave it or delete it.
-->

| Question | The tool said | Expected | Kind | Evidence from the events | What would mend it |
|---|---|---|---|---|---|
| y01 | 26.0 hours | 2.0 hours | tool fault | The ticket entered In review at 16:00 and was reviewed at 18:00 the same day. The code measured to the next status change, a day later. | Stop the wait at the first review event |
| TODO | TODO | TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO | TODO | TODO |

### The figure I checked by hand

- The question: TODO (an id such as `f04`)
- The events I used, as they stand in the file: TODO
- The arithmetic: TODO
- My figure, and the tool's: TODO

### The finding I sent back

- Why this one, and not another: TODO
- The question it failed: TODO
- The issue: #TODO
- The pull request: #TODO
- Before: `runs/answers-before.txt`. After: `runs/answers-after.txt`
- What changed, in one sentence: TODO

### What the report cannot show

<!-- Two things about how this team works that no figure in runs/report.md can tell Ines, and where she would have to look instead. -->

TODO
