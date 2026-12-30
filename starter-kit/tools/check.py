"""Check your work before you hand in an assignment.

    uv run python tools/check.py a1              assignment 1, and the same for a2 to a6
    uv run python tools/check.py a1 --offline    only what your files show: nothing is asked of GitHub
    uv run python tools/check.py tests           the tests of every ticket that is started. GitHub runs this
                                                 on each pull request

Run it from the top folder of your repository. It reads your files, your git history and, through `gh`, the record
that GitHub keeps of your issues and pull requests. It prints one line for each check:

    [PASS]  done
    [NOTE]  worth knowing, but it does not stop you handing in
    [FAIL]  to be mended before you hand in. The line says how
    [SKIP]  not looked at, because you said --offline

It ends with 0 when nothing has to be mended, with 1 when something has, and with 2 when it did not understand you.
It costs nothing, calls no model, never opens a .env file, and changes nothing but git's own copy of what GitHub has.
The due dates are those of tools/week.json as GitHub has it, and every time is printed in their time zone.

It cannot judge quality. Each assignment's RUBRIC.md says what a person looks at.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from datetime import datetime, tzinfo
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # so that `python tools/check.py` finds pmkit

try:
    import pmkit
    from pmkit.audit import audit, fields_of, holds, roster
    from pmkit.load import LoadError, load_board, load_checks, load_team, read_lines
    from pmkit.trackers import Text, find_worker, read_text, read_worker, split_title, value_of
    from pmkit.trackers.github import GIVEN_UP, board_from_github, labels_of
except Exception as broken:  # an agent may have broken a finished module: say so in one line
    print(f"[FAIL]  pmkit does not load ({type(broken).__name__}: {broken}). Put the kit's finished files back")
    sys.exit(1)

PLAN, FINDINGS = "docs/staffing-plan.md", "docs/findings.md"
LIFE, STATUS = "docs/life-of-a-ticket.md", "docs/status-report.md"
MY_CHECKS, EXPORT = "board/my-checks.jsonl", "board/export.json"
FIRST_AUDIT, REPORT, REVIEW = "runs/audit-release-1.txt", "runs/report.md", "assignments/a5-direct-the-tools/PR-REVIEW.md"
FOLDERS = {1: "a1-specify-the-plan", 2: "a2-direct-the-board", 3: "a3-check-the-board", 4: "a4-specify-the-run",
           5: "a5-direct-the-tools", 6: "a6-check-the-run"}
HEADINGS = {
    PLAN: ("What the release delivers", "The routing rule", "Ready and done", "Limits, and the review arithmetic", "Order",
           "What the board I inherit tells me", "Risks, and questions for the team"),
    LIFE: ("The steps and their gates", "Who moves a status", "Review, by risk tier", "From a finding to a ticket",
           "The measures, defined", "What the weekly report must show"),
    STATUS: ("In one paragraph", "Done, with evidence", "Waiting, and on whom", "The numbers, and what they hide",
             "Risks, and what I am doing about each", "The ask"),
}
# The three tickets of week 2: what each builds, its tests, and how many of the kit's functions it leaves to build.
TICKETS = {1: ("time", "tests/test_ticket1_time.py", 3), 2: ("the queue", "tests/test_ticket2_queue.py", 5),
           3: ("the intake", "tests/test_ticket3_intake.py", 2)}
# What stays as it arrived. An agent may add tests, and may not change these.
FIXED = ("world", "scripts", "tests", "tools/check.py")
LABELS = ("needs-triage", "needs-info", "ready-for-agent", "ready-for-human", "wontfix")
EXAMPLE = "m00"  # the worked example in board/my-checks.jsonl, which does not count as yours
WEEK_1 = {"title": "Week 1", "kinds": ("board fault", "plan fault", "record fault", "wrong check"), "example": "x01",
          "named": "The check it failed", "before": "runs/audit-before.txt", "after": "runs/audit-after.txt",
          "what": "check", "last": "What the audit cannot see"}
WEEK_2 = {"title": "Week 2", "kinds": ("tool fault", "record fault", "definition gap", "wrong check"), "example": "y01",
          "named": "The question it failed", "before": "runs/answers-before.txt", "after": "runs/answers-after.txt",
          "what": "question", "last": "What the report cannot show"}
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FEW_WORDS = 5  # a part of a page with fewer words of your own counts as empty

results: list[tuple[str, str]] = []


def report(status: str, message: str) -> None:
    results.append((status, message))
    print(f"[{status}]  {message}", flush=True)


def verdict(good: bool, yes: str, no: str) -> bool:
    report("PASS" if good else "FAIL", yes if good else no)
    return good


def listed(names) -> str:
    names = [str(name) for name in names]
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)


def read(name: str) -> str:
    """A file of the repository as text, or nothing when it is not there."""
    path = ROOT / name
    return path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else ""


def run(*command: str) -> tuple[int, str]:
    """The exit code of a program and what it printed, or what went wrong."""
    try:
        done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return 127, f"{command[0]} is not installed"
    return done.returncode, (done.stdout if done.returncode == 0 or not done.stderr.strip() else done.stderr).strip()


# ------------------------------------------------------------------ a page of yours, part by part

Lines = list[tuple[int, str]]  # each line with its number in the file


def without_notes(text: str) -> str:
    """The text without the kit's <!-- notes -->. Every line keeps its number."""
    return re.sub(r"<!--.*?-->", lambda note: "\n" * note.group().count("\n"), text, flags=re.DOTALL)


def lines_of(name: str) -> Lines:
    return list(enumerate(without_notes(read(name)).splitlines(), 1))


def parts_of(lines: Lines, mark: str) -> dict[str, Lines]:
    """What stands under each heading that begins with this mark, such as "## "."""
    parts: dict[str, Lines] = {}
    inside = None
    for number, line in lines:
        if line.startswith(mark):
            inside = line.removeprefix(mark).strip(" #*")
            parts[inside] = []
        elif inside is not None:
            parts[inside].append((number, line))
    return parts


def part(parts: dict[str, Lines], heading: str) -> Lines | None:
    return next((lines for title, lines in parts.items() if heading.lower() in title.lower()), None)


def cells_of(line: str) -> list[str] | None:
    """The cells of a table's row, or None for any other line and for the line of hyphens under the names."""
    line = line.strip()
    if not line.startswith("|") or re.fullmatch(r"\|[\s|:-]+", line):
        return None
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", line.removeprefix("|").removesuffix("|"))]


def rows_of(lines: Lines) -> list[tuple[int, list[str]]]:
    """The rows of the tables, each with its line number, without the first row of a table, which names its columns."""
    rows, inside = [], False
    for number, line in lines:
        table = line.strip().startswith("|")
        cells = cells_of(line)
        if table and inside and cells:
            rows.append((number, cells))
        inside = table
    return rows


def own_words(lines: Lines) -> int:
    """How many words are yours: no heading, no names of columns, and no label of the kit before a colon."""
    count = sum(len(re.findall(r"[^\W\d_][\w'-]+", " ".join(cells))) for _, cells in rows_of(lines))
    for _, line in lines:
        if not line.strip().startswith(("|", "#")):
            count += len(re.findall(r"[^\W\d_][\w'-]+", re.sub(r"^\s*(?:[-*]\s+|\d+\.\s+)?[^:|]{1,60}:(?=\s|$)", "", line)))
    return count


def gaps(lines: Lines) -> list[str]:
    """What is still to be written in these lines: the TODOs, and the cells of a table that hold nothing."""
    blank = [number for number, line in lines if "TODO" in line]
    empty = [number for number, cells in rows_of(lines) if "" in cells and number not in blank]
    found = [f"still says TODO on {places(blank)}"] if blank else []
    return found + ([f"has an empty cell on {places(empty)}"] if empty else [])


