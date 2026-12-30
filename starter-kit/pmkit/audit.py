"""The audit: runs board checks on a board and names the tickets that fail each one.

A check is data, one line of a .jsonl file. A rule picks tickets with `where` and says with `must` what has
to hold for each of them. Four checks need the whole board at once and are built in here.

The audit compares strings and numbers. It cannot tell a good criterion from an empty one, and it can be
wrong in both directions: a person decides what a failure means.
"""

from collections.abc import Callable
from dataclasses import dataclass
from math import fsum

from pmkit.model import Board, Team, Ticket, Worker

ACTIVE = ("ready", "in_progress", "in_review")  # a ticket here takes, or will soon take, a reviewer's time


@dataclass(frozen=True)
class CheckResult:
    check_id: str
    passed: bool
    tickets: tuple[str, ...]   # the tickets that fail it; empty when it passes
    message: str               # the claim, and for a built-in check that fails, what it found


def audit(board: Board, team: Team, checks: list[dict]) -> list[CheckResult]:
    """One result for each check, in the order of the checks. The checks come from `load_checks`."""
    people = roster(board, team)
    facts = {ticket.id: fields_of(ticket, board, people) for ticket in board.tickets}
    results = []
    for check in checks:
        if check["kind"] == "builtin":
            failing, found = BUILTINS[check["builtin"]](board, team)
        else:
            failing, found = failing_rule(check, facts), []
        passed = not failing and not found
        message = check["claim"] if passed or not found else f"{check['claim']} [{'; '.join(found)}]"
        results.append(CheckResult(check["id"], passed, tuple(failing), message))
    return results


# ------------------------------------------------------------------ what a rule may name

# Every field, with the kind of value it holds. The computed ones are worked out in `fields_of`.
FIELDS = {
    "status": "text", "size": "text", "risk": "text", "worker_kind": "text", "source": "text", "parent": "text",
    "text": "text", "labels": "list",
    "criteria_count": "number", "blockers_open": "number", "evidence_count": "number", "agent_usd": "number",
    "days_since_event": "number",
    "has_accountable_person": "true or false", "reviewer_is_person": "true or false",
    "reviewer_is_worker": "true or false", "reviewer_may_approve": "true or false",
    "label_matches_worker": "true or false",
}


def roster(board: Board, team: Team) -> dict[str, Worker]:
    """Everyone by id. Where the board and the team file both name somebody, the team file counts."""
    return {worker.id: worker for worker in (*board.workers, *team.workers)}


def fields_of(ticket: Ticket, board: Board, people: dict[str, Worker]) -> dict:
    """The fields of one ticket that a rule may name, the computed ones included."""
    done = {other.id for other in board.tickets if other.status == "done"}
    events = [event for event in board.events if event.ticket == ticket.id]
    last = max((event.at for event in events), default=ticket.created_at)
    reviewer, accountable = people.get(ticket.reviewer), people.get(ticket.accountable)
    reviewer_is_person = reviewer is not None and reviewer.kind == "person"
    return {
        "status": ticket.status, "size": ticket.size, "risk": ticket.risk, "worker_kind": ticket.worker_kind,
        "source": ticket.source, "parent": ticket.parent, "labels": ticket.labels,
        "text": f"{ticket.title}\n{ticket.body}",
        "criteria_count": len(ticket.criteria),
        # A blocker that names no ticket on the board counts as open: nobody can say that it is done.
        "blockers_open": sum(blocker not in done for blocker in ticket.blocked_by),
        "evidence_count": len(ticket.evidence),
        "agent_usd": fsum(event.usd or 0 for event in events),
        "days_since_event": (board.exported_at - last).days,
        "has_accountable_person": accountable is not None and accountable.kind == "person",
        "reviewer_is_person": reviewer_is_person,
        "reviewer_is_worker": ticket.reviewer is not None and ticket.reviewer == ticket.worker,
        "reviewer_may_approve": reviewer_is_person and ticket.risk in reviewer.may_approve,
        "label_matches_worker": label_matches_worker(ticket),
    }


def label_matches_worker(ticket: Ticket) -> bool:
    """Does the label send the ticket to the worker that it names?

    `ready-for-agent` is for an unattended agent and for nobody else. A ticket that a person builds, alone or
    with an attended agent, carries `ready-for-human`. A ticket with both labels, or with no kind of worker,
    does not match.
    """
    wanted = {"agent-unattended": "ready-for-agent", "agent-attended": "ready-for-human", "person": "ready-for-human"}
    carried = [label for label in ticket.labels if label in ("ready-for-agent", "ready-for-human")]
    return carried == [wanted.get(ticket.worker_kind)]


# ------------------------------------------------------------------ the eight comparisons


@dataclass(frozen=True)
class Operator:
    fits: tuple[str, ...]      # the kinds of field that it compares
    takes: str                 # what stands beside it in the check
    holds: Callable


