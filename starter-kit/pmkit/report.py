"""The weekly status report, in Markdown. Every figure in it comes from flow.py or intake.py.

The cap on agent cost is in the team file and on no board: without a team the report says that the cap is not known.
"""

from pmkit import POLICIES
from pmkit.audit import roster
from pmkit.flow import cost, cycle_time, review_wait, rework, summary, throughput, time_in_status
from pmkit.intake import Finding, draft_tickets
from pmkit.model import STATUS_NAMES, STATUSES, WORKER_KINDS, Board, Team, Ticket

KIND_NAMES = {"person": "People", "agent-attended": "Attended agent", "agent-unattended": "Unattended agent"}


def status_report(board: Board, findings: list[Finding] | None = None, team: Team | None = None,
                  policies_path=POLICIES) -> str:
    """The whole report, as the text of a Markdown file."""
    parts = [
        f"# Status report: {board.project}",
        f"The board as it stood on {board.exported_at.day} {board.exported_at:%B %Y at %H:%M} "
        f"(offset {board.exported_at.isoformat()[-6:]}). All durations are wall-clock hours.",
        *_done(board), *_waiting(board), *_kinds(board), *_longest_waits(board), *_past_the_cap(board, team),
        *_findings(board, findings, policies_path), *_cannot_show(board),
    ]
    return "\n\n".join(parts) + "\n"


def _done(board: Board) -> list[str]:
    done = [ticket for ticket in board.tickets if ticket.status == "done"]
    rows = [(ticket.id, ticket.title, KIND_NAMES.get(ticket.worker_kind, "not known"),
             ", ".join(ticket.evidence) or "**none linked**") for ticket in done]
    weeks = ", ".join(f"{count} in {week}" for week, count in throughput(board).items())
    return ["## 1. Done, with evidence", f"{len(done)} of {len(board.tickets)} tickets are done"
            + (f": {weeks}." if weeks else "."), _table(("Ticket", "Title", "Built by", "Evidence"), rows)]


def _waiting(board: Board) -> list[str]:
    """Each open ticket, with the person or the ticket that it waits for."""
    hours = time_in_status(board)
    rows = [(ticket.id, ticket.title, STATUS_NAMES[ticket.status], _waits_for(ticket, board),
             _number(hours[ticket.id][ticket.status]))
            for status in reversed(STATUSES[:-1]) for ticket in board.tickets if ticket.status == status]
    return ["## 2. Waiting, and on whom",
            _table(("Ticket", "Title", "Status", "Waiting on", "Hours in this status"), rows, "Nothing is waiting.")]


def _waits_for(ticket: Ticket, board: Board) -> str:
    names = {worker.id: worker.name for worker in board.workers}
    done = {other.id for other in board.tickets if other.status == "done"}
    blockers = [blocker for blocker in ticket.blocked_by if blocker not in done]
    if blockers and ticket.status in ("backlog", "ready"):
        return f"{', '.join(blockers)}, which {'is' if len(blockers) == 1 else 'are'} not done"
    accountable = names.get(ticket.accountable, "nobody: no accountable person is named")
    if ticket.status == "in_review":
        return f"{names.get(ticket.reviewer, 'nobody: no reviewer is named')}, to review it"
    if ticket.status == "in_progress":
        return f"{names.get(ticket.worker, 'nobody: no worker is named')}, to finish building it"
    if ticket.status == "ready":
        worker = names.get(ticket.worker) or KIND_NAMES.get(ticket.worker_kind, "a worker that nobody named")
        return f"{worker}, to take it"
    return f"{accountable}{'' if ticket.accountable is None else ', to get it specified'}"


def _kinds(board: Board) -> list[str]:
    figures = summary(board)
    rows = []
    for kind in WORKER_KINDS:
        one = figures.get(kind)
        if one is not None:
            rows.append((KIND_NAMES[kind], one.tickets, _number(one.median_cycle_hours),
                         _number(one.median_review_wait_hours), one.rework, f"{one.usd:.2f}", f"{one.person_minutes:g}"))
    heads = ("Built by", "Tickets done", "Median cycle time, hours", "Median review wait, hours", "Rework",
             "Agent cost, dollars", "People's minutes")
    return ["## 3. The measures by kind of worker", "Over the tickets that are done. Dollars and minutes are never "
            "added together.", _table(heads, rows)]


