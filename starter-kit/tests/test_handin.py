"""The forms that GitHub shows, the dates, and the hand-in check. All of these pass from the first day on.

They write the pages that they need into a folder of their own, so that nothing you write can make them fail.
"""

import json
import re
import shutil
import sys

import pytest

import pmkit
from pmkit.load import load_checks, load_team
from pmkit.trackers import find_worker, read_text, read_worker, split_title

sys.path.insert(0, str(pmkit.ROOT / "tools"))
import check  # noqa: E402

FORMS = pmkit.ROOT / ".github" / "ISSUE_TEMPLATE"
TEAM = load_team(pmkit.TEAM)
KITS = next(one for one in load_checks(pmkit.CHECKS) if one["kind"] == "rule")  # one of the checks that came with the board


# ------------------------------------------------------------------ the two forms on GitHub


def form(name: str) -> list[tuple[str, str]]:
    """The fields of one of our forms, each with its label and the text that stands in it at the start."""
    fields = []
    for part in re.split(r"^  - type: ", (FORMS / name).read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]:
        if not part.startswith("markdown"):
            value = re.search(r"^      value: \|\n((?:        .*\n|\n)+)", part, re.MULTILINE)
            fields.append((re.search(r"^      label: (.+)$", part, re.MULTILINE).group(1),
                           re.sub(r"^        ", "", value.group(1), flags=re.MULTILINE).strip() if value else ""))
    return fields


def issue_from(name: str, answers: dict[str, str]) -> str:
    """The text of an issue as GitHub makes it from a form: each label as a heading, with the answer under it."""
    return "\n\n".join(f"### {label}\n\n{answers.get(label, value) or '_No response_'}" for label, value in form(name)) + "\n"


FILLED = {"Worker": "person (Rahel)", "Reviewer": "Linh", "Accountable": "Ines", "Risk": "low", "Size": "S", "Deliverable": "D6",
          "Source": "brief", "Blocked by": "QE-296"}


@pytest.mark.parametrize(("name", "source"), [("ticket.yml", "brief"), ("finding.yml", "finding")])
def test_an_issue_made_from_a_form_is_a_ticket_that_the_audit_can_read(name, source):
    start = dict(form(name))["Ticket"]
    assert start.splitlines() == [f"{field}: {source}" if field == "Source" else f"{field}:" for field in FILLED]
    lines = "\n".join(f"{field}: {source if field == 'Source' else value}" for field, value in FILLED.items())
    text = read_text(issue_from(name, {
        "Ticket": lines, "Acceptance criteria": "- [ ] The first thing holds.\n- [ ] The second thing holds.",
        "Out of scope": "Everything else.", "Evidence": "[the run](runs/after.txt)"}))
    assert read_worker(text.fields["worker"], TEAM) == ("person", "rahel")
    assert find_worker(text.fields["reviewer"], TEAM) == "linh" and find_worker(text.fields["accountable"], TEAM) == "ines"
    assert (text.fields["risk"], text.fields["size"], text.fields["deliverable"], text.fields["source"]) == ("low", "S", "D6", source)
    assert text.fields["blocked by"] == "QE-296"
    assert text.criteria == ("The first thing holds.", "The second thing holds.")
    assert text.evidence == ("runs/after.txt",)


@pytest.mark.parametrize("name", ["ticket.yml", "finding.yml"])
def test_a_form_that_nobody_filled_in_gives_a_ticket_with_nothing_on_it(name):
    text = read_text(issue_from(name, {}))
    assert not text.criteria or name == "finding.yml"
    assert not text.evidence and read_worker(text.fields["worker"], TEAM) == (None, None)


def test_a_new_ticket_needs_a_number_in_its_title_before_it_has_an_id():
    for name in ("ticket.yml", "finding.yml"):
        title = re.search(r'^title: "(.*)"$', (FORMS / name).read_text(encoding="utf-8"), re.MULTILINE).group(1)
        assert split_title(title)[0] is None
        assert split_title(f"{title}231: Say what is different")[0] == "QE-231"


