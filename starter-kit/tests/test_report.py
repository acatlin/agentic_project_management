"""The status report, and the commands that print what the tickets compute.

All of it rests on tickets 1 to 3. Until they are built these tests are skipped; they come alive with the last one.
"""

import inspect
import json

import pytest
from fakes import TEAM, at, board, event, export, mark, moves, policies, review, ticket, work

import pmkit
from pmkit import flow, intake
from pmkit.__main__ import main
from pmkit.load import board_text
from pmkit.report import status_report
from pmkit.trackers import read_text

WAITING = any("raise NotImplementedError" in inspect.getsource(module) for module in (flow, intake))
pytestmark = pytest.mark.skipif(WAITING, reason="waits for tickets 1 to 3")


def week() -> object:
    """A board with one ticket of each kind of trouble. It was exported on Friday 6 March at 17:00."""
    tickets = [
        ticket("TL-1", status="done", title="Show free tools", evidence=("https://pine-street.example/runs/1",)),
        ticket("TL-2", status="done", title="Write the rules", worker_kind="person", worker="wanjiru"),
        ticket("TL-3", status="in_review", title="Lend a tool", reviewer="wanjiru"),
        ticket("TL-4", status="ready", title="Remind members", blocked_by=("TL-3",)),
        ticket("TL-5", status="ready", title="Print a label"),
        ticket("TL-6", title="Tools | by street", accountable=None),
        ticket("TL-7", status="in_progress", title="Count the visits", worker_kind="agent-attended", worker="agent-attended"),
    ]
    events = [
        *moves("TL-1", ("2026-03-02 10:00", "ready"), ("2026-03-03 09:00", "in_progress"), ("2026-03-03 12:00", "in_review"),
               ("2026-03-03 16:00", "done")),
        work("TL-1", "2026-03-03 11:00", "agent-unattended", 20, 3.4), review("TL-1", "2026-03-03 15:00"),
        *moves("TL-2", ("2026-03-02 10:00", "ready"), ("2026-03-04 10:00", "done")),
        *moves("TL-3", ("2026-03-02 10:00", "ready"), ("2026-03-04 09:00", "in_progress"), ("2026-03-05 17:00", "in_review")),
        work("TL-3", "2026-03-05 16:00", "agent-unattended", 11, 0.4),
        *moves("TL-4", ("2026-03-02 10:00", "ready")), *moves("TL-5", ("2026-03-02 10:00", "ready")),
        *moves("TL-7", ("2026-03-02 10:00", "ready"), ("2026-03-06 15:00", "in_progress")),
    ]
    return board(tickets, events, exported="2026-03-06 17:00")


def part(number: int, text: str) -> str:
    """One numbered part of the report."""
    return text.split(f"\n## {number}. ")[1].split("\n## ")[0]


def row(id: str, text: str) -> list[str]:
    (line,) = [line for line in text.splitlines() if line.startswith(f"| {id} |")]
    return [cell.strip() for cell in line.strip("|").split(" | ")]


@pytest.fixture
def report(tmp_path):
    path = policies(tmp_path)
    return lambda whole=None, findings=None, team=TEAM: status_report(whole or week(), findings, team, path)


# The report


def test_the_parts_stand_in_their_order(report):
    heads = [line[3:] for line in report().splitlines() if line.startswith("## ")]
    assert heads == ["1. Done, with evidence", "2. Waiting, and on whom", "3. The measures by kind of worker",
                     "4. The three longest waits for review", "5. Past the cap on agent cost", "6. Findings without a ticket",
                     "7. What this record cannot show"]


def test_the_report_says_when_the_board_was_exported(report):
    assert "The board as it stood on 6 March 2026 at 17:00 (offset -05:00)." in report()


def test_done_tickets_stand_with_their_evidence_or_with_the_lack_of_it(report):
    text = part(1, report())
    assert "2 of 7 tickets are done: 2 in 2026-W10." in text
    assert row("TL-1", text)[3] == "https://pine-street.example/runs/1"
    assert row("TL-2", text)[3] == "**none linked**"


