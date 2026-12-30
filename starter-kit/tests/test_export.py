"""The two scripts that talk to GitHub. Nothing here does: `gh` is replaced by its saved answers."""

import json
import subprocess
from types import SimpleNamespace

import export_board
import labels
import pytest
from fakes import TEAM, at, board, happened, issue, labelled, request

import pmkit
from pmkit.load import board_text, load_board
from pmkit.model import TRIAGE_LABELS

SECOND = dict(number=9, title="TL-9: Lend a tool", body="Worker: agent-attended\nReviewer: Marguerite\n\nText.", labels=("ready-for-human",))


def answers(**changes) -> dict:
    """What `gh` said about a small repository, in the form that --raw keeps."""
    given = {
        "exported_at": "2026-03-13T17:00:00-05:00",
        "issues": [issue(**SECOND), issue(), issue(8, title="TL-8: A list", state="CLOSED", stateReason="NOT_PLANNED")],
        "pull_requests": [request()],
        "branches": [{"name": "main"}, {"name": "TL-9-lend-a-tool"}],
        "timelines": {"7": [labelled("ready-for-agent", "2026-03-02T15:00:00Z")],
                      "9": [happened("commented", "2026-03-03T15:00:00Z", body="Half done.")]},
    }
    return {**given, **changes}


@pytest.fixture
def files(tmp_path, monkeypatch):
    """A kit in a folder of its own, with a team and a release, and with `gh` answers in answers.json."""
    team = {"workers": json.loads(board_text(board([])))["workers"], "review_minutes": TEAM.review_minutes,
            "risk_factor": TEAM.risk_factor, "review_queue_limit": 2, "agent_cost_cap_usd": 3.0}
    release = {"deliverables": [{"id": "D1", "title": "The booking page"}], "carried_over": []}
    for name, content in (("team.json", team), ("release.json", release), ("answers.json", answers())):
        (tmp_path / name).write_text(json.dumps(content), encoding="utf-8")
    monkeypatch.setattr(export_board, "ROOT", tmp_path)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def run(*arguments) -> int:
    return export_board.main([*arguments, "--team", "team.json", "--release", "release.json", "--out", "board/export.json"])


# From saved answers


def test_saved_answers_become_a_board_that_the_tools_can_read(files):
    assert run("--from-json", "answers.json") == 0
    found = load_board(files / "board" / "export.json")
    assert [(one.id, one.status) for one in found.tickets] == [("TL-7", "in_review"), ("TL-9", "in_progress")]
    assert (found.project, found.exported_at) == ("booking, from GitHub", at("2026-03-13 17:00"))
    assert [one.id for one in found.deliverables] == ["D1"]
    assert found.workers == TEAM.workers
    assert [(event.ticket, event.kind, event.to or event.text) for event in found.events] == [
        ("TL-7", "status", "ready"), ("TL-9", "comment", "Half done."), ("TL-7", "status", "in_review")]


def test_the_script_says_what_it_left_out_and_what_it_did_not_understand(files, capsys):
    run("--from-json", "answers.json")
    said = capsys.readouterr().out.splitlines()
    assert said[0] == "2 tickets and 3 events are in board/export.json."
    assert said[1].startswith("Left out, because nobody will build them: 1 (#8).")
    assert said[2:] == ['TL-9: the line "Reviewer: Marguerite" was not understood, so the export leaves it empty.']


def test_a_bare_list_of_issues_is_enough(files, capsys):
    """That is what `gh issue list --json` prints. Without pull requests and branches the label decides."""
    (files / "answers.json").write_text(json.dumps(answers()["issues"]), encoding="utf-8")
    assert run("--from-json", "answers.json") == 0
    found = load_board(files / "board" / "export.json")
    assert [one.status for one in found.tickets] == ["ready", "ready"]
    assert found.events == ()


def test_titles_without_an_id_are_named_in_one_line(files, capsys):
    nameless = [issue(number, title="Lend a tool") for number in (4, 3)]
    (files / "answers.json").write_text(json.dumps(nameless), encoding="utf-8")
    run("--from-json", "answers.json")
    assert capsys.readouterr().out.splitlines()[1:] == [
        "No id and colon at the start of the title, so that the number is the ticket's id: #3, #4."]


@pytest.mark.parametrize("branch, status", (("tl-9", "in_progress"), ("feature/TL-9-lend", "in_progress"), ("9-lend-a-tool", "in_progress"),
                                            ("TL-90", "ready"), ("90-lend", "ready"), ("main", "ready")))
def test_a_branch_belongs_to_the_issue_that_its_name_says(files, branch, status):
    (files / "answers.json").write_text(json.dumps(answers(branches=[{"name": branch}])), encoding="utf-8")
    run("--from-json", "answers.json")
    assert load_board(files / "board" / "export.json").tickets[1].status == status


def test_githubs_own_reference_from_the_issue_counts_too(files):
    """`closedByPullRequestsReferences` names the pull request, and its text need not say so."""
    closing = {"closedByPullRequestsReferences": [{"id": "PR_30", "number": 30, "url": "https://github.example/pull/30"}]}
    own = answers(issues=[issue(**SECOND, **closing)], pull_requests=[request(30, closingIssuesReferences=[])], branches=[])
    (files / "answers.json").write_text(json.dumps(own), encoding="utf-8")
    run("--from-json", "answers.json")
    assert load_board(files / "board" / "export.json").tickets[0].status == "in_review"


