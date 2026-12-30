"""The commands. Each reads files, prints plain text and changes nothing; --save keeps what was printed.

    python -m pmkit audit BOARD       does the board keep the team's policies?
    python -m pmkit flow BOARD        time, waiting, rework and cost, ticket by ticket
    python -m pmkit answers BOARD     the flow questions, with the tool's answer beside the expected one
    python -m pmkit intake ...        draft tickets from an evaluation's findings; it publishes nothing
    python -m pmkit report BOARD      the status report, in Markdown

Exit code 0 means that all is well, 1 that a check or a question failed, and 2 that the command could not run: one
line says why.
"""

import argparse
import sys
import textwrap
from pathlib import Path

import pmkit
from pmkit import flow
from pmkit.audit import audit
from pmkit.intake import Finding, draft_tickets, read_findings
from pmkit.load import LoadError, load_board, load_checks, load_questions, load_team
from pmkit.model import STATUS_NAMES, STATUSES, Board
from pmkit.report import KIND_NAMES, status_report
from pmkit.trackers.github import issue_text


class Parser(argparse.ArgumentParser):
    """An argument parser that says what is wrong in one line."""

    def error(self, message: str):
        print(f"pmkit: {message}. For help: python -m pmkit --help", file=sys.stderr)
        raise SystemExit(2)