@pytest.mark.parametrize("name", ["README.md", "docs/agents/issue-tracker.md"])
def test_a_ticket_that_a_page_shows_is_ready_by_the_teams_own_rules(name):
    """You may write a README of your own: a page that shows no ticket passes too."""
    blocks = re.findall(r"^```\n(.*?)^```$", (pmkit.ROOT / name).read_text(encoding="utf-8"), re.MULTILINE | re.DOTALL)
    for title, _, body in (block.partition("\n") for block in blocks if block.startswith("QE-")):
        text = read_text(body.replace("[ ] ...", "[ ] Something holds."))  # one of the two leaves its criteria open
        assert split_title(title)[0] and check.form_problems(text) == []
        reviewer = next(one for one in TEAM.workers if one.id == find_worker(text.fields["reviewer"], TEAM))
        assert text.fields["risk"] in reviewer.may_approve and reviewer.id != read_worker(text.fields["worker"], TEAM)[1]


# ------------------------------------------------------------------ the hand-in check, with pages of its own


@pytest.fixture
def folder(tmp_path, monkeypatch):
    """An empty folder in the place of the repository, with a copy of the company in it. No program is started."""
    shutil.copytree(pmkit.WORLD, tmp_path / "world", ignore=shutil.ignore_patterns("board", "findings"))
    monkeypatch.setattr(check, "ROOT", tmp_path)
    monkeypatch.setattr(check, "run", lambda *command: (128, "not a git repository"))
    check.results.clear()
    return tmp_path


def write(folder, name: str, text: str) -> None:
    (folder / name).parent.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text, encoding="utf-8")


def said(status: str) -> str:
    return "\n".join(message for one, message in check.results if one == status)


def own(**changes) -> dict:
    """A sound check on the size of tickets with medium risk. It stands for one of yours and is no hint."""
    return {"id": "m01", "claim": "A ticket has a size.", "source": "policies.md#8", "evidence": "A ticket is size S or M.",
            "kind": "rule", "where": [{"field": "risk", "equals": "medium"}], "must": [{"field": "size", "in": ["S", "M"]}]} | changes


@pytest.mark.parametrize(("changes", "why"), [
    ({}, None),
    ({"evidence": "A ticket has size S or M."}, "do not stand in world/policies.md"),
    ({"source": "rules.md"}, "there is no file rules.md"),
    ({"source": "../README.md"}, "there is no file"),
    ({"evidence": "A ticket"}, "too short"),
    ({"evidence": ""}, "needs a"),
    ({"must": []}, "the audit cannot run it"),
    ({"must": [{"field": "colour", "equals": "red"}]}, 'no field "colour"'),
    ({"id": KITS["id"]}, "another check has this id"),
    ({"where": KITS["where"], "must": KITS["must"]}, f"the same as {KITS['id']}"),
])
def test_a_board_check_of_yours_counts_when_the_audit_can_run_it_and_its_words_stand_in_the_source(folder, changes, why):
    write(folder, check.MY_CHECKS, json.dumps(own(**changes)) + "\n")
    good = check.own_checks()
    assert (len(good) == 1 and not said("FAIL")) if why is None else (not good and why in said("FAIL"))


def test_the_worked_example_is_not_one_of_yours_under_another_name(folder):
    example = own(id="m00", where=[], must=[{"field": "days_since_event", "at_most": 9}])
    write(folder, check.MY_CHECKS, "\n".join(json.dumps(one) for one in (example, {**example, "id": "m01"})))
    assert check.own_checks() == [] and "the same as m00" in said("FAIL")


PAGE = "# The page\n\n<!-- A note with a TODO in it. -->\n\n" + "\n\n".join(
    f"## {number}. {heading}\n\nFive words of my own.\n\n| Name | Value |\n|---|---|\n| one | two |"
    for number, heading in enumerate(check.HEADINGS[check.LIFE], 1)) + "\n"


@pytest.mark.parametrize(("old", "new", "why"), [
    ("", "", None),
    ("Five words of my own.", "TODO", "still says TODO on"),
    ("| one | two |", "| one | |", "has an empty cell on"),
    ("Five words of my own.\n\n| Name | Value |\n|---|---|\n| one | two |", "", "write something under"),
    ("## 3. Review, by risk tier", "## 3. Reviews", "has lost its heading"),
])
def test_a_page_is_filled_in_when_no_part_of_it_is_missing_or_empty(folder, old, new, why):
    write(folder, check.LIFE, PAGE.replace(old, new) if old else PAGE)
    check.check_page(check.LIFE)
    assert (not said("FAIL")) if why is None else why in said("FAIL")


