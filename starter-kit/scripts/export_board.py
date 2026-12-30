"""Reads your repository on GitHub with `gh`, and writes its board to board/export.json. It changes nothing there.

    uv run python scripts/export_board.py                     the repository of this folder
    uv run python scripts/export_board.py --raw FILE          the same, and keeps what `gh` answered in FILE
    uv run python scripts/export_board.py --from-json FILE    from such a file, with no network

What it runs, and only reads with:

    gh issue list --state all --limit 200 --json ...          the issues, with the Status of the project's board
    gh pr list --state all --limit 200 --json ...             the pull requests, to see which issue each one closes
    gh api --paginate --slurp repos/{owner}/{repo}/branches
    gh api --paginate --slurp repos/{owner}/{repo}/issues/N/timeline       once for each issue

It needs `gh` 2.94.0 or later. The Status of the project's board needs one more permission, which this command gives:
`gh auth refresh -s project`. Without it the script says so, and works the status out from what happened to each issue:
pmkit/trackers/github.py has the rule. A pull request counts for an issue when GitHub, or a line such as `Closes #12`,
says that it closes the issue.

The deliverables come from world/release-2.json and the workers from world/team.json.
"""

import argparse
import json
import re
import subprocess
import sys
from dataclasses import replace
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # so that `python scripts/export_board.py` finds pmkit

import pmkit  # noqa: E402
from pmkit.load import LoadError, board_text, convert_time, load_board, load_team, read_json  # noqa: E402
from pmkit.model import Board, Deliverable, Team  # noqa: E402
from pmkit.trackers import not_understood, read_text, split_title  # noqa: E402
from pmkit.trackers.github import (ISSUE_FIELDS, PULL_REQUEST_FIELDS, board_from_github, closes, is_ticket,  # noqa: E402
                                   ticket_id)

LIMIT = 200


class GhError(RuntimeError):
    """`gh` could not answer. The message is one line."""


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Writes the board of your GitHub repository to a file.")
    parser.add_argument("--from-json", metavar="FILE", type=Path, help="use the answers saved in this file, and no network")
    parser.add_argument("--raw", metavar="FILE", type=Path, help="keep the answers of gh in this file")
    parser.add_argument("--out", metavar="FILE", type=Path, default=pmkit.EXPORT, help="the export (board/export.json)")
    parser.add_argument("--team", metavar="FILE", type=Path, default=pmkit.TEAM, help="the team (world/team.json)")
    parser.add_argument("--release", metavar="FILE", type=Path, default=pmkit.RELEASE,
                        help="the deliverables (world/release-2.json)")
    options = parser.parse_args(arguments)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        answers = saved(options.from_json) if options.from_json else ask_github()
        if options.raw:
            write(options.raw, json.dumps(answers, ensure_ascii=False, indent=1) + "\n")
        team = load_team(options.team)
        board = build(answers, team, deliverables_of(options.release))
        write(options.out, board_text(board))
        load_board(options.out)  # what was written is a board that the tools can read
    except (GhError, LoadError, OSError) as why:
        print(f"export_board: {why}", file=sys.stderr)
        return 2
    for line in account(answers, board, team, options.out):
        print(line)
    return 0


# ------------------------------------------------------------------ what GitHub knows


def ask_github() -> dict:
    """Everything the export needs, as `gh` returned it. The keys are those of a file made with --raw."""
    try:
        issues = json.loads(gh("issue", "list", "--state", "all", "--limit", str(LIMIT), "--json", ISSUE_FIELDS))
    except GhError as why:
        if "read:project" not in str(why):
            raise
        print("The Status of the project's board cannot be read without one more permission, which this command gives:\n"
              "  gh auth refresh -s project\nUntil then a status is worked out from what happened to each issue.\n")
        fields = ISSUE_FIELDS.replace("projectItems,", "")
        issues = json.loads(gh("issue", "list", "--state", "all", "--limit", str(LIMIT), "--json", fields))
    print("Reading the history of the issues, one after the other:", len(issues))
    return {
        "exported_at": datetime.now().astimezone().replace(microsecond=0).isoformat(),
        "issues": issues,
        "pull_requests": json.loads(gh("pr", "list", "--state", "all", "--limit", str(LIMIT), "--json", PULL_REQUEST_FIELDS)),
        "branches": pages("repos/{owner}/{repo}/branches"),
        "timelines": {str(issue["number"]): pages(f"repos/{{owner}}/{{repo}}/issues/{issue['number']}/timeline")
                      for issue in issues},
    }