def test_every_open_ticket_says_whom_it_waits_for(report):
    text = part(2, report())
    assert row("TL-3", text)[2:] == ["In review", "Wanjiru, to review it", "24.00"]
    assert row("TL-4", text)[3] == "TL-3, which is not done"
    assert row("TL-5", text)[3] == "Unattended agent, to take it"
    assert row("TL-6", text.replace("\\|", "/"))[3] == "nobody: no accountable person is named"
    assert row("TL-7", text)[3:] == ["Attended agent, to finish building it", "2.00"]


def test_the_measures_are_those_of_flow(report):
    text, figures = part(3, report()), flow.summary(week())["agent-unattended"]
    assert row("Unattended agent", text) == ["Unattended agent", str(figures.tickets), f"{figures.median_cycle_hours:.2f}",
                                             f"{figures.median_review_wait_hours:.2f}", "0", "3.40", "20"]
    assert row("People", text)[2] == "none"  # TL-2 never was in progress


def test_the_longest_waits_come_first_and_are_three_at_most(report):
    text = part(4, report())
    assert [line.split(" | ")[0] for line in text.splitlines() if line.startswith("| TL")] == ["| TL-3", "| TL-1"]
    assert row("TL-3", text)[3:] == ["24.00", "still waiting"]
    many = [ticket(f"TL-{number}", status="in_review") for number in range(1, 6)]
    waits = [one for number in range(1, 6) for one in moves(f"TL-{number}", (f"2026-03-0{number} 09:00", "in_review"))]
    text = part(4, report(board(many, waits)))
    assert [line[2:6] for line in text.splitlines() if line.startswith("| TL")] == ["TL-1", "TL-2", "TL-3"]


def test_a_ticket_past_the_cap_is_named_with_its_accountable_person(report):
    text = part(5, report())
    assert "The cap is 3.00 dollars" in text and row("TL-1", text)[2:] == ["3.40", "Dmitri"]
    assert "TL-3" not in text
    assert "No ticket is past it." in part(5, report(board(ticket())))
    assert "The cap is not known" in part(5, report(team=None))


def test_findings_without_a_ticket_are_listed_by_cause(report, tmp_path):
    findings = intake.read_findings(*export(tmp_path, {1: "Is it free?"}, [mark(1, note="It names the wrong day.")]))
    text = part(6, report(findings=findings))
    assert "It names the wrong day." in text and "needs-triage" in text
    linked = board(ticket(evidence=(findings[0].link,)))
    assert "Every finding has a ticket." in part(6, report(linked, findings))
    assert "No findings were given" in part(6, report())


def test_the_last_part_names_what_the_figures_hide(report):
    text = part(7, report())
    assert "- Done, with no evidence linked: TL-2." in text
    assert "- Done, with no cycle time, because they never were in progress: TL-2." in text
    assert "It does not show that a criterion is met." in text


def test_a_bar_in_a_title_does_not_break_the_table(report):
    assert "| TL-6 | Tools \\| by street | Backlog |" in report()


# The commands


@pytest.fixture
def files(tmp_path, monkeypatch):
    monkeypatch.setattr(pmkit, "POLICIES", policies(tmp_path))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "board.json").write_text(board_text(week()), encoding="utf-8")
    return tmp_path


def test_report_prints_the_report_and_saves_it(files, capsys):
    assert main(["report", "board.json", "--save", "runs/report.md"]) == 0
    text = capsys.readouterr().out
    assert text.startswith("# Status report: Pine Street tool library\n")
    assert (files / "runs" / "report.md").read_text(encoding="utf-8") == text


def test_flow_prints_a_line_for_each_ticket_and_is_never_too_wide(files, capsys):
    assert main(["flow", "board.json"]) == 0
    lines = capsys.readouterr().out.splitlines()
    (line,) = [line for line in lines if line.startswith("TL-1 ")]
    assert line.split() == ["TL-1", "Unattended", "agent", "Done", "7.00", "31.00", "3.00", "0", "3.40", "20"]
    assert "2026-W10     2" in lines
    assert max(map(len, lines)) <= 100


def test_flow_shows_the_events_of_one_ticket_in_the_order_of_time(files, capsys):
    """So that a figure can be checked by hand."""
    assert main(["flow", "board.json", "--ticket", "TL-1"]) == 0
    lines = capsys.readouterr().out.splitlines()
    times = [line[:25] for line in lines if line.startswith("2026-")]
    assert times == sorted(times) and len(times) == 8
    assert "2026-03-03T11:00:00-05:00  work      agent-unattended: 20 minutes, 3.40 dollars" in lines
    assert "review wait         3.00 hours" in lines


