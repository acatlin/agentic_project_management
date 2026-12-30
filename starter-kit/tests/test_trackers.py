"""The readers of the three trackers: what an issue or a task says, and what became of it, as a ticket.

The shapes come from real answers of GitHub, from ClickUp's documented examples and from Linear's public schema. The
tickets in them are invented.
"""

import pytest
from fakes import (ISSUE_TEXT, PLAIN_TEXT, TEAM, at, happened, issue, labelled, linear_issue, mentioned, request, task, task_moved,
                   ticket)

from pmkit.load import LoadError, board_text, load_board
from pmkit.model import Deliverable
from pmkit.trackers import not_understood, read_text
from pmkit.trackers.clickup import board_from_clickup
from pmkit.trackers.github import board_from_github, issue_text
from pmkit.trackers.linear import board_from_linear

BOOKING = (Deliverable("D1", "The booking page"),)


def one(*issues, **known):
    """The ticket that comes of one issue."""
    (only,) = board_from_github(list(issues), TEAM, BOOKING, **known).tickets
    return only


def moved(timeline, **changes):
    """The moves that GitHub's record of an issue gives, as (from, to)."""
    board = board_from_github([issue(**changes)], TEAM, BOOKING, {7: timeline})
    return [(event.frm, event.to) for event in board.events if event.kind == "status"]


# The text of an issue


def test_an_issue_in_the_courses_form_becomes_a_ticket():
    assert one(issue()) == ticket(
        "TL-7", title="Show which tools are free", body="A member sees at once whether a tool can be booked.\n\n## Out of scope\n\n"
        "Booking the tool.", status="ready", risk="medium", evidence=("https://pine-street.example/runs/7",),
        created_at=at("2026-03-02 09:00"))


def test_the_board_carries_the_team_and_the_deliverables():
    board = board_from_github([issue()], TEAM, BOOKING)
    assert (board.workers, board.deliverables) == (TEAM.workers, BOOKING)


def test_a_title_with_no_id_gets_the_number_of_the_issue():
    found = one(issue(title="Show which tools are free"))
    assert (found.id, found.title) == ("#7", "Show which tools are free")


@pytest.mark.parametrize("line, field, value", (
    ("Worker: agent-attended", "worker_kind", "agent-attended"),
    ("**Worker:** `agent-attended`", "worker_kind", "agent-attended"),
    ("- worker: Agent-Attended", "worker_kind", "agent-attended"),
    ("Worker: agent-attended", "worker", "agent-attended"),
    ("Worker: person", "worker", None),
    ("Worker: person (Wanjiru)", "worker", "wanjiru"),
    ("Reviewer: wanjiru", "reviewer", "wanjiru"),
    ("Reviewer: @Anneke", "reviewer", "anneke"),
    ("Risk: High", "risk", "high"),
    ("Size: m", "size", "M"),
    ("Deliverable: D3 (The reminders)", "parent", "D3"),
    ("Source: carry-over", "source", "carry-over"),
    ("Source: carry over", "source", "brief"),
    ("Size: S", "source", "brief"),
))
def test_the_first_lines_are_read_however_they_are_dressed(line, field, value):
    assert getattr(one(issue(body=line + "\n\nThe text.")), field) == value


@pytest.mark.parametrize("line, field", (("Reviewer: Marguerite", "reviewer"), ("Worker: whoever is free", "worker_kind"),
                                         ("Risk: scary", "risk"), ("Size: XL", "size"), ("Accountable: ...", "accountable")))
def test_a_line_that_cannot_be_read_leaves_its_field_empty(line, field):
    """No error: the board loads, and the audit then fails the ticket."""
    assert getattr(one(issue(body=line + "\n\nThe text.")), field) is None


def assigned(*people):
    """Assignees as `gh` returns them, from (login, name)."""
    return [{"id": f"U_{login}", "login": login, "name": name, "databaseId": 1} for login, name in people]