def places(numbers: list[int]) -> str:
    if len(numbers) > 6:
        return f"{len(numbers)} lines, the first of them line {numbers[0]}"
    return f"line{'s' if len(numbers) > 1 else ''} {listed(numbers)}"


def check_page(name: str) -> dict[str, Lines]:
    """Every heading of the kit's page is there, with words of your own under it and nothing left to fill in."""
    lines = lines_of(name)
    if not any(line.strip() for _, line in lines):
        report("FAIL", f"{name} is missing or empty: put the kit's page back and fill it in")
        return {}
    parts = parts_of(lines, "## ")
    problems = [f"{name} {gap}" for gap in gaps(lines)]
    gone = [heading for heading in HEADINGS[name] if part(parts, heading) is None]
    if gone:
        problems.append(f"{name} has lost its heading{'s' if len(gone) > 1 else ''} {listed(gone)}: put them back as they were")
    empty = [heading for heading in HEADINGS[name] if part(parts, heading) is not None
             and own_words(part(parts, heading)) < FEW_WORDS and not gaps(part(parts, heading))]
    if empty:
        problems.append(f"{name}: write something under {listed(empty)}")
    for problem in problems:
        report("FAIL", problem)
    if not problems:
        report("PASS", f"{name}: the {len(HEADINGS[name])} parts are filled in")
    return parts


def note_blanks(number: int) -> None:
    """SUBMIT.md is the text that you post. It may name the pull request that carries it, so a blank is only a note."""
    name = f"assignments/{FOLDERS[number]}/SUBMIT.md"
    blank = [line for line, text in lines_of(name) if "TODO" in text]
    if blank or not read(name):
        report("NOTE", f"{name} {f'still says TODO on {places(blank)}' if blank else 'is missing'}. It is the text that you post")


def text_of(lines: Lines | None, label: str) -> str:
    """What stands after a label such as "- The issue:" in the lines of a part."""
    for _, line in lines or []:
        found = re.match(rf"\s*(?:[-*]\s+)?\**{re.escape(label)}\**\s*:\**\s*(.*)", line, re.IGNORECASE)
        if found:
            return found.group(1).strip()
    return ""


def number_in(text: str, kind: str) -> int | None:
    """12 from "#12", or from the address of an issue or a pull request."""
    found = re.search(rf"/{kind}/(\d+)|#(\d+)", text)
    return int(found.group(1) or found.group(2)) if found else None


# ------------------------------------------------------------------ GitHub, through the gh command line


class Unreachable(Exception):
    """GitHub did not answer, or `gh` could not ask, so that nothing can be said about your work."""


NETWORK_ERROR = re.compile(r"TLS handshake timeout|i/o timeout|dial tcp|connection (reset|refused)|no such host"
                           r"|error connecting to|context deadline exceeded|unexpected EOF|timed out|HTTP 50[0-9]", re.IGNORECASE)
ISSUE_FIELDS = "number,title,body,state,stateReason,labels,createdAt,url"
PULL_FIELDS = ("number,title,body,author,baseRefName,createdAt,mergedAt,mergeCommit,url,files,closingIssuesReferences,"
               "statusCheckRollup,comments,reviews")


def ask(*arguments: str):
    """The answer of a `gh` command that prints JSON, or None when GitHub says that there is no such thing."""
    for attempt in range(3):
        code, out = run("gh", *arguments)
        if code == 0 or not NETWORK_ERROR.search(out):
            break
        time.sleep(2 * (attempt + 1))
    first = out.splitlines()[0] if out else "no answer"
    if "Unknown JSON field" in out:
        raise Unreachable("this gh is too old for the check: update it to version 2.94.0 or later")
    if code and NETWORK_ERROR.search(out):
        raise Unreachable(f"GitHub could not be reached ({first}). Try again, or use --offline for what your files show")
    if code:
        return None
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return None


class Hub:
    """What GitHub knows of this repository: where it is, its issues, and the pull requests that were merged."""

    def __init__(self, repository: dict, issues: list[dict], pulls: list[dict]):
        self.url = repository["url"]
        self.owner = repository["nameWithOwner"].split("/")[0]
        self.branch = (repository.get("defaultBranchRef") or {}).get("name") or "main"
        self.issues = {issue["number"]: issue for issue in issues}
        self.pulls = sorted((pull for pull in pulls if pull.get("mergedAt") and pull.get("baseRefName") == self.branch),
                            key=lambda pull: time_of(pull["mergedAt"]))
        self.due, self.zone = {}, None

    def closing(self, issue: int) -> list[dict]:
        """The merged pull requests that closed this issue, oldest first."""
        return [pull for pull in self.pulls if issue in closed_by(pull)]

    def bringing(self, name: str) -> list[dict]:
        """The merged pull requests that brought this file or changed it, oldest first."""
        return [pull for pull in self.pulls
                if any(one["path"] == name and one.get("changeType") != "DELETED" for one in pull.get("files") or [])]

    def then(self, pull: dict, name: str) -> str | None:
        """The file as it stood when this pull request was merged, or None when git cannot say."""
        commit = (pull.get("mergeCommit") or {}).get("oid")
        code, out = run("git", "show", f"{commit}:{name}") if commit else (1, "")
        return out if code == 0 else None

    def note_direct(self, name: str) -> None:
        """A line when the file was changed on the default branch after the last pull request that brought it."""
        pulls = self.bringing(name)
        if not pulls:
            return
        commit = (pulls[-1].get("mergeCommit") or {}).get("oid")
        then, now = (run("git", "rev-parse", "--verify", "--quiet", f"{one}:{name}") for one in (commit, f"origin/{self.branch}"))
        if commit and then[0] == now[0] == 0 and then[1] != now[1]:
            report("NOTE", f"{name} was changed on {self.branch} after pull request #{pulls[-1]['number']}, with no pull request of its own")


def closed_by(pull: dict) -> set[int]:
    return {one["number"] for one in pull.get("closingIssuesReferences") or []}


def connect(offline: bool, *skipped: str) -> Hub | None:
    """The repository on GitHub. None, with the reason printed, when it cannot be asked."""
    if offline:
        for what in skipped:
            report("SKIP", f"{what}: not run offline")
        return None
    code, remotes = run("git", "remote")
    if code or not remotes:
        report("FAIL", "this folder is not a repository on GitHub yet: README.md, \"Set up once\". "
                       "--offline checks your files without it")
        return None
    try:
        if run("gh", "auth", "status")[0] and ask("api", "rate_limit") is None:
            raise Unreachable("gh is not signed in, or not installed: gh auth login")
        repository = ask("repo", "view", "--json", "nameWithOwner,visibility,url,defaultBranchRef")
        if not isinstance(repository, dict):
            raise Unreachable("gh cannot see this repository on GitHub: run the check in the folder that you pushed")
        issues = ask("issue", "list", "--state", "all", "--limit", "200", "--json", ISSUE_FIELDS)
        pulls = ask("pr", "list", "--state", "merged", "--limit", "60", "--json", PULL_FIELDS)
        hub = Hub(repository, issues or [], pulls or [])
        run("git", "fetch", "origin", "--quiet")
        report("PASS", f"your repository: {hub.url}")
        if repository.get("visibility") != "PUBLIC":
            report("NOTE", "the repository is not public, so whoever marks it cannot open your links")
        load_due(hub)
        return hub
    except Unreachable as why:
        report("FAIL", str(why))
        return None