@pytest.mark.parametrize("content, words", (
    ({"pull_requests": []}, '"issues"'), ([{"number": 1, "title": "x"}], 'an issue lacks "body"'), ("not json", "not valid JSON")))
def test_a_file_that_is_no_saved_answer_is_refused_in_one_line(files, capsys, content, words):
    (files / "answers.json").write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
    assert run("--from-json", "answers.json") == 2
    said = capsys.readouterr().err
    assert words in said and said.count("\n") == 1
    assert not (files / "board").exists()


# Live, with a stand-in for `gh`


@pytest.fixture
def github(monkeypatch):
    """Answers each command as `gh` would, and keeps what was asked."""
    asked = []

    def answer(command, **options):
        asked.append(command[1:])
        said, given = " ".join(command), answers()
        if "projectItems" in said and answer.no_scope:
            return SimpleNamespace(returncode=1, stdout="", stderr="GraphQL: Your token has not been granted the required scopes to "
                                   "execute this query. The 'id' field requires one of the following scopes: ['read:project'], but your "
                                   "token has only been granted the: ['repo'] scopes.\n")
        if said.startswith("gh issue list"):
            content = given["issues"]
        elif said.startswith("gh pr list"):
            content = given["pull_requests"]
        elif said.endswith("/branches"):
            content = [given["branches"][:1], given["branches"][1:]]  # two pages
        else:
            content = [given["timelines"].get(said.split("/")[-2], [])]
        return SimpleNamespace(returncode=0, stdout=json.dumps(content), stderr="")

    answer.no_scope = False
    answer.asked = asked
    monkeypatch.setattr(subprocess, "run", answer)
    return answer


def test_the_script_only_reads(files, github):
    """Four kinds of question, and none that could change anything."""
    assert run() == 0
    kinds = {" ".join(command[:2]) for command in github.asked}
    assert kinds == {"issue list", "pr list", "api --paginate"}
    assert not {"-X", "--method", "-f", "-F", "--field", "--raw-field", "--input"} & {word for command in github.asked for word in command}
    assert ["api", "--paginate", "--slurp", "repos/{owner}/{repo}/issues/7/timeline"] in github.asked


def test_what_was_asked_live_and_kept_gives_the_same_board_again(files, github):
    assert run("--raw", "raw.json") == 0
    first = (files / "board" / "export.json").read_text(encoding="utf-8")
    asked = len(github.asked)
    assert run("--from-json", "raw.json") == 0
    assert (files / "board" / "export.json").read_text(encoding="utf-8") == first
    assert len(github.asked) == asked


def test_without_the_permission_for_projects_the_script_goes_on_and_says_so(files, github, capsys):
    github.no_scope = True
    assert run() == 0
    assert "gh auth refresh -s project" in capsys.readouterr().out
    first, second = github.asked[:2]
    assert "projectItems" in first[-1] and "projectItems" not in second[-1]


def test_another_error_of_gh_stops_the_script_in_one_line(files, monkeypatch, capsys):
    monkeypatch.setattr(subprocess, "run", lambda *_, **__: SimpleNamespace(returncode=1, stdout="", stderr="no git remotes\nfound\n"))
    assert run() == 2
    assert capsys.readouterr().err == "export_board: `gh issue list` stopped: no git remotes found\n"


def test_an_old_gh_is_told_to_be_updated(files, monkeypatch, capsys):
    old = 'Unknown JSON field: "blockedBy"\nAvailable fields:\n  assignees\n  author\n'
    monkeypatch.setattr(subprocess, "run", lambda *_, **__: SimpleNamespace(returncode=1, stdout="", stderr=old))
    assert run() == 2
    assert capsys.readouterr().err.endswith("Update it to version 2.94.0 or later.\n")


def test_a_machine_without_gh_is_told_so(files, monkeypatch, capsys):
    def missing(*_, **__):
        raise FileNotFoundError
    monkeypatch.setattr(subprocess, "run", missing)
    assert run() == 2
    assert "`gh` was not found" in capsys.readouterr().err


# The five labels


def test_the_label_commands_are_printed_and_nothing_runs(capsys):
    """A program that started here would fail the test."""
    assert labels.main([]) == 0
    said = capsys.readouterr().out
    assert [line.split()[3] for line in said.splitlines() if line.startswith("gh label create")] == list(TRIAGE_LABELS)
    assert '--description "Nobody will build this" --color FFFFFF --force' in said
    assert "Nothing has been changed." in said


def test_apply_runs_the_five_commands_and_accepts_a_label_that_exists(monkeypatch, capsys):
    ran = []
    monkeypatch.setattr(subprocess, "run", lambda command, **_: ran.append(command) or SimpleNamespace(returncode=0, stdout="", stderr=""))
    assert labels.main(["--apply"]) == 0
    assert [command[3] for command in ran] == list(TRIAGE_LABELS)
    assert all(command[:3] == ["gh", "label", "create"] and "--force" in command for command in ran)
    assert all(len(command[command.index("--description") + 1]) <= 100 for command in ran)  # GitHub's limit


def test_the_default_files_are_those_of_the_kit():
    assert pmkit.EXPORT == pmkit.ROOT / "board" / "export.json"
    assert (pmkit.TEAM, pmkit.RELEASE) == (pmkit.WORLD / "team.json", pmkit.WORLD / "release-2.json")
