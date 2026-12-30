# Triage Labels

The skills speak in terms of five canonical triage roles. This file maps those roles to the actual label strings used in this repo's issue tracker.

| Label in mattpocock/skills | Label in our tracker | Meaning                                  |
| -------------------------- | -------------------- | ---------------------------------------- |
| `needs-triage`             | `needs-triage`       | Maintainer needs to evaluate this issue  |
| `needs-info`               | `needs-info`         | Waiting on reporter for more information |
| `ready-for-agent`          | `ready-for-agent`    | Fully specified, ready for an AFK agent  |
| `ready-for-human`          | `ready-for-human`    | Requires human implementation            |
| `wontfix`                  | `wontfix`            | Will not be actioned                     |

When a skill mentions a role (e.g. "apply the AFK-ready triage label"), use the corresponding label string from this table.

In this repository only a ticket for an unattended agent (`Worker: agent-unattended`) carries `ready-for-agent`. A ticket that a person builds, alone or with an attended agent (`Worker: person (Rahel)`, `Worker: agent-attended`), carries `ready-for-human`, and its `Worker` line says which of the two. In a repository without a project board, a ticket that may not start yet carries `needs-triage` instead, whoever its worker is: `issue-tracker.md` says which tickets those are.

`uv run python scripts/labels.py --apply` makes the five labels. The names are fixed: the audit and the export read them.

The text and the table above the last two paragraphs are from Matt Pocock's skills, version 1.3.1 (MIT License, Copyright (c) 2026 Matt Pocock, in `LICENSE-mattpocock-skills.txt` beside this file).
