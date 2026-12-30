"""What the three trackers share: how a ticket's fields are written in the text of an issue or a task.

The title begins with the ticket's id and a colon. The first lines of the text carry the fields:

    Worker: agent-unattended
    Reviewer: Rahel
    Accountable: Ines
    Risk: medium
    Size: S
    Deliverable: D2
    Source: brief
    Blocked by: QE-203, QE-204

    ## Acceptance criteria
    - [ ] ...
    ## Out of scope
    ## Evidence

Only the first lines count as fields, down to the first line that is something else. A line further down that looks
like a field is text, because a pasted message may hold anything.

Linear and ClickUp have no field for a reviewer, an accountable person, a risk tier, a size or a source. A ticket may
carry them there as labels or tags, made of the field's name, a hyphen and the value: `reviewer-rahel`, `risk-medium`,
`size-s`. Such a label is a field and no label of the ticket. A line at the top of the text counts before it.

A field that cannot be read (a reviewer who is not on the team, a kind of worker that is not one of the three) is
no error. The ticket loads with that field empty, and the audit then fails it: a faulty board can be audited. A
status that a tracker's table does not have is an error, because no figure would mean anything without it. Each
tracker has a table of its own: "Todo" is Ready on GitHub and Linear, and "TO DO" is Backlog in ClickUp.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime

from pmkit.load import LoadError
from pmkit.model import RISKS, SIZES, SOURCES, Event, Team, Ticket

FIELD_NAMES = ("worker", "reviewer", "accountable", "risk", "size", "deliverable", "source", "blocked by")
EMPTY = {"", "...", "-", "none", "n/a", "todo", "_no response_"}  # the last is what GitHub writes for a blank answer


@dataclass(frozen=True)
class Text:
    """The parts of an issue's text."""

    fields: dict[str, str]     # "worker" -> "agent-unattended", as written
    criteria: tuple[str, ...]  # the task-list items under "Acceptance criteria"
    evidence: tuple[str, ...]  # the links under "Evidence"
    body: str                  # the rest


# ------------------------------------------------------------------ from the text to its parts


def split_title(title: str) -> tuple[str | None, str]:
    """("QE-205", "Answer by region") from "QE-205: Answer by region". The id is None when there is none."""
    found = re.match(r"\s*([A-Z][A-Z0-9]*-\d+)\s*:\s*(.*)", title, flags=re.DOTALL)
    return (found.group(1), found.group(2).strip()) if found else (None, title.strip())


def read_text(text: str | None) -> Text:
    """The fields, the criteria, the evidence links and what is left of the text of an issue."""
    lines = re.sub(r"<!--.*?-->", "", text or "", flags=re.DOTALL).splitlines()  # a reader on GitHub sees none either
    fields, start = _first_lines(lines)
    sections: list[tuple[str, list[str]]] = [("", [])]
    fenced = False
    for line in lines[start:]:
        fenced ^= line.lstrip().startswith(("```", "~~~"))
        heading = re.match(r"\s{0,3}#{1,6}\s+(.+?)[\s#]*$", line)
        if heading and not fenced:
            sections.append((heading.group(1), []))
        else:
            sections[-1][1].append(line)

    criteria, evidence, rest = [], [], []
    for name, content in sections:
        plain = name.lower().strip(" :")
        if plain == "acceptance criteria":
            criteria += _tasks(content)
        elif plain == "evidence":
            evidence += _links(content)
        elif plain in FIELD_NAMES:  # GitHub's issue forms, and the skill to-tickets, put a field under a heading
            fields.setdefault(plain, " ".join(line.strip() for line in content if line.strip()))
        elif plain != "out of scope" or " ".join(content).strip().lower() not in EMPTY:  # a blank in the form says nothing
            rest += ([f"## {name}"] if name else []) + content
    return Text(fields, tuple(criteria), tuple(dict.fromkeys(evidence)), "\n".join(rest).strip())


