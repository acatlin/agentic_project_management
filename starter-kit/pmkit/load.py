"""Reads the kit's files, and writes a board back.

The loader is strict. A file that breaks the layout is refused with a LoadError, whose message is one line that
names the ticket, the event or the check, and says what to change. A tool that guessed would give a figure that
nobody could trust.
"""

import json
from datetime import datetime
from pathlib import Path

from pmkit.audit import BUILTINS, FIELDS, OPERATORS
from pmkit.model import (EVENT_KINDS, REVIEW_RESULTS, RISKS, SIZES, SOURCES, STATUSES, WORKER_KINDS, Board,
                         Deliverable, Event, Team, Ticket, Worker)

MEASURES = ("time_in_status", "cycle_time", "lead_time", "review_wait", "rework", "cost_usd", "cost_person_minutes",
            "throughput", "summary")


class LoadError(ValueError):
    """A file that cannot be used. The message is one line: where, what is wrong, what to change."""


# ------------------------------------------------------------------ the layout of each part of a file
# A key maps to the kind of its value: a tuple lists the only values allowed.

WORKER = {"id": "text", "kind": ("person", "agent"), "name": "text", "role": "text",
          "agent_kind": ("attended", "unattended", "review"), "hours_per_week": "number",
          "review_hours_per_week": "number", "may_approve": "list", "usd_per_run": "number"}
WORKER_MAY_LACK = {"agent_kind", "hours_per_week", "review_hours_per_week", "usd_per_run"}

TICKET = {"id": "text", "title": "text", "body": "text", "criteria": "list", "status": STATUSES, "labels": "list",
          "worker_kind": WORKER_KINDS, "worker": "worker", "reviewer": "worker", "accountable": "worker",
          "size": SIZES, "risk": RISKS, "parent": "text", "blocked_by": "list", "evidence": "list",
          "source": SOURCES, "created_at": "time", "closed_at": "time"}
TICKET_MAY_LACK = {"worker_kind", "worker", "reviewer", "accountable", "size", "risk", "parent", "closed_at"}

EVENT = {"ticket": "text", "at": "time", "kind": EVENT_KINDS, "by": "worker", "from": STATUSES, "to": STATUSES,
         "minutes": "number", "usd": "number", "result": REVIEW_RESULTS, "text": "text"}
EVENT_NEEDS = {"status": ("from", "to"), "work": ("minutes",), "review": ("result",), "comment": ("text",),
               "evidence": ("text",)}

DELIVERABLE = {"id": "text", "title": "text"}
BOARD = {"project": "text", "exported_at": "time", "statuses": "list", "deliverables": "items", "workers": "items",
         "tickets": "items", "events": "items"}
TEAM = {"workers": "items", "review_minutes": "object", "risk_factor": "object", "review_queue_limit": "number",
        "agent_cost_cap_usd": "number"}


def load_board(path) -> Board:
    """The board in one file: an export, or the board of an earlier release."""
    data = read(read_json(path), str(path), BOARD)
    for status in data["statuses"]:
        convert(status, STATUSES, f'{path}: a status in "statuses"')
    workers = load_workers(data["workers"])
    ids = {worker.id for worker in workers}
    deliverables = [Deliverable(**read(one, f"deliverable {number}", DELIVERABLE))
                    for number, one in enumerate(data["deliverables"], 1)]
    tickets = [Ticket(**read(one, name_of(one, "ticket", number), TICKET, TICKET_MAY_LACK, ids))
               for number, one in enumerate(data["tickets"], 1)]
    unique([ticket.id for ticket in tickets], "ticket")
    known = {ticket.id for ticket in tickets}
    events = [load_event(one, number, ids, known) for number, one in enumerate(data["events"], 1)]
    return Board(data["project"], data["exported_at"], data["statuses"], tuple(deliverables), workers,
                 tuple(tickets), tuple(events))


def load_team(path) -> Team:
    """The roster, with the figures behind the limits: review minutes, risk factors, the queue, the cost cap."""
    data = read(read_json(path), str(path), TEAM)
    for key, needed in (("review_minutes", ("S", "M")), ("risk_factor", RISKS)):
        for name in needed:
            convert(data[key].get(name), "number", f'{path}: "{name}" in "{key}"')
    return Team(load_workers(data["workers"]), data["review_minutes"], data["risk_factor"],
                data["review_queue_limit"], data["agent_cost_cap_usd"])


def load_workers(items: list) -> tuple[Worker, ...]:
    workers = []
    for number, one in enumerate(items, 1):
        where = name_of(one, "worker", number)
        worker = Worker(**read(one, where, WORKER, WORKER_MAY_LACK))
        for tier in worker.may_approve:
            convert(tier, RISKS, f'{where}: a tier in "may_approve"')
        if worker.kind == "agent" and worker.agent_kind is None:
            raise LoadError(f'{where}: an agent needs "agent_kind": attended, unattended or review.')
        workers.append(worker)
    unique([worker.id for worker in workers], "worker")
    return tuple(workers)


