"""Small boards and small answers from other tools, made in code. Everything in here is invented.

The project is the booking page of a tool library in Pine Street. Anneke and Wanjiru review, Dmitri answers for what
members are told, and Paolo is a member. Nothing here is taken from the companies in the rest of the course.
"""

import json
from datetime import datetime

from pmkit.model import STATUSES, Board, Deliverable, Event, Team, Ticket, Worker

ZONE = "-05:00"  # where most of the team works. Wanjiru is eight hours ahead, at +03:00.


def at(time: str) -> datetime:
    """"2026-03-02 09:00" in the team's own zone, or with the offset written after it: "2026-03-02 17:00 +03:00"."""
    day, clock, *offset = time.split()
    return datetime.fromisoformat(f"{day}T{clock}:00{offset[0] if offset else ZONE}")


def person(id: str, name: str, review_hours: float = 4, may_approve: tuple = ("low", "medium")) -> Worker:
    return Worker(id, "person", name, "Runs the tool library", None, 20, review_hours, may_approve, None)


def agent(kind: str) -> Worker:
    return Worker(f"agent-{kind}", "agent", f"{kind.capitalize()} agent", "Builds", kind, None, None, (), 0.4)


WORKERS = (person("anneke", "Anneke", 4, ("low", "medium", "high")), person("wanjiru", "Wanjiru", 2, ("low",)),
           person("dmitri", "Dmitri", 0, ()), agent("attended"), agent("unattended"), agent("review"))
TEAM = Team(WORKERS, {"S": 20, "M": 45}, {"low": 1, "medium": 1.5, "high": 2}, 2, 3.0)


def ticket(id: str = "TL-1", **changes) -> Ticket:
    """A ticket with nothing wrong with it. Say only what a test is about: ticket(size="L")."""
    given = dict(
        id=id, title="Show which tools are free", body="A member sees at once whether a tool can be booked.",
        criteria=("A free tool has a green mark.", "A lent tool shows the day it is due back."), status="backlog",
        labels=("ready-for-agent",), worker_kind="agent-unattended", worker="agent-unattended", reviewer="anneke",
        accountable="dmitri", size="S", risk="low", parent="D1", blocked_by=(), evidence=(), source="brief",
        created_at=at("2026-03-02 09:00"), closed_at=None)
    return Ticket(**{**given, **changes})


def event(ticket: str, time: str, kind: str, **known) -> Event:
    empty = dict.fromkeys(("by", "frm", "to", "minutes", "usd", "result", "text"))
    return Event(ticket=ticket, at=at(time), kind=kind, **{**empty, **known})


def moves(id: str, *steps: tuple[str, str]) -> list[Event]:
    """Status events from ("2026-03-02 10:00", "ready") and so on. The first one leaves the backlog."""
    statuses = ["backlog", *(status for _, status in steps)]
    return [event(id, time, "status", by="anneke", frm=before, to=status)
            for (time, status), before in zip(steps, statuses)]


def work(id: str, time: str, by: str, minutes: float, usd: float | None = None) -> Event:
    return event(id, time, "work", by=by, minutes=minutes, usd=usd)


def review(id: str, time: str, by: str = "anneke", minutes: float = 20, result: str = "approved") -> Event:
    return event(id, time, "review", by=by, minutes=minutes, result=result)


def board(tickets, events=(), exported: str = "2026-03-13 17:00") -> Board:
    """A board of these tickets, exported on a Friday afternoon."""
    tickets = (tickets,) if isinstance(tickets, Ticket) else tuple(tickets)
    return Board("Pine Street tool library", at(exported), STATUSES, (Deliverable("D1", "The booking page"),), WORKERS,
                 tickets, tuple(events))


# ------------------------------------------------------------------ Phoenix