def _first_lines(lines: list[str]) -> tuple[dict[str, str], int]:
    """The fields at the top of the text, and the number of the line where the rest begins."""
    fields: dict[str, str] = {}
    end = 0
    for number, line in enumerate(lines):
        plain = re.sub(r"[*`]", "", line).strip().removeprefix("- ")
        name, colon, value = plain.partition(":")
        if colon and name.strip().lower() in FIELD_NAMES:
            fields.setdefault(name.strip().lower(), value.strip())
            end = number + 1
        elif plain and not (plain.startswith("#") and not fields):  # a form may put one heading above the lines
            break
    return fields, end


def _tasks(lines: list[str]) -> list[str]:
    """The items of a task list, ticked or not. An item with no words in it is a blank of the form."""
    found = [re.match(r"\s*(?:[-*+]|\d+\.)\s+\[[ xX]\]\s*(.*)", line) for line in lines]
    return [one.group(1).strip() for one in found if one and re.search(r"\w", one.group(1))]


def _links(lines: list[str]) -> list[str]:
    """The web addresses, and the targets of Markdown links such as [the run](runs/after.txt)."""
    found = re.findall(r"(?<=\]\()[^)\s]+|(?<!\]\()https?://[^\s)>\]]+", "\n".join(lines))
    return [link.rstrip(".,;:!?'\"`*") for link in found]  # the full stop belongs to the sentence


# ------------------------------------------------------------------ from the words to a ticket


def value_of(fields: dict[str, str], name: str) -> str:
    value = re.sub(r"[*`]", "", fields.get(name, "")).strip()
    return "" if value.lower() in EMPTY else value


def fill_in(text: Text, **fields: str | None) -> Text:
    """The text with these fields where no line at its top gives them. A line with a blank after its colon gives nothing."""
    missing = {name: value for name, value in fields.items() if value and not value_of(text.fields, name)}
    return replace(text, fields={**text.fields, **missing})


def fields_in_labels(text: Text, labels: Iterable[str], names: tuple[str, ...]) -> tuple[Text, tuple[str, ...]]:
    """The text with the fields that stand in labels, such as `risk-medium`, and the labels that are left.

    `names` are the fields that a tracker keeps so. Two labels that give one field two values say nothing: which of
    them counts is not for a reader to choose, so the field gets a value that nobody can read.
    """
    found: dict[str, list[str]] = {}
    others = []
    for label in labels:
        name, _, value = label.partition("-")
        if name.lower() in names and value:
            found.setdefault(name.lower(), []).append(value)
        else:
            others.append(label)
    values = {name: said[0] if len(set(said)) == 1 else "either " + " or ".join(said) for name, said in found.items()}
    return fill_in(text, **values), tuple(others)


def find_worker(name: str | None, team: Team) -> str | None:
    """The id of somebody on the team, by name or by id, in capitals or not. None for anybody else."""
    wanted = (name or "").strip().lstrip("@").lower()
    return next((worker.id for worker in team.workers if wanted in (worker.name.lower(), worker.id.lower())), None)


def find_person(names: Iterable[str | None], team: Team) -> str | None:
    """The one person on the team among these names. None where there is nobody, and where there are two."""
    found = {find_worker(name, team) for name in names}
    people = [worker.id for worker in team.workers if worker.kind == "person" and worker.id in found]
    return people[0] if len(people) == 1 else None


def read_worker(value: str, team: Team, assignee: str | None = None) -> tuple[str | None, str | None]:
    """The kind of worker and the worker's id, from the `Worker` field.

    The field holds one of the three kinds. After `person` a name may follow: `person (Rahel)`. Where none does, the
    issue's assignee is the person who builds. An agent's ticket has an assignee too, who directs the work and is not
    its worker. The triage label is never used to guess the kind: whether the two agree is for the audit to say.
    """
    found = re.fullmatch(r"(person|agent-attended|agent-unattended)(?:[\s,:(]+(.*?)\)?)?", value.strip(), re.IGNORECASE)
    if not found:
        return None, None
    kind = found.group(1).lower()
    if kind == "person":
        return kind, find_person([found.group(2)], team) if found.group(2) else assignee
    return kind, next((worker.id for worker in team.workers if f"agent-{worker.agent_kind}" == kind), None)