def findings(*rows: str) -> str:
    table = "| Check | Board | Ticket | Kind | Evidence | What would mend it |\n|---|---|---|---|---|---|\n" + "\n".join(rows)
    return ("## Week 1: the audit of my board\n\n" + table + "\n\n### The finding I sent back\n\n- Why this one: it was the first that I met.\n"
            "- The check it failed: `m01` (an id)\n- The issue: #7\n- The pull request: #8\n- What changed, in one sentence: two words\n\n"
            "### What the audit cannot see\n\nTwo things that nobody can count.\n\n## Week 2: the answers run\n\nTODO\n")


def row(id: str, kind: str = "board fault", evidence: str = "The ticket says so in its own words.") -> str:
    return f"| {id} | mine | QE-900 | {kind} | {evidence} | Another line |"


@pytest.mark.parametrize(("rows", "why"), [
    ([row("m01"), row("m02", "Plan fault"), row("m03", "`wrong check`")], None),
    ([row("m01"), row("m02")], "2 sorted failures"),
    ([row("m01"), row("m02"), row("x01")], "2 sorted failures"),
    ([row("m01"), row("m02"), row("m03", "tool fault")], 'the kind "tool fault" is not one of'),
    ([row("m01"), row("m02"), row("m03", "board fault or plan fault")], "is not one of"),
    ([row("m01"), row("m02"), row("m09")], "m09 is not among the checks that fail"),
    ([row("m01"), row("m02"), row("m03", evidence="Wrong.")], "too short to settle anything"),
    ([row("m01"), row("m02"), row("m02")], "the same row twice"),
])
def test_three_failures_are_sorted_when_each_has_a_kind_and_evidence_and_did_fail(folder, rows, why):
    write(folder, check.FINDINGS, findings(*rows))
    sent = check.check_findings(check.WEEK_1, {"runs/audit-before.txt": {"m01", "m02", "m03"}})
    assert check.number_in(check.text_of(sent, "The issue"), "issues") == 7
    assert (not said("FAIL")) if why is None else why in said("FAIL")


BEFORE = "Audit of mine: 2 tickets\n\nm01  FAIL  QE-900: A ticket has a size.\nm02  PASS  Another claim.\n\n2 checks: 1 pass, 1 fail (m01)\n"


@pytest.mark.parametrize(("before", "after", "why"), [
    (BEFORE, BEFORE.replace("FAIL  QE-900: ", "PASS  "), None),
    (BEFORE, BEFORE, "says the same as"),
    (BEFORE, BEFORE.replace("m02  PASS  ", "m02  FAIL  QE-901: "), "gives the same line before and after"),
    (BEFORE.replace("FAIL  QE-900: ", "PASS  "), BEFORE, "passes in runs/audit-before.txt"),
    (BEFORE, "I ran it again and it was fine.", "not what the tools print"),
])
def test_the_second_pass_is_the_same_check_with_another_result(folder, before, after, why):
    write(folder, "runs/audit-before.txt", before)
    write(folder, "runs/audit-after.txt", after)
    check.check_second_pass(check.WEEK_1, [(1, "- The check it failed: `m01`")], "the audit")
    assert (not said("FAIL")) if why is None else why in said("FAIL")


def test_a_figure_of_the_report_is_neither_an_id_nor_a_date_nor_the_number_of_a_heading():
    text = "## 4. The numbers\n\nQE-901 waited 81.35 hours on 12 March 2031 at 17:00, see #12 and https://a.example/runs/901. We did 34."
    assert check.figures(text) == {"81.35", "34"}


def test_a_figure_counts_as_quoted_when_it_stands_in_the_report_as_it_is_or_rounded():
    tool = {"81.35", "34", "2.07", "9"}
    assert check.quoted({"81.35", "81.4", "81", "34", "2.1"}, tool) == {"81.35", "81.4", "81", "34", "2.1"}
    assert check.quoted({"82", "35", "9", "2.2"}, tool) == set()


def test_a_printout_that_the_tools_would_not_print_today_gets_a_note_and_a_corrected_board_is_allowed(folder, monkeypatch):
    write(folder, "board/release-1-corrected.json", "{}")
    write(folder, check.REPORT, "# Status report\n\nWhat stood here before the last merge.\n")
    prints = {"world/board/release-1.json": "# Status report\n\nWhat stands here now.", "board/release-1-corrected.json": "# Status report\n\nMended."}
    monkeypatch.setattr(check, "run", lambda *command: (0, prints[command[4]]))
    commands = [("report", board) for board in check.boards()]
    check.check_printout(check.REPORT, *commands)
    assert "is not what the tools print today" in said("NOTE") and not said("FAIL")
    for text in prints.values():
        check.results.clear()
        write(folder, check.REPORT, text + "\n")
        check.check_printout(check.REPORT, *commands)
        assert not check.results