def check_fixed_files(offline: bool) -> None:
    """The world, the scripts, the kit's tests and this script are as they were when the kit arrived."""
    code, out = run("git", "log", "--diff-filter=A", "--reverse", "--format=%h", "--", TICKETS[1][1])
    if code or not out:
        if offline:
            report("SKIP", "the kit's own files are as they arrived: no git history here to compare with")
        else:
            report("FAIL", "the kit was never committed here, so nothing can be compared with it: README.md, \"Set up once\"")
        return
    arrived = out.splitlines()[0]

    def changed(*paths: str) -> list[str]:
        return run("git", "diff", "--no-renames", "--name-only", "--diff-filter=MD", arrived, "--", *paths)[1].split()

    names = changed(*FIXED)
    verdict(not names, "the kit's world, scripts and tests are as they arrived",
            f"changed since the kit arrived, and fixed: {listed(names)}. Put them back: git checkout {arrived} -- {' '.join(names)}")
    tools = changed("pmkit", "pyproject.toml", ".github", ".claude/settings.json", ":!pmkit/flow.py", ":!pmkit/intake.py")
    if tools:
        report("NOTE", f"changed, and finished when the kit arrived: {listed(tools)}. That needs an issue of yours that asks for it")


def check_same(hub: Hub, names: tuple[str, ...]) -> None:
    """What is checked here is what GitHub shows to everybody else."""
    absent, other = [], []
    for name in names:
        code, there = run("git", "rev-parse", "--verify", "--quiet", f"origin/{hub.branch}:{name}")
        if code:
            absent.append(name)
        elif run("git", "hash-object", "--", name)[1] != there:
            other.append(name)
    if absent:
        report("FAIL", f"not on GitHub's {hub.branch} yet: {listed(absent)}. Commit on a branch, push, open a pull request, merge it")
    if other:
        report("FAIL", f"not the same here as on GitHub's {hub.branch}: {listed(other)}. Merge your change, or run git pull")
    if not absent and not other:
        report("PASS", f"GitHub's {hub.branch} has the same text as this folder: {listed(names)}")


def check_arrived(hub: Hub, files: dict[str, Callable[[str], bool]], week: dict | None = None) -> list[datetime]:
    """Each file came by a merged pull request. `files` says, for each, when its text counts as finished.

    Returns the moments at which all of them were there and finished: the first, and each later change. With a week,
    only that week's part of docs/findings.md counts, because the other week's is written later on the same page.
    """
    first, moments = [], []
    for name, finished in files.items():
        pulls = hub.bringing(name)
        texts = {pull["number"]: hub.then(pull, name) for pull in pulls}
        ready = [pull for pull in pulls if (text := texts[pull["number"]]) is None or finished(text)]
        if not pulls:
            report("FAIL", f"{name}: no merged pull request brought it. Change it on a branch, open a pull request and merge that")
        elif not ready:
            report("FAIL", f"{name}: pull request #{pulls[-1]['number']} brought it before it was finished. Merge the finished file")
        else:
            report("PASS", f"{name} arrived with pull request #{ready[0]['number']}")
            first.append(time_of(ready[0]["mergedAt"]))
            before = None
            for pull in ready:
                text = texts[pull["number"]]
                now = week_part(text, week) if text and week and name == FINDINGS else text
                if now is None or now != before:
                    moments.append(time_of(pull["mergedAt"]))
                before = now
            hub.note_direct(name)
    return sorted({max(moment, max(first)) for moment in moments}) if len(first) == len(files) else []


# ------------------------------------------------------------------ times and due dates
# GitHub gives times in UTC, week.json with an offset. Both carry it, so that they compare exactly.


def time_of(text: str) -> datetime:
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is None:
        raise ValueError(f"{text} has no offset from UTC")
    return moment


def show(moment: datetime, zone: tzinfo | None) -> str:
    """Fri 5 Feb 2027 21:14, in the given zone, with English names on every system."""
    local = moment.astimezone(zone)
    return f"{DAYS[local.weekday()]} {local.day} {MONTHS[local.month - 1]} {local.year} {local:%H:%M}"


def load_due(hub: Hub) -> None:
    """The due dates, from the default branch on GitHub: a copy in this folder could say anything."""
    path = "repos/{owner}/{repo}/contents/tools/week.json"
    data = ask("api", "-H", "Accept: application/vnd.github.raw+json", path)
    try:
        for name, text in data["due"].items():
            hub.due[name] = time_of(text)
    except (KeyError, TypeError, ValueError, AttributeError) as why:
        hub.due = {}
        report("NOTE", f"the due dates in GitHub's tools/week.json cannot be read ({why}): tell your instructor")
    commits = ask("api", "repos/{owner}/{repo}/commits?path=tools/week.json&per_page=10") or []
    if len(commits) > 1:
        report("NOTE", f"tools/week.json was changed {len(commits) - 1} time{'s' if len(commits) > 2 else ''} after the kit arrived. "
                       "If the class did not change its dates, put the kit's file back")


def date_line(hub: Hub, number: int, event: str, moments: list[datetime]) -> None:
    """When the assignment was finished, beside its due time. `moments` holds the first time and every later change."""
    due = hub.due.get(f"a{number}")
    if due is None or due.year >= 2099:
        report("NOTE", f"assignment {number}: its due date is not set in tools/week.json, so no date was checked")
        return
    when = f"due {show(due, due.tzinfo)}"
    if not moments:
        report("FAIL", f"assignment {number} is not finished on GitHub yet, {when}")
        return
    in_time = [moment for moment in moments if moment <= due]
    if len(in_time) == len(moments):
        report("PASS", f"assignment {number}: {event} {show(moments[-1], due.tzinfo)}, {when}")
    elif in_time:
        report("NOTE", f"assignment {number}: {event} {show(in_time[-1], due.tzinfo)}, {when}, and changed again "
                       f"{show(moments[-1], due.tzinfo)}")
    else:
        report("FAIL", f"assignment {number}: {event} {show(moments[0], due.tzinfo)}, {when}. This cannot be mended: "
                       "say so where you hand in")


def print_links(hub: Hub, links: list[tuple[str, str]]) -> None:
    print("\nFor the hand-in:")
    for name, address in [("Repository", hub.url), *links]:
        print(f"  {name + ':':<18} {address}")


# ------------------------------------------------------------------ a1: the plan, six checks, the first audit


def plain(text: str) -> str:
    """One space between words, straight quotation marks and no Markdown stars, so that a copied sentence compares."""
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return " ".join(text.replace("*", "").split())


def check_plan() -> None:
    parts = check_page(PLAN)
    release = json.loads(read("world/release-2.json"))
    for heading, ids, what in (
            ("What the release delivers", [one["id"] for one in release["deliverables"]], "deliverable"),
            ("What the board I inherit tells me", release["carried_over"], "carried-over ticket")):
        text = " ".join(line for _, line in part(parts, heading) or [])
        gone = [id for id in ids if not re.search(rf"\b{id}\b", text)]
        if text.strip() and gone and "TODO" not in text:
            report("FAIL", f"{PLAN}: no word about {what} {listed(gone)} under {heading}")


def evidence_problem(check: dict) -> str | None:
    """What is wrong with the source and the evidence of a check. None when the words stand in the file it names."""
    source, evidence = check.get("source"), check.get("evidence")
    if not isinstance(source, str) or not isinstance(evidence, str) or not source.strip() or not evidence.strip():
        return 'needs a "source", such as "policies.md#11", and "evidence", the exact words that it rests on'
    file, _, rule = source.strip().removeprefix("world/").partition("#")
    world = (ROOT / "world").resolve()
    path = (world / file).resolve()
    if not path.is_relative_to(world) or not path.is_file():
        return f'names the source "{source}", and there is no file {file} in world/'
    if len(plain(evidence).split()) < 3:
        return f'has evidence that is too short to rest on: "{evidence}"'
    text = path.read_text(encoding="utf-8")
    if plain(evidence) not in plain(text):
        return f'quotes words that do not stand in world/{file}: "{evidence}". Copy them exactly'
    policy = re.search(rf"^{re.escape(rule)}\. .+?(?=^\d+\. |^#|\Z)", text, re.MULTILINE | re.DOTALL) if rule else None
    if policy and plain(evidence) not in plain(policy.group()):
        report("NOTE", f'{MY_CHECKS}, {check["id"]}: the words stand in world/{file}, and not in number {rule} of it')
    return None