OPERATORS = {
    "equals": Operator(("text", "number", "true or false"), "one value", lambda value, wanted: value == wanted),
    "in": Operator(("text", "number"), "a list", lambda value, wanted: value in wanted),
    "not_in": Operator(("text", "number"), "a list", lambda value, wanted: value not in wanted),
    "has": Operator(("list",), "one value", lambda value, wanted: wanted in value),
    "contains_any": Operator(("text",), "a list", lambda value, wanted: any(
        word.lower() in (value or "").lower() for word in wanted)),
    "at_least": Operator(("number",), "a number", lambda value, wanted: value >= wanted),
    "at_most": Operator(("number",), "a number", lambda value, wanted: value <= wanted),
    "is": Operator(("true or false",), "true or false", lambda value, wanted: value is wanted),
}


def failing_rule(check: dict, facts: dict[str, dict]) -> list[str]:
    """The tickets that meet all of `where` and not all of `must`. An empty `where` picks every ticket."""
    return [ticket for ticket, fields in facts.items()
            if all(holds(condition, fields) for condition in check["where"])
            and not all(holds(condition, fields) for condition in check["must"])]


def holds(condition: dict, fields: dict) -> bool:
    """One condition, such as {"field": "size", "in": ["S", "M"]}, on the fields of one ticket."""
    name = next(key for key in condition if key != "field")
    return OPERATORS[name].holds(fields[condition["field"]], condition[name])


# ------------------------------------------------------------------ the four checks of the whole board
# Each gives the tickets that fail, and what it found in words.


def no_dependency_cycle(board: Board, team: Team) -> tuple[list[str], list[str]]:
    """Fails when following `blocked_by` from a ticket leads back to it."""
    blockers = {ticket.id: ticket.blocked_by for ticket in board.tickets}

    def waits_for_itself(start: str) -> bool:
        ahead, seen = list(blockers[start]), set()
        while ahead:
            ticket = ahead.pop()
            if ticket == start:
                return True
            if ticket not in seen:
                seen.add(ticket)
                ahead.extend(blockers.get(ticket, ()))
        return False

    failing = [ticket for ticket in blockers if waits_for_itself(ticket)]
    return failing, [f"{ticket} waits for {', '.join(blockers[ticket])}" for ticket in failing]


def review_minutes_within_hours(board: Board, team: Team) -> tuple[list[str], list[str]]:
    """Fails when the tickets in Ready, In progress or In review ask a reviewer for more than a week's hours.

    A ticket asks for `review_minutes[size] * risk_factor[risk]`. One with no size counts as M, and one with
    no risk tier as medium. The table has no L, because an L ticket is split first: one that slipped through
    counts as M.
    """
    failing, found = [], []
    for reviewer, tickets in by_reviewer(board, ACTIVE).items():
        minutes = sum(team.review_minutes.get(ticket.size, team.review_minutes["M"])
                      * team.risk_factor[ticket.risk or "medium"] for ticket in tickets)
        worker = roster(board, team)[reviewer]
        has = (worker.review_hours_per_week or 0) * 60
        if minutes > has:
            failing += [ticket.id for ticket in tickets]
            found.append(f"{worker.name}: {minutes:g} minutes asked for, {has:g} in a week")
    return failing, found


def review_queue_within_limit(board: Board, team: Team) -> tuple[list[str], list[str]]:
    """Fails when a reviewer has more tickets in In review than the team's limit."""
    failing, found = [], []
    for reviewer, tickets in by_reviewer(board, ("in_review",)).items():
        if len(tickets) > team.review_queue_limit:
            failing += [ticket.id for ticket in tickets]
            found.append(f"{roster(board, team)[reviewer].name}: {len(tickets)} in review, "
                         f"the limit is {team.review_queue_limit}")
    return failing, found


def by_reviewer(board: Board, statuses: tuple[str, ...]) -> dict[str, list[Ticket]]:
    """The tickets in these statuses, under the reviewer that each one names."""
    queues: dict[str, list[Ticket]] = {}
    for ticket in board.tickets:
        if ticket.reviewer and ticket.status in statuses:
            queues.setdefault(ticket.reviewer, []).append(ticket)
    return dict(sorted(queues.items()))


def every_deliverable_has_tickets(board: Board, team: Team) -> tuple[list[str], list[str]]:
    """Fails when a deliverable has no ticket, or a ticket written for the brief has no deliverable.

    A ticket from another source (a finding, a customer, an earlier release) may stand under none.
    """
    known = [deliverable.id for deliverable in board.deliverables]
    parents = {ticket.parent for ticket in board.tickets}
    failing = [ticket for ticket in board.tickets if ticket.source == "brief" and ticket.parent not in known]
    found = [f"{deliverable} has no ticket" for deliverable in known if deliverable not in parents]
    found += [f"{ticket.id} is under {ticket.parent or 'no deliverable'}" for ticket in failing]
    return [ticket.id for ticket in failing], found


BUILTINS = {
    "no_dependency_cycle": no_dependency_cycle,
    "review_minutes_within_hours": review_minutes_within_hours,
    "review_queue_within_limit": review_queue_within_limit,
    "every_deliverable_has_tickets": every_deliverable_has_tickets,
}