def test_the_check_ends_with_a_line_that_counts_and_never_with_a_traceback(folder, monkeypatch, capsys):
    monkeypatch.setattr(check, "run_tests", lambda *files: (False, "1 failed"))
    for name in ("a1", "a2", "a3", "a4", "a5", "a6"):
        assert check.main([name, "--offline"]) == 1
        last = capsys.readouterr().out.splitlines()[-1]
        assert last.startswith(f"{name}: ") and "to mend" in last and "run it without --offline" in last
    assert check.main([]) == 2 and check.main(["a7"]) == 2


# ------------------------------------------------------------------ what GitHub's record says, with answers of our own


def pull(number: int, closes: tuple[int, ...] = (), files: tuple[str, ...] = (), day: int = 5) -> dict:
    return {"number": number, "body": "", "author": {"login": "YOUR-NAME"}, "baseRefName": "main", "url": f"https://a.example/pull/{number}",
            "createdAt": f"2027-02-{day:02d}T10:00:00Z", "mergedAt": f"2027-02-{day:02d}T12:00:00Z", "mergeCommit": {"oid": "abc"},
            "files": [{"path": name, "changeType": "MODIFIED"} for name in files],
            "closingIssuesReferences": [{"number": one} for one in closes], "statusCheckRollup": [{"conclusion": "SUCCESS"}],
            "comments": [{"author": {"login": "YOUR-NAME"}, "createdAt": f"2027-02-{day:02d}T11:00:00Z", "body": "Reviewed. " * 9}], "reviews": []}


def issue(number: int, title: str, body: str = "", **more) -> dict:
    return {"number": number, "title": title, "body": body, "state": "OPEN", "stateReason": "", "labels": [{"name": "ready-for-human"}],
            "createdAt": "2027-02-01T10:00:00Z", "url": f"https://a.example/issues/{number}"} | more


def hub(issues=(), pulls=()) -> check.Hub:
    repository = {"nameWithOwner": "YOUR-NAME/a-repository", "url": "https://a.example", "defaultBranchRef": {"name": "main"}}
    return check.Hub(repository, list(issues), list(pulls))


def test_a_carried_over_ticket_may_be_closed_as_not_planned_or_as_a_duplicate_and_not_forgotten(folder):
    closed = [issue(1, "QE-901: One", state="CLOSED", stateReason="NOT_PLANNED"), issue(2, "QE-902: Two", state="CLOSED", stateReason="DUPLICATE"),
              issue(3, "QE-903: Three", state="CLOSED", stateReason="COMPLETED", labels=[{"name": "wontfix"}]), issue(4, "QE-904: Four")]
    check.check_carried_over(hub(closed), ["QE-901", "QE-902", "QE-903", "QE-904", "QE-905"])
    passed = said("PASS")
    assert "closed as not planned: QE-901" in passed and "closed as a duplicate: QE-902" in passed and "wontfix: QE-903" in passed
    assert "QE-904 is issue #4" in said("FAIL") and "QE-905 came over from release 1" in said("FAIL")


def test_the_issue_that_was_sent_back_was_closed_by_a_merged_pull_request(folder):
    sent = [(1, "- The issue: #7"), (2, "- The pull request: https://a.example/pull/8")]
    assert check.check_sent_back(hub([issue(7, "QE-907: Seven")], [pull(8, closes=(7,))]), sent)
    assert not check.check_sent_back(hub([issue(7, "QE-907: Seven")], [pull(8)]), sent)
    assert "no merged pull request closed issue #7" in said("FAIL")
    assert not check.check_sent_back(hub([], [pull(8, closes=(7,))]), sent) and "no such issue" in said("FAIL")


