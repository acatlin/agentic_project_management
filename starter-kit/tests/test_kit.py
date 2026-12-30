"""The parts that come complete: they import, they explain themselves, and they find their files.

Every test here passes before any ticket is built.
"""

import importlib
import json
from pathlib import Path

import pytest
from fakes import board, policies, ticket

import pmkit
from pmkit import flow, intake
from pmkit.__main__ import main
from pmkit.load import board_text

COMPLETE = ("pmkit", "pmkit.model", "pmkit.load", "pmkit.audit", "pmkit.report", "pmkit.__main__", "pmkit.trackers",
            "pmkit.trackers.github", "pmkit.trackers.clickup", "pmkit.trackers.linear", "export_board", "labels")
COMMANDS = ("audit", "flow", "answers", "intake", "report")
SIZE_CHECK = {"id": "k1", "claim": "No ticket of size L has left the backlog.", "kind": "rule",
              "where": [{"field": "size", "equals": "L"}], "must": [{"field": "status", "equals": "backlog"}]}


@pytest.fixture
def files(tmp_path, monkeypatch):
    """A board with one ticket, and one check, as files. The board's own checks are switched off."""
    monkeypatch.setattr(pmkit, "MY_CHECKS", tmp_path / "none.jsonl")
    (tmp_path / "board.json").write_text(board_text(board(ticket(size="S", status="ready"))), encoding="utf-8")
    (tmp_path / "large.json").write_text(board_text(board(ticket(size="L", status="ready"))), encoding="utf-8")
    (tmp_path / "checks.jsonl").write_text(json.dumps(SIZE_CHECK), encoding="utf-8")
    policies(tmp_path)
    return tmp_path


@pytest.mark.parametrize("name", COMPLETE)
def test_a_complete_part_imports_and_waits_for_no_ticket(name):
    source = Path(importlib.import_module(name).__file__).read_text(encoding="utf-8")
    assert "raise NotImplementedError" not in source


@pytest.mark.parametrize("path", ("WORLD", "TEAM", "POLICIES", "CHECKS", "QUESTIONS", "FINDINGS", "RELEASE"))
def test_the_files_that_the_commands_use_by_themselves_are_there(path):
    assert getattr(pmkit, path).exists()


def test_the_names_that_the_tickets_fill_are_there():
    """The tests of the three tickets call these functions, built or not."""
    for name in ("time_in_status", "cycle_time", "lead_time", "review_wait", "rework", "cost", "throughput", "summary"):
        assert callable(getattr(flow, name))
    assert callable(intake.read_findings) and callable(intake.draft_tickets)


# The commands


def test_the_help_names_the_five_commands(capsys):
    with pytest.raises(SystemExit) as stop:
        main(["--help"])
    assert stop.value.code == 0
    text = capsys.readouterr().out
    assert all(command in text for command in COMMANDS)


@pytest.mark.parametrize("command", COMMANDS)
def test_each_command_explains_itself(command, capsys):
    with pytest.raises(SystemExit) as stop:
        main([command, "--help"])
    assert stop.value.code == 0
    assert "--save" in capsys.readouterr().out


def test_the_audit_prints_one_line_a_check_and_says_how_many_fail(files, capsys):
    assert main(["audit", str(files / "large.json"), "--checks", str(files / "checks.jsonl")]) == 1
    text = capsys.readouterr().out
    assert "k1  FAIL  TL-1: No ticket of size L has left the backlog.\n" in text
    assert text.endswith("1 checks: 0 pass, 1 fail (k1)\n")


def test_the_audit_ends_with_0_when_every_check_passes(files, capsys):
    assert main(["audit", str(files / "board.json"), "--checks", str(files / "checks.jsonl")]) == 0
    assert "k1  PASS  No ticket of size L has left the backlog.\n" in capsys.readouterr().out


def test_your_own_checks_run_after_the_kits(files, capsys, monkeypatch):
    """Without --checks the audit runs world/board-checks.jsonl, and then board/my-checks.jsonl."""
    (files / "mine.jsonl").write_text(json.dumps({**SIZE_CHECK, "id": "m1"}), encoding="utf-8")
    monkeypatch.setattr(pmkit, "CHECKS", files / "checks.jsonl")
    monkeypatch.setattr(pmkit, "MY_CHECKS", files / "mine.jsonl")
    assert main(["audit", str(files / "board.json")]) == 0
    text = capsys.readouterr().out
    assert text.index("k1  PASS") < text.index("m1  PASS")


def test_save_keeps_what_was_printed(files, capsys):
    kept = files / "runs" / "audit.txt"
    main(["audit", str(files / "board.json"), "--checks", str(files / "checks.jsonl"), "--save", str(kept)])
    assert kept.read_text(encoding="utf-8") == capsys.readouterr().out


@pytest.mark.parametrize("arguments, words", (
    ([], "COMMAND"),
    (["audit"], "BOARD"),
    (["audit", "nowhere.json"], "nowhere.json: there is no such file."),
    (["polish", "board.json"], "polish"),
))
def test_a_command_that_cannot_run_says_why_in_one_line(arguments, words, capsys):
    try:
        code = main(arguments)
    except SystemExit as stop:
        code = stop.code
    said = capsys.readouterr()
    assert code == 2
    assert said.out == ""
    assert words in said.err and said.err.count("\n") == 1


def test_a_command_that_needs_a_ticket_says_so_in_one_line(files, capsys, monkeypatch):
    """Before the tickets are built the measures raise NotImplementedError. The command turns that into a sentence."""
    def stub(board):
        raise NotImplementedError("Ticket 1")
    monkeypatch.setattr(flow, "cycle_time", stub)
    assert main(["flow", str(files / "board.json")]) == 2
    said = capsys.readouterr()
    assert said.err == "pmkit: this needs a part of the tools that is not built yet (Ticket 1).\n"