def same_rule(check: dict) -> str:
    """What a check tests, whatever it is called."""
    return json.dumps([check.get("builtin"), check.get("where"), check.get("must")], sort_keys=True)


def own_checks() -> list[dict]:
    """Your checks that the audit can run, with a line for each that it cannot. The worked example is not among them."""
    try:
        lines = read_lines(ROOT / MY_CHECKS)
        kit = load_checks(pmkit.CHECKS)
    except LoadError as why:
        report("FAIL", f"{str(why).replace(str(ROOT) + os.sep, '')} Every line is one check in braces")
        return []
    known = {same_rule(one): one["id"] for one in kit}
    ids, good = {one["id"] for one in kit}, []
    example = next((same_rule(one) for one in lines if one.get("id") == EXAMPLE), None)
    board, team = load_board(pmkit.WORLD / "board" / "release-1.json"), load_team(pmkit.TEAM)
    for one in lines:
        id = one.get("id", "a check with no id")
        if id == EXAMPLE:
            continue
        problem = None
        with tempfile.TemporaryDirectory() as folder:  # the loader reads files, so it gets this line as one
            alone = Path(folder) / "one.jsonl"
            alone.write_text(json.dumps(one), encoding="utf-8")
            try:
                load_checks(alone)
                audit(board, team, [one])
            except LoadError as why:
                problem = f"the audit cannot run it. {why}"
        if problem is None and id in ids:
            problem = "another check has this id"
        if problem is None and same_rule(one) in known:
            problem = f"it tests the same as {known[same_rule(one)]}, so it is no check of your own"
        if problem is None and example and same_rule(one) == example:
            problem = f"it tests the same as {EXAMPLE}, the example that came with the kit"
        if problem is None:
            problem = evidence_problem(one)
        ids.add(id)
        if problem:
            report("FAIL", f"{MY_CHECKS}, {id}: {problem}")
            continue
        known[same_rule(one)] = id
        good.append(one)
        people = roster(board, team)
        if one["kind"] == "rule" and not any(all(holds(condition, fields_of(ticket, board, people)) for condition in one["where"])
                                             for ticket in board.tickets):
            report("NOTE", f'{MY_CHECKS}, {id}: its "where" picks no ticket of the board you inherit, so it cannot fail there')
    return good


def lines_by_id(text: str) -> dict[str, tuple[bool, str]]:
    """For each check in a printout of the audit: whether it passed, and the line without its id."""
    return {found.group(1): (found.group(2) == "PASS", " ".join(found.group(3).split()))
            for found in re.finditer(r"^(\w+)[ \t]+(PASS|FAIL)[ \t]*(.*)$", text, re.MULTILINE)}


def check_first_audit(mine: list[dict]) -> None:
    """The saved printout is the audit of the board you inherit, by the kit's checks and by yours."""
    command = "uv run python -m pmkit audit world/board/release-1.json --save " + FIRST_AUDIT
    text = read(FIRST_AUDIT)
    if not text:
        report("FAIL", f"{FIRST_AUDIT} is missing. This writes it: {command}")
        return
    board, team = load_board(pmkit.WORLD / "board" / "release-1.json"), load_team(pmkit.TEAM)
    if not text.startswith(f"Audit of {board.project}:"):
        report("FAIL", f"{FIRST_AUDIT} is not an audit of world/board/release-1.json. This writes it: {command}")
        return
    saved = lines_by_id(text)
    kit = {one.check_id: one for one in audit(board, team, load_checks(pmkit.CHECKS))}
    now = {one.check_id: one for one in audit(board, team, mine)}

    def agrees(one) -> bool:
        good, line = saved[one.check_id]
        return good == one.passed and all(re.search(rf"\b{ticket}\b", line) for ticket in one.tickets)

    wrong = [id for id, one in kit.items() if id not in saved or not agrees(one)]
    there = [id for id in now if id in saved]
    if wrong:
        report("FAIL", f"{FIRST_AUDIT} is not what the audit prints for {listed(wrong)}. Run it again: {command}")
    elif len(there) < min(6, len(now)) or not now:
        report("FAIL", f"{FIRST_AUDIT} holds {len(there)} of your own checks. Write six, then run it again: {command}")
    else:
        report("PASS", f"{FIRST_AUDIT} holds the audit by the kit's {len(kit)} checks and {len(there)} of yours")
        old = [id for id in now if id not in saved or not agrees(now[id])]
        if old:
            report("NOTE", f"{FIRST_AUDIT} is older than {listed(old)} in {MY_CHECKS}. Run the audit again if you have not handed in yet")


def check_a1(offline: bool) -> None:
    check_plan()
    mine = own_checks()
    verdict(len(mine) >= 6, f"{MY_CHECKS}: {len(mine)} checks of your own, each with words from world/ behind it, and the audit runs them",
            f"{MY_CHECKS}: {len(mine)} of the 6 checks of your own are ready ({EXAMPLE} is the example and does not count)")
    check_first_audit(mine)
    check_fixed_files(offline)
    note_blanks(1)
    hub = connect(offline, "each of the three files arrived by a merged pull request", "the date")
    if hub:
        check_same(hub, (PLAN, MY_CHECKS, FIRST_AUDIT))
        moments = check_arrived(hub, {PLAN: finished, MY_CHECKS: six_checks, FIRST_AUDIT: bool})
        date_line(hub, 1, "the plan, the checks and the audit were merged", moments)
        print_links(hub, [(f"Pull request #{pull['number']}", pull["url"]) for pull in unique(hub.bringing(PLAN) + hub.bringing(MY_CHECKS))])


def finished(text: str) -> bool:
    return "TODO" not in without_notes(text)


def six_checks(text: str) -> bool:
    """Whether the file held six checks besides the example. Who deletes the example has done nothing wrong."""
    return sum(line.lstrip().startswith("{") and f'"{EXAMPLE}"' not in line for line in text.splitlines()) >= 6


def unique(pulls: list[dict]) -> list[dict]:
    return list({pull["number"]: pull for pull in pulls}.values())


# ------------------------------------------------------------------ a2: the board you made