def load_event(one: dict, number: int, workers: set[str], tickets: set[str]) -> Event:
    where = f"event {number}"
    if isinstance(one, dict):
        where += f" ({one.get('ticket', 'no ticket')}, {one.get('kind', 'no kind')}, {one.get('at', 'no time')})"
    fields = read(one, where, EVENT, set(EVENT) - {"ticket", "at", "kind"}, workers | {"customer"})
    if fields["ticket"] not in tickets:
        raise LoadError(f'{where}: no ticket on this board has the id "{fields["ticket"]}". Correct the id.')
    for key in EVENT_NEEDS[fields["kind"]]:
        if fields[key] is None:
            raise LoadError(f'{where}: a {fields["kind"]} event needs the key "{key}". Add it.')
    return Event(frm=fields.pop("from"), **fields)


# ------------------------------------------------------------------ the two kinds of check


def load_checks(*paths) -> list[dict]:
    """The board checks of one or more files, in order. A check that the audit cannot run is refused by its id."""
    checks = [check for path in paths for check in read_lines(path)]
    for check in checks:
        where = f"check {check.get('id', '(no id)')}"
        needs(check, ("id", "claim", "kind"), where)
        if check["kind"] == "builtin":
            needs(check, ("builtin",), where)
            if check["builtin"] not in BUILTINS:
                raise LoadError(f'{where}: there is no builtin "{check["builtin"]}". Use one of {", ".join(BUILTINS)}.')
        elif check["kind"] == "rule":
            needs(check, ("where", "must"), where)
            for part in ("where", "must"):
                if not isinstance(check[part], list):
                    raise LoadError(f'{where}: "{part}" should be a list of conditions, in square brackets.')
                for condition in check[part]:
                    check_condition(condition, f'{where}, "{part}"')
            if not check["must"]:
                raise LoadError(f'{where}: "must" is empty, so the check could never fail. Say what has to hold.')
        else:
            raise LoadError(f'{where}: "kind" is {shown(check["kind"])}. Use rule or builtin.')
    unique([check["id"] for check in checks], "check")
    return checks


def check_condition(condition: dict, where: str) -> None:
    """Refuse a condition that names an unknown field or operator, or compares things that do not fit."""
    if not isinstance(condition, dict) or "field" not in condition:
        raise LoadError(f'{where}: a condition needs a "field", as in {{"field": "size", "in": ["S", "M"]}}.')
    field = condition["field"]
    if field not in FIELDS:
        raise LoadError(f'{where}: there is no field "{field}". The fields are {", ".join(FIELDS)}.')
    names = [key for key in condition if key != "field"]
    unknown = [name for name in names if name not in OPERATORS]
    if unknown:
        raise LoadError(f'{where}: there is no operator "{unknown[0]}". The operators are {", ".join(OPERATORS)}.')
    if len(names) != 1:
        raise LoadError(f'{where}: the condition on "{field}" needs exactly one operator, and has {len(names)}.')
    name, wanted, kind = names[0], condition[names[0]], FIELDS[field]
    operator = OPERATORS[name]
    if kind not in operator.fits:
        fitting = [other for other, one in OPERATORS.items() if kind in one.fits]
        raise LoadError(f'{where}: "{name}" does not fit "{field}", which holds {article(kind)}. '
                        f'Use {" or ".join(fitting)}.')
    if operator.takes == "a list":
        if not isinstance(wanted, list) or not wanted:
            raise LoadError(f'{where}: "{name}" takes a list with something in it, and has {shown(wanted)}.')
    values = wanted if operator.takes == "a list" else [wanted]
    kind = "text" if kind == "list" else kind
    for value in values:
        if kind_of(value) != kind:
            raise LoadError(f'{where}: "{field}" is compared with {shown(value)}, which is not {article(kind)}.')


def load_questions(path) -> list[dict]:
    """The flow questions of a file, each with its expected answer."""
    questions = read_lines(path)
    for question in questions:
        where = f"question {question.get('id', '(no id)')}"
        needs(question, ("id", "question", "measure", "of", "expect"), where)
        convert(question["measure"], MEASURES, f'{where}: "measure"')
        if not isinstance(question["expect"], dict) or not question["expect"]:
            raise LoadError(f'{where}: "expect" should be an object such as {{"hours": 26.5, "tolerance": 0.1}}.')
    unique([question["id"] for question in questions], "question")
    return questions


# ------------------------------------------------------------------ reading, and refusing


def read_json(path):
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise LoadError(f"{path}: there is no such file.") from None
    except (OSError, UnicodeDecodeError) as why:
        raise LoadError(f"{path}: this file cannot be read ({why.__class__.__name__}).") from None
    try:
        return json.loads(text)
    except json.JSONDecodeError as why:
        raise LoadError(f"{path}: this is not valid JSON at line {why.lineno}, column {why.colno}: {why.msg}.") from None


