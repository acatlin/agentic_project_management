"""GitHub: issues, as `gh issue list --json` returns them, become a board.

    a ticket's field    where it is on GitHub
    id, title           the issue's title, "QE-205: Answer by region". With no such start, "#" and the issue's number
    worker, reviewer, accountable, risk, size, parent, source
                        the first lines of the issue's text (see pmkit/trackers/__init__.py)
                        A line `Worker: person` that names nobody means the issue's assignee, if that is one person on
                        the team. A student's own account is on no team: write the name, `Worker: person (Rahel)`
    blocked_by          GitHub's own "blocked by". Where the issue has none, the `Blocked by` line
    criteria, evidence  the task list under "Acceptance criteria", the links under "Evidence"
    labels              the issue's labels
    status              the Status field of the project. Where it cannot be read, what happened:
                        a closed issue is done; an open pull request that is not a draft puts it in review; a draft
                        pull request or a branch, in progress; a ready-for-... label, ready; otherwise backlog

What does not map: the assignee of a ticket that an agent builds (the person who directs the work, which on a
student's own repository is the student), milestones, sub-issues, and who did what: everything in a student's
repository happens under the student's account, whoever did it, so an event made here says when and what, and not by
whom. Nothing on GitHub records what a session on your own computer cost, or how long a person took, so there are no
`work` events.

A pull request belongs to an issue when GitHub says that it closes it, or when a line of its text does
(`Closes #12`). Nothing else ties the two together. No pull request at all is an ordinary case: none of the
course's skills opens one, or closes an issue.

An issue closed as not planned or as a duplicate, or with the label `wontfix`, is no ticket, and is left out: it is
closed, and nobody did it.
"""

import re
from datetime import UTC, datetime

from pmkit.model import STATUSES, Board, Deliverable, Event, Team, Ticket, Worker
from pmkit.trackers import find_person, make_event, make_ticket, read_status, read_text, refuse_twins, split_title

# What scripts/export_board.py asks `gh` for.
ISSUE_FIELDS = ("number,title,body,state,stateReason,labels,assignees,createdAt,closedAt,url,blockedBy,projectItems,"
                "closedByPullRequestsReferences")
PULL_REQUEST_FIELDS = ("number,title,body,state,isDraft,createdAt,closedAt,mergedAt,url,headRefName,"
                       "closingIssuesReferences,reviews")

STATUS_FIELD = {"Backlog": "backlog", "Ready": "ready", "Todo": "ready", "In progress": "in_progress",
                "In review": "in_review", "Done": "done"}
READY_LABELS = {"ready-for-agent", "ready-for-human"}
GIVEN_UP = {"NOT_PLANNED", "DUPLICATE"}  # GitHub's reasons for closing an issue that is not done


def board_from_github(issues: list[dict], team: Team, deliverables: tuple[Deliverable, ...] = (),
                      timelines: dict | None = None) -> Board:
    """The board of a repository.

    `issues` is the answer of `gh issue list --state all --json` with ISSUE_FIELDS. An issue may carry two more
    keys, which scripts/export_board.py adds: `pullRequests` (those of `gh pr list` that close the issue) and
    `branches` (the names of its branches). `timelines` maps an issue's number to its timeline from GitHub's API.
    Without it the board has no history.
    """
    issues = sorted(filter(is_ticket, issues), key=lambda issue: issue["number"])
    ids = {f"#{issue['number']}": ticket_id(issue) for issue in issues}
    refuse_twins(ids)
    timelines = {str(number): timeline for number, timeline in (timelines or {}).items()}
    tickets, events = [], []
    for issue in issues:
        id = ids[f"#{issue['number']}"]
        timeline = timelines.get(str(issue["number"]), [])
        requests = issue["pullRequests"] if "pullRequests" in issue else requests_in(timeline, issue["number"])
        assignees = [person.get(name) for person in issue.get("assignees") or [] for name in ("name", "login")]
        tickets.append(make_ticket(
            id=id, title=split_title(issue["title"])[1], text=read_text(issue["body"]), team=team,
            status=status_of(issue, requests), labels=labels_of(issue), created_at=time_of(issue["createdAt"]),
            closed_at=time_of(issue.get("closedAt")), blocked_by=blockers_of(issue, set(ids.values())), ids=ids,
            assignee=find_person(assignees, team)))
        events += history(id, timeline, requests)
    return Board("GitHub issues", datetime.now(UTC).replace(microsecond=0), STATUSES, tuple(deliverables),
                 team.workers, tuple(tickets), tuple(sorted(events, key=lambda event: event.at)))


def is_ticket(issue: dict) -> bool:
    return (issue.get("stateReason") or "").upper() not in GIVEN_UP and "wontfix" not in labels_of(issue)


def ticket_id(issue: dict) -> str:
    return split_title(issue["title"])[0] or f"#{issue['number']}"


def labels_of(issue: dict) -> tuple[str, ...]:
    return tuple(label["name"] for label in issue["labels"])


def blockers_of(issue: dict, on_board: set[str]) -> list[str] | None:
    """GitHub's own blockers, or None. One that is closed and is no ticket of this board holds nothing up any more."""
    blockers = (issue.get("blockedBy") or {}).get("nodes")
    if not blockers:
        return None
    return [ticket_id(one) for one in blockers if one["state"].upper() == "OPEN" or ticket_id(one) in on_board]