def gh(*arguments: str) -> str:
    """The answer of one `gh` command."""
    try:
        answer = subprocess.run(["gh", *arguments], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    except FileNotFoundError:
        raise GhError("the program `gh` was not found. Install GitHub's command line, then sign in.") from None
    if "Unknown JSON field" in answer.stderr:
        raise GhError("this `gh` is too old to say which issue blocks which. Update it to version 2.94.0 or later.")
    if answer.returncode:
        raise GhError(f"`gh {' '.join(arguments[:2])}` stopped: {' '.join(answer.stderr.split())}")
    return answer.stdout


def pages(path: str) -> list:
    """Every item of a list in GitHub's API. `gh` returns one list for each page."""
    return [item for page in json.loads(gh("api", "--paginate", "--slurp", path)) for item in page]


def saved(path: Path) -> dict:
    """The answers in a file: one made with --raw, or the bare list of `gh issue list --json`."""
    answers = read_json(path)
    if isinstance(answers, list):
        answers = {"issues": answers}
    if not isinstance(answers, dict) or not isinstance(answers.get("issues"), list):
        raise LoadError(f'{path}: this should be a list of issues, or an object with the key "issues".')
    for issue in answers["issues"]:
        for key in ("number", "title", "body", "state", "labels", "createdAt"):
            if key not in issue:
                raise LoadError(f'{path}: an issue lacks "{key}". Save it with: gh issue list --state all --json {ISSUE_FIELDS}')
    return answers


# ------------------------------------------------------------------ from the answers to a board


def build(answers: dict, team: Team, deliverables: tuple[Deliverable, ...]) -> Board:
    requests, branches = answers.get("pull_requests") or [], [branch["name"] for branch in answers.get("branches") or []]
    issues = [with_its_work(issue, requests, branches) for issue in answers["issues"]]
    board = board_from_github(issues, team, deliverables, answers.get("timelines"))
    address = re.search(r"/([^/]+)/issues/\d+$", issues[0].get("url") or "") if issues else None
    exported = answers.get("exported_at")
    return replace(board, project=f"{address.group(1)}, from GitHub" if address else board.project,
                   exported_at=convert_time(exported, '"exported_at"') if exported else board.exported_at)


def with_its_work(issue: dict, requests: list[dict], branches: list[str]) -> dict:
    """The issue with the two keys that board_from_github can use: its pull requests and its branches.

    A branch is the issue's when its name holds the ticket's id, or begins with the issue's number and a dash,
    as `gh issue develop` names it.
    """
    named = {one["number"] for one in issue.get("closedByPullRequestsReferences") or []}
    own = [request for request in requests if request["number"] in named or issue["number"] in closes(request)]
    pattern = rf"(?<![a-z0-9]){re.escape(ticket_id(issue).lower())}(?!\d)|^{issue['number']}-"
    mine = [branch for branch in branches if re.search(pattern, branch.lower())]
    return {**issue, "branches": mine} | ({"pullRequests": own} if own or requests else {})


def deliverables_of(path: Path) -> tuple[Deliverable, ...]:
    release = read_json(path)
    try:
        return tuple(Deliverable(one["id"], one["title"]) for one in release["deliverables"])
    except (KeyError, TypeError):
        raise LoadError(f'{path}: this file needs "deliverables", a list of objects with "id" and "title".') from None


def account(answers: dict, board: Board, team: Team, path: Path) -> list[str]:
    """What the script says at the end: what it wrote, what it left out, and what it could not read."""
    issues = answers["issues"]
    out = sorted(issue["number"] for issue in issues if not is_ticket(issue))
    shown = path.resolve().relative_to(ROOT).as_posix() if path.resolve().is_relative_to(ROOT) else path
    lines = [f"{len(board.tickets)} tickets and {len(board.events)} events are in {shown}."]
    if out:
        lines.append(f"Left out, because nobody will build them: {len(out)} ({', '.join(f'#{one}' for one in out)}). They were closed "
                     "as not planned or as a duplicate, or carry the label wontfix.")
    if len(issues) >= LIMIT:
        lines.append(f"GitHub gave {LIMIT} issues, which is as many as the script asks for. There may be more.")
    kept = sorted(filter(is_ticket, issues), key=lambda issue: issue["number"])
    nameless = [f"#{issue['number']}" for issue in kept if not split_title(issue["title"])[0]]
    if nameless:
        lines.append(f"No id and colon at the start of the title, so that the number is the ticket's id: {', '.join(nameless)}.")
    tickets = {ticket.id: ticket for ticket in board.tickets}
    for issue in kept:
        for field in not_understood(read_text(issue["body"]), tickets[ticket_id(issue)]):
            lines.append(f'{ticket_id(issue)}: the line "{field}" was not understood, so the export leaves it empty.')
    return lines


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.exit(main())