def main(arguments: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # a Windows console may use an older set of letters
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    options = parser().parse_args(arguments)
    try:
        text, code = options.run(options)
        if options.save:
            keep(options.save, text)
    except NotImplementedError as why:
        print(f"pmkit: this needs a part of the tools that is not built yet ({why}).", file=sys.stderr)
        return 2
    except (LoadError, OSError) as why:
        print(f"pmkit: {why}", file=sys.stderr)
        return 2
    print(text, end="")
    return code


def parser() -> Parser:
    top = Parser(prog="python -m pmkit", description="Tools for running a project that people and agents build.")
    commands = top.add_subparsers(dest="command", required=True, metavar="COMMAND", parser_class=Parser)

    def command(name: str, run, what: str, board: bool = True) -> argparse.ArgumentParser:
        one = commands.add_parser(name, help=what, description=what)
        if board:
            one.add_argument("board", metavar="BOARD", help="a board file, such as world/board/release-1.json")
        one.add_argument("--save", metavar="PATH", type=Path, help="also write what is printed to this file")
        one.set_defaults(run=run)
        return one

    one = command("audit", run_audit, "Run board checks on a board. Exit code 1 when one fails.")
    one.add_argument("--checks", metavar="FILE", type=Path, nargs="+",
                     help="files of board checks (without this: world/board-checks.jsonl and board/my-checks.jsonl)")
    one.add_argument("--team", metavar="FILE", type=Path, default=pmkit.TEAM, help="the team file (world/team.json)")

    one = command("flow", run_flow, "Print the measures of every ticket, or the history of one.")
    one.add_argument("--ticket", metavar="ID", help="one ticket, with its events in the order of time")

    one = command("answers", run_answers, "Answer the flow questions from a board. Exit code 1 when one fails.")
    one.add_argument("--questions", metavar="FILE", type=Path, default=pmkit.QUESTIONS,
                     help="the questions (world/flow-questions.jsonl)")

    one = command("intake", run_intake, "Draft tickets from the failing marks of an evaluation.", board=False)
    one.add_argument("--findings", metavar="DIR", type=Path, required=True,
                     help="the folder with spans.json and marks.json, such as world/findings")
    one.add_argument("--board", metavar="BOARD", required=True, help="the board that may already have their tickets")
    one.add_argument("--phoenix", metavar="ADDRESS", help="where Phoenix runs, for the links (http://localhost:6006)")
    one.add_argument("--policies", metavar="FILE", type=Path, default=pmkit.POLICIES,
                     help="the policies: rule 4 names what is reserved for people (world/policies.md)")

    one = command("report", run_report, "Write the status report, in Markdown.")
    one.add_argument("--findings", metavar="DIR", type=Path, help="the folder with spans.json and marks.json")
    one.add_argument("--phoenix", metavar="ADDRESS", help="where Phoenix runs, for the links (http://localhost:6006)")
    one.add_argument("--policies", metavar="FILE", type=Path, default=pmkit.POLICIES,
                     help="the policies: rule 4 names what is reserved for people (world/policies.md)")
    one.add_argument("--team", metavar="FILE", type=Path, default=pmkit.TEAM, help="the team file (world/team.json)")
    return top


def keep(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


# ------------------------------------------------------------------ the five commands
# Each returns the text to print and the exit code.


def run_audit(options) -> tuple[str, int]:
    board, team = load_board(options.board), load_team(options.team)
    files = options.checks or [pmkit.CHECKS] + ([pmkit.MY_CHECKS] if pmkit.MY_CHECKS.exists() else [])
    results = audit(board, team, load_checks(*files))
    lines = [f"Audit of {board.project}: {len(board.tickets)} tickets, exported {board.exported_at.isoformat()}", ""]
    width = max((len(result.check_id) for result in results), default=0)
    for result in results:
        failing = "" if result.passed else (", ".join(result.tickets) or "no ticket") + ": "
        lines.append(f"{result.check_id:<{width}}  {'PASS' if result.passed else 'FAIL'}  {failing}{result.message}")
    return tally(lines, "checks", [result.check_id for result in results if not result.passed], len(results))


def run_flow(options) -> tuple[str, int]:
    board = load_board(options.board)
    if options.ticket:
        return one_ticket(board, options.ticket), 0
    hours, minutes = "{:.2f}".format, "{:g}".format
    cycles, leads, waits = flow.cycle_time(board), flow.lead_time(board), flow.review_wait(board)
    returns, costs = flow.rework(board), flow.cost(board)
    rows = [("Ticket", "Built by", "Status", "Cycle", "Lead", "Review wait", "Rework", "Dollars", "Minutes")]
    for ticket in board.tickets:
        cycle, lead = cycles[ticket.id], leads[ticket.id]
        rows.append((ticket.id, KIND_NAMES.get(ticket.worker_kind, "not known"), STATUS_NAMES[ticket.status],
                     "none" if cycle is None else hours(cycle), "none" if lead is None else hours(lead),
                     hours(waits[ticket.id]), str(returns[ticket.id]), f"{costs[ticket.id].usd:.2f}",
                     minutes(costs[ticket.id].person_minutes)))
    lines = [f"The measures of {board.project}", "Times are wall-clock hours. The minutes are people's.", "", *columns(rows, 3)]
    rows = [("Built by", "Done", "Median cycle", "Median review wait", "Rework", "Dollars", "Minutes")]
    for kind, one in flow.summary(board).items():
        rows.append((KIND_NAMES[kind], str(one.tickets),
                     *("none" if value is None else hours(value) for value in (one.median_cycle_hours, one.median_review_wait_hours)),
                     str(one.rework), f"{one.usd:.2f}", minutes(one.person_minutes)))
    lines += ["", "By kind of worker, over the tickets that are done", "", *columns(rows, 1), "", "Tickets done in a week", ""]
    lines += columns([("Week", "Done"), *((week, str(count)) for week, count in flow.throughput(board).items())], 1)
    return "\n".join(lines) + "\n", 0


def one_ticket(board: Board, id: str) -> str:
    """The measures of one ticket above its events in the order of time, so that a figure can be checked by hand."""
    ticket = next((ticket for ticket in board.tickets if ticket.id == id), None)
    if ticket is None:
        raise LoadError(f"{id} is not on this board. Its tickets run from {board.tickets[0].id} to {board.tickets[-1].id}."
                        if board.tickets else "This board has no tickets.")
    spent = flow.cost(board)[id]
    figures = [("cycle time", said(flow.cycle_time(board)[id], "hours")),
               ("lead time", said(flow.lead_time(board)[id], "hours")),
               ("review wait", said(flow.review_wait(board)[id], "hours")), ("rework", str(flow.rework(board)[id])),
               ("cost", f"{spent.usd:.2f} dollars, and {said(spent.person_minutes, 'minutes')} of people's time")]
    figures += [(f"status {STATUS_NAMES[status]}", said(hours, "hours"))
                for status, hours in flow.time_in_status(board)[id].items()]
    lines = [f"{id}: {ticket.title}", "", *columns(figures, 2), "", f"{ticket.created_at.isoformat()}  created"]
    for event in sorted((event for event in board.events if event.ticket == id), key=lambda event: event.at):
        detail = f"{event.frm} to {event.to}" if event.kind == "status" else event.result or event.text or ""
        minutes = "" if event.minutes is None else said(event.minutes, "minutes")
        price = "" if event.usd is None else f"{event.usd:.2f} dollars"
        text = ", ".join(one for one in (detail, minutes, price) if one)
        start = f"{event.at.isoformat()}  {event.kind:<8}  {event.by or 'not recorded'}: "
        lines += textwrap.wrap(start + " ".join(text.split()), 100, subsequent_indent=" " * 37) or [start]
    return "\n".join([*lines, f"{board.exported_at.isoformat()}  exported"]) + "\n"


def run_answers(options) -> tuple[str, int]:
    board, questions = load_board(options.board), load_questions(options.questions)
    lines, failed = [f"Answers from the history of {board.project}", ""], []
    for question in questions:
        answer, expected, right = answer_to(question, board)
        failed += [] if right else [question["id"]]
        lines += [f"{question['id']}  {'PASS' if right else 'FAIL'}  {question['measure']} of {question['of']}",
                  *textwrap.wrap(question["question"], 94, initial_indent="     ", subsequent_indent="     "),
                  f"     the tool: {answer}    expected: {expected}", ""]
    return tally(lines[:-1], "questions", failed, len(questions))


def run_intake(options) -> tuple[str, int]:
    board, findings = load_board(options.board), findings_in(options)
    drafts = draft_tickets(findings, board, options.policies)
    folder = (options.save or Path("runs/intake.txt")).with_suffix("")
    lines = [f"Failing marks read: {len(findings)}. Drafts, one for each cause that has no ticket yet: {len(drafts)}."]
    commands = []
    for draft in drafts:
        lines += ["", f"{draft.id}  {draft.labels[0]}  {draft.title}", "", *indented(draft.body)]
        file = folder / f"{draft.id}.md"
        commands.append(f'gh issue create --title "{draft.id}: {for_a_shell(draft.title)}" --label {draft.labels[0]} '
                        f"--body-file {file.as_posix()}")
        if options.save:
            keep(file, issue_text(draft, board.workers))
    if drafts:
        lines += ["", "Nothing has been published. These commands would publish the drafts, once a person has read them.",
                  f"They read the drafts' text from {folder.as_posix()}/, which "
                  + ("has been written." if options.save else "--save runs/intake.txt writes."), "", *commands]
    return "\n".join(lines) + "\n", 0


def run_report(options) -> tuple[str, int]:
    board, team = load_board(options.board), load_team(options.team)
    return status_report(board, findings_in(options) if options.findings else None, team, options.policies), 0


def findings_in(options) -> list[Finding]:
    address = {"base_url": options.phoenix} if options.phoenix else {}
    return read_findings(options.findings / "spans.json", options.findings / "marks.json", **address)


# ------------------------------------------------------------------ one question


def answer_to(question: dict, board: Board) -> tuple[str, str, bool]:
    """The tool's answer in words, the expected one in words, and whether they agree."""
    measure, of, expect = question["measure"], question["of"], dict(question["expect"])
    tolerance = expect.pop("tolerance", 0)
    if measure == "summary":
        measures = flow.summary(board)
        if of not in measures:
            raise LoadError(f'question {question["id"]}: "of" is "{of}". Use one of {", ".join(measures)}.')
        given = vars(measures[of])
    elif measure == "throughput":
        given = {"count": flow.throughput(board).get(of, 0)}
    else:
        if of not in {ticket.id for ticket in board.tickets}:
            raise LoadError(f'question {question["id"]}: no ticket on this board has the id "{of}".')
        if measure == "time_in_status":
            status = expect.pop("status", None)
            if status not in STATUSES:
                raise LoadError(f'question {question["id"]}: "expect" needs a "status": one of {", ".join(STATUSES)}.')
            given = {"hours": flow.time_in_status(board)[of][status]}
        elif measure == "rework":
            given = {"count": flow.rework(board)[of]}
        elif measure in ("cost_usd", "cost_person_minutes"):
            given = {"usd": flow.cost(board)[of].usd} if measure == "cost_usd" else {"minutes": flow.cost(board)[of].person_minutes}
        else:
            given = {"hours": getattr(flow, measure)(board)[of]}
    unknown = [key for key in expect if key not in given]
    if unknown:
        raise LoadError(f'question {question["id"]}: "expect" has "{unknown[0]}". For {measure} use {", ".join(given)}.')
    right = all(given[key] is None and wanted is None if None in (given[key], wanted)
                else abs(given[key] - wanted) <= tolerance + 1e-9 for key, wanted in expect.items())
    return ", ".join(said(given[key], key) for key in expect), ", ".join(said(wanted, key) for key, wanted in expect.items()), right


# ------------------------------------------------------------------ how things look


def said(value: float | None, unit: str) -> str:
    """A figure with its unit. Hours and dollars get two decimal places here, and nowhere earlier."""
    if value is None:
        return f"no {unit}"
    if unit == "count":
        return str(value)
    if unit == "usd":
        return f"{value:.2f} dollars"
    return f"{value:.2f} {unit}" if "hours" in unit else f"{value:g} {unit.removesuffix('s') if value == 1 else unit}"


def tally(lines: list[str], what: str, failed: list[str], count: int) -> tuple[str, int]:
    last = f"{count} {what}: {count - len(failed)} pass, {len(failed)} fail" + (f" ({', '.join(failed)})" if failed else "")
    return "\n".join([*lines, "", last]) + "\n", 1 if failed else 0


def columns(rows: list[tuple[str, ...]], left: int) -> list[str]:
    """Rows as columns: the first `left` of them start at the left, and the rest, which are figures, end at the right."""
    widths = [max(len(row[place]) for row in rows) for place in range(len(rows[0]))]
    return ["  ".join(cell.ljust(width) if place < left else cell.rjust(width)
                      for place, (cell, width) in enumerate(zip(row, widths))).rstrip() for row in rows]


def indented(body: str) -> list[str]:
    """A ticket's text, four places in and no wider than a terminal. A quotation keeps its mark on every line."""
    lines = []
    for line in body.split("\n"):
        start = "    > " if line.startswith("> ") else "    "
        lines += textwrap.wrap(line.removeprefix("> "), 100, initial_indent=start, subsequent_indent=start,
                               break_long_words=False, break_on_hyphens=False) or [""]
    return lines


def for_a_shell(title: str) -> str:
    """A title without the characters that a shell acts on inside double quotes: it may quote a stranger's words."""
    return " ".join("".join(" " if letter in '"`$\\!%' or not letter.isprintable() else letter for letter in title).split())


if __name__ == "__main__":
    sys.exit(main())