def trace(number: int, question: str) -> list[dict]:
    """The three spans of one question, as Phoenix's client returned them on 29 December 2026: the first span first.

    The first span has no parent. It holds what was asked and answered; the two inside it hold other texts.
    """
    trace_id, first = f"{number:032x}", f"{number:015x}0"

    def span(place: int, name: str, kind: str, attributes: dict) -> dict:
        return {"id": f"span-{number}-{place}", "name": name,
                "context": {"trace_id": trace_id, "span_id": f"{number:015x}{place}"}, "span_kind": kind,
                "parent_id": None if place == 0 else first, "start_time": "2026-03-10T14:00:00+00:00",
                "end_time": "2026-03-10T14:00:01+00:00", "status_code": "OK", "status_message": "",
                "attributes": attributes, "events": []}

    return [span(0, "member question", "CHAIN", {"input.value": question, "output.value": f"Answer number {number}."}),
            span(1, "write the answer", "LLM", {"input.value": f"[TL#4] Passages.\n\n{question}", "output.value": "A draft."}),
            span(2, "find passages", "RETRIEVER", {"input.value": "words to search for"})]


def mark(number: int, label: str | None = "fail", note: str | None = "It names the wrong tool.", by: str = "HUMAN",
         day: int = 11, place: int = 0) -> dict:
    """One mark on a span of trace `number`: the first one, or the one in `place`. A mark has no trace id."""
    score = 0.0 if label == "fail" else 1.0
    return {"id": f"mark-{number}-{by}-{day}", "created_at": f"2026-03-{day:02d}T15:00:00+00:00",
            "updated_at": f"2026-03-{day:02d}T15:00:00+00:00", "source": "API", "user_id": None, "name": "review",
            "annotator_kind": by, "result": {"label": label, "score": score, "explanation": note}, "metadata": {},
            "identifier": "reviewer-1", "span_id": f"{number:015x}{place}"}


def export(folder, traces: dict[int, str], marks: list[dict]) -> tuple:
    """An export in a folder: spans.json and marks.json, each a list with the newest first."""
    spans, file = folder / "spans.json", folder / "marks.json"
    spans.write_text(json.dumps([span for number, question in traces.items() for span in trace(number, question)]), encoding="utf-8")
    file.write_text(json.dumps(sorted(marks, key=lambda one: one["created_at"], reverse=True)), encoding="utf-8")
    return spans, file


def policies(folder):
    """The rules of the tool library. Only the fourth matters to the intake."""
    path = folder / "policies.md"
    path.write_text("""# Our rules

3. **Pull.** A worker takes a ticket only from Ready.
4. **Reserved for people.** A ticket that changes what members are promised (deposit, refund, price), touches a
   secret or a key, or deletes data is built by a person. It is never given to an unattended agent.
5. **Approval.** Nothing merges without the approval of a person.
""", encoding="utf-8")
    return path


# ------------------------------------------------------------------ GitHub, ClickUp and Linear


ISSUE_TEXT = """Worker: agent-unattended
Reviewer: Anneke
Accountable: Dmitri
Risk: medium
Size: S
Deliverable: D1
Source: brief

A member sees at once whether a tool can be booked.

## Acceptance criteria

- [ ] A free tool has a green mark.
- [x] A lent tool shows the day it is due back.

## Out of scope

Booking the tool.

## Evidence

- https://pine-street.example/runs/7
"""


def issue(number: int = 7, title: str = "TL-7: Show which tools are free", body: str = ISSUE_TEXT, labels=("ready-for-agent",),
          **changes) -> dict:
    """One issue in the shape of `gh issue list --json`, as a public repository answered on 29 December 2026."""
    given = {"assignees": [], "blockedBy": {"nodes": [], "totalCount": 0}, "body": body, "closedAt": None,
             "closedByPullRequestsReferences": [], "createdAt": "2026-03-02T14:00:00Z",
             "labels": [{"id": f"LA_{name}", "name": name, "description": "", "color": "1D76DB"} for name in labels],
             "number": number, "state": "OPEN", "stateReason": "", "title": title,
             "url": f"https://github.example/pine-street/booking/issues/{number}"}
    return {**given, **changes}


def request(number: int = 21, closes: int = 7, **changes) -> dict:
    """One pull request in the shape of `gh pr list --json`, with GitHub's own reference to the issue it closes."""
    given = {"body": "Shows the marks.", "closedAt": None, "closingIssuesReferences": [{"id": "I_7", "number": closes}],
             "createdAt": "2026-03-04T15:00:00Z", "headRefName": "tool-marks", "isDraft": False, "mergedAt": None,
             "number": number, "reviews": [], "state": "OPEN", "title": "Show which tools are free",
             "url": f"https://github.example/pine-street/booking/pull/{number}"}
    return {**given, **changes}