def check_a2(offline: bool) -> None:
    release = json.loads(read("world/release-2.json"))
    board = None
    try:
        board = load_board(ROOT / EXPORT)
    except LoadError as why:
        report("FAIL", f"{str(why).replace(str(ROOT) + os.sep, '')} Write it again: uv run python scripts/export_board.py")
    if board and not board.tickets:
        report("FAIL", f"{EXPORT} holds no ticket: it is the empty board of the kit. Yours: uv run python scripts/export_board.py")
        board = None
    missing = []
    if board:
        report("PASS", f"{EXPORT} loads: {len(board.tickets)} tickets, exported {board.exported_at:%d %B %Y at %H:%M}")
        bare = [one["id"] for one in release["deliverables"] if one["id"] not in {ticket.parent for ticket in board.tickets}]
        verdict(not bare, "every deliverable, D1 to D6, has a ticket",
                f"no ticket names deliverable {listed(bare)}. Give one the line Deliverable: {bare[0] if bare else ''} and export again")
        for what, lacks in (("acceptance criteria", lambda ticket: not ticket.criteria),
                            ("a kind of worker", lambda ticket: ticket.worker_kind is None),
                            ("a reviewer", lambda ticket: ticket.reviewer is None),
                            ("an accountable person", lambda ticket: ticket.accountable is None)):
            without = [ticket.id for ticket in board.tickets if lacks(ticket)]
            verdict(not without, f"every ticket has {what}",
                    f"no {what.removeprefix('an ').removeprefix('a ')} that the export could read: {listed(without)}. Mend the "
                    "ticket on GitHub and export again")
        missing = [id for id in release["carried_over"] if id not in {ticket.id for ticket in board.tickets}]
        there = [id for id in release["carried_over"] if id not in missing]
        if there:
            report("PASS", f"carried over, and a ticket of the export: {listed(there)}")
        if missing and offline:
            report("SKIP", f"{listed(missing)}: not in the export. Whether GitHub shows the issue closed as not planned or as a "
                           "duplicate was not checked, because GitHub was not asked")
    check_fixed_files(offline)
    note_blanks(2)
    hub = connect(offline, "the tickets of the export are issues on GitHub, with their labels",
                  f"{EXPORT} arrived by a merged pull request", "the date")
    if not hub:
        if missing and not offline:
            report("NOTE", f"{listed(missing)}: not in the export, and GitHub could not be asked whether the issue was closed as not "
                           "planned or as a duplicate")
        return
    if board:
        check_carried_over(hub, missing)
        check_issues(hub, board)
    check_same(hub, (EXPORT,))
    moments = check_arrived(hub, {EXPORT: lambda text: '"tickets": []' not in text})
    date_line(hub, 2, "the exported board was merged", moments)
    print_links(hub, [("Issues", f"{hub.url}/issues"), *((f"Pull request #{pull['number']}", pull["url"]) for pull in hub.bringing(EXPORT))])


def check_carried_over(hub: Hub, missing: list[str]) -> None:
    """A carried-over ticket that is not in the export was closed on purpose: its issue says so."""
    for id in missing:
        found = [issue for issue in hub.issues.values() if split_title(issue["title"])[0] == id]
        closed = [issue for issue in found if issue["state"].upper() == "CLOSED"
                  and ((issue.get("stateReason") or "").upper() in GIVEN_UP or "wontfix" in labels_of(issue))]
        if closed:
            reason = {"NOT_PLANNED": "as not planned", "DUPLICATE": "as a duplicate"}.get(
                (closed[0].get("stateReason") or "").upper(), "with the label wontfix")
            report("PASS", f"carried over, and closed {reason}: {id}, issue #{closed[0]['number']}")
        elif found:
            report("FAIL", f"{id} is issue #{found[0]['number']}, and is not in {EXPORT}: export again. If nobody will build it, "
                           "close it as not planned or as a duplicate, and say why on the issue")
        else:
            report("FAIL", f"{id} came over from release 1, and is neither in {EXPORT} nor an issue. Give it an issue whose title "
                           f"begins with {id}: and export again, or close that issue as not planned, with a reason")


def check_issues(hub: Hub, board) -> None:
    by_id = {split_title(issue["title"])[0] or f"#{issue['number']}": issue for issue in hub.issues.values()}
    gone = [ticket.id for ticket in board.tickets if ticket.id not in by_id]
    bare = [ticket.id for ticket in board.tickets if ticket.id in by_id and not set(labels_of(by_id[ticket.id])) & set(LABELS)]
    if gone:
        report("FAIL", f"in {EXPORT}, and no issue on GitHub begins with it: {listed(gone)}. Export again")
    if bare:
        report("FAIL", f"no triage label on the issue: {listed(bare)}. docs/agents/triage-labels.md has the five")
    if not gone and not bare:
        report("PASS", f"the {len(board.tickets)} tickets of the export are issues on GitHub, each with a triage label")
    moved = [ticket.id for ticket in board.tickets if ticket.id in by_id
             and set(ticket.labels) & set(LABELS) != set(labels_of(by_id[ticket.id])) & set(LABELS)]
    if moved:
        report("NOTE", f"the label was changed after the export: {listed(moved)}")
    try:  # the same reader made the export, so a difference is a change on GitHub since then, or one by hand in the file
        now = {ticket.id: ticket for ticket in board_from_github(list(hub.issues.values()), load_team(pmkit.TEAM)).tickets}
    except LoadError as why:
        report("FAIL", f"the issues on GitHub: {why}")
        return
    other = {ticket.id: [name.replace("_", " ") for name in ("title", "worker_kind", "worker", "reviewer", "accountable", "risk", "size", "criteria")
                         if getattr(ticket, name) != getattr(now[ticket.id], name)] for ticket in board.tickets if ticket.id in now}
    other = [f"{id} ({listed(names)})" for id, names in other.items() if names]
    if other:
        report("NOTE", f"not the same in {EXPORT} as on the issue: {listed(other)}. Export again if you have not handed in yet")


# ------------------------------------------------------------------ a3 and a6: failures sorted, one sent back


def check_findings(week: dict, failing: dict[str, set[str]]) -> Lines | None:
    """One week's part of docs/findings.md. `failing` maps each printout to the ids that fail in it."""
    parts = parts_of(lines_of(FINDINGS), "## ")
    lines = part(parts, week["title"])
    if lines is None:
        report("FAIL", f"{FINDINGS} has no part with the heading {week['title']}: put the kit's page back and fill it in")
        return None
    where = f"{FINDINGS}, {week['title'].lower()}"
    problems = [f"{where}: {gap}" for gap in gaps(lines)]
    table = [(number, cells) for number, cells in rows_of(lines) if cells[0].strip("`* ") != week["example"]]
    good, seen = [], set()
    for number, cells in table:
        if "TODO" in " ".join(cells) or "" in cells or len(cells) < 6:
            continue  # said above, or not a row of this table
        id, kind = cells[0].strip("`* "), cells[3].strip("`*. ").lower()
        if kind not in week["kinds"]:
            problems.append(f'{where}, line {number}: the kind "{cells[3]}" is not one of {listed(week["kinds"])}')
        elif not any(id in ids for ids in failing.values()):
            files = " or ".join(failing) or week["before"]
            problems.append(f"{where}, line {number}: {id} is not among the {week['what']}s that fail in {files}")
        elif len(re.findall(r"\w+", cells[4])) < FEW_WORDS:
            problems.append(f"{where}, line {number}: the evidence for {id} is too short to settle anything")
        elif (id, cells[2]) in seen:
            problems.append(f"{where}, line {number}: {id} has the same row twice")
        else:
            good.append(id)
        seen.add((id, cells[2]))
    if len(good) < 3:
        problems.append(f"{where}: {len(good)} sorted failure{'s' if len(good) != 1 else ''}, and it needs three. {week['example']} is "
                        "the example and does not count")
    inner = parts_of(lines, "### ")
    for heading in inner:
        if own_words(inner[heading]) < FEW_WORDS and not gaps(inner[heading]):
            problems.append(f"{where}: write something under {heading}")
    for heading in ("The finding I sent back", week["last"]):
        if part(inner, heading) is None:
            problems.append(f"{where} has lost its heading {heading}: put it back as it was")
    for problem in problems:
        report("FAIL", problem)
    if not problems:
        report("PASS", f"{where}: {len(good)} failures, each sorted into one of the four kinds")
    rest = sorted(set().union(*failing.values()) - set(good)) if week is WEEK_2 else sorted(failing.get(week["before"], set()) - set(good))
    if good and rest:
        report("NOTE", f"{where}: these failed in {week['before']} too, and have no row: {listed(rest)}")
    return part(inner, "The finding I sent back")


