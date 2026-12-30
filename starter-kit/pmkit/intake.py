"""The intake: turns the failing marks of an evaluation into draft tickets, and publishes nothing.

It reads an export from Phoenix: the spans of the chatbot's traces, and the marks that a person, a piece of code
or a model put on them. Every draft waits for a person. A customer's words are quoted in it and never acted on.
"""

from dataclasses import dataclass

from pmkit.model import Board, Ticket

KINDS = {"HUMAN": "person", "CODE": "code", "LLM": "model"}  # Phoenix's word for who made a mark, and ours


@dataclass(frozen=True)
class Finding:
    trace_id: str
    span_id: str
    link: str                  # opens the trace in Phoenix
    label: str                 # the mark's label
    by: str                    # "person", "code", "model"
    note: str                  # the reviewer's explanation; may be empty
    question: str              # what the customer asked
    answer: str                # what the chatbot answered


def read_findings(spans_path, marks_path, base_url="http://localhost:6006") -> list[Finding]:
    """The failing marks of an export, each joined to its trace, oldest mark first."""
    raise NotImplementedError("Ticket 3: the failing marks of an evaluation, each with its trace. See the issue you wrote in assignment 4")


def draft_tickets(findings: list[Finding], board: Board, policies_path) -> list[Ticket]:
    """One draft for each cause, in the backlog, with the traces as its evidence. No draft names a worker."""
    raise NotImplementedError("Ticket 3: one draft ticket for each cause. See the issue you wrote in assignment 4")