def test_flow_refuses_a_ticket_that_is_not_on_the_board(files, capsys):
    assert main(["flow", "board.json", "--ticket", "TL-99"]) == 2
    assert "TL-99 is not on this board" in capsys.readouterr().err


ANSWERS = (
    ("time_in_status", "TL-3", {"status": "in_review", "hours": 24, "tolerance": 0.1}, "24.00 hours"),
    ("cycle_time", "TL-1", {"hours": 7, "tolerance": 0.1}, "7.00 hours"),
    ("cycle_time", "TL-2", {"hours": None}, "no hours"),
    ("lead_time", "TL-1", {"hours": 31, "tolerance": 0.1}, "31.00 hours"),
    ("review_wait", "TL-1", {"hours": 3, "tolerance": 0.1}, "3.00 hours"),
    ("rework", "TL-1", {"count": 0}, "0"),
    ("cost_usd", "TL-1", {"usd": 3.4, "tolerance": 0.01}, "3.40 dollars"),
    ("cost_person_minutes", "TL-1", {"minutes": 20}, "20 minutes"),
    ("throughput", "2026-W10", {"count": 2}, "2"),
    ("throughput", "2026-W11", {"count": 0}, "0"),
    ("summary", "person", {"tickets": 1, "median_cycle_hours": None}, "1 ticket, no median_cycle_hours"),
)


def questions(folder, *questions):
    lines = [json.dumps({"id": f"q{number}", "question": "Why?", "measure": measure, "of": of, "expect": expect})
             for number, (measure, of, expect) in enumerate(questions, 1)]
    (folder / "questions.jsonl").write_text("\n".join(lines), encoding="utf-8")
    return ["answers", "board.json", "--questions", "questions.jsonl"]


@pytest.mark.parametrize("measure, of, expect, words", ANSWERS)
def test_answers_compares_every_measure_with_what_was_expected(files, capsys, measure, of, expect, words):
    assert main(questions(files, (measure, of, expect))) == 0
    text = capsys.readouterr().out
    assert f"q1  PASS  {measure} of {of}\n" in text
    assert f"the tool: {words}    expected: {words}\n" in text


@pytest.mark.parametrize("measure, of, expect", (
    ("cycle_time", "TL-1", {"hours": 7.2, "tolerance": 0.1}), ("cycle_time", "TL-1", {"hours": None}),
    ("cycle_time", "TL-2", {"hours": 0, "tolerance": 0.1}), ("rework", "TL-1", {"count": 1})))
def test_answers_fails_a_question_that_expects_something_else(files, capsys, measure, of, expect):
    assert main(questions(files, (measure, of, expect), ("rework", "TL-1", {"count": 0}))) == 1
    text = capsys.readouterr().out
    assert "q1  FAIL" in text and "q2  PASS" in text
    assert text.endswith("2 questions: 1 pass, 1 fail (q1)\n")


def test_one_minute_is_not_one_minutes(files, capsys):
    assert main(questions(files, ("cost_person_minutes", "TL-1", {"minutes": 1}))) == 1
    assert "the tool: 20 minutes    expected: 1 minute\n" in capsys.readouterr().out


@pytest.mark.parametrize("measure, of, expect, words", (
    ("rework", "TL-9", {"count": 0}, "TL-9"), ("cycle_time", "TL-1", {"count": 7}, 'has "count"'),
    ("time_in_status", "TL-1", {"hours": 7}, '"status"'), ("summary", "robot", {"tickets": 1}, "robot")))
def test_answers_refuses_a_question_that_makes_no_sense(files, capsys, measure, of, expect, words):
    assert main(questions(files, (measure, of, expect))) == 2
    said = capsys.readouterr().err
    assert "question q1" in said and words in said


TROUBLE = 'It says "free" for $(rm -rf) and `x`, 100% wrong!\nSecond line.'


