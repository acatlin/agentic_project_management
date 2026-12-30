"""What a board is made of. Every other file in the package speaks in these words.

Nothing here changes once it is made: a tool that needs another board makes a new one.
"""

from dataclasses import dataclass
from datetime import datetime

STATUSES = ("backlog", "ready", "in_progress", "in_review", "done")
WORKER_KINDS = ("person", "agent-attended", "agent-unattended")
TRIAGE_LABELS = ("needs-triage", "needs-info", "ready-for-agent", "ready-for-human", "wontfix")
SIZES = ("S", "M", "L")
RISKS = ("low", "medium", "high")
SOURCES = ("brief", "carry-over", "finding", "customer")
EVENT_KINDS = ("status", "work", "review", "comment", "evidence")
REVIEW_RESULTS = ("approved", "changes_requested")

STATUS_NAMES = {"backlog": "Backlog", "ready": "Ready", "in_progress": "In progress", "in_review": "In review",
                "done": "Done"}


@dataclass(frozen=True)
class Worker:
    id: str                    # "rahel", "agent-unattended"
    kind: str                  # "person" or "agent"
    name: str
    role: str
    agent_kind: str | None     # "attended", "unattended", "review"; None for a person
    hours_per_week: float | None
    review_hours_per_week: float | None
    may_approve: tuple[str, ...]   # risk tiers; empty for an agent
    usd_per_run: float | None      # invented; None for a person


@dataclass(frozen=True)
class Ticket:
    id: str
    title: str
    body: str
    criteria: tuple[str, ...]
    status: str                # one of STATUSES
    labels: tuple[str, ...]
    worker_kind: str | None    # one of WORKER_KINDS
    worker: str | None         # a Worker id
    reviewer: str | None       # a Worker id
    accountable: str | None    # a Worker id
    size: str | None           # one of SIZES
    risk: str | None           # one of RISKS
    parent: str | None         # a deliverable id, "D1" to "D6"
    blocked_by: tuple[str, ...]
    evidence: tuple[str, ...]  # links
    source: str                # one of SOURCES
    created_at: datetime
    closed_at: datetime | None


@dataclass(frozen=True)
class Event:
    ticket: str
    at: datetime               # with its offset
    kind: str                  # one of EVENT_KINDS
    by: str | None             # a Worker id, or "customer"
    frm: str | None            # "from" in the file: a status
    to: str | None
    minutes: float | None      # on work and review events
    usd: float | None          # on an agent's work event
    result: str | None         # on a review event: one of REVIEW_RESULTS
    text: str | None           # a comment's text, or an evidence link


@dataclass(frozen=True)
class Deliverable:
    id: str                    # "D1"
    title: str


@dataclass(frozen=True)
class Team:
    workers: tuple[Worker, ...]
    review_minutes: dict       # {"S": 20, "M": 45}
    risk_factor: dict          # {"low": 1, "medium": 1.5, "high": 2}
    review_queue_limit: int
    agent_cost_cap_usd: float


@dataclass(frozen=True)
class Board:
    project: str
    exported_at: datetime
    statuses: tuple[str, ...]
    deliverables: tuple[Deliverable, ...]
    workers: tuple[Worker, ...]
    tickets: tuple[Ticket, ...]
    events: tuple[Event, ...]