def happened(event: str, time: str, **known) -> dict:
    """One event of an issue's timeline, in the shape of GitHub's API."""
    return {"id": 1, "actor": {"login": "a-student"}, "event": event, "commit_id": None, "created_at": time, **known}


def labelled(name: str, time: str, event: str = "labeled") -> dict:
    return happened(event, time, label={"name": name, "color": "1D76DB"})


def mentioned(number: int, time: str, body: str, draft: bool = False, merged: str | None = None) -> dict:
    """The event that a pull request leaves on an issue whose number stands in its text."""
    return {"actor": {"login": "a-student"}, "event": "cross-referenced", "created_at": time, "updated_at": time,
            "source": {"type": "issue", "issue": {
                "number": number, "state": "closed" if merged else "open", "draft": draft, "body": body, "created_at": time,
                "closed_at": merged, "pull_request": {"merged_at": merged}}}}


PLAIN_TEXT = ISSUE_TEXT.split("\n\n", 1)[1]  # the same without its first lines: ClickUp and Linear keep the fields elsewhere
FIELDS = ("reviewer-anneke", "accountable-dmitri", "risk-medium", "size-s", "source-brief")


def task(id: str = "86a7", name: str = "TL-7: Show which tools are free", status: str = "in agent build", type: str = "custom",
         tags=("ready-for-agent", *FIELDS, "worker-agent-unattended", "deliverable-d1"), text: str = PLAIN_TEXT, **changes) -> dict:
    """One task in the shape of ClickUp's documented answer to Get Task. Its dates are texts, in milliseconds."""
    given = {"id": id, "custom_id": None, "name": name, "text_content": text, "description": text, "markdown_description": text,
             "status": {"id": "p7_x", "status": status, "color": "#d3d3d3", "orderindex": 1, "type": type},
             "date_created": "1772460000000", "date_updated": "1772460000000", "date_closed": None, "date_done": None,
             "archived": False, "creator": {"id": 183, "username": "Dmitri", "email": "dmitri@pine-street.example"},
             "assignees": [], "checklists": [], "tags": [{"name": one, "tag_fg": "#EA80FC", "tag_bg": "#EA80FC", "creator": 183}
                                                         for one in tags],
             "parent": None, "priority": None, "custom_fields": [], "dependencies": [], "linked_tasks": [],
             "url": f"https://app.clickup.example/t/{id}"}
    return {**given, **changes}


def task_moved(id: str, milliseconds: str, before: str | None, after: str, user: str = "Anneke") -> dict:
    """The event that ClickUp sends when a task's status changes, in its documented shape."""
    return {"event": "taskStatusUpdated", "task_id": id, "webhook_id": "7fa3", "history_items": [{
        "id": "2800", "type": 1, "date": milliseconds, "field": "status", "parent_id": "162", "data": {"status_type": "custom"},
        "source": None, "user": {"id": 183, "username": user, "email": f"{user.lower()}@pine-street.example"},
        "before": {"status": before, "type": "removed" if before is None else "custom"},
        "after": {"status": after, "type": "custom"}}]}


def linear_issue(identifier: str = "PIN-7", title: str = "TL-7: Show which tools are free", state: str = "In Progress",
                 type: str = "started", text: str = PLAIN_TEXT, labels=("ready-for-agent", *FIELDS), **changes) -> dict:
    """One issue with the fields that this reader asks Linear for, from Linear's public schema."""
    given = {"id": f"uuid-{identifier}", "identifier": identifier, "title": title, "description": text,
             "url": f"https://linear.example/pine/issue/{identifier}", "createdAt": "2026-03-02T14:00:00.000Z",
             "completedAt": None, "canceledAt": None, "state": {"id": "s1", "name": state, "type": type, "position": 2},
             "assignee": {"id": "u1", "name": "Delivery lead"}, "delegate": {"id": "a1", "name": "Unattended agent"},
             "labels": {"nodes": [{"id": "l1", "name": name} for name in labels]},
             "projectMilestone": {"id": "m1", "name": "D1: The booking page"}, "parent": None, "relations": {"nodes": []}, "inverseRelations": {"nodes": []}, "history": {"nodes": []}}
    return {**given, **changes}