def blocks_by_id(text: str) -> dict[str, tuple[bool, str]]:
    """For each question in a printout of the answers run: whether it passed, and all that was printed about it."""
    found = re.split(r"^(?=\w+[ \t]+(?:PASS|FAIL)[ \t])", text, flags=re.MULTILINE)[1:]
    blocks = {}
    for block in found:
        id, result = block.split()[:2]
        answers = re.search(r"the tool: .*", block)
        blocks[id] = (result == "PASS", " ".join((answers.group() if answers else block).split()))
    return blocks


def check_second_pass(week: dict, sent: Lines | None, command: str) -> None:
    """The two printouts are of the same check, and what was sent back came out another way the second time."""
    texts = {name: read(name) for name in (week["before"], week["after"])}
    for name, text in texts.items():
        if not text:
            report("FAIL", f"{name} is missing. This writes it: {command} --save {name}")
    if not all(texts.values()):
        return
    start = "Audit of" if week is WEEK_1 else "Answers from"
    odd = [name for name, text in texts.items() if not text.startswith(start)]
    if odd:
        report("FAIL", f"{listed(odd)}: not what the tools print. This writes it: {command} --save {odd[0]}")
        return
    before, after = (lines_by_id if week is WEEK_1 else blocks_by_id)(texts[week["before"]]), (
        lines_by_id if week is WEEK_1 else blocks_by_id)(texts[week["after"]])
    if before == after:
        report("FAIL", f"{week['after']} says the same as {week['before']}: the second pass changed nothing. Run the same command "
                       "again after the pull request is merged")
        return
    named = re.search(r"\b[a-z]+\d+\b", text_of(sent, week["named"]))
    if not named:
        report("FAIL", f'{FINDINGS}: "{week["named"]}" does not name a {week["what"]}, such as {"c01" if week is WEEK_1 else "f01"}')
        return
    id = named.group()
    if id not in before or id not in after:
        report("FAIL", f"{id} is not in {week['before'] if id not in before else week['after']}: the same check has to run twice")
    elif before[id][0]:
        report("FAIL", f"{id}, the {week['what']} that you sent back, passes in {week['before']}: name one that failed there")
    elif before[id] == after[id]:
        report("FAIL", f"{id}, the {week['what']} that you sent back, gives the same line before and after")
    else:
        still = "" if after[id][0] else ", and still fails: say why in the findings"
        report("PASS", f"{id} gives another result in {week['after']} than in {week['before']}{still}")
    worse = [one for one, (good, _) in after.items() if not good and before.get(one, (False, ""))[0]]
    if worse:
        report("NOTE", f"passed before, and fails after: {listed(worse)}")


def check_printout(name: str, *commands: tuple[str, ...]) -> None:
    """A printout is what the tools print today: not made before the last change, and not mended by hand."""
    today = [run(sys.executable, "-m", "pmkit", *command) for command in commands]
    today = [out.split() for code, out in today if code in (0, 1) and out]
    if read(name) and today and read(name).split() not in today:
        report("NOTE", f"{name} is not what the tools print today: something was changed after it was made, or it was changed by hand. "
                       f"If you have not handed in yet, write it again: uv run python -m pmkit {' '.join(commands[0])} --save {name}")


def boards() -> list[str]:
    """The board that you inherit, and any corrected copy of it that you made."""
    copies = sorted(f"board/{path.name}" for path in (ROOT / "board").glob("*.json") if path.name != "export.json")
    return ["world/board/release-1.json", *(name for name in copies if not name.startswith("board/raw"))]


def check_sent_back(hub: Hub, sent: Lines | None) -> list[datetime]:
    """The issue that the findings name was closed by a merged pull request. Returns when."""
    issue, pull = number_in(text_of(sent, "The issue"), "issues"), number_in(text_of(sent, "The pull request"), "pull")
    if issue is None:
        report("FAIL", f'{FINDINGS}: "The issue" under "The finding I sent back" has no number, such as #31')
        return []
    if issue not in hub.issues:
        report("FAIL", f"{FINDINGS} names issue #{issue}, and this repository has no such issue")
        return []
    closing = hub.closing(issue)
    if not closing:
        report("FAIL", f"no merged pull request closed issue #{issue}. A line Closes #{issue} in the pull request's text ties the two")
        return []
    numbers = [one["number"] for one in closing]
    report("PASS", f"issue #{issue} was closed by pull request #{numbers[0]}")
    if pull not in numbers:
        report("NOTE", f"{FINDINGS} names pull request #{pull or 'nothing'}, and issue #{issue} was closed by #{numbers[0]}")
    if time_of(hub.issues[issue]["createdAt"]) > time_of(closing[0]["createdAt"]):
        report("NOTE", f"issue #{issue} was written after pull request #{numbers[0]}: the issue comes first")
    return [time_of(closing[0]["mergedAt"])]


def note_own_check(hub: Hub, sent: Lines | None) -> None:
    """A check of yours may be mended when it was wrong. When a ticket or the plan was at fault, that is what has to change."""
    named, issue = re.search(r"\b[a-z]+\d+\b", text_of(sent, WEEK_1["named"])), number_in(text_of(sent, "The issue"), "issues")
    if not named or not any(file["path"] == MY_CHECKS for pull in hub.closing(issue or 0) for file in pull.get("files") or []):
        return
    rows = rows_of(part(parts_of(lines_of(FINDINGS), "## "), WEEK_1["title"]) or [])
    kinds = {cells[3].strip("`*. ").lower() for _, cells in rows if len(cells) > 3 and cells[0].strip("`* ") == named.group()}
    if kinds and "wrong check" not in kinds:
        report("NOTE", f"the pull request that closed issue #{issue} changed {MY_CHECKS}, and {named.group()} was sorted as a "
                       f"{listed(sorted(kinds))}. Was the check mended, or what it found?")


def week_part(text: str, week: dict) -> str:
    """This week's part of docs/findings.md, without the kit's notes."""
    lines = part(parts_of(list(enumerate(without_notes(text).splitlines(), 1)), "## "), week["title"])
    return "\n".join(line for _, line in lines or []).strip()


def week_finished(week: dict) -> Callable[[str], bool]:
    """Whether this week's part of docs/findings.md held no TODO. The other week's may."""
    return lambda text: bool(week_part(text, week)) and "TODO" not in week_part(text, week)


def check_a3(offline: bool) -> None:
    failing = {name: {id for id, (good, _) in lines_by_id(read(name)).items() if not good} for name in (WEEK_1["before"], FIRST_AUDIT)}
    sent = check_findings(WEEK_1, {name: ids for name, ids in failing.items() if read(name)})
    check_second_pass(WEEK_1, sent, "uv run python -m pmkit audit board/export.json")
    check_printout(WEEK_1["after"], ("audit", EXPORT))
    inherited = f"Audit of {load_board(pmkit.WORLD / 'board' / 'release-1.json').project}:"
    if read(WEEK_1["before"]).startswith(inherited):
        report("NOTE", f"{WEEK_1['before']} is an audit of the board you inherit. The second pass is about the board you made")
    check_fixed_files(offline)
    note_blanks(3)
    hub = connect(offline, "the issue that you sent back was closed by a merged pull request",
                  "the findings and both printouts arrived by a merged pull request", "the date")
    if hub:
        files = (FINDINGS, WEEK_1["before"], WEEK_1["after"])
        closed = check_sent_back(hub, sent)
        note_own_check(hub, sent)
        check_same(hub, files)
        moments = check_arrived(hub, dict(zip(files, (week_finished(WEEK_1), bool, bool))), WEEK_1)
        finish(hub, 3, "the second pass was merged", closed, moments)