@pytest.mark.parametrize(("kind", "noted"), [("board fault", True), ("wrong check", False)])
def test_a_check_of_yours_that_was_changed_to_mend_a_ticket_gets_a_note(folder, kind, noted):
    write(folder, check.FINDINGS, findings(row("m01", kind), row("m02"), row("m03")))
    sent = [(1, "- The check it failed: `m01`"), (2, "- The issue: #7")]
    check.note_own_check(hub([], [pull(8, closes=(7,), files=("board/export.json",))]), sent)
    assert not check.results
    check.note_own_check(hub([], [pull(8, closes=(7,), files=(check.MY_CHECKS,))]), sent)
    assert ("Was the check mended, or what it found?" in said("NOTE")) is noted


def test_each_of_the_three_tickets_is_found_by_the_test_file_that_it_names():
    bodies = {11: "- [ ] `uv run pytest tests/test_ticket1_time.py` passes\n\n## Out of scope\n\ntests/test_ticket2_queue.py",
              12: "- [ ] tests/test_ticket1_time.py still passes\n- [ ] tests/test_ticket2_queue.py passes",
              13: "- [ ] tests/test_ticket3_intake.py passes", 14: "Source: finding\n\n- [ ] tests/test_ticket2_queue.py still passes"}
    tickets = check.tool_tickets(hub([issue(number, f"QE-9{number}: One", body) for number, body in bodies.items()]))
    assert {number: [one["number"] for one in issues] for number, issues in tickets.items()} == {1: [11], 2: [12], 3: [13]}


@pytest.mark.parametrize(("due", "status", "words"), [
    ("2027-02-06T23:59:59-05:00", "PASS", "Fri 5 Feb 2027 07:00"),
    ("2027-02-05T23:59:59-05:00", "NOTE", "changed again Sat 6 Feb 2027 07:00"),
    ("2027-02-04T23:59:59-05:00", "FAIL", "This cannot be mended"),
    ("2099-01-09T23:59:59-05:00", "NOTE", "its due date is not set"),
])
def test_an_assignment_is_in_time_by_the_first_merge_that_had_everything(folder, due, status, words):
    known = hub(pulls=[pull(8, files=("docs/a.md",), day=5), pull(9, files=("docs/a.md",), day=6)])
    known.due["a2"] = check.time_of(due)
    moments = check.check_arrived(known, {"docs/a.md": bool})
    check.date_line(known, 2, "merged", moments[:1] if status == "PASS" else moments)
    assert check.results[-1][0] == status and words in check.results[-1][1]


def test_the_second_weeks_part_of_the_findings_does_not_change_when_the_first_was_finished(folder, monkeypatch):
    first = findings(row("m01"), row("m02"), row("m03"))
    texts = {"one": first.replace("two words", "TODO"), "two": first, "three": first.replace("answers run\n\nTODO", "answers run\n\nWritten later.")}
    monkeypatch.setattr(check, "run", lambda *command: (0, texts[command[2].partition(":")[0]]) if command[1] == "show" else (1, ""))
    pulls = [pull(8 + place, files=(check.FINDINGS,), day=5 + place) | {"mergeCommit": {"oid": name}} for place, name in enumerate(texts)]
    known = hub(pulls=pulls)
    assert [moment.day for moment in check.check_arrived(known, {check.FINDINGS: check.week_finished(check.WEEK_1)}, check.WEEK_1)] == [6]
    assert [moment.day for moment in check.check_arrived(known, {check.FINDINGS: check.week_finished(check.WEEK_2)}, check.WEEK_2)] == [7]


def test_a_change_that_went_straight_to_main_gets_a_note(folder, monkeypatch):
    texts = {"abc:docs/a.md": "1", "origin/main:docs/a.md": "2", "abc:docs/b.md": "3", "origin/main:docs/b.md": "3"}
    monkeypatch.setattr(check, "run", lambda *command: (0, texts[command[-1]]) if command[:2] == ("git", "rev-parse") else (0, "text"))
    check.check_arrived(hub(pulls=[pull(8, files=("docs/a.md", "docs/b.md"))]), {"docs/a.md": bool, "docs/b.md": bool})
    assert said("NOTE") == "docs/a.md was changed on main after pull request #8, with no pull request of its own" and not said("FAIL")


def test_the_dates_file_has_six_dates_and_each_has_an_offset():
    data = json.loads((pmkit.ROOT / "tools" / "week.json").read_text(encoding="utf-8"))
    times = [check.time_of(data["due"][f"a{number}"]) for number in range(1, 7)]
    assert times == sorted(times) and len(data["due"]) == 6
