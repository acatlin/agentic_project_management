# The team

> Invented for teaching. Quillon Espresso, the people, the hours and the costs on this page are invented.

Four people and three kinds of agent work on the chatbot, and you lead the delivery. `team.json` holds the same figures for the tools.

## The people

| Person | What they do | Hours a week here | Of these, for review | May approve | Accountable for |
|---|---|---|---|---|---|
| **Ines** (`ines`) | Runs the support desk. Sponsor of the chatbot | 2 | 0 | Nothing | What customers are told and promised |
| **Rahel** (`rahel`) | Engineer. Reviews and merges code | 20 | 6 | Low, medium and high risk | The code, the search and the page |
| **Tobias** (`tobias`) | Support specialist. Knows the warranty rules, reviews answers and marks traces | 8 | 2 | Low and medium risk | The words of the desk |
| **Linh** (`linh`) | Data analyst. Keeps the test questions and the evaluation run in Phoenix | 10 | 1 | Low and medium risk | The test questions and the evaluation |
| **You** (`lead`) | Delivery lead. You write the tickets, direct the agents and run the board | 15 | 0 | Nothing | The board, and the weekly report |

Four things that the table does not show:

- **Rahel is the only person who may approve high risk.** A high-risk ticket that she builds herself has nobody left to approve it.
- **Ines gives two hours a week.** They go to the weekly review and to decisions that nobody else may take. She reviews no tickets.
- **You review nothing,** because you direct the agents whose work would be under review.
- **Linh works six hours ahead of the others.** What she records on the board carries her own offset, `+01:00`. Everybody else's carries `-05:00`.

What they read and write besides English: Ines has Spanish, Rahel and Tobias have German, Linh has Vietnamese.

Oskar led release 1 and has moved to another project. His name stands on the old board, and he takes no tickets, reviews or questions for release 2.

## The agents

They are named by what they are, and never given a person's name. An agent can be responsible for building a ticket. It is never accountable for one.

| Agent | What it may do | What it may never do | Cost of a run (invented) |
|---|---|---|---|
| **Attended agent** (`agent-attended`) | Build a ticket in a session that a person watches and answers. The ticket is labelled `ready-for-human`, because the person has to be there | Merge, approve, close a ticket, read a secret | about 0.90 dollars, and the watching person's time |
| **Unattended agent** (`agent-unattended`) | Take a ticket labelled `ready-for-agent`, build it alone and come back with a pull request | The same, and: take a matter reserved for people (rule 4) or a ticket with text from outside (rule 9) | about 0.40 dollars |
| **Review agent** (`agent-review`) | Read a pull request before the reviewer does, and leave comments | Approve, merge, or stand in for the reviewer | about 0.15 dollars |

A run is one start of an agent on one ticket. A ticket often takes more than one.