def finish(hub: Hub, number: int, event: str, closed: list[datetime], moments: list[datetime]) -> None:
    """The date of an assignment that ends when an issue is closed and its files are merged, whichever comes last."""
    date_line(hub, number, event, sorted({max(moment, closed[0]) for moment in moments}) if closed and moments else [])
    print_links(hub, [("Issues", f"{hub.url}/issues"), ("Pull requests", f"{hub.url}/pulls?q=is%3Apr")])


# ------------------------------------------------------------------ a4 and a5: three tickets for the tools


def tool_tickets(hub: Hub) -> dict[int, list[dict]]:
    """For each of the three tickets, the issues that name its test file anywhere but under "Out of scope".

    An issue that names several belongs to the last of them: a later ticket may ask that the earlier tests still pass.
    The first in each list is the one that counts: the issue that was built first, or else the newest.
    """
    found: dict[int, list[dict]] = {number: [] for number in TICKETS}
    for issue in hub.issues.values():
        source = value_of(read_text(issue.get("body")).fields, "source").lower()
        if (issue.get("stateReason") or "").upper() in GIVEN_UP or source == "finding":
            continue
        text = re.sub(r"^#+ *Out of scope.*?(?=^#+ |\Z)", "", (issue.get("body") or "").replace("\r", ""),
                      flags=re.MULTILINE | re.DOTALL | re.IGNORECASE)
        named = {int(number) for number in re.findall(r"test_ticket([123])_", text)}
        if named:
            found[max(named)].append(issue)

    def first(issue: dict) -> tuple:
        closing = hub.closing(issue["number"])
        return (0, time_of(closing[0]["mergedAt"]).timestamp()) if closing else (1, -issue["number"])

    return {number: sorted(issues, key=first) for number, issues in found.items()}


def form_problems(text: Text) -> list[str]:
    """What a ticket still lacks to be ready, by the ticket form and policy 2."""
    team = load_team(pmkit.TEAM)
    lacks = [name for name, there in (
        ("Worker", read_worker(value_of(text.fields, "worker"), team)[0]),
        ("Reviewer", find_worker(value_of(text.fields, "reviewer"), team)),
        ("Accountable", find_worker(value_of(text.fields, "accountable"), team)),
        ("Risk", value_of(text.fields, "risk").lower() in ("low", "medium", "high")),
        ("Size", value_of(text.fields, "size").upper() in ("S", "M"))) if not there]
    problems = [f"no answer that can be read after {listed(lacks)}"] if lacks else []
    if len(text.criteria) < 2:
        problems.append(f"{len(text.criteria)} acceptance criteria, and policy 2 asks for two. Each is a line that starts - [ ]")
    return problems


def check_a4(offline: bool) -> None:
    check_page(LIFE)
    check_fixed_files(offline)
    note_blanks(4)
    hub = connect(offline, "three issues carry the ticket form, each with its criteria and its test file",
                  f"{LIFE} arrived by a merged pull request", "the date")
    if not hub:
        return
    links = []
    for number, issues in tool_tickets(hub).items():
        name, tests, _ = TICKETS[number]
        if not issues:
            report("FAIL", f"ticket {number}, {name}: no issue names {tests}. Say in the ticket which test file has to pass")
            continue
        issue = issues[0]
        links.append((f"Ticket {number}", issue["url"]))
        text, label = read_text(issue.get("body")), f"ticket {number}, {name}, issue #{issue['number']}"
        problems = form_problems(text)
        if not split_title(issue["title"])[0]:
            problems.append("the title does not begin with an id and a colon, such as QE-231:")
        for problem in problems:
            report("FAIL", f"{label}: {problem}")
        if not problems:
            report("PASS", f"{label}: {len(text.criteria)} acceptance criteria, and {tests}")
        kind = read_worker(value_of(text.fields, "worker"), load_team(pmkit.TEAM))[0]
        wanted = "ready-for-agent" if kind == "agent-unattended" else "ready-for-human"
        if kind and issue["state"].upper() == "OPEN" and wanted not in labels_of(issue):
            report("NOTE", f"{label}: its worker is {kind}, and the label that goes with that is {wanted}")
        if len(issues) > 1:
            report("NOTE", f"ticket {number}: {len(issues)} issues name its test file, and #{issue['number']} was read")
    check_same(hub, (LIFE,))
    date_line(hub, 4, "the specification was merged", check_arrived(hub, {LIFE: finished}))
    print_links(hub, links)


def left_to_build() -> dict[int, int]:
    """For each ticket, how many of the kit's functions still say that they are not built."""
    text = read("pmkit/flow.py") + read("pmkit/intake.py")
    return {number: len(re.findall(rf"NotImplementedError\(\s*[\"']Ticket {number}", text)) for number in TICKETS}


def run_tests(*files: str) -> tuple[bool, str]:
    """Whether they pass, and everything that pytest printed."""
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", *files], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"})
    out = (done.stdout + done.stderr).strip()
    if "No module named pytest" in out:
        out = "pytest is not installed here. Put uv run in front: uv run python tools/check.py"
    return done.returncode == 0, out


def last_line(out: str) -> str:
    return out.splitlines()[-1].strip("= ") if out else "no output"


def check_reviews(pulls: list[int]) -> None:
    """PR-REVIEW.md is filled in, and names the three pull requests."""
    lines = lines_of(REVIEW)
    text = "\n".join(line for _, line in lines)
    if not text.strip():
        report("FAIL", f"{REVIEW} is missing: put the kit's sheet back and fill it in")
        return
    problems = gaps(lines)
    named = {int(one or other) for one, other in re.findall(r"/pull/(\d+)|#(\d+)", text)}
    if pulls and not set(pulls) <= named:
        problems.append(f"does not name pull request {listed(f'#{one}' for one in pulls if one not in named)}")
    elif len(named) < 3:
        problems.append(f"names {len(named)} pull requests by number, such as #14, and it needs three")
    for problem in problems:
        report("FAIL", f"{REVIEW} {problem}")
    if not problems:
        report("PASS", f"{REVIEW} is filled in for the three pull requests")


def check_review_comment(hub: Hub, pull: dict) -> None:
    """The review stands on the pull request too, from before the merge, and the tests were green."""
    you = {hub.owner, (pull.get("author") or {}).get("login")}
    said = [one for one in (pull.get("comments") or []) + (pull.get("reviews") or [])
            if (one.get("author") or {}).get("login") in you and len((one.get("body") or "").strip()) > 40]
    if not any(time_of(one.get("createdAt") or one.get("submittedAt")) <= time_of(pull["mergedAt"]) for one in said):
        report("NOTE", f"pull request #{pull['number']} has no comment of yours from before the merge: the review belongs there too")
    ends = [one.get("conclusion") or one.get("state") for one in pull.get("statusCheckRollup") or []]
    if "SUCCESS" not in ends or set(ends) - {"SUCCESS", "SKIPPED", "NEUTRAL"}:
        report("NOTE", f"pull request #{pull['number']} was merged without a green check ({listed(ends) or 'none ran'})")


