"""The audit: the eight comparisons, the fields that are worked out, and the four checks of the whole board."""

import pytest
from fakes import TEAM, agent, board, event, moves, person, ticket, work

from pmkit.audit import BUILTINS, FIELDS, OPERATORS, audit, fields_of, label_matches_worker, roster


def rule(must: list[dict], where: list[dict] = (), id: str = "k1") -> dict:
    return {"id": id, "claim": "The claim.", "kind": "rule", "where": list(where), "must": must}


def builtin(name: str) -> dict:
    return {"id": "b1", "claim": "The claim.", "kind": "builtin", "builtin": name}


def failing(tickets, *checks, events=()):
    """The tickets that fail the one check, or the results of several."""
    results = audit(board(tickets, events), TEAM, list(checks))
    return results[0].tickets if len(checks) == 1 else results


def field(name: str, one=None, others=(), events=()):
    """What a rule sees in a field of the ticket."""
    one = one or ticket()
    whole = board([one, *others], events)
    return fields_of(one, whole, roster(whole, TEAM))[name]


# The eight comparisons


@pytest.mark.parametrize("condition, passes, fails", (
    ({"field": "size", "equals": "S"}, {"size": "S"}, {"size": "M"}),
    ({"field": "size", "in": ["S", "M"]}, {"size": "M"}, {"size": "L"}),
    ({"field": "status", "not_in": ["ready"]}, {"status": "backlog"}, {"status": "ready"}),
    ({"field": "labels", "has": "wontfix"}, {"labels": ("needs-info", "wontfix")}, {"labels": ("needs-info",)}),
    ({"field": "text", "contains_any": ["deposit", "fee"]}, {"body": "Return the DEPOSIT."}, {"body": "Nothing."}),
    ({"field": "criteria_count", "at_least": 2}, {"criteria": ("a", "b")}, {"criteria": ("a",)}),
    ({"field": "evidence_count", "at_most": 1}, {"evidence": ("a",)}, {"evidence": ("a", "b")}),
    ({"field": "reviewer_is_person", "is": True}, {"reviewer": "anneke"}, {"reviewer": "agent-review"}),
))
def test_each_operator_passes_and_fails(condition, passes, fails):
    good, bad = ticket("TL-1", **passes), ticket("TL-2", **fails)
    assert failing([good, bad], rule([condition])) == ("TL-2",)


def test_every_operator_has_a_test():
    used = {"equals", "in", "not_in", "has", "contains_any", "at_least", "at_most", "is"}
    assert set(OPERATORS) == used


def test_a_missing_value_equals_nothing_and_is_in_no_list():
    """A ticket with no size fails a check that asks for one, and is not a ticket of size L."""
    one = ticket(size=None)
    assert failing([one], rule([{"field": "size", "in": ["S", "M", "L"]}])) == ("TL-1",)
    assert failing([one], rule([{"field": "size", "not_in": ["L"]}])) == ()


# How a rule works


def test_a_rule_applies_to_the_tickets_that_meet_all_of_where():
    tickets = [ticket("TL-1", size="L", status="ready"), ticket("TL-2", size="L", status="backlog"), ticket("TL-3", status="ready")]
    where = [{"field": "size", "equals": "L"}, {"field": "status", "equals": "ready"}]
    assert failing(tickets, rule([{"field": "risk", "equals": "high"}], where)) == ("TL-1",)


def test_a_rule_passes_only_when_all_of_must_hold():
    must = [{"field": "size", "equals": "S"}, {"field": "risk", "equals": "low"}]
    assert failing([ticket("TL-1"), ticket("TL-2", risk="high")], rule(must)) == ("TL-2",)


def test_there_is_one_result_a_check_in_the_order_of_the_checks():
    small, person_only = rule([{"field": "size", "equals": "S"}]), rule([{"field": "worker_kind", "equals": "person"}], id="k2")
    first, second = failing([ticket()], small, person_only)
    assert (first.check_id, first.passed, first.tickets, first.message) == ("k1", True, (), "The claim.")
    assert (second.check_id, second.passed, second.tickets) == ("k2", False, ("TL-1",))


# The fields that are worked out


def test_criteria_and_evidence_are_counted():
    one = ticket(criteria=("a", "b", "c"), evidence=("https://pine-street.example/1",))
    assert (field("criteria_count", one), field("evidence_count", one)) == (3, 1)


@pytest.mark.parametrize("accountable, answer", (("dmitri", True), ("agent-attended", False), (None, False)))
def test_only_a_person_is_accountable(accountable, answer):
    assert field("has_accountable_person", ticket(accountable=accountable)) is answer


