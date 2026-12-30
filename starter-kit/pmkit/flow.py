"""The measures: what a board's history says about time, waiting, rework and cost.

Every duration is in wall-clock hours, so a night and a weekend count like any other hours. The file may hold
its events in any order, and each time carries its own offset: events are sorted by time before anything is
measured. An interval that is still open ends at the board's export. Nothing is rounded here; whoever prints
a figure rounds it.
"""

from dataclasses import dataclass

from pmkit.model import Board


@dataclass(frozen=True)
class Cost:
    """What a ticket cost, in two currencies that are never added together."""

    usd: float                 # the agents' runs, in dollars
    person_minutes: float      # people's work and review, in minutes


@dataclass(frozen=True)
class KindSummary:
    """The measures of one kind of worker, over its tickets that are Done now."""

    tickets: int
    median_cycle_hours: float | None        # None when no ticket has a cycle time
    median_review_wait_hours: float | None  # None when there is no ticket
    rework: int
    usd: float
    person_minutes: float


# ------------------------------------------------------------------ ticket 1: time


def time_in_status(board: Board) -> dict[str, dict[str, float]]:
    """For each ticket, the hours it spent in each of the five statuses. 0.0 for a status it never had."""
    raise NotImplementedError("Ticket 1: the hours each ticket spent in each status. See the issue you wrote in assignment 4")


def cycle_time(board: Board) -> dict[str, float | None]:
    """For each ticket, the hours from its first entry into In progress to its last entry into Done."""
    raise NotImplementedError("Ticket 1: the hours from the start of each ticket's work to its end. See the issue you wrote in assignment 4")


def lead_time(board: Board) -> dict[str, float | None]:
    """For each ticket, the hours from its creation to its last entry into Done. None if it never was done."""
    raise NotImplementedError("Ticket 1: the hours from each ticket's creation to its end. See the issue you wrote in assignment 4")


# ------------------------------------------------------------------ ticket 2: the queue, and what came back


def review_wait(board: Board) -> dict[str, float]:
    """For each ticket, the hours it waited for a reviewer, all its visits to In review together."""
    raise NotImplementedError("Ticket 2: how long each ticket waited for its reviewer. See the issue you wrote in assignment 4")


def rework(board: Board) -> dict[str, int]:
    """For each ticket, the times it went from In review back to In progress, plus the times it left Done."""
    raise NotImplementedError("Ticket 2: how often each ticket came back. See the issue you wrote in assignment 4")


def cost(board: Board) -> dict[str, Cost]:
    """For each ticket, what the agents' runs cost in dollars, and the minutes that people worked and reviewed."""
    raise NotImplementedError("Ticket 2: what each ticket cost, in dollars and in people's minutes. See the issue you wrote in assignment 4")


def throughput(board: Board) -> dict[str, int]:
    """For each ISO week, such as "2026-W45", the tickets finished in it. A week with none is left out."""
    raise NotImplementedError("Ticket 2: how many tickets were finished in each week. See the issue you wrote in assignment 4")


def summary(board: Board) -> dict[str, KindSummary]:
    """For each kind of worker, the measures over its tickets that are Done now."""
    raise NotImplementedError("Ticket 2: the measures for each kind of worker. See the issue you wrote in assignment 4")