@pytest.mark.parametrize("line, people, worker", (
    ("Worker: person", assigned(("wanjiru-k", "Wanjiru")), "wanjiru"),
    ("Worker: person", assigned(("anneke", "")), "anneke"),
    ("Worker: person (Dmitri)", assigned(("wanjiru-k", "Wanjiru")), "dmitri"),
    ("Worker: person (Marguerite)", assigned(("wanjiru-k", "Wanjiru")), None),
    ("Worker: person", assigned(("a-student", "A Student")), None),
    ("Worker: person", assigned(("wanjiru-k", "Wanjiru"), ("anneke", "Anneke")), None),
    ("Worker: person (agent-attended)", [], None),
    ("Worker: agent-attended", assigned(("wanjiru-k", "Wanjiru")), "agent-attended"),
    ("Reviewer: Anneke", assigned(("wanjiru-k", "Wanjiru")), None),
))
def test_a_person_who_builds_is_named_in_the_line_or_is_the_one_assignee(line, people, worker):
    """The assignee builds a person's ticket and directs an agent's. On a student's repository that is an account of no team."""
    assert one(issue(body=line + "\n\nThe text.", assignees=people)).worker == worker


def test_the_lines_that_were_not_understood_can_be_named():
    text = read_text("Worker: agent-attended\nReviewer: Marguerite\nRisk:\nSize: XL\n\nThe text.")
    found = one(issue(body="Worker: agent-attended\nReviewer: Marguerite\nRisk:\nSize: XL\n\nThe text."))
    assert not_understood(text, found) == ["Reviewer: Marguerite", "Size: XL"]


@pytest.mark.parametrize("line, named", (("Worker: person", []), ("Worker: person (Wanjiru)", []), ("Worker: agent-unattended", []),
                                         ("Worker: person (Marguerite)", ["Worker: person (Marguerite)"])))
def test_a_person_in_the_worker_line_who_is_not_on_the_team_is_named_too(line, named):
    text = line + "\n\nThe text."
    assert not_understood(read_text(text), one(issue(body=text))) == named


def test_the_kind_of_worker_is_never_guessed_from_the_label():
    """The label says ready-for-agent and no line says who builds it. The audit has to see that."""
    found = one(issue(body="Reviewer: Anneke\n\nThe text.", labels=("ready-for-agent",)))
    assert (found.worker_kind, found.worker, found.labels) == (None, None, ("ready-for-agent",))


def test_only_the_first_lines_are_fields():
    """A member's message may hold a line that looks like one. It stays text."""
    found = one(issue(body="Worker: person\n\nA member wrote:\n\n> Hello\n\nWorker: agent-unattended\nRisk: low\n"))
    assert (found.worker_kind, found.risk) == ("person", None)
    assert "Worker: agent-unattended" in found.body


def test_a_text_with_windows_line_ends_reads_the_same():
    """GitHub returns them for an issue that was written on its page."""
    assert one(issue(body=ISSUE_TEXT.replace("\n", "\r\n"))) == one(issue())


def test_a_field_under_a_heading_is_read_too():
    """GitHub's issue forms write every answer under a heading."""
    form = "### Worker\n\nagent-attended\n\n### Reviewer\n\nAnneke\n\n### Risk\n\n_No response_\n\n### Acceptance criteria\n\n- [ ] It works.\n"
    found = one(issue(body=form))
    assert (found.worker_kind, found.reviewer, found.risk, found.criteria) == ("agent-attended", "anneke", None, ("It works.",))


def test_the_criteria_are_the_task_list_ticked_or_not_and_blanks_are_none():
    text = "## Acceptance criteria\n- [ ] One.\n* [x] Two.\n- [ ] ...\n- [ ]\n- A plain line.\n\n## Out of scope\n- [ ] Not this.\n"
    assert one(issue(body=text)).criteria == ("One.", "Two.")


def test_the_evidence_is_the_links_and_not_the_lines_without_one():
    text = "## Evidence\n- https://pine-street.example/runs/7.\n- [the test run](runs/after.txt)\n- I looked at it.\n- <https://pine-street.example/a>\n"
    assert one(issue(body=text)).evidence == ("https://pine-street.example/runs/7", "runs/after.txt", "https://pine-street.example/a")


def test_a_part_of_the_form_that_was_left_blank_says_nothing():
    """A heading that somebody else wrote stays, even where only another heading follows it."""
    for blank in ("", "\n...\n", "\n_No response_\n"):
        assert one(issue(body=f"Text.\n\n## Out of scope\n{blank}\n## Evidence\n")).body == "Text."
    assert one(issue(body="## Notes\n### First\nText.")).body == "## Notes\n## First\nText."


def test_an_issue_with_no_text_is_a_ticket_with_empty_fields():
    found = one(issue(body="", labels=()))
    assert (found.criteria, found.worker_kind, found.body, found.status) == ((), None, "", "backlog")