@pytest.mark.parametrize("reviewer, answer", (("anneke", True), ("agent-review", False), (None, False)))
def test_only_a_person_is_a_reviewer(reviewer, answer):
    assert field("reviewer_is_person", ticket(reviewer=reviewer)) is answer


@pytest.mark.parametrize("worker, reviewer, answer", (("anneke", "anneke", True), ("anneke", "wanjiru", False), (None, None, False)))
def test_a_reviewer_who_is_the_worker_is_found(worker, reviewer, answer):
    assert field("reviewer_is_worker", ticket(worker=worker, reviewer=reviewer)) is answer


@pytest.mark.parametrize("reviewer, risk, answer", (
    ("anneke", "high", True), ("wanjiru", "high", False), ("wanjiru", "low", True), ("anneke", None, False), (None, "low", False)))
def test_a_reviewer_may_approve_the_tiers_that_the_team_file_gives_them(reviewer, risk, answer):
    assert field("reviewer_may_approve", ticket(reviewer=reviewer, risk=risk)) is answer


@pytest.mark.parametrize("kind, labels, answer", (
    ("agent-unattended", ("ready-for-agent",), True),
    ("agent-unattended", ("ready-for-human",), False),
    ("agent-attended", ("ready-for-human",), True),
    ("agent-attended", ("ready-for-agent",), False),
    ("person", ("ready-for-human", "needs-info"), True),
    ("person", ("ready-for-agent",), False),
    ("person", ("ready-for-human", "ready-for-agent"), False),
    ("agent-unattended", ("ready-for-human", "ready-for-agent"), False),
    ("agent-unattended", (), False),
    (None, ("ready-for-agent",), False),
    (None, (), False),
))
def test_the_label_matches_the_kind_of_worker(kind, labels, answer):
    """`ready-for-agent` is for an unattended agent alone. Whatever a person builds carries `ready-for-human`."""
    assert label_matches_worker(ticket(worker_kind=kind, labels=labels)) is answer
    assert field("label_matches_worker", ticket(worker_kind=kind, labels=labels)) is answer


def test_a_blocker_is_open_until_it_is_done():
    """TL-2 is done and TL-3 is not. TL-9 is on no board, so nobody can say that it is done."""
    others = [ticket("TL-2", status="done"), ticket("TL-3", status="in_review")]
    assert field("blockers_open", ticket(blocked_by=("TL-2",)), others) == 0
    assert field("blockers_open", ticket(blocked_by=("TL-2", "TL-3", "TL-9")), others) == 2


def test_agent_usd_adds_the_dollars_of_every_run_on_the_ticket():
    runs = [work("TL-1", "2026-03-03 10:00", "agent-unattended", 14, 1.1), work("TL-1", "2026-03-03 11:00", "agent-review", 2, 0.4),
            work("TL-1", "2026-03-03 12:00", "anneke", 30), work("TL-2", "2026-03-03 10:00", "agent-unattended", 9, 5)]
    assert field("agent_usd", ticket(), [ticket("TL-2")], runs) == pytest.approx(1.5)
    assert field("agent_usd") == 0


def test_days_since_event_are_whole_days_from_the_last_event_to_the_export():
    """The board was exported on Friday 13 March at 17:00. A comment counts as an event, wherever it stands in the file."""
    events = [event("TL-1", "2026-03-10 18:00", "comment", by="customer", text="Hello?"),
              *moves("TL-1", ("2026-03-04 09:00", "ready"))]
    assert field("days_since_event", events=events) == 2  # 2 days and 23 hours
    assert field("days_since_event") == 11  # no event: from the writing of the ticket, on 2 March at 09:00


def test_the_text_of_a_ticket_is_its_title_and_its_body():
    text = field("text", ticket(title="Deposits", body="Nothing else."))
    assert "Deposits" in text and "Nothing else." in text


def test_every_field_that_a_rule_may_name_has_a_value():
    whole = board(ticket())
    assert set(fields_of(ticket(), whole, roster(whole, TEAM))) == set(FIELDS)


def test_the_team_file_counts_where_the_board_says_otherwise():
    """An old board may carry an old roster. Who may approve what is for the team file to say."""
    assert roster(board(ticket()), TEAM)["wanjiru"].may_approve == ("low",)
    newer = {worker.id: worker for worker in (person("wanjiru", "Wanjiru", 2, ("low", "medium", "high")), agent("review"))}
    team = type(TEAM)(tuple(newer.values()), TEAM.review_minutes, TEAM.risk_factor, 2, 3.0)
    assert roster(board(ticket()), team)["wanjiru"].may_approve == ("low", "medium", "high")


