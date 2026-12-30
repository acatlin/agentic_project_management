"""ClickUp: tasks, as its API returns them, become a board. Reading only.

    SHAPE TO CONFIRM. This was written from the example replies in ClickUp's own API reference, copied on
    29 December 2026. No Workspace has answered it yet.

    a ticket's field    where it is in ClickUp
    id, title           the task's name, "QE-205: Answer by region". With no such start, its custom id or its own id
    worker, reviewer, accountable, risk, size, parent, source
                        a tag for each: worker-agent-unattended, reviewer-rahel, accountable-ines, risk-medium, size-s,
                        deliverable-d2, source-brief. The free plan counts every value of a Custom Field, and no tag.
                        A line at the top of the description counts before a tag (see pmkit/trackers/__init__.py)
                        With the tag worker-person the assignee builds, if that is one person on the team
    blocked_by          the task's dependencies: `depends_on`, where the task itself is the one that waits. Where it has
                        none, the `Blocked by` line
    criteria, evidence  the task list under "Acceptance criteria" and the links under "Evidence", in the description
    labels              the other tags
    status              the status's name, from the table below. ClickUp's TO DO is Backlog, not Ready
    created_at          date_created; closed_at is date_done, or else date_closed. Dates are texts, in milliseconds

What does not map: the assignees of a task that an agent builds (they direct the work), checklists, priority, points,
time estimates and Custom Fields. ClickUp's own "time in status" needs a paid plan and is not used.

The history is not in a task. ClickUp sends an event `taskStatusUpdated` for each move, to a program that waits for
it. Whoever keeps that log puts a task's events under the key `events` of the task, as they came. Without them the
board has no history. An event says who moved the card: a name that is on the team becomes `by`.

A task that was closed without being done, or that has the tag `wontfix`, is no ticket, and is left out.
"""

from datetime import UTC, datetime

from pmkit.model import STATUSES, Board, Deliverable, Event, Team
from pmkit.trackers import (fields_in_labels, find_person, find_worker, make_event, make_ticket, read_status, read_text,
                            refuse_twins, split_title)

STATUS_NAMES = {"TO DO": "backlog", "SPEC READY": "ready", "IN AGENT BUILD": "in_progress", "HUMAN REVIEW": "in_review",
                "DONE": "done"}
FIELD_TAGS = ("worker", "reviewer", "accountable", "risk", "size", "deliverable", "source")  # a tag may hold any of them


def board_from_clickup(tasks: list[dict], team: Team, deliverables: tuple[Deliverable, ...] = ()) -> Board:
    """The board of a List, oldest ticket first.

    `tasks` is the list under `tasks` in ClickUp's answer to Get Tasks, or a list of answers to Get Task.
    """
    given_up = {task["id"] for task in tasks if not is_ticket(task)}
    tasks = sorted(filter(is_ticket, tasks), key=lambda task: int(task["date_created"]))
    ids = {task["id"]: task_id(task) for task in tasks}
    refuse_twins(ids)
    tickets, events = [], []
    for task in tasks:
        id = ids[task["id"]]
        text = read_text(task.get("markdown_description") or task.get("description") or task.get("text_content"))
        text, labels = fields_in_labels(text, tags_of(task), FIELD_TAGS)
        waits_for = [one["depends_on"] for one in task.get("dependencies") or [] if one["task_id"] == task["id"]]
        tickets.append(make_ticket(
            id=id, title=split_title(task["name"])[1], text=text, team=team,
            status=read_status(task["status"]["status"], STATUS_NAMES, id),
            labels=labels, created_at=time_of(task["date_created"]), closed_at=time_of(task.get("date_done") or task.get("date_closed")),
            blocked_by=[ids.get(one, one) for one in waits_for if one not in given_up] if waits_for else None, ids=ids,
            assignee=find_person([one.get("username") for one in task.get("assignees") or []], team)))
        events += history(id, task, team)
    return Board("ClickUp tasks", datetime.now(UTC).replace(microsecond=0), STATUSES, tuple(deliverables), team.workers,
                 tuple(tickets), tuple(sorted(events, key=lambda event: event.at)))


def is_ticket(task: dict) -> bool:
    """Every List has a status of the type `closed`. A task that stands there, and not in DONE, was given up."""
    given_up = task["status"].get("type") == "closed" and task["status"]["status"].strip().upper() != "DONE"
    return not given_up and "wontfix" not in tags_of(task)


def task_id(task: dict) -> str:
    return split_title(task["name"])[0] or task.get("custom_id") or task["id"]


def tags_of(task: dict) -> list[str]:
    return [tag["name"] for tag in task.get("tags") or []]


def time_of(milliseconds: str | int | None) -> datetime | None:
    return datetime.fromtimestamp(int(milliseconds) / 1000, UTC) if milliseconds else None


def history(ticket: str, task: dict, team: Team) -> list[Event]:
    """The moves in the log of `taskStatusUpdated` events. The first status of a new task is no move."""
    events = []
    for sent in task.get("events") or []:
        if sent.get("event") != "taskStatusUpdated" or sent.get("task_id") != task["id"]:
            continue
        for item in sent["history_items"]:
            if item["field"] != "status" or not item["before"].get("status"):
                continue
            events.append(make_event(
                ticket, time_of(item["date"]), "status", by=find_worker((item.get("user") or {}).get("username"), team),
                frm=read_status(item["before"]["status"], STATUS_NAMES, ticket),
                to=read_status(item["after"]["status"], STATUS_NAMES, ticket)))
    return events