@pytest.mark.parametrize("worker", (("agent-unattended", "agent-unattended"), ("person", "wanjiru"), ("person", None), (None, None)))
def test_a_ticket_written_out_reads_back_the_same(worker):
    """The form that the intake writes is the form that the reader knows."""
    first = ticket("TL-7", status="ready", evidence=("https://pine-street.example/runs/7",), blocked_by=("TL-3",),
                   worker_kind=worker[0], worker=worker[1])
    again = one(issue(body=issue_text(first, TEAM.workers)))
    for field in ("worker_kind", "worker", "reviewer", "accountable", "size", "risk", "parent", "source", "criteria", "evidence", "blocked_by"):
        assert getattr(again, field) == getattr(first, field), field


# What is no ticket


@pytest.mark.parametrize("changes", ({"state": "CLOSED", "stateReason": "NOT_PLANNED"}, {"state": "CLOSED", "stateReason": "DUPLICATE"},
                                     {"labels": ("wontfix",)}))
def test_an_issue_that_nobody_will_build_is_left_out(changes):
    assert one(issue(8, title="TL-8: A list of tools"), issue(**changes)).id == "TL-8"


def test_two_issues_with_one_id_are_refused():
    with pytest.raises(LoadError, match="#7 and #9 both begin with TL-7"):
        board_from_github([issue(7), issue(9)], TEAM)


# Blockers


def blocker(number, title, state="OPEN"):
    return {"id": f"I_{number}", "number": number, "state": state, "title": title, "url": f"https://github.example/issues/{number}"}


def test_the_blockers_are_githubs_own():
    """Where GitHub has them, a line in the text that says something else does not count."""
    found = one(issue(body="Blocked by: TL-1\n\nText.", blockedBy={"nodes": [blocker(3, "TL-3: Lend a tool"), blocker(4, "No id")], "totalCount": 2}))
    assert found.blocked_by == ("TL-3", "#4")


def test_the_line_counts_where_github_has_no_blocker():
    issues = [issue(5, title="TL-5: Lend a tool"), issue(body="Blocked by: #5, TL-3 and TL-4\n\nText.")]
    assert board_from_github(issues, TEAM).tickets[1].blocked_by == ("TL-5", "TL-3", "TL-4")
    assert one(issue(body="Blocked by: none\n\nText.")).blocked_by == ()


def test_a_closed_blocker_that_is_no_ticket_holds_nothing_up():
    """It was closed as not planned, say, so it is on no board. An audit would count an unknown blocker as open."""
    found = one(issue(blockedBy={"nodes": [blocker(3, "TL-3: Dropped", "CLOSED"), blocker(4, "TL-4: Elsewhere")], "totalCount": 2}))
    assert found.blocked_by == ("TL-4",)
    dropped = {"nodes": [blocker(3, "TL-3: Dropped", "CLOSED")], "totalCount": 1}
    assert one(issue(body="Blocked by: TL-3\n\nText.", blockedBy=dropped)).blocked_by == ()


# The status of an issue: from what happened


@pytest.mark.parametrize("status, changes", (
    ("done", {"state": "CLOSED", "stateReason": "COMPLETED", "closedAt": "2026-03-05T15:00:00Z", "pullRequests": [request()]}),
    ("in_review", {"pullRequests": [request()]}),
    ("in_review", {"pullRequests": [request(20, isDraft=True), request()]}),
    ("in_progress", {"pullRequests": [request(isDraft=True)]}),
    ("in_progress", {"branches": ["7-show-free-tools"]}),
    ("ready", {"pullRequests": [request(state="CLOSED"), request(20, state="MERGED")]}),
    ("ready", {"labels": ("ready-for-human",)}),
    ("ready", {"labels": ("ready-for-agent",)}),
    ("backlog", {"labels": ("needs-triage",)}),
))
def test_the_status_is_worked_out_from_what_happened(status, changes):
    assert one(issue(**changes)).status == status


def test_a_board_without_one_pull_request_is_a_board():
    """None of the course's skills opens one, so this is the ordinary case and no fault."""
    board = board_from_github([issue(), issue(8, title="TL-8: Lend a tool", state="CLOSED", closedAt="2026-03-05T15:00:00Z", labels=())], TEAM)
    assert [found.status for found in board.tickets] == ["ready", "done"]
    assert board.tickets[1].closed_at == at("2026-03-05 10:00")