def _longest_waits(board: Board) -> list[str]:
    names = {worker.id: worker.name for worker in board.workers}
    waits = review_wait(board)
    longest = sorted((ticket for ticket in board.tickets if waits[ticket.id] > 0),
                     key=lambda ticket: (-waits[ticket.id], ticket.id))[:3]
    rows = [(ticket.id, ticket.title, names.get(ticket.reviewer, "nobody"), _number(waits[ticket.id]),
             "still waiting" if ticket.status == "in_review" else STATUS_NAMES[ticket.status]) for ticket in longest]
    return ["## 4. The three longest waits for review",
            _table(("Ticket", "Title", "Reviewer", "Hours waited", "Now"), rows, "No ticket has been in review.")]


def _past_the_cap(board: Board, team: Team | None) -> list[str]:
    title = "## 5. Past the cap on agent cost"
    if team is None:
        return [title, "The cap is not known: no team file was given."]
    names = {worker_id: worker.name for worker_id, worker in roster(board, team).items()}
    costs = cost(board)
    past = [ticket for ticket in board.tickets if costs[ticket.id].usd > team.agent_cost_cap_usd]
    rows = [(ticket.id, ticket.title, f"{costs[ticket.id].usd:.2f}", names.get(ticket.accountable, "nobody"))
            for ticket in past]
    return [title, f"The cap is {team.agent_cost_cap_usd:.2f} dollars for a ticket, all its agent runs together.",
            _table(("Ticket", "Title", "Agent cost, dollars", "Accountable"), rows, "No ticket is past it.")]


def _findings(board: Board, findings: list[Finding] | None, policies_path) -> list[str]:
    title = "## 6. Findings without a ticket"
    if findings is None:
        return [title, "No findings were given to this report."]
    drafts = draft_tickets(findings, board, policies_path)
    rows = [(draft.title, draft.labels[0], ", ".join(draft.evidence)) for draft in drafts]
    return [title, f"Failing marks read: {len(findings)}. Causes that have no ticket yet: {len(drafts)}.",
            _table(("Cause, in the reviewer's words", "Label", "Traces"), rows, "Every finding has a ticket.")]


def _cannot_show(board: Board) -> list[str]:
    cycles, waits, returns = cycle_time(board), review_wait(board), rework(board)
    done = [ticket for ticket in board.tickets if ticket.status == "done"]
    lines = [
        "The hours of a night and a weekend count like working hours. A long wait may hold little working time.",
        "A review that nobody logged, and a card that nobody moved, are not in these figures.",
        "Minutes are what people wrote down. The time to write a ticket or to watch an agent is often missing.",
        "An evidence link was counted, not opened. It does not show that a criterion is met.",
    ]
    gaps = [
        ("Done, with no evidence linked", [ticket.id for ticket in done if not ticket.evidence]),
        ("Done, with no cycle time, because they never were in progress",
         [ticket.id for ticket in done if cycles[ticket.id] is None]),
        ("Done, with no wait for a review on record", [ticket.id for ticket in done if waits[ticket.id] == 0]),
        ("Done, and in no row of part 3, because no kind of worker is named",
         [ticket.id for ticket in done if ticket.worker_kind is None]),
        ("Came back at least once, so one figure hides more than one round",
         [ticket for ticket, count in returns.items() if count]),
    ]
    lines += [f"{what}: {', '.join(tickets)}." for what, tickets in gaps if tickets]
    return ["## 7. What this record cannot show", "\n".join(f"- {line}" for line in lines)]


def _number(hours: float | None) -> str:
    return "none" if hours is None else f"{hours:.2f}"


def _table(heads: tuple[str, ...], rows: list[tuple], if_empty: str = "None.") -> str:
    """A Markdown table, or one sentence when there is nothing to put in it."""
    if not rows:
        return if_empty
    cells = [heads, ["---"] * len(heads), *rows]
    return "\n".join("| " + " | ".join(str(cell).replace("|", "\\|").replace("\n", " ") for cell in row) + " |"
                     for row in cells)
