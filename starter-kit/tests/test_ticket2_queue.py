"""Ticket 2, the queue: how long tickets waited for a reviewer, what came back, what it cost, and how many got done.

Each test is a small board and one sentence about it.
"""

import pytest
from fakes import at, board, moves, review, ticket, work

from pmkit.flow import cost, review_wait, rework, summary, throughput

# In review from Tuesday at 16:00. Anneke answers at 18:00 the same day, and the card moves the next morning.
REVIEWED = [*moves("TL-1", ("2026-03-02 11:00", "ready"), ("2026-03-03 09:00", "in_progress"),
                   ("2026-03-03 16:00", "in_review"), ("2026-03-04 09:00", "done")), review("TL-1", "2026-03-03 18:00")]


# The wait for a reviewer


def test_the_wait_ends_when_the_reviewer_answers_and_not_when_the_card_moves():
    """In review at 16:00 and reviewed at 18:00: two hours, although the card moved on the next day."""
    assert review_wait(board(ticket("TL-1", status="done"), REVIEWED))["TL-1"] == pytest.approx(2)


def test_a_ticket_that_still_waits_has_waited_until_the_export():
    """Nobody has answered yet, so the wait runs to the moment when the board was exported."""
    waiting = board(ticket("TL-1", status="in_review"), REVIEWED[:3], exported="2026-03-04 10:00")
    assert review_wait(waiting)["TL-1"] == pytest.approx(18)


def test_the_wait_does_not_depend_on_the_order_of_the_file():
    """The review may stand above the move that it answers."""
    done = ticket("TL-1", status="done")
    assert review_wait(board(done, reversed(REVIEWED))) == review_wait(board(done, REVIEWED))


# What came back


def test_rework_counts_the_times_a_reviewer_sent_the_ticket_back():
    """From In review back to In progress is one. The first way forward is none."""
    back = moves("TL-1", ("2026-03-03 09:00", "in_progress"), ("2026-03-03 12:00", "in_review"),
                 ("2026-03-03 14:00", "in_progress"), ("2026-03-03 16:00", "in_review"), ("2026-03-04 09:00", "done"))
    counts = rework(board([ticket("TL-1", status="done"), ticket("TL-2", status="done")],
                          [*back, *moves("TL-2", ("2026-03-03 09:00", "in_progress"), ("2026-03-03 12:00", "in_review"),
                                         ("2026-03-04 09:00", "done"))]))
    assert counts == {"TL-1": 1, "TL-2": 0}


# What it cost


def test_the_dollars_of_every_agent_run_on_a_ticket_are_added():
    """The agent that built it ran twice, and the review agent once."""
    runs = [work("TL-1", "2026-03-03 10:00", "agent-unattended", 14, 0.38),
            work("TL-1", "2026-03-03 13:00", "agent-unattended", 9, 0.22),
            work("TL-1", "2026-03-03 14:00", "agent-review", 3, 0.15)]
    assert cost(board(ticket("TL-1"), runs))["TL-1"].usd == pytest.approx(0.75)


def test_only_the_minutes_of_people_are_a_persons_minutes():
    """Wanjiru worked 60 minutes and Anneke reviewed for 20. The agent's 14 minutes are not anybody's time."""
    spent = [work("TL-1", "2026-03-03 10:00", "agent-attended", 14, 0.9), work("TL-1", "2026-03-03 11:00", "wanjiru", 60),
             review("TL-1", "2026-03-03 18:00", "anneke", 20)]
    ticket_cost = cost(board(ticket("TL-1"), spent))["TL-1"]
    assert ticket_cost.person_minutes == pytest.approx(80)
    assert ticket_cost.usd == pytest.approx(0.9)


# How many got done


def test_throughput_counts_the_tickets_that_got_done_in_each_week():
    """2 to 8 March 2026 is the ISO week 2026-W10, and the week after it is 2026-W11."""
    tickets = [ticket(id, status="done") for id in ("TL-1", "TL-2", "TL-3")]
    events = [event for id, day in (("TL-1", "03"), ("TL-2", "05"), ("TL-3", "10")) for event in moves(
        id, (f"2026-03-{day} 09:00", "in_progress"), (f"2026-03-{day} 12:00", "in_review"), (f"2026-03-{day} 15:00", "done"))]
    assert throughput(board(tickets, events)) == {"2026-W10": 2, "2026-W11": 1}


def test_the_summary_is_made_for_each_kind_of_worker_over_its_tickets_that_are_done():
    """Three tickets of an unattended agent took 5, 7 and 30 hours: the median is 7. The one still in review is not counted."""
    tickets = [ticket("TL-1", status="done"), ticket("TL-2", status="done"), ticket("TL-3", status="in_review"),
               ticket("TL-4", status="done", worker_kind="person", worker="wanjiru"), ticket("TL-5", status="done")]
    events = [work("TL-1", "2026-03-03 10:00", "agent-unattended", 10, 0.5), work("TL-3", "2026-03-03 10:00", "agent-unattended", 9, 0.4),
              review("TL-1", "2026-03-03 13:00", "anneke", 20), work("TL-4", "2026-03-03 10:00", "wanjiru", 90)]
    for id, end in (("TL-1", "03 14:00"), ("TL-2", "03 16:00"), ("TL-4", "03 15:00"), ("TL-5", "04 15:00")):
        events += moves(id, ("2026-03-03 09:00", "in_progress"), ("2026-03-03 12:00", "in_review"), (f"2026-03-{end}", "done"))
    events += moves("TL-3", ("2026-03-03 09:00", "in_progress"), ("2026-03-03 12:00", "in_review"))

    kinds = summary(board(tickets, events, exported="2026-03-06 17:00"))
    assert kinds["agent-unattended"].tickets == 3
    assert kinds["agent-unattended"].median_cycle_hours == pytest.approx(7)
    assert kinds["agent-unattended"].usd == pytest.approx(0.5)
    assert kinds["agent-unattended"].person_minutes == pytest.approx(20)
    assert kinds["person"].tickets == 1
    assert kinds["person"].person_minutes == pytest.approx(90)


def test_two_offsets_give_the_wait_that_the_clock_shows():
    """Wanjiru's 20:30 at +03:00 is 12:30 at -05:00: half an hour after the ticket came to her."""
    events = [*moves("TL-1", ("2026-03-03 09:00", "in_progress"), ("2026-03-03 12:00", "in_review")),
              review("TL-1", "2026-03-03 20:30 +03:00", "wanjiru")]
    assert review_wait(board(ticket("TL-1", status="in_review", created_at=at("2026-03-02 09:00")), events))["TL-1"] == pytest.approx(0.5)