def test_a_pull_request_counts_when_it_closes_the_issue():
    """The timeline shows every pull request that mentions the issue. Only the one with a closing line is its own."""
    started = "2026-03-04T15:00:00Z"
    assert board_from_github([issue()], TEAM, timelines={7: [mentioned(21, started, "Closes #7")]}).tickets[0].status == "in_review"
    assert board_from_github([issue()], TEAM, timelines={"7": [mentioned(21, started, "See #7. Closes #70")]}).tickets[0].status == "ready"


# The status of an issue: from the project's board. The shape is read from gh's source and was seen in no answer.


@pytest.mark.parametrize("name, status", (("Backlog", "backlog"), ("Ready", "ready"), ("Todo", "ready"), ("To do", "ready"),
                                          ("In progress", "in_progress"), ("IN REVIEW", "in_review"), ("Done", "done")))
def test_the_projects_status_comes_first_where_there_is_one(name, status):
    on_board = {"projectItems": [{"status": {"optionId": "f75ad846", "name": name}, "title": "Booking"}]}
    assert one(issue(pullRequests=[request()], **on_board)).status == status


@pytest.mark.parametrize("items", (None, [], [{"status": None, "title": "Booking"}], [{"status": {"optionId": "", "name": ""}, "title": "B"}]))
def test_without_a_status_in_the_project_what_happened_counts(items):
    assert one(issue(pullRequests=[request()], projectItems=items)).status == "in_review"


def test_a_status_that_the_reader_does_not_know_stops_it():
    with pytest.raises(LoadError, match='TL-7: the status "Parked" is not one that this reader knows'):
        one(issue(projectItems=[{"status": {"optionId": "1", "name": "Parked"}, "title": "Booking"}]))


# The history of an issue


def test_the_moves_are_worked_out_from_the_timeline():
    timeline = [labelled("ready-for-agent", "2026-03-02T15:00:00Z"), happened("assigned", "2026-03-02T15:10:00Z"),
                mentioned(21, "2026-03-04T15:00:00Z", "Closes #7", merged="2026-03-05T15:00:00Z"),
                happened("closed", "2026-03-05T15:00:01Z", state_reason=None)]
    closed = {"state": "CLOSED", "stateReason": "COMPLETED", "closedAt": "2026-03-05T15:00:01Z"}
    assert moved(timeline, **closed) == [("backlog", "ready"), ("ready", "in_review"), ("in_review", "done")]


def test_a_change_of_label_that_changes_nothing_is_no_move():
    timeline = [labelled("ready-for-agent", "2026-03-02T15:00:00Z"), labelled("ready-for-human", "2026-03-02T15:00:01Z"),
                labelled("ready-for-agent", "2026-03-02T15:00:02Z", "unlabeled"), labelled("bug", "2026-03-02T15:00:03Z"),
                labelled("ready-for-human", "2026-03-03T15:00:00Z", "unlabeled")]
    assert moved(timeline) == [("backlog", "ready"), ("ready", "backlog")]


def test_an_issue_that_was_opened_again_goes_back():
    timeline = [labelled("ready-for-agent", "2026-03-02T15:00:00Z"), happened("closed", "2026-03-03T15:00:00Z"),
                happened("reopened", "2026-03-04T15:00:00Z")]
    assert moved(timeline)[1:] == [("ready", "done"), ("done", "ready")]


def test_reviews_and_comments_are_events_and_carry_no_name():
    """Everything in a student's repository happens under the student's account, whoever did it."""
    reviews = [{"author": {"login": "a-student"}, "state": state, "submittedAt": time, "body": ""} for state, time in (
        ("COMMENTED", "2026-03-04T16:00:00Z"), ("CHANGES_REQUESTED", "2026-03-04T17:00:00Z"), ("APPROVED", "2026-03-05T14:00:00Z"))]
    timeline = [happened("commented", "2026-03-03T15:00:00Z", body="The mark is too small.")]
    board = board_from_github([issue(pullRequests=[request(reviews=reviews)])], TEAM, BOOKING, {7: timeline})
    assert [(event.kind, event.result or event.text) for event in board.events if event.kind != "status"] == [
        ("comment", "The mark is too small."), ("review", "changes_requested"), ("review", "approved")]
    assert {event.by for event in board.events} == {None}