def time_of(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def status_of(issue: dict, requests: list[dict]) -> str:
    """The project's Status field where the export has it, and otherwise what happened to the issue."""
    for item in issue.get("projectItems") or []:
        name = (item.get("status") or {}).get("name")
        if name:
            return read_status(name, STATUS_FIELD, ticket_id(issue))
    if issue["state"].upper() == "CLOSED":
        return "done"
    drafts = [request["isDraft"] for request in requests if request["state"].upper() == "OPEN"]
    if not all(drafts):
        return "in_review"
    if drafts or issue.get("branches"):
        return "in_progress"
    return "ready" if READY_LABELS & set(labels_of(issue)) else "backlog"


# ------------------------------------------------------------------ pull requests, and the history


def closes(request: dict) -> set[int]:
    """The issues that a pull request closes: GitHub's own references, and the lines that say so in its text."""
    referred = {one["number"] for one in request.get("closingIssuesReferences") or []}
    written = re.findall(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\s+#(\d+)", request.get("body") or "",
                         re.IGNORECASE)
    return referred | {int(number) for number in written}


def requests_in(timeline: list[dict], number: int) -> list[dict]:
    """The pull requests that a timeline mentions and that close this issue, in the shape of `gh pr list`."""
    found = {}
    for event in timeline:
        source = (event.get("source") or {}).get("issue") or {}
        if event["event"] != "cross-referenced" or not source.get("pull_request"):
            continue
        merged = source["pull_request"].get("merged_at")
        request = {"number": source["number"], "body": source.get("body"), "isDraft": source.get("draft", False),
                   "state": "MERGED" if merged else source["state"].upper(), "createdAt": source["created_at"],
                   "closedAt": source.get("closed_at"), "mergedAt": merged}
        if number in closes(request):
            found[request["number"]] = request
    return list(found.values())


def history(ticket: str, timeline: list[dict], requests: list[dict]) -> list[Event]:
    """The events that GitHub's record supports: moves, reviews and comments, with no name on them.

    A move is worked out from what happened by the same rules as the status, starting in the backlog. Two things are
    missing, so that the last move may differ from the ticket's status. A card that somebody moved on the project's
    board and nowhere else is not followed: GitHub records it, in a shape that nobody has seen yet for this reader.
    And a pull request that began as a draft counts as in review from its first day once it is no draft any more.
    """
    happened = [(event["created_at"], event["event"], event) for event in timeline if event.get("created_at")]
    for request in requests:
        happened.append((request["createdAt"], "request opened", request))
        if request["state"].upper() == "CLOSED" and request.get("closedAt"):  # closed, and not merged
            happened.append((request["closedAt"], "request dropped", request))
        happened += [(review["submittedAt"], "review", review) for review in request.get("reviews") or []]

    status, labels, events = "backlog", set(), []
    for at, what, detail in sorted(happened, key=lambda one: one[0]):
        to, name = status, (detail.get("label") or {}).get("name")
        if what == "labeled" and name in READY_LABELS:
            labels.add(name)
            to = "ready" if status == "backlog" else status
        elif what == "unlabeled" and name in READY_LABELS:
            labels.discard(name)
            to = "backlog" if status == "ready" and not labels else status
        elif what == "request opened" and status != "done":
            to = "in_progress" if detail["isDraft"] else "in_review"
        elif what == "request dropped" and status == "in_review":
            to = "in_progress"
        elif what == "closed":
            to = "done"
        elif what == "reopened":
            to = "ready" if labels else "backlog"
        elif what == "commented" and detail.get("body"):
            events.append(make_event(ticket, time_of(at), "comment", text=detail["body"]))
        elif what == "review" and detail["state"] in ("APPROVED", "CHANGES_REQUESTED"):
            events.append(make_event(ticket, time_of(at), "review", result=detail["state"].lower()))
        if to != status:
            events.append(make_event(ticket, time_of(at), "status", frm=status, to=to))
            status = to
    return events


# ------------------------------------------------------------------ the other way: a ticket as an issue's text


def issue_text(ticket: Ticket, workers: tuple[Worker, ...]) -> str:
    """A ticket as the text of an issue, in the form that `board_from_github` reads. What nobody knows stays blank."""
    names = {worker.id: worker.name for worker in workers}
    named = ticket.worker_kind == "person" and ticket.worker in names  # without the name nobody sees who the person is
    worker = f"person ({names[ticket.worker]})" if named else ticket.worker_kind
    fields = [("Worker", worker), ("Reviewer", names.get(ticket.reviewer)),
              ("Accountable", names.get(ticket.accountable)), ("Risk", ticket.risk), ("Size", ticket.size),
              ("Deliverable", ticket.parent), ("Source", ticket.source), ("Blocked by", ", ".join(ticket.blocked_by))]
    lines = [f"{name}: {value or ''}".rstrip() for name, value in fields if value or name != "Blocked by"]
    criteria = [f"- [ ] {one}" for one in ticket.criteria] or ["- [ ] ...", "- [ ] ..."]
    evidence = [f"- {link}" for link in ticket.evidence]
    return "\n".join([*lines, "", ticket.body, "", "## Acceptance criteria", *criteria, "", "## Out of scope", "",
                      "## Evidence", *evidence]).rstrip() + "\n"
