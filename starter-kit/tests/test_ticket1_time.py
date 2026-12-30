"""Ticket 1, time: how long a ticket spent in each status, and how long it took from start to end.

Each test is a small board and one sentence about it. Hours are wall-clock hours: nights and weekends count.
"""

import pytest
from fakes import at, board, moves, ticket

from pmkit.flow import cycle_time, lead_time, time_in_status

# Written down on Monday at 09:00, taken on Tuesday at 09:00, in review from 15:00, done on Wednesday at 10:00.
PLAIN = [("2026-03-02 11:00", "ready"), ("2026-03-03 09:00", "in_progress"), ("2026-03-03 15:00", "in_review"),
         ("2026-03-04 10:00", "done")]


def plain_board(events=None):
    return board(ticket("TL-1", status="done", created_at=at("2026-03-02 09:00")), events or moves("TL-1", *PLAIN))


# Time in status


def test_the_hours_in_each_status_run_from_one_move_to_the_next():
    """A ticket's hours in a status are the hours between entering it and leaving it."""
    hours = time_in_status(plain_board())["TL-1"]
    assert hours["ready"] == pytest.approx(22)
    assert hours["in_progress"] == pytest.approx(6)
    assert hours["in_review"] == pytest.approx(19)


def test_the_first_status_starts_when_the_ticket_is_written_down():
    """No event says that a ticket entered the backlog: its time there starts at created_at."""
    assert time_in_status(plain_board())["TL-1"]["backlog"] == pytest.approx(2)


def test_a_status_that_is_still_open_runs_to_the_export():
    """A ticket that is in review now has waited until the moment when the board was exported."""
    waiting = board(ticket("TL-1", status="in_review"), moves("TL-1", *PLAIN[:3]), exported="2026-03-05 15:00")
    hours = time_in_status(waiting)["TL-1"]
    assert hours["in_review"] == pytest.approx(48)
    assert hours["done"] == 0


def test_the_events_may_stand_in_any_order_in_the_file():
    """The history is what happened, in the order of time, whatever the order of the lines."""
    shuffled = [moves("TL-1", *PLAIN)[place] for place in (2, 0, 3, 1)]
    assert time_in_status(plain_board(shuffled)) == time_in_status(plain_board())
    assert cycle_time(plain_board(shuffled)) == cycle_time(plain_board())


# Cycle time and lead time


def test_cycle_time_runs_from_in_progress_to_done():
    """Taken on Tuesday at 09:00 and done on Wednesday at 10:00: 25 hours."""
    assert cycle_time(plain_board())["TL-1"] == pytest.approx(25)


def test_lead_time_runs_from_the_writing_of_the_ticket_to_done():
    """Written down on Monday at 09:00 and done on Wednesday at 10:00: 49 hours."""
    assert lead_time(plain_board())["TL-1"] == pytest.approx(49)


def test_two_people_in_two_time_zones_share_one_clock():
    """17:00 at +03:00 is 09:00 at -05:00. The offset that a time carries counts."""
    far = moves("TL-1", ("2026-03-02 11:00", "ready"), ("2026-03-03 17:00 +03:00", "in_progress"),
                ("2026-03-03 11:00", "in_review"), ("2026-03-03 12:00", "done"))
    assert cycle_time(plain_board(far))["TL-1"] == pytest.approx(3)


def test_a_ticket_that_is_not_done_has_no_cycle_time_and_no_lead_time():
    """Neither figure exists before the end. It is None, and not 0."""
    waiting = board(ticket("TL-1", status="in_review"), moves("TL-1", *PLAIN[:3]))
    assert cycle_time(waiting)["TL-1"] is None
    assert lead_time(waiting)["TL-1"] is None


def test_a_ticket_that_never_was_in_progress_has_a_lead_time_and_no_cycle_time():
    """Somebody moved the card from Ready to Done. Nobody knows when the work started."""
    jumped = board(ticket("TL-1", status="done"), moves("TL-1", PLAIN[0], ("2026-03-04 10:00", "done")))
    assert cycle_time(jumped)["TL-1"] is None
    assert lead_time(jumped)["TL-1"] == pytest.approx(49)