def test_a_board_from_github_can_be_written_and_read(tmp_path):
    timeline = [labelled("ready-for-agent", "2026-03-02T15:00:00Z"), happened("commented", "2026-03-03T15:00:00Z", body="Hello.")]
    board = board_from_github([issue()], TEAM, BOOKING, {7: timeline})
    (tmp_path / "board.json").write_text(board_text(board), encoding="utf-8")
    assert load_board(tmp_path / "board.json") == board


# One ticket in three trackers


def clickup(*tasks):
    return board_from_clickup(list(tasks), TEAM, BOOKING).tickets


def linear(*issues):
    return board_from_linear(list(issues), TEAM, BOOKING).tickets


def tagged(text, *fields):
    """The same text and the same labels in ClickUp and in Linear, where nobody works on the ticket yet."""
    return (clickup(task(text=text, tags=fields))[0],
            linear(linear_issue(text=text, labels=fields, assignee=None, delegate=None, projectMilestone=None))[0])


def test_one_ticket_reads_the_same_from_all_three():
    """Lines at the top of the text on GitHub; tags in ClickUp; labels, a delegate and a milestone in Linear."""
    on_github = one(issue(projectItems=[{"status": {"optionId": "1", "name": "In progress"}, "title": "Booking"}]))
    assert clickup(task()) == (on_github,)
    assert linear(linear_issue()) == (on_github,)
    assert on_github.labels == ("ready-for-agent",)


def test_a_line_in_the_text_counts_before_a_label_or_a_tag():
    for found in tagged("Reviewer: Wanjiru\nRisk: high\n\nText.", "reviewer-anneke", "risk-low", "size-s"):
        assert (found.reviewer, found.risk, found.size) == ("wanjiru", "high", "S")


def test_a_line_that_was_left_blank_gives_way_to_a_label_or_a_tag():
    """The form of the intake has every line, and nothing after the colon."""
    for found in tagged("Reviewer:\nRisk: ...\n\nText.", "reviewer-anneke", "risk-low", "size-s"):
        assert (found.reviewer, found.risk, found.size) == ("anneke", "low", "S")


def test_two_labels_that_contradict_each_other_leave_the_field_empty():
    """Which of the two counts is not for a reader to choose. The audit fails the ticket."""
    for found in tagged("Text.", "reviewer-anneke", "reviewer-wanjiru", "risk-low", "risk-high", "size-m", "accountable-dmitri"):
        assert (found.reviewer, found.risk, found.size, found.accountable) == (None, None, "M", "dmitri")
        assert found.labels == ()


@pytest.mark.parametrize("label, field, value", (("Reviewer-Anneke", "reviewer", "anneke"), ("risk-scary", "risk", None),
                                                 ("source-carry-over", "source", "carry-over"), ("reviewer-marguerite", "reviewer", None)))
def test_the_words_of_a_label_are_read_as_those_of_a_line(label, field, value):
    for found in tagged("Text.", label):
        assert getattr(found, field) == value


def test_the_oldest_ticket_comes_first():
    """ClickUp and Linear send the newest first. A printout of the audit then names the tickets in the same order for all three."""
    assert [found.id for found in clickup(task("b", "TL-8: B", date_created="1772467200000"), task())] == ["TL-7", "TL-8"]
    assert [found.id for found in linear(linear_issue("PIN-8", "TL-8: B", createdAt="2026-03-02T16:00:00.000Z"), linear_issue())] == ["TL-7", "TL-8"]


# ClickUp: the documented shape, tried on no workspace


def test_a_clickup_task_becomes_a_ticket():
    """ClickUp has no field for a reviewer or a risk tier on its free plan, so each field is a tag."""
    (found,) = clickup(task())
    assert (found.id, found.title, found.status) == ("TL-7", "Show which tools are free", "in_progress")
    assert (found.worker_kind, found.worker, found.risk) == ("agent-unattended", "agent-unattended", "medium")
    assert (found.reviewer, found.accountable, found.size, found.parent) == ("anneke", "dmitri", "S", "D1")
    assert found.labels == ("ready-for-agent",)
    assert len(found.criteria) == 2 and found.evidence == ("https://pine-street.example/runs/7",)
    assert found.created_at == at("2026-03-02 09:00")


@pytest.mark.parametrize("name, status", (("to do", "backlog"), ("SPEC READY", "ready"), ("in agent build", "in_progress"),
                                          ("Human Review", "in_review"), ("DONE", "done")))