def read_lines(path) -> list[dict]:
    """The objects of a .jsonl file, one a line. Empty lines are passed over."""
    try:
        lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        raise LoadError(f"{path}: there is no such file.") from None
    objects = []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            one = json.loads(line)
        except json.JSONDecodeError as why:
            raise LoadError(f"{path}, line {number}: this is not valid JSON at column {why.colno}: {why.msg}.") from None
        if not isinstance(one, dict):
            raise LoadError(f"{path}, line {number}: a line should hold one object in braces.")
        objects.append(one)
    return objects


def read(data, where: str, layout: dict, may_lack: set = frozenset(), workers: set = frozenset()) -> dict:
    """The fields of one object, checked and converted. A key that was left out, and may be, becomes None."""
    if not isinstance(data, dict):
        raise LoadError(f"{where}: this should be an object in braces, and is {shown(data)}.")
    for key in data:
        if key not in layout:
            raise LoadError(f'{where}: the key "{key}" is not in the layout. The keys are {", ".join(layout)}.')
    fields = {}
    for key, kind in layout.items():
        if key in data:
            fields[key] = convert(data[key], kind, f'{where}: "{key}"', workers)
        elif key in may_lack:
            fields[key] = None
        else:
            raise LoadError(f'{where}: the key "{key}" is missing. Add it.')
    return fields


def convert(value, kind, name: str, workers: set = frozenset()):
    """One value in the form that the model wants, or a LoadError that says what it should be."""
    if value is None:
        raise LoadError(f"{name} is null or missing. Give a value, or leave the key out where it does not apply.")
    if isinstance(kind, tuple):
        if value not in kind:
            raise LoadError(f"{name} is {shown(value)}. Use one of {', '.join(kind)}.")
        return value
    if kind == "worker":
        if value not in workers:
            raise LoadError(f'{name} is {shown(value)}, who is not among the "workers". Correct the id, or add them.')
        return value
    if kind == "time":
        return convert_time(value, name)
    if kind == "list":
        if not isinstance(value, list) or any(not isinstance(one, str) for one in value):
            raise LoadError(f"{name} should be a list of texts, and is {shown(value)}.")
        return tuple(value)
    wanted = {"text": str, "number": (int, float), "items": list, "object": dict}[kind]
    if not isinstance(value, wanted) or isinstance(value, bool):
        raise LoadError(f"{name} should be {article(kind)}, and is {shown(value)}.")
    return value


def convert_time(value, name: str) -> datetime:
    try:
        time = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise LoadError(f"{name} is {shown(value)}. Write a time such as 2026-11-02T09:00:00-05:00.") from None
    if time.tzinfo is None:
        raise LoadError(f"{name} is {shown(value)}, which has no offset. Add one, such as -05:00.")
    return time


def needs(one: dict, keys: tuple[str, ...], where: str) -> None:
    for key in keys:
        if one.get(key) is None:
            raise LoadError(f'{where}: the key "{key}" is missing. Add it.')


def unique(ids: list[str], what: str) -> None:
    for one in ids:
        if ids.count(one) > 1:
            raise LoadError(f'{what} {one}: this id stands on more than one {what}. Give each its own.')


def name_of(one, what: str, number: int) -> str:
    return f"{what} {one['id']}" if isinstance(one, dict) and one.get("id") else f"{what} {number}, which has no id"


def kind_of(value) -> str:
    if isinstance(value, bool):
        return "true or false"
    return "number" if isinstance(value, int | float) else "text" if isinstance(value, str) else "neither"


def article(kind: str) -> str:
    return {"text": "a text", "number": "a number", "list": "a list", "items": "a list",
            "object": "an object in braces"}.get(kind, kind)


def shown(value) -> str:
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 60 else text[:57] + "..."


# ------------------------------------------------------------------ writing a board


def board_text(board: Board) -> str:
    """The board as the text of a file: the layout that `load_board` reads, one ticket and one event to a line."""

    def line(record, renamed: dict = {}) -> str:
        pairs = {renamed.get(key, key): value for key, value in vars(record).items() if value is not None}
        return json.dumps({key: value.isoformat() if isinstance(value, datetime) else value
                           for key, value in pairs.items()}, ensure_ascii=False)

    def block(name: str, lines: list[str]) -> str:
        return f'  "{name}": [\n    ' + ",\n    ".join(lines) + "\n  ]" if lines else f'  "{name}": []'

    parts = [f'  "project": {json.dumps(board.project, ensure_ascii=False)}',
             f'  "exported_at": "{board.exported_at.isoformat()}"',
             f'  "statuses": {json.dumps(board.statuses)}',
             block("deliverables", [line(one) for one in board.deliverables]),
             block("workers", [line(one) for one in board.workers]),
             block("tickets", [line(one) for one in board.tickets]),
             block("events", [line(one, {"frm": "from"}) for one in board.events])]
    return "{\n" + ",\n".join(parts) + "\n}\n"
