"""Linear: issues, as its API returns them, become a board. Reading only.

    SHAPE TO CONFIRM. This was written from Linear's public schema, read on 29 December 2026. No workspace has
    answered it yet, and the query that would bring these fields has not been run.

    a ticket's field    where it is in Linear
    id, title           the issue's title, "QE-205: Answer by region". With no such start, Linear's own `identifier`
    worker              the delegate, by its name: "Attended agent" or "Unattended agent". An issue with an assignee and
                        no delegate is a person's, and the assignee builds. With neither, nobody has been chosen yet
    reviewer, accountable, risk, size, source
                        a label for each: reviewer-rahel, accountable-ines, risk-medium, size-s, source-brief. Where
                        nothing names an accountable person, the assignee is, who is always a person in Linear
    parent              the name of the project milestone, "D2: Answers by region", before the colon
                        A line at the top of the description counts before each of these (see pmkit/trackers/__init__.py)
    blocked_by          the relations of the type `blocks` that point at the issue (`inverseRelations`). Where it has
                        none, the `Blocked by` line
    criteria, evidence  the task list under "Acceptance criteria" and the links under "Evidence", in the description
    labels              the other labels
    status              the state's name, from the table below. In Review is not among a new team's states: add it
    created_at          createdAt; closed_at is completedAt
    events              the entries of `history` that change the state, with the actor where they are on the team

What does not map: a delegate with any other name, because it says which program builds and not whether anybody watches
it (a `Worker:` line can say so); the assignee of a ticket that an agent builds, who directs the work; estimate,
priority, project, cycle and sub-issues. Linear keeps no minutes and no dollars, so there are no `work` events, and a
review of a pull request is not in its history.

An issue whose state has the type `canceled` or `duplicate` is no ticket, and is left out.
"""

from datetime import UTC, datetime

from pmkit.model import STATUSES, Board, Deliverable, Event, Team
from pmkit.trackers import (fields_in_labels, fill_in, find_person, find_worker, make_event, make_ticket, read_status, read_text,
                            refuse_twins, split_title)

STATE_NAMES = {"Backlog": "backlog", "Todo": "ready", "In Progress": "in_progress", "In Review": "in_review",
               "Done": "done"}
FIELD_LABELS = ("reviewer", "accountable", "risk", "size", "source")  # a label may hold any of them
ENDED = ("completed", "canceled", "duplicate")  # an issue in such a state, and on no board, holds nothing up


def board_from_linear(issues: list[dict], team: Team, deliverables: tuple[Deliverable, ...] = ()) -> Board:
    """The board of a team, oldest ticket first. `issues` is the list at `data.team.issues.nodes` in Linear's answer."""
    issues = sorted(filter(is_ticket, issues), key=lambda issue: time_of(issue["createdAt"]))
    ids = {issue["identifier"]: ticket_id(issue) for issue in issues}
    refuse_twins(ids)
    tickets, events = [], []
    for issue in issues:
        id = ids[issue["identifier"]]
        blockers = [one["issue"] for one in nodes(issue, "inverseRelations") if one["type"] == "blocks"]
        text, labels = fields_in_labels(read_text(issue.get("description")), [one["name"] for one in nodes(issue, "labels")],
                                        FIELD_LABELS)
        text = fill_in(text, worker=who_builds(issue, team), deliverable=(issue.get("projectMilestone") or {}).get("name"))
        assignee = find_person(names_of(issue.get("assignee")), team)
        tickets.append(make_ticket(
            id=id, title=split_title(issue["title"])[1], text=text, team=team,
            status=read_status(issue["state"]["name"], STATE_NAMES, id),
            labels=labels, created_at=time_of(issue["createdAt"]), closed_at=time_of(issue.get("completedAt")),
            blocked_by=[ticket_id(one) for one in blockers if one["identifier"] in ids
                        or one["state"]["type"] not in ENDED] if blockers else None, ids=ids,
            assignee=assignee, accountable=assignee))
        events += history(id, issue, team)
    return Board("Linear issues", datetime.now(UTC).replace(microsecond=0), STATUSES, tuple(deliverables), team.workers,
                 tuple(tickets), tuple(sorted(events, key=lambda event: event.at)))


def is_ticket(issue: dict) -> bool:
    return issue["state"]["type"] not in ("canceled", "duplicate")


def ticket_id(issue: dict) -> str:
    return split_title(issue["title"])[0] or issue["identifier"]


def who_builds(issue: dict, team: Team) -> str | None:
    """What a `Worker` line would say: the delegate, who is an agent, or a person where somebody is assigned alone."""
    if issue.get("delegate"):
        return find_worker(issue["delegate"]["name"], team) or issue["delegate"]["name"]
    return "person" if issue.get("assignee") else None


def names_of(user: dict | None) -> list[str]:
    """Linear knows a person by a full name and by a shorter one that others see."""
    return [user[name] for name in ("name", "displayName") if user.get(name)] if user else []


def nodes(issue: dict, name: str) -> list[dict]:
    """The items of a list. Linear puts every list under `nodes`."""
    return (issue.get(name) or {}).get("nodes") or []


def time_of(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def history(ticket: str, issue: dict, team: Team) -> list[Event]:
    """The entries of the history that go from one state to another."""
    return [make_event(ticket, time_of(entry["createdAt"]), "status",
                       by=find_worker((entry.get("actor") or {}).get("name"), team),
                       frm=read_status(entry["fromState"]["name"], STATE_NAMES, ticket),
                       to=read_status(entry["toState"]["name"], STATE_NAMES, ticket))
            for entry in nodes(issue, "history") if entry.get("fromState") and entry.get("toState")]