def test_clickup_has_a_table_of_its_own(name, status):
    """TO DO is Backlog there, and Todo is Ready on GitHub and in Linear."""
    assert clickup(task(status=name))[0].status == status


def test_an_unknown_status_in_clickup_stops_the_reader():
    with pytest.raises(LoadError, match='TL-7: the status "on hold"'):
        clickup(task(status="on hold"))


def test_a_clickup_task_that_was_closed_and_not_done_is_left_out():
    (found,) = clickup(task(), task("86b1", "TL-8: A list", "dropped", "closed"), task("86b2", "TL-9: Another", tags=("wontfix",)))
    assert found.id == "TL-7"


@pytest.mark.parametrize("tags, names, kind, worker", (
    (("worker-person",), ("Wanjiru",), "person", "wanjiru"),
    (("worker-person",), ("Wanjiru", "Unattended agent"), "person", "wanjiru"),
    (("worker-person",), ("Wanjiru", "Anneke"), "person", None),
    (("worker-person",), ("Somebody Else",), "person", None),
    (("worker-agent-attended",), ("Wanjiru",), "agent-attended", "agent-attended"),
    (("worker-person", "worker-agent-attended"), ("Wanjiru",), None, None),
    ((), ("Wanjiru",), None, None),
))
def test_who_builds_a_clickup_task(tags, names, kind, worker):
    """The tag says what kind of worker. The assignee is that person, or the one who directs the agent."""
    people = [{"id": number, "username": name, "email": "somebody@pine-street.example"} for number, name in enumerate(names)]
    (found,) = clickup(task(tags=tags, assignees=people))
    assert (found.worker_kind, found.worker) == (kind, worker)


def test_a_worker_line_counts_before_the_tag():
    (found,) = clickup(task(text="Worker: person\n\nText.", tags=("worker-agent-unattended",)))
    assert (found.worker_kind, found.worker) == ("person", None)


def test_clickups_dependencies_are_the_blockers():
    waiting = task("86a7", dependencies=[{"task_id": "86a7", "depends_on": "86a3", "type": 1, "date_created": "1772460000000"},
                                         {"task_id": "86a9", "depends_on": "86a7", "type": 1, "date_created": "1772460000000"}])
    assert clickup(task("86a3", "TL-3: Lend a tool"), waiting)[1].blocked_by == ("TL-3",)
    assert clickup(task("86a3", "TL-3: Lend a tool", "dropped", "closed"), waiting)[0].blocked_by == ()


def test_the_log_of_clickups_events_becomes_the_history():
    """The history is not in a task. It comes as a log of the events that ClickUp sent, kept beside the task."""
    log = [task_moved("86a7", "1772553600000", "spec ready", "in agent build"), task_moved("86a7", "1772460000000", None, "to do"),
           task_moved("86a7", "1772467200000", "to do", "spec ready", "Somebody Else"), task_moved("other", "1772467200000", "to do", "done")]
    board = board_from_clickup([task(events=log)], TEAM, BOOKING)
    assert [(event.at, event.frm, event.to, event.by) for event in board.events] == [
        (at("2026-03-02 11:00"), "backlog", "ready", None), (at("2026-03-03 11:00"), "ready", "in_progress", "anneke")]


# Linear: the shape of its public schema, tried on no workspace


def test_a_linear_issue_becomes_a_ticket():
    (found,) = linear(linear_issue())
    assert (found.id, found.status, found.worker_kind, found.reviewer, found.risk) == ("TL-7", "in_progress", "agent-unattended", "anneke", "medium")
    assert (found.accountable, found.size, found.parent, found.source) == ("dmitri", "S", "D1", "brief")
    assert (found.labels, len(found.criteria)) == (("ready-for-agent",), 2)


@pytest.mark.parametrize("delegate, assignee, kind, worker", (
    ("Attended agent", "Anneke", "agent-attended", "agent-attended"),
    ("Unattended agent", None, "agent-unattended", "agent-unattended"),
    (None, "Wanjiru", "person", "wanjiru"),
    (None, "Somebody Else", "person", None),
    (None, None, None, None),
    ("A coding agent", "Wanjiru", None, None),
    ("Review agent", "Wanjiru", None, None),
))
def test_who_builds_a_linear_issue(delegate, assignee, kind, worker):
    """The delegate is the agent. With no delegate the assignee builds, and with neither nobody has been chosen yet.

    A delegate with another name says which program it is, and not whether anybody watches it.
    """
    (found,) = linear(linear_issue(delegate=delegate and {"id": "a1", "name": delegate}, assignee=assignee and {"id": "u1", "name": assignee}))
    assert (found.worker_kind, found.worker) == (kind, worker)


