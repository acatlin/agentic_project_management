"""The loader: it reads what fits the layout, and refuses the rest with one line that says what to change."""

import json

import pytest
from fakes import TEAM, WORKERS, at, board, moves, review, ticket, work

from pmkit.load import LoadError, board_text, load_board, load_checks, load_questions, load_team

FULL = board([ticket("TL-1", status="done", evidence=("https://pine-street.example/runs/1",), closed_at=at("2026-03-04 10:00")),
              ticket("TL-2", worker_kind=None, worker=None, reviewer=None, accountable=None, size=None, risk=None,
                     parent=None, blocked_by=("TL-1",), source="finding")],
             [*moves("TL-1", ("2026-03-02 17:00 +03:00", "ready"), ("2026-03-04 10:00", "done")),
              work("TL-1", "2026-03-03 10:00", "agent-unattended", 14, 0.38), review("TL-1", "2026-03-03 12:00")])


def file(folder, content, name="board.json"):
    path = folder / name
    path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
    return path


def lines(folder, *objects, name="checks.jsonl"):
    return file(folder, "\n".join(json.dumps(one) for one in objects) + "\n\n", name)


def refusal(load, *paths) -> str:
    """The message of the LoadError. It is always one line."""
    with pytest.raises(LoadError) as stop:
        load(*paths)
    message = str(stop.value)
    assert "\n" not in message
    return message


# A board


def test_a_board_that_is_written_and_read_again_is_the_same_board(tmp_path):
    """Nothing is lost: not an offset, not the order of the events, and not what is missing."""
    assert load_board(file(tmp_path, board_text(FULL))) == FULL


def test_a_written_board_leaves_out_what_does_not_apply_and_holds_one_event_on_a_line(tmp_path):
    text = board_text(FULL)
    assert "null" not in text and "None" not in text
    (line,) = [line for line in text.splitlines() if '"kind": "review"' in line]
    assert json.loads(line) == {"ticket": "TL-1", "at": "2026-03-03T12:00:00-05:00", "kind": "review", "by": "anneke",
                                "minutes": 20, "result": "approved"}


def broken(change) -> dict:
    data = json.loads(board_text(FULL))
    change(data)
    return data


@pytest.mark.parametrize("change, words", (
    (lambda b: b["tickets"][0].update(status="finished"), ('ticket TL-1: "status" is "finished"', "in_review")),
    (lambda b: b["tickets"][1].update(reviewer="nobody"), ('ticket TL-2: "reviewer" is "nobody"', "workers")),
    (lambda b: b["tickets"][1].update(size=None), ('ticket TL-2: "size" is null', "leave the key out")),
    (lambda b: b["tickets"][0].pop("criteria"), ('ticket TL-1: the key "criteria" is missing',)),
    (lambda b: b["tickets"][0].update(owner="anneke"), ('ticket TL-1: the key "owner" is not in the layout', "accountable")),
    (lambda b: b["tickets"][0].update(created_at="2026-03-02T09:00:00"), ('ticket TL-1: "created_at"', "no offset", "-05:00")),
    (lambda b: b["tickets"][0].update(created_at="Monday"), ('ticket TL-1: "created_at" is "Monday"', "2026-11-02T09:00:00")),
    (lambda b: b["tickets"][0].update(criteria="It works."), ('ticket TL-1: "criteria" should be a list',)),
    (lambda b: b["tickets"][1].update(id="TL-1"), ("ticket TL-1", "more than one ticket")),
    (lambda b: b["events"][0].update(ticket="TL-9"), ("event 1 (TL-9, status", "TL-9", "Correct the id")),
    (lambda b: b["events"][0].pop("from"), ("event 1 (TL-1, status", '"from"')),
    (lambda b: b["events"][3].update(result="fine"), ("event 4 (TL-1, review", '"fine"', "changes_requested")),
    (lambda b: b["events"][2].update(by="petra"), ("event 3 (TL-1, work", '"petra"')),
    (lambda b: b["workers"][3].pop("agent_kind"), ("worker agent-attended", "agent_kind")),
    (lambda b: b.pop("exported_at"), ('"exported_at" is missing',)),
))
def test_a_board_that_breaks_the_layout_is_refused_by_name(tmp_path, change, words):
    message = refusal(load_board, file(tmp_path, broken(change)))
    assert all(word in message for word in words), message


def test_a_customer_may_be_the_author_of_an_event(tmp_path):
    data = broken(lambda b: b["events"].append({"ticket": "TL-1", "at": "2026-03-05T09:00:00-05:00", "kind": "comment",
                                                "by": "customer", "text": "Thank you!"}))
    assert load_board(file(tmp_path, data)).events[-1].by == "customer"