def check_a5(offline: bool) -> None:
    for number, count in left_to_build().items():
        if count:
            report("FAIL", f"ticket {number}, {TICKETS[number][0]}: {count} of its {TICKETS[number][2]} functions still to be built")
    good, out = run_tests()
    failed = re.findall(r"^(?:FAILED|ERROR) (\S+)", out, re.MULTILINE)
    verdict(good, f"uv run pytest passes: {last_line(out)}",
            f"uv run pytest does not pass: {last_line(out)}" + (f". The first that fails: {failed[0]}" if failed else ""))
    left_out = re.findall(r"\d+ (?:skipped|deselected|xfailed)", last_line(out))
    if good and left_out:
        report("NOTE", f"not every test ran: {listed(left_out)}. When the three tickets are built, none is left out")
    check_fixed_files(offline)
    hub = connect(offline, "three merged pull requests, each of which closes one of the three tickets",
                  f"{REVIEW} names those three pull requests", "the date")
    merged: dict[int, dict] = {}
    tickets = tool_tickets(hub) if hub else {}
    three = {issue["number"]: number for number, issues in tickets.items() for issue in issues}
    for number, issues in tickets.items():
        name = f"ticket {number}, {TICKETS[number][0]}"
        closing = [(issue, pull) for issue in issues for pull in hub.closing(issue["number"])]
        if not issues:
            report("FAIL", f"{name}: no issue names {TICKETS[number][1]}. That is what assignment 4 asks for")
        elif not closing:
            report("FAIL", f"{name}: no merged pull request closed issue #{issues[0]['number']}. A line Closes #{issues[0]['number']} "
                           "in the pull request's text ties the two")
        else:
            issue, pull = closing[0]
            others = sorted({three[one] for one in closed_by(pull) if one in three} - {number})
            if others:
                report("FAIL", f"{name}: pull request #{pull['number']} also closes ticket {listed(others)}. One ticket, one pull "
                               "request. This cannot be mended: say so where you hand in")
                continue
            report("PASS", f"{name}: issue #{issue['number']} was closed by pull request #{pull['number']}")
            merged[number] = pull
            check_review_comment(hub, pull)
    for name in ("pmkit/flow.py", "pmkit/intake.py") if hub else ():
        hub.note_direct(name)
    check_reviews([pull["number"] for pull in merged.values()])
    note_blanks(5)
    if hub:
        check_same(hub, (REVIEW, "pmkit/flow.py", "pmkit/intake.py"))
        moments = [time_of(pull["mergedAt"]) for pull in merged.values()]
        if moments != sorted(moments):
            report("NOTE", "the three were not merged in the order of the tickets: 1, then 2, then 3")
        date_line(hub, 5, "the third pull request was merged", [max(moments)] if len(merged) == 3 else [])
        print_links(hub, [(f"Pull request {number}", pull["url"]) for number, pull in merged.items()])


# ------------------------------------------------------------------ a6: the answers run and the report

NOT_A_FIGURE = re.compile(r"https?://\S+|\S+/\S+|\b[A-Z]{1,3}-?\d+\b|\b\d{4}-W?\d\d(?:-\d\d)?\b|\b\d\d?:\d\d\b|\b[a-z]\d\d\b|#\d+"
                          r"|\b\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December)\b"
                          r"|\b(?:19|20)\d\d\b|^\s*#+ .*$|^\s*\d+\.\s", re.MULTILINE)


def figures(text: str) -> set[str]:
    """The numbers of a text that say how much: no ids, dates, times, addresses or numbers of headings."""
    return set(re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w]|\.\d)", NOT_A_FIGURE.sub(" ", without_notes(text).replace(",", ""))))


def quoted(mine: set[str], tool: set[str]) -> set[str]:
    """Which of my figures stand in the tool's report, as they are or rounded. One digit alone proves nothing."""
    def stands(one: str) -> bool:
        places = len(one.partition(".")[2])
        half = 0.5 / 10 ** places + 1e-9  # 81.35 becomes 81.4 for a person and 81.3 for some programs: both are fair
        return one in tool or any(abs(float(other) - float(one)) <= half for other in tool if len(other.partition(".")[2]) > places)
    return {one for one in mine if (len(one) > 1) and stands(one)}


def check_a6(offline: bool) -> None:
    blocks = blocks_by_id(read(WEEK_2["before"]))
    failing = {WEEK_2["before"]: {id for id, (good, _) in blocks.items() if not good}} if blocks else {}
    sent = check_findings(WEEK_2, failing)
    check_second_pass(WEEK_2, sent, "uv run python -m pmkit answers world/board/release-1.json")
    check_printout(WEEK_2["after"], *(("answers", board) for board in boards()))
    check_page(STATUS)
    tool = read(REPORT)
    if not tool.startswith("# Status report") or tool.count("\n## ") < 7:
        report("FAIL", f"{REPORT} is {'not what the tools print' if tool else 'missing'}. This writes it: uv run python -m pmkit report "
                       f"world/board/release-1.json --findings world/findings --save {REPORT}")
    else:
        there = sorted(quoted(figures(read(STATUS)), figures(tool)), key=float)
        verdict(len(there) >= 2, f"{STATUS} quotes {len(there)} figures that stand in {REPORT}: {listed(there[:6])}"
                + (" and more" if len(there) > 6 else ""),
                f"{STATUS} quotes {len(there)} figures that stand in {REPORT}, and it needs two. Copy them as the report prints them")
        check_printout(REPORT, *(("report", board, "--findings", "world/findings") for board in boards()))
    check_fixed_files(offline)
    note_blanks(6)
    hub = connect(offline, "the issue that you sent back was closed by a merged pull request",
                  "the findings, both printouts and both reports arrived by a merged pull request", "the date")
    if hub:
        files = (FINDINGS, WEEK_2["before"], WEEK_2["after"], REPORT, STATUS)
        closed = check_sent_back(hub, sent)
        check_same(hub, files)
        moments = check_arrived(hub, dict(zip(files, (week_finished(WEEK_2), bool, bool, bool, finished))), WEEK_2)
        finish(hub, 6, "the second pass and the report were merged", closed, moments)


# ------------------------------------------------------------------ the tests, as GitHub runs them


def check_tests(offline: bool = False) -> None:
    """The tests of every ticket that is started, and all the others. A ticket that nobody has started cannot fail."""
    left = left_to_build()
    waiting = [number for number, (_, _, count) in TICKETS.items() if left[number] >= count]
    for number, (name, tests, _) in TICKETS.items():
        if number in waiting:
            report("NOTE", f"ticket {number}, {name}: not started, so {tests} was left out")
        elif left[number]:
            report("NOTE", f"ticket {number}, {name}: started, and {left[number]} of its functions still to be built")
    skipped = {TICKETS[number][1] for number in waiting}
    good, out = run_tests(*sorted({f"tests/{path.name}" for path in (ROOT / "tests").glob("test_*.py")} - skipped))
    if not good:
        print(out)
    what = f"the tests of ticket {listed(sorted(set(TICKETS) - set(waiting)))} and the kit's own" if len(waiting) < 3 else "the kit's own tests"
    verdict(good, f"{what} pass: {last_line(out)}", f"{what} do not all pass: see above")


COMMANDS = {"a1": check_a1, "a2": check_a2, "a3": check_a3, "a4": check_a4, "a5": check_a5, "a6": check_a6, "tests": check_tests}


def main(arguments: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # a Windows console may use an older set of letters
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    arguments = list(sys.argv[1:] if arguments is None else arguments)
    offline = "--offline" in arguments
    names = [one for one in arguments if one != "--offline"]
    if len(names) != 1 or names[0] not in COMMANDS:
        print(__doc__.strip())
        return 2
    results.clear()
    COMMANDS[names[0]](offline)
    count = {status: sum(one == status for one, _ in results) for status in ("PASS", "FAIL", "SKIP")}
    end = f"{count['FAIL']} to mend" if count["FAIL"] else "Nothing to mend"
    if count["SKIP"]:
        end += f", and {count['SKIP']} not looked at. Before you hand in, run it without --offline"
    print(f"\n{names[0]}: {count['PASS']} pass. {end}.")
    return 1 if count["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