def test_a_worker_line_counts_before_linears_delegate():
    (found,) = linear(linear_issue(text="Worker: person (Anneke)\nDeliverable: D2\n\nText."))
    assert (found.worker_kind, found.worker, found.parent) == ("person", "anneke", "D2")


@pytest.mark.parametrize("milestone", (None, {"id": "m1", "name": "Spring"}))
def test_a_linear_issue_in_no_deliverables_milestone_has_none(milestone):
    assert linear(linear_issue(projectMilestone=milestone))[0].parent is None


def test_a_linear_issue_with_no_id_in_its_title_keeps_linears_own():
    assert linear(linear_issue(title="Show which tools are free"))[0].id == "PIN-7"


@pytest.mark.parametrize("name, status", (("Backlog", "backlog"), ("Todo", "ready"), ("In Progress", "in_progress"),
                                          ("in review", "in_review"), ("Done", "done")))
def test_linear_has_a_table_of_its_own(name, status):
    assert linear(linear_issue(state=name))[0].status == status


def test_an_unknown_state_in_linear_stops_the_reader():
    with pytest.raises(LoadError, match='TL-7: the status "Triage"'):
        linear(linear_issue(state="Triage", type="triage"))


@pytest.mark.parametrize("state, type", (("Canceled", "canceled"), ("Duplicate", "duplicate")))
def test_a_linear_issue_that_was_cancelled_is_left_out(state, type):
    (found,) = linear(linear_issue(), linear_issue("PIN-8", "TL-8: A list", state, type))
    assert found.id == "TL-7"


@pytest.mark.parametrize("text, labels, accountable", (
    ("Text.", (), "wanjiru"), ("Text.", ("accountable-dmitri",), "dmitri"), ("Accountable: Anneke\n\nText.", ("accountable-dmitri",), "anneke"),
    ("Text.", ("accountable-marguerite",), None), ("Accountable: Marguerite\n\nText.", (), None)))
def test_linears_assignee_is_accountable_only_where_neither_a_line_nor_a_label_names_anybody(text, labels, accountable):
    """In Linear a person stays on the issue as its assignee, and the agent stands beside them as the delegate."""
    (found,) = linear(linear_issue(text=text, labels=labels, assignee={"id": "u1", "name": "Wanjiru K.", "displayName": "wanjiru"}))
    assert found.accountable == accountable


def test_linears_blocking_relations_are_the_blockers():
    others = {"nodes": [{"id": "r1", "type": "blocks", "issue": {"identifier": "PIN-3", "title": "TL-3: Lend a tool", "state": {"type": "started"}}},
                        {"id": "r2", "type": "related", "issue": {"identifier": "PIN-4", "title": "TL-4: Other", "state": {"type": "started"}}}]}
    assert linear(linear_issue(inverseRelations=others))[0].blocked_by == ("TL-3",)
    others["nodes"][0]["issue"]["state"]["type"] = "canceled"
    assert linear(linear_issue(inverseRelations=others))[0].blocked_by == ()


def test_linears_history_gives_the_moves():
    def entry(time, before, after, actor="Anneke"):
        return {"id": time, "createdAt": time, "actor": {"id": "u", "name": actor}, "fromState": before and {"name": before},
                "toState": after and {"name": after}}
    history = {"nodes": [entry("2026-03-03T16:00:00.000Z", "Todo", "In Progress", "Nobody Known"), entry("2026-03-02T16:00:00.000Z", "Backlog", "Todo"),
                         entry("2026-03-03T17:00:00.000Z", None, None)]}
    board = board_from_linear([linear_issue(history=history)], TEAM, BOOKING)
    assert [(event.at, event.frm, event.to, event.by) for event in board.events] == [
        (at("2026-03-02 11:00"), "backlog", "ready", "anneke"), (at("2026-03-03 11:00"), "ready", "in_progress", None)]


def test_the_fakes_of_clickup_and_linear_are_honest():
    """Their text holds none of the lines, so whatever a test reads of a field came from a tag, a label or a name."""
    assert read_text(PLAIN_TEXT).fields == {} and len(read_text(ISSUE_TEXT).fields) == 7