# The four checks of the whole board


def results(name: str, tickets, team=TEAM):
    return audit(board(tickets), team, [builtin(name)])[0]


def test_tickets_that_wait_for_each_other_are_found():
    """1 waits for 2, 2 for 3 and 3 for 1. Ticket 4 waits for them and is on no circle itself."""
    chain = [ticket("TL-1", blocked_by=("TL-2",)), ticket("TL-2", blocked_by=("TL-3",)), ticket("TL-3", blocked_by=("TL-1",)),
             ticket("TL-4", blocked_by=("TL-1",))]
    assert results("no_dependency_cycle", chain).tickets == ("TL-1", "TL-2", "TL-3")
    assert results("no_dependency_cycle", [ticket(blocked_by=("TL-1",))]).tickets == ("TL-1",)


def test_a_plain_chain_of_blockers_passes():
    chain = [ticket("TL-1"), ticket("TL-2", blocked_by=("TL-1",)), ticket("TL-3", blocked_by=("TL-1", "TL-2"))]
    assert results("no_dependency_cycle", chain).passed


def test_a_reviewer_with_more_minutes_asked_for_than_they_have_fails():
    """Wanjiru has two hours a week. M at medium risk asks for 45 times 1.5, which is 67.5 minutes: two are too many."""
    two = [ticket(id, reviewer="wanjiru", size="M", risk="medium", status=status) for id, status in (("TL-1", "ready"), ("TL-2", "in_review"))]
    result = results("review_minutes_within_hours", [*two, ticket("TL-3", reviewer="wanjiru"), ticket("TL-4", status="ready")])
    assert result.tickets == ("TL-1", "TL-2")
    assert result.message == "The claim. [Wanjiru: 135 minutes asked for, 120 in a week]"


def test_review_minutes_count_open_tickets_only_and_may_reach_the_limit():
    """S at high risk asks for 40 minutes. Three make 120, which is all that Wanjiru has. Backlog and Done ask for none."""
    three = [ticket(f"TL-{number}", reviewer="wanjiru", risk="high", status="in_progress") for number in (1, 2, 3)]
    rest = [ticket("TL-4", reviewer="wanjiru"), ticket("TL-5", reviewer="wanjiru", status="done")]
    assert results("review_minutes_within_hours", three + rest).passed


def test_a_ticket_with_no_size_and_no_risk_tier_counts_as_m_and_medium():
    """67.5 minutes, so that two are too many for Wanjiru, and one is not."""
    one, two = (ticket(id, reviewer="wanjiru", size=None, risk=None, status="ready") for id in ("TL-1", "TL-2"))
    assert results("review_minutes_within_hours", [one]).passed
    assert not results("review_minutes_within_hours", [one, two]).passed


def test_more_tickets_in_review_than_the_limit_fail():
    """The limit is two for one reviewer. Three wait for Anneke, and two for Wanjiru."""
    queue = [ticket(f"TL-{number}", status="in_review", reviewer="anneke" if number < 4 else "wanjiru") for number in range(1, 6)]
    result = results("review_queue_within_limit", queue)
    assert result.tickets == ("TL-1", "TL-2", "TL-3")
    assert "Anneke: 3 in review, the limit is 2" in result.message
    assert results("review_queue_within_limit", queue[1:]).passed


def test_a_deliverable_with_no_ticket_fails_and_no_ticket_is_to_blame():
    result = results("every_deliverable_has_tickets", [ticket(parent=None, source="customer")])
    assert (result.passed, result.tickets) == (False, ())
    assert result.message == "The claim. [D1 has no ticket]"


def test_a_ticket_for_the_brief_needs_a_deliverable_of_this_board():
    tickets = [ticket("TL-1"), ticket("TL-2", parent=None), ticket("TL-3", parent="D7"), ticket("TL-4", parent=None, source="finding")]
    assert results("every_deliverable_has_tickets", tickets).tickets == ("TL-2", "TL-3")
    assert results("every_deliverable_has_tickets", [tickets[0], tickets[3]]).passed


def test_there_are_four_checks_of_the_whole_board():
    assert set(BUILTINS) == {"no_dependency_cycle", "review_minutes_within_hours", "review_queue_within_limit",
                             "every_deliverable_has_tickets"}
