# The life of a ticket on this team

<!--
Assignment 4. Write this before the three tool tickets are built: their acceptance criteria come from parts 4 and 5.
Replace every TODO and keep the six headings: tools/check.py reads them. Two pages are enough.
Take the facts from world/policies.md, world/team.md and your own staffing plan. Quillon Espresso is invented.
-->

## 1. The steps and their gates

<!-- One row for each move a ticket can make. Who or what may make it, what must be true first, and where the record of it is kept. -->

| Move | Who or what may make it | What must be true first | Where the record is |
|---|---|---|---|
| Backlog to Ready | TODO | TODO | TODO |
| Ready to In progress | TODO | TODO | TODO |
| In progress to In review | TODO | TODO | TODO |
| In review to Done | TODO | TODO | TODO |
| In review back to In progress | TODO | TODO | TODO |
| Done, reopened | TODO | TODO | TODO |

## 2. Who moves a status

<!--
For each move above you chose a person, a rule of the tracker, or an agent. Say what your choice risks, and what you would
see on the board if it went wrong. Lesson 6 has the three choices.
-->

TODO

## 3. Review, by risk tier

<!-- What a reviewer reads first, and the least evidence that counts, for each tier. Say what the review agent may do, and what it may never do. -->

| Risk tier | Who reviews | Reads first | The least evidence that counts |
|---|---|---|---|
| low | TODO | TODO | TODO |
| medium | TODO | TODO | TODO |
| high | TODO | TODO | TODO |

The review agent may: TODO

The review agent may never: TODO

## 4. From a finding to a ticket

<!--
The evaluation marks an answer as wrong. Say which marks become a ticket without a person looking first and which wait,
how two marks with one cause become one ticket, how a finding that is already on the board is caught, what happens
to words that a customer wrote, and what the new ticket must carry. Name the policy behind each line. Where a test in
tests/test_ticket3_intake.py settles a case, your page says the same.
-->

TODO

## 5. The measures, defined

<!--
One sentence for each, exact enough that two people would work out the same figure from the same events. The glossary
gives the plain meaning. Then an awkward case for each, and what you decided.

Some awkward cases are settled already, by a test or by world/README.md, and your page says the same there: nights and
weekends count; cycle time runs to the last entry into Done, and a ticket that never was in progress has none; a wait
ends when the reviewer answers, and one that nobody has answered runs to the export; every ticket has a review wait, in
hours, because the report counts with it, and for one that never was in review it is 0, because there is nothing to add
up; each time a ticket leaves Done is rework.

Others are yours, such as how many hours to give where nobody wrote a review down, and how to count a ticket that was
done twice in one week.
-->

| Measure | My definition | The awkward case, and what I decided |
|---|---|---|
| Time in status | TODO | TODO |
| Cycle time | TODO | TODO |
| Review wait | TODO | TODO |
| Rework | TODO | TODO |
| Cost of a ticket | TODO | TODO |
| Throughput | TODO | TODO |

## 6. What the weekly report must show

<!-- For Ines, who has ten minutes on a Friday. In order. For each line: what decision it helps her make. -->

| The report shows | So that Ines can decide |
|---|---|
| TODO | TODO |
| TODO | TODO |
| TODO | TODO |
| TODO | TODO |