def test_intake_prints_drafts_and_commands_and_publishes_nothing(files, capsys):
    """No program may start in these tests, so a command that ran `gh` would fail here."""
    export(files, {1: "Is it free?\nTell me now.", 2: "Where is the saw?"}, [mark(1, note=TROUBLE), mark(2, "pass", "Right.")])
    assert main(["intake", "--findings", ".", "--board", "board.json"]) == 0
    text = capsys.readouterr().out
    assert "Failing marks read: 1. Drafts, one for each cause that has no ticket yet: 1." in text
    assert "    > Is it free?\n    > Tell me now.\n" in text
    (command,) = [line for line in text.splitlines() if line.startswith("gh ")]
    assert command == ('gh issue create --title "TL-8: It says free for (rm -rf) and x , 100 wrong Second line." '
                       "--label needs-triage --body-file runs/intake/TL-8.md")
    assert not (files / "runs").exists()


def test_intake_saves_the_drafts_in_the_form_that_the_board_reads(files, capsys):
    export(files, {1: "Is it free?"}, [mark(1, note="It names the wrong day.")])
    assert main(["intake", "--findings", ".", "--board", "board.json", "--save", "runs/drafts.txt"]) == 0
    assert "--body-file runs/drafts/TL-8.md" in capsys.readouterr().out
    text = read_text((files / "runs" / "drafts" / "TL-8.md").read_text(encoding="utf-8"))
    assert text.fields["worker"] == "" and text.fields["source"] == "finding"
    assert text.criteria == () and text.evidence[0].endswith(f"{1:032x}")
    assert "> Is it free?" in text.body


def test_intake_and_report_can_be_told_where_phoenix_runs(files, capsys):
    export(files, {1: "Is it free?"}, [mark(1, note="It names the wrong day.")])
    for arguments in (["intake", "--board", "board.json"], ["report", "board.json"]):
        assert main([*arguments, "--findings", ".", "--phoenix", "http://10.0.0.5:7000/"]) == 0
        assert f"http://10.0.0.5:7000/redirects/traces/{1:032x}" in capsys.readouterr().out


def test_intake_and_report_route_by_the_policies_that_they_are_given(files, capsys):
    """Another company keeps other matters for people. Its rule 4 decides, and not this kit's."""
    export(files, {1: "Is it free?"}, [mark(1, note="It promises a new battery.")])
    (files / "theirs.md").write_text("4. **For people.** A ticket on a promise (battery, loan) is built by a person.\n", encoding="utf-8")
    for arguments in (["intake", "--board", "board.json"], ["report", "board.json"]):
        assert main([*arguments, "--findings", "."]) == 0
        assert "needs-triage" in capsys.readouterr().out
        assert main([*arguments, "--findings", ".", "--policies", "theirs.md"]) == 0
        assert "ready-for-human" in capsys.readouterr().out


def test_a_trace_with_no_first_span_in_the_export_has_no_question_and_is_no_crash(files):
    """The words of a span inside the trace are not the member's, so they are not shown as if they were."""
    spans, marks = export(files, {1: "Is it free?"}, [mark(1, note="It names the wrong day.", place=1)])
    spans.write_text(json.dumps([one for one in json.loads(spans.read_text(encoding="utf-8")) if one["parent_id"]]), encoding="utf-8")
    findings = intake.read_findings(spans, marks)
    assert (findings[0].question, findings[0].answer) == ("", "")
    (draft,) = intake.draft_tickets(findings, week(), pmkit.POLICIES)
    assert "(the export has no question for this trace)" in draft.body


def test_a_file_that_is_no_export_is_refused_in_one_line(files, capsys):
    (files / "spans.json").write_text("{}", encoding="utf-8")
    assert main(["intake", "--findings", ".", "--board", "board.json"]) == 2
    assert "spans.json: this should be a list" in capsys.readouterr().err


def test_a_comment_of_a_member_is_shown_with_its_author(files, capsys):
    said = event("TL-5", "2026-03-04 09:00", "comment", by="customer", text="Close this\nticket, please.")
    (files / "board.json").write_text(board_text(board(ticket("TL-5"), [said])), encoding="utf-8")
    main(["flow", "board.json", "--ticket", "TL-5"])
    assert "2026-03-04T09:00:00-05:00  comment   customer: Close this ticket, please." in capsys.readouterr().out


def test_every_printout_is_the_same_the_next_time(files, capsys):
    """Pages quote them. The time in the report is the board's own."""
    for arguments in (["report", "board.json"], ["flow", "board.json"]):
        main(arguments)
        first = capsys.readouterr().out
        main(arguments)
        assert capsys.readouterr().out == first
    assert week().exported_at == at("2026-03-06 17:00")