def test_a_file_that_is_missing_or_is_no_json_is_named(tmp_path):
    assert "there is no such file" in refusal(load_board, tmp_path / "gone.json")
    assert "line 2" in refusal(load_board, file(tmp_path, '{"project": "x",\n nonsense}'))


# The team


def team_data() -> dict:
    return {"workers": json.loads(board_text(board([])))["workers"], "review_minutes": {"S": 20, "M": 45},
            "risk_factor": {"low": 1, "medium": 1.5, "high": 2}, "review_queue_limit": 2, "agent_cost_cap_usd": 3.0}


def test_the_team_file_gives_the_roster_and_the_limits(tmp_path):
    assert load_team(file(tmp_path, team_data())) == TEAM


def test_a_team_file_without_a_figure_is_refused(tmp_path):
    data = team_data()
    del data["risk_factor"]["high"]
    assert '"high" in "risk_factor"' in refusal(load_team, file(tmp_path, data))
    assert '"workers"' in refusal(load_team, file(tmp_path, {**team_data(), "workers": len(WORKERS)}))


# Board checks


RULE = {"id": "m1", "claim": "Every ticket has a size.", "kind": "rule", "where": [],
        "must": [{"field": "size", "in": ["S", "M", "L"]}]}
BUILTIN = {"id": "m2", "claim": "No ticket waits for itself.", "kind": "builtin", "builtin": "no_dependency_cycle"}


def test_the_checks_of_two_files_are_read_in_order(tmp_path):
    first, second = lines(tmp_path, RULE), lines(tmp_path, BUILTIN, name="mine.jsonl")
    assert [check["id"] for check in load_checks(first, second)] == ["m1", "m2"]


@pytest.mark.parametrize("change, words", (
    ({"must": [{"field": "size", "is_one_of": ["S"]}]}, ("check m1", "is_one_of", "at_least")),
    ({"must": [{"field": "colour", "equals": "red"}]}, ("check m1", "colour", "criteria_count")),
    ({"must": [{"field": "size"}]}, ("check m1", "exactly one operator")),
    ({"must": [{"field": "size", "equals": "S", "in": ["S"]}]}, ("check m1", "exactly one operator")),
    ({"must": [{"equals": "S"}]}, ("check m1", 'needs a "field"')),
    ({"must": [{"field": "size", "in": "S"}]}, ("check m1", "takes a list")),
    ({"must": [{"field": "labels", "equals": "wontfix"}]}, ("check m1", '"labels"', "Use has")),
    ({"must": [{"field": "criteria_count", "at_least": "two"}]}, ("check m1", '"two"', "not a number")),
    ({"must": [{"field": "reviewer_is_person", "is": "yes"}]}, ("check m1", '"yes"', "true or false")),
    ({"must": []}, ("check m1", '"must" is empty')),
    ({"where": {"field": "size", "equals": "S"}}, ("check m1", '"where" should be a list')),
    ({"kind": "guess"}, ("check m1", '"guess"', "rule or builtin")),
    ({"kind": "builtin", "builtin": "all_is_well"}, ("check m1", "all_is_well", "no_dependency_cycle")),
    ({"claim": None}, ("check m1", '"claim" is missing')),
    ({"id": None}, ("check None", '"id" is missing')),
))
def test_a_check_that_the_audit_cannot_run_is_refused_by_its_id(tmp_path, change, words):
    message = refusal(load_checks, lines(tmp_path, {**RULE, **change}))
    assert all(word in message for word in words), message


def test_two_checks_with_one_id_are_refused(tmp_path):
    assert "check m1" in refusal(load_checks, lines(tmp_path, RULE), lines(tmp_path, RULE, name="mine.jsonl"))


def test_a_line_that_is_no_json_is_named(tmp_path):
    assert "checks.jsonl, line 2" in refusal(load_checks, file(tmp_path, json.dumps(RULE) + "\n{oops", "checks.jsonl"))


# Flow questions


QUESTION = {"id": "q1", "question": "How long did TL-1 wait?", "measure": "review_wait", "of": "TL-1",
            "expect": {"hours": 2, "tolerance": 0.1}, "evidence": [], "note": ""}


def test_flow_questions_are_read_in_order(tmp_path):
    path = lines(tmp_path, QUESTION, {**QUESTION, "id": "q2"}, name="questions.jsonl")
    assert [question["id"] for question in load_questions(path)] == ["q1", "q2"]


def test_a_question_that_nobody_can_answer_is_refused_by_its_id(tmp_path):
    message = refusal(load_questions, lines(tmp_path, {**QUESTION, "measure": "speed"}))
    assert "question q1" in message and "cycle_time" in message
    assert '"expect"' in refusal(load_questions, lines(tmp_path, {**QUESTION, "expect": 2}))
