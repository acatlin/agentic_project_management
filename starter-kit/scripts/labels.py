"""The five triage labels of the board: prints the `gh` commands that make them, and with --apply runs them.

    uv run python scripts/labels.py            prints the commands and changes nothing
    uv run python scripts/labels.py --apply    runs them on the repository of this folder

A new repository on GitHub already has `wontfix`. With --force, `gh` updates a label that exists and does not stop,
so the script may be run twice.
"""

import argparse
import subprocess
import sys

LABELS = (
    ("needs-triage", "D93F0B", "Somebody has to look at this and decide what happens to it"),
    ("needs-info", "FBCA04", "Waiting for an answer before anybody can go on"),
    ("ready-for-agent", "1D76DB", "Fully specified: an unattended agent may take it"),
    ("ready-for-human", "0E8A16", "Fully specified, for a person: alone, or with an attended agent"),
    ("wontfix", "FFFFFF", "Nobody will build this"),
)


def commands() -> list[list[str]]:
    return [["gh", "label", "create", name, "--description", description, "--color", colour, "--force"]
            for name, colour, description in LABELS]


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prints the gh commands that make the five triage labels.")
    parser.add_argument("--apply", action="store_true", help="run the commands on the repository of this folder")
    options = parser.parse_args(arguments)
    for command in commands():
        print(" ".join(f'"{word}"' if " " in word else word for word in command))  # these quotes work in every shell
        if not options.apply:
            continue
        try:
            answer = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        except FileNotFoundError:
            print("labels: the program `gh` was not found. Install GitHub's command line, then sign in.", file=sys.stderr)
            return 2
        if answer.returncode:
            print(f"labels: gh stopped: {' '.join(answer.stderr.split())}", file=sys.stderr)
            return 2
    print("\nThe five labels are on the repository." if options.apply else
          "\nNothing has been changed. To run these commands: uv run python scripts/labels.py --apply")
    return 0


if __name__ == "__main__":
    sys.exit(main())