def read_status(name: str, table: dict[str, str], ticket: str) -> str:
    """The module's word for a status, from the tracker's own table. Capitals and spaces make no difference."""
    status = {_squeezed(known): status for known, status in table.items()}.get(_squeezed(name))
    if status is None:
        raise LoadError(f'{ticket}: the status "{name}" is not one that this reader knows. They are '
                        f"{', '.join(table)}. Rename the status, or move the ticket.")
    return status


def _squeezed(name: str) -> str:
    return re.sub(r"\s+", "", name).lower()


def refuse_twins(ids: dict[str, str]) -> None:
    """Two issues with one ticket id cannot both be on a board. `ids` turns the tracker's names into ticket ids."""
    for id in ids.values():
        twins = [name for name, other in ids.items() if other == id]
        if len(twins) > 1:
            raise LoadError(f"{' and '.join(twins)} both begin with {id}. Give one of them an id of its own.")


def make_ticket(*, id: str, title: str, text: Text, team: Team, status: str, labels: tuple[str, ...],
                created_at: datetime, closed_at: datetime | None, blocked_by: list[str] | None, ids: dict[str, str],
                assignee: str | None = None, accountable: str | None = None) -> Ticket:
    """A ticket from the text of an issue and from what the tracker itself knows.

    `blocked_by` holds the tracker's own blockers that still count. It is None where the tracker has none at all, and
    only then the `Blocked by` line is read: `ids` turns the tracker's names in it ("#12") into ticket ids.
    `assignee` is the person on the team to whom the issue is assigned. `accountable` is used where the text names
    nobody at all, and not where it names somebody who is not on the team.
    """
    kind, worker = read_worker(value_of(text.fields, "worker"), team, assignee)
    answers = value_of(text.fields, "accountable")
    size, risk = value_of(text.fields, "size").upper(), value_of(text.fields, "risk").lower()
    source = _squeezed(value_of(text.fields, "source"))
    deliverable = re.match(r"D\d+\b", value_of(text.fields, "deliverable"), re.IGNORECASE)
    named = re.findall(r"#\d+|\b[A-Z][A-Z0-9]*-\d+\b", value_of(text.fields, "blocked by"))
    return Ticket(
        id=id, title=title, body=text.body, criteria=text.criteria, status=status, labels=labels,
        worker_kind=kind, worker=worker,
        reviewer=find_worker(value_of(text.fields, "reviewer"), team),
        accountable=find_worker(answers, team) if answers else accountable,
        size=size if size in SIZES else None,
        risk=risk if risk in RISKS else None,
        parent=deliverable.group(0).upper() if deliverable else None,
        blocked_by=tuple(dict.fromkeys([ids.get(one, one) for one in named] if blocked_by is None else blocked_by)),
        evidence=text.evidence,
        source=source if source in SOURCES else "brief",
        created_at=created_at, closed_at=closed_at,
    )


def not_understood(text: Text, ticket: Ticket) -> list[str]:
    """The lines at the top of an issue that say something of which nothing could be made."""
    worker = ticket.worker_kind if value_of(text.fields, "worker").lower() == "person" else ticket.worker
    made = {"worker": worker, "reviewer": ticket.reviewer, "accountable": ticket.accountable,
            "risk": ticket.risk, "size": ticket.size, "deliverable": ticket.parent}
    return [f"{name.capitalize()}: {value_of(text.fields, name)}" for name, value in made.items()
            if value is None and value_of(text.fields, name)]


def make_event(ticket: str, at: datetime, kind: str, **known) -> Event:
    empty = dict.fromkeys(("by", "frm", "to", "minutes", "usd", "result", "text"))
    return Event(ticket=ticket, at=at, kind=kind, **{**empty, **known})
