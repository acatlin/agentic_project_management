"""Tools for running a project that people and agents build together.

The package audits a board against the team's policies, measures the board's history, turns evaluation
findings into draft tickets and writes the status report. It reads files, uses the standard library only,
calls no model and needs no key. `python -m pmkit --help` lists the commands.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Where the commands look when a file is not named.
WORLD = ROOT / "world"
TEAM = WORLD / "team.json"
POLICIES = WORLD / "policies.md"
CHECKS = WORLD / "board-checks.jsonl"
MY_CHECKS = ROOT / "board" / "my-checks.jsonl"
QUESTIONS = WORLD / "flow-questions.jsonl"
FINDINGS = WORLD / "findings"
RELEASE = WORLD / "release-2.json"
EXPORT = ROOT / "board" / "export.json"
