/**
 * The student kit: its invented company hangs together (the board, the checks on it and the questions about its
 * history agree with each other and with the documents they quote), it ships no secrets and no answers, and its own
 * tests fail where a ticket is still to be built and pass on the finished reference build.
 *
 * What cannot run yet is skipped with a message and never deleted: a test that needs the whole kit waits until the
 * kit is there, the checks that run Python wait for uv, and the check on the reference build, which is instructor
 * material, is also skipped in a public clone. On GitHub nothing waits for the kit (waitsForKit in site-files.ts).
 */
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, describe, it } from "node:test";
import { unzipSync } from "fflate";
import {
  ROOT,
  SITE_DIR,
  STARTER_KIT_DIR,
  STARTER_KIT_FOLDER_IN_ZIP,
  STARTER_KIT_ZIP,
  posixRelative,
  staysOutOfKit,
  waitsForKit,
  walk,
} from "../scripts/site-files.ts";

const REFERENCE = join(ROOT, "instructor", "assignment-solutions", "reference");
const kitFiles = (existsSync(STARTER_KIT_DIR) ? walk(STARTER_KIT_DIR) : [])
  .map((file) => ({ file, name: posixRelative(STARTER_KIT_DIR, file) }))
  .filter(({ name }) => !staysOutOfKit(name));
// Git for Windows can check text out with CRLF; these tests are about content, not line endings.
const lf = (body: string): string => body.replace(/\r\n/gu, "\n");
const text = (name: string): string => lf(readFileSync(join(STARTER_KIT_DIR, name), "utf8"));
const inKit = (name: string): boolean => existsSync(join(STARTER_KIT_DIR, name));
/** A test about one part of the kit runs as soon as that part is there, before the rest is. */
const waitsForPart = (name: string): false | string => (inKit(name) ? false : waitsForKit());

const ASSIGNMENTS = [
  "a1-specify-the-plan",
  "a2-direct-the-board",
  "a3-check-the-board",
  "a4-specify-the-run",
  "a5-direct-the-tools",
  "a6-check-the-run",
] as const;
const TICKET_TESTS = ["test_ticket1_time.py", "test_ticket2_queue.py", "test_ticket3_intake.py"] as const;

/** The files the lessons, the assignments page and the cheat sheet refer to by name. */
const EXPECTED = [
  "README.md", "CLAUDE.md", ".claude/settings.json", ".claude/skills/tutor/SKILL.md",
  ".claude/skills/drift-check/SKILL.md",
  ".gitignore", ".gitattributes", ".python-version", "pyproject.toml", "uv.lock",
  ".github/ISSUE_TEMPLATE/config.yml", ".github/ISSUE_TEMPLATE/ticket.yml", ".github/ISSUE_TEMPLATE/finding.yml",
  ".github/pull_request_template.md", ".github/workflows/tests.yml",
  "docs/agents/issue-tracker.md", "docs/agents/triage-labels.md", "docs/agents/domain.md",
  "docs/agents/LICENSE-mattpocock-skills.txt", // two of the three files above carry text of the skills
  ...["__init__", "model", "load", "audit", "flow", "intake", "report", "__main__"].map((name) => `pmkit/${name}.py`),
  ...["__init__", "github", "clickup", "linear"].map((name) => `pmkit/trackers/${name}.py`),
  "scripts/export_board.py", "scripts/labels.py", "tools/check.py", "tools/week.json",
  "tests/conftest.py", "tests/fakes.py", ...["kit", "load", "audit", "trackers", "export", "report", "handin"].map((name) => `tests/test_${name}.py`),
  ...TICKET_TESTS.map((name) => `tests/${name}`),
  "world/README.md", "world/team.json", "world/team.md", "world/policies.md", "world/release-2-brief.md", "world/release-2.json",
  "world/board/release-1.json", "world/board-checks.jsonl", "world/flow-questions.jsonl", "world/findings/spans.json", "world/findings/marks.json",
  "board/my-checks.jsonl", "board/export.json",
  "docs/staffing-plan.md", "docs/findings.md", "docs/life-of-a-ticket.md", "docs/status-report.md", "docs/clickup-track.md",
  ...ASSIGNMENTS.flatMap((folder) => ["README.md", "RUBRIC.md", "SUBMIT.md"].map((name) => `assignments/${folder}/${name}`)),
  "assignments/a5-direct-the-tools/PR-REVIEW.md",
  "runs/.gitkeep",
];

/** What a key looks like at the four services that this module's tools and lessons touch. */
const KEYS = [
  { service: "Anthropic", shape: /\bsk-ant-[A-Za-z0-9_-]{16,}/u },
  { service: "GitHub", shape: /\b(?:gh[oprsu]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})/u },
  { service: "ClickUp", shape: /\bpk_\d+_[A-Z0-9]{20,}/u },
  { service: "Linear", shape: /\blin_(?:api|oauth)_[A-Za-z0-9]{20,}/u },
];

describe("the student kit", () => {
  it("has every file that the blueprint of the module names", { skip: waitsForKit() }, () => {
    const missing = EXPECTED.filter((name) => !inKit(name));
    assert.deepEqual(missing, [], "missing from starter-kit/");
  });

  it("ships no key, no .env, no answers and nothing from the instructor's folder", () => {
    for (const { file, name } of kitFiles) {
      assert.doesNotMatch(name, /(^|\/)instructor(\/|$)/iu, `${name} does not belong in the kit`);
      const body = readFileSync(file, "utf8");
      for (const { service, shape } of KEYS) {
        assert.doesNotMatch(body, shape, `${name} holds something that looks like a key for ${service}`);
      }
      assert.doesNotMatch(body, /assignment-solutions|\binstructor\/|[A-Z]:\\Users\\|\/[a-z]\/Users\//u, `${name} names a folder of the instructor's computer`);
      assert.doesNotMatch(body, /[\u2013\u2014]/u, `${name} holds a long dash`);
    }
    // The build drops a file named "solution" without a word, so its presence here is a mistake to put right.
    const everything = existsSync(STARTER_KIT_DIR) ? walk(STARTER_KIT_DIR).map((file) => posixRelative(STARTER_KIT_DIR, file)) : [];
    const dropped = everything.filter((name) => /solution/iu.test(name) && !/(^|\/)\.venv\//u.test(name));
    assert.deepEqual(dropped, [], "solutions belong in instructor/");
  });

  it("keeps .env out of Git and away from Claude Code, asks before work leaves the machine, and leaves merging to the student", { skip: waitsForKit() }, () => {
    assert.match(text(".gitignore"), /^\.env$/mu);
    const settings = JSON.parse(text(".claude/settings.json")) as { permissions: Record<string, string[]> };
    const rules = (kind: string): string[] => settings.permissions[kind] ?? [];
    assert.ok(rules("deny").includes("Read(./.env)") && rules("deny").includes("Read(./.env.*)"), "deny Read(./.env) and Read(./.env.*)");
    assert.equal(settings.permissions["defaultMode"], undefined, "the kit sets no starting mode");
    for (const shell of ["Bash", "PowerShell"]) {
      const covers = (kind: string, command: string): boolean => rules(kind).some((rule) => rule.startsWith(`${shell}(${command}`));
      for (const command of ["gh pr merge", "gh pr review"]) {
        assert.ok(covers("deny", command), `deny ${command} for ${shell}`); // of gh pr review, only its --approve and -a
      }
      for (const command of ["git push", "gh pr create", "gh pr comment", "gh issue close", "gh project", "gh api"]) {
        assert.ok(covers("ask", command), `ask before ${command} for ${shell}`);
        assert.ok(!covers("allow", command), `${command} must not be allowed without asking for ${shell}`);
      }
    }
  });

  it("runs its tests on GitHub without a secret", { skip: waitsForKit() }, () => {
    assert.doesNotMatch(text(".github/workflows/tests.yml"), /secrets\./u);
  });

  it("needs no key and no package but pytest: its tools use Python's own library", { skip: waitsForKit() }, () => {
    const project = text("pyproject.toml");
    assert.match(project, /^dependencies = \[\s*\]/mu, "pyproject.toml should list no dependency");
    for (const name of [".env.example", "requirements.txt"]) {
      assert.ok(!inKit(name), `${name}: the kit needs no key and no package, so it should not look as if it did`);
    }
    const group = /^dev = \[([^\]]*)\]/mu.exec(project)?.[1] ?? "";
    assert.deepEqual([...group.matchAll(/"([a-z0-9-]+)/gu)].map((match) => match[1]), ["pytest"], "pytest is the one development dependency");
    for (const { file, name } of kitFiles.filter((entry) => entry.name.endsWith(".py"))) {
      assert.doesNotMatch(readFileSync(file, "utf8"), /_API_KEY\b|_API_TOKEN\b|\bload_dotenv\b|^\s*(?:import|from) anthropic\b/mu, `${name} should need no key`);
    }
  });

  it("keeps the folder and the heading that week 1's live steps copy into a demonstration repository", { skip: waitsForKit() }, () => {
    const memory = text("CLAUDE.md");
    assert.ok(memory.split("\n").length <= 80, "CLAUDE.md is read in every session: keep it under 80 lines");
    const part = /^## Agent skills\n([\s\S]*?)(?=^## )/mu.exec(memory)?.[1] ?? "";
    assert.deepEqual([...part.matchAll(/^### (.+)$/gmu)].map((match) => match[1]), ["Issue tracker", "Triage labels", "Domain docs"]);
    for (const [name] of part.matchAll(/docs\/agents\/[a-z-]+\.md/gu)) {
      assert.ok(inKit(name), `CLAUDE.md names ${name}, which does not exist`);
    }
    assert.equal([...part.matchAll(/See `docs\/agents\/[a-z-]+\.md`\./gu)].length, 3, "each of the three parts says which file to see");
  });

  it("shows, on its three pages about tickets, how a person's ticket names the person", { skip: waitsForKit() }, () => {
    for (const name of ["README.md", "CLAUDE.md", "docs/agents/issue-tracker.md"]) {
      assert.match(text(name), /person \(Rahel\)/u, name);
    }
    assert.match(text("README.md"), /^```\nQE-\d+: .+\n\nWorker: person \(Rahel\)\nReviewer: /mu, "the README's sample ticket");
  });

  it("says, in every README, that the company is invented", () => {
    const readmes = kitFiles.filter(({ name }) => /(^|\/)README\.md$/u.test(name));
    if (waitsForKit() === false) {
      assert.ok(readmes.length >= 2 + ASSIGNMENTS.length, "expected the kit's README, the world's and one per assignment");
    }
    for (const { file, name } of readmes) {
      assert.match(readFileSync(file, "utf8"), /invented/iu, `${name} should say that the company is invented`);
    }
  });

  it("names, in its documents, only scripts that exist", { skip: waitsForKit() }, () => {
    for (const { file, name } of kitFiles.filter((entry) => entry.name.endsWith(".md"))) {
      for (const [script] of readFileSync(file, "utf8").matchAll(/\b(?:scripts|tools|tests|pmkit)\/(?:[a-z0-9_]+\/)*[a-z0-9_]+\.py\b/gu)) {
        assert.ok(inKit(script), `${name} names ${script}, which does not exist`);
      }
    }
  });

  it("is what the download holds, and nothing that running the kit leaves behind", () => {
    const zip = join(SITE_DIR, STARTER_KIT_ZIP);
    assert.ok(existsSync(zip), "run npm run build first");
    const entries = Object.keys(unzipSync(new Uint8Array(readFileSync(zip))));
    const expected = kitFiles.map(({ name }) => `${STARTER_KIT_FOLDER_IN_ZIP}/${name}`);
    assert.deepEqual([...entries].sort(), expected.sort(), "the kit has changed since the last build: run npm run build again");
  });

  it("keeps its hidden files and its empty runs folder in the download", { skip: waitsForKit() }, () => {
    const entries = Object.keys(unzipSync(new Uint8Array(readFileSync(join(SITE_DIR, STARTER_KIT_ZIP)))));
    for (const name of [".gitignore", ".claude/settings.json", ".github/workflows/tests.yml", "board/export.json", "runs/.gitkeep"]) {
      assert.ok(entries.includes(`${STARTER_KIT_FOLDER_IN_ZIP}/${name}`), `the zip is missing ${name}`);
    }
  });
});

describe("what the download leaves out", () => {
  it("drops secrets, answers and generated files, and keeps the empty runs folder and the empty export", () => {
    for (const name of [
      ".env", ".env.local", ".claude/settings.local.json", "runs/audit-1.txt", "runs/notes/.gitkeep", "out/report.md", ".venv/pyvenv.cfg",
      "tests/__pycache__/a.pyc", ".pytest_cache/README.md", ".ruff_cache/x", "pmkit.egg-info/PKG-INFO", "docs/SOLUTION.md", "a1-solution/plan.md",
    ]) {
      assert.ok(staysOutOfKit(name), `${name} must not ship`);
    }
    for (const name of ["runs/.gitkeep", "board/export.json", "board/my-checks.jsonl", "world/board/release-1.json", ".claude/settings.json", ".env.example"]) {
      assert.ok(!staysOutOfKit(name), `${name} must ship`);
    }
  });
});

describe("the four templates", () => {
  /** The headings are the contract between the hand-in check, the assignments' steps and the marking sheet. */
  const HEADINGS: Record<string, string[]> = {
    "docs/staffing-plan.md": [
      "1. What the release delivers", "2. The routing rule", "3. Ready and done", "4. Limits, and the review arithmetic", "5. Order",
      "6. What the board I inherit tells me", "7. Risks, and questions for the team",
    ],
    "docs/life-of-a-ticket.md": [
      "1. The steps and their gates", "2. Who moves a status", "3. Review, by risk tier", "4. From a finding to a ticket",
      "5. The measures, defined", "6. What the weekly report must show",
    ],
    "docs/status-report.md": [
      "1. In one paragraph", "2. Done, with evidence", "3. Waiting, and on whom", "4. The numbers, and what they hide",
      "5. Risks, and what I am doing about each", "6. The ask",
    ],
    "docs/findings.md": [
      "Week 1: the audit of my board", "The finding I sent back", "What the audit cannot see", "Week 2: the answers run",
      "The figure I checked by hand", "The finding I sent back", "What the report cannot show",
    ],
  };

  for (const [name, headings] of Object.entries(HEADINGS)) {
    it(`${name} keeps its headings, and ships as blanks`, { skip: waitsForPart(name) }, () => {
      const body = text(name);
      assert.deepEqual([...body.matchAll(/^#{2,3} (.+)$/gmu)].map((match) => match[1]?.trim()), headings);
      // A blank is the word TODO: here it is the student's to fill, so the rule about unfinished markers is for the site's pages only.
      assert.ok(/\bTODO\b/u.test(body), `${name} has no blank left: has it been filled in?`);
    });
  }
});

const STATUSES = ["backlog", "ready", "in_progress", "in_review", "done"];
const WORKER_KINDS = ["person", "agent-attended", "agent-unattended"];
const TRIAGE_LABELS = ["needs-triage", "needs-info", "ready-for-agent", "ready-for-human", "wontfix"];
const RISKS = ["low", "medium", "high"];
const FIELDS = [
  "status", "labels", "size", "risk", "worker_kind", "source", "parent", "text", "criteria_count", "has_accountable_person",
  "reviewer_is_person", "reviewer_is_worker", "reviewer_may_approve", "label_matches_worker", "blockers_open", "evidence_count",
  "agent_usd", "days_since_event",
];
const OPERATORS = ["equals", "in", "not_in", "has", "contains_any", "at_least", "at_most", "is"];
const BUILTINS = ["no_dependency_cycle", "review_minutes_within_hours", "review_queue_within_limit", "every_deliverable_has_tickets"];
const MEASURES = ["time_in_status", "cycle_time", "lead_time", "review_wait", "rework", "cost_usd", "cost_person_minutes", "throughput", "summary"];

/** A key that does not apply to a ticket is left out of the file, never written as null. */
interface Ticket {
  id: string;
  status: string;
  labels: string[];
  worker_kind?: string;
  size?: string;
  risk?: string;
  parent?: string;
}
interface HistoryEvent {
  ticket: string;
  at: string;
  kind: string;
  from?: string;
  to?: string;
}
interface Board {
  project: string;
  exported_at: string;
  statuses: string[];
  deliverables: { id: string; title: string }[];
  tickets: Ticket[];
  events: HistoryEvent[];
}
interface BoardCheck {
  id: string;
  category: string;
  claim: string;
  source: string;
  evidence: string;
  kind: string;
  builtin?: string;
  where?: Record<string, unknown>[];
  must?: Record<string, unknown>[];
}
interface FlowQuestion {
  id: string;
  question: string;
  measure: string;
  of: string;
  expect: Record<string, unknown>;
  evidence: string[];
}

const json = <T>(name: string): T => JSON.parse(text(name)) as T;
/** One JSON object a line. The kit's own reader knows no comments, so a line that starts with # or // fails here too. */
const lines = <T>(name: string): T[] => text(name).split("\n").filter((line) => line.trim() !== "").map((line) => JSON.parse(line) as T);
const oneLine = (body: string): string => body.replace(/\s+/gu, " ").trim();

/** A check must be one that the audit can run, and must quote words that are really in the document it names. */
function checkBoardCheck(check: BoardCheck): void {
  const { id } = check;
  assert.ok(check.claim.length > 10 && check.category.length > 0, `${id}: a claim and a category`);
  const document = `world/${check.source.split("#")[0]}`;
  assert.ok(inKit(document), `${id} rests on ${document}, which does not exist`);
  assert.ok(check.evidence.length > 0 && oneLine(text(document)).includes(oneLine(check.evidence)), `${id}: ${document} does not say "${check.evidence}"`);
  if (check.kind === "builtin") {
    assert.ok(BUILTINS.includes(check.builtin ?? ""), `${id}: there is no builtin "${check.builtin}"`);
    return;
  }
  assert.equal(check.kind, "rule", `${id}: kind is rule or builtin`);
  assert.ok((check.must ?? []).length > 0, `${id} must hold something, or it can never fail`);
  for (const condition of [...(check.where ?? []), ...(check.must ?? [])]) {
    const { field, ...rest } = condition;
    assert.ok(FIELDS.includes(String(field)), `${id}: a ticket has no field "${String(field)}"`);
    const operators = Object.keys(rest);
    assert.ok(operators.length === 1 && OPERATORS.includes(operators[0] ?? ""), `${id}: one operator for ${String(field)}, found ${operators.join(", ")}`);
  }
}

describe("the invented company", { skip: waitsForPart("world/README.md") }, () => {
  it("has a team of people and agents, and no agent that may approve", () => {
    const { workers } = json<{ workers: { id: string; kind: string; agent_kind?: string; may_approve: string[] }[] }>("world/team.json");
    assert.equal(new Set(workers.map(({ id }) => id)).size, workers.length, "an id is used twice");
    for (const { id, kind, agent_kind: agentKind, may_approve: mayApprove } of workers) {
      assert.ok(kind === "person" || kind === "agent", `${id}: kind`);
      assert.ok(mayApprove.every((risk) => RISKS.includes(risk)), `${id}: may_approve holds risk tiers`);
      if (kind === "agent") {
        assert.deepEqual(mayApprove, [], `${id} is an agent and approves nothing`);
        assert.ok(["attended", "unattended", "review"].includes(agentKind ?? ""), `${id}: agent_kind`);
      }
    }
    assert.ok(workers.some(({ may_approve: mayApprove }) => mayApprove.includes("high")), "somebody may approve a high-risk ticket");
  });

  it("has a board of about 30 tickets, whose events name tickets that are on it", () => {
    const board = json<Board>("world/board/release-1.json");
    assert.deepEqual(board.statuses, STATUSES);
    assert.ok(board.tickets.length >= 26 && board.tickets.length <= 34, `found ${board.tickets.length} tickets`);
    const ids = new Set(board.tickets.map(({ id }) => id));
    assert.equal(ids.size, board.tickets.length, "a ticket's id is used twice");
    assert.doesNotMatch(text("world/board/release-1.json"), /:\s*null\b/u, "a key that does not apply is left out, never written as null");
    const isOne = (value: string | undefined, allowed: string[]): boolean => value === undefined || allowed.includes(value);
    for (const ticket of board.tickets) {
      assert.ok(STATUSES.includes(ticket.status), `${ticket.id}: status ${ticket.status}`);
      assert.ok(isOne(ticket.worker_kind, WORKER_KINDS), `${ticket.id}: worker_kind ${ticket.worker_kind}`);
      assert.ok(isOne(ticket.size, ["S", "M", "L"]) && isOne(ticket.risk, RISKS), `${ticket.id}: size ${ticket.size}, risk ${ticket.risk}`);
      assert.ok(ticket.labels.every((label) => TRIAGE_LABELS.includes(label)), `${ticket.id}: labels ${ticket.labels.join(", ")}`);
      assert.ok(isOne(ticket.parent, board.deliverables.map(({ id }) => id)), `${ticket.id}: parent ${ticket.parent}`);
    }
    assert.ok(board.events.length >= 200, `found ${board.events.length} events`);
    for (const event of board.events) {
      const where = `${event.ticket} at ${event.at}`;
      assert.ok(ids.has(event.ticket), `${where}: no such ticket`);
      assert.match(event.at, /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:\d{2}|Z)$/u, `${where}: a time carries its offset`);
      assert.ok(["status", "work", "review", "comment", "evidence"].includes(event.kind), `${where}: kind ${event.kind}`);
      if (event.kind === "status") {
        assert.ok(STATUSES.includes(event.from ?? "") && STATUSES.includes(event.to ?? ""), `${where}: from and to are statuses`);
      }
      assert.ok(Date.parse(event.at) <= Date.parse(board.exported_at), `${where}: after the export`);
    }
    // The tools must sort the events before they measure anything, so the file must not do it for them.
    const times = board.events.map(({ at }) => Date.parse(at));
    assert.ok(times.some((time, place) => place > 0 && time < (times[place - 1] ?? 0)), "the events should not be in order of time");
  });

  it("has a release whose six deliverables are the brief's, and whose carried-over tickets are on the board", () => {
    const release = json<{ deliverables: { id: string; title: string }[]; carried_over: string[] }>("world/release-2.json");
    assert.deepEqual(release.deliverables.map(({ id }) => id), ["D1", "D2", "D3", "D4", "D5", "D6"]);
    const brief = oneLine(text("world/release-2-brief.md"));
    for (const { id, title } of release.deliverables) {
      assert.ok(brief.includes(title), `the brief does not name ${id}, "${title}"`);
    }
    const board = json<Board>("world/board/release-1.json");
    assert.equal(release.carried_over.length, 5);
    for (const id of release.carried_over) {
      assert.ok(board.tickets.some((ticket) => ticket.id === id), `${id} is not on the release 1 board`);
      assert.ok(brief.includes(id), `the brief does not name ${id}`);
    }
  });

  it("has fourteen board checks that the audit can run, each resting on words of the document it names", () => {
    const checks = lines<BoardCheck>("world/board-checks.jsonl");
    assert.deepEqual(checks.map(({ id }) => id), Array.from({ length: 14 }, (_, place) => `c${String(place + 1).padStart(2, "0")}`));
    checks.forEach(checkBoardCheck);
    assert.deepEqual([...new Set(checks.flatMap(({ builtin }) => builtin ?? []))].sort(), [...BUILTINS].sort(), "each builtin is used");
  });

  it("starts the student's own checks with a worked example that passes the same rules", { skip: waitsForKit() }, () => {
    const mine = lines<BoardCheck>("board/my-checks.jsonl");
    assert.equal(mine.length, 1, "one worked example, and the student writes the rest");
    mine.forEach(checkBoardCheck);
    const shipped = new Set(lines<BoardCheck>("world/board-checks.jsonl").map(({ id }) => id));
    assert.ok(mine.every(({ id }) => !shipped.has(id)), "the example's id is one of the shipped checks'");
  });

  it("starts the student's export as an empty board that says which script writes it", { skip: waitsForKit() }, () => {
    const board = json<Board>("board/export.json");
    assert.match(board.project, /scripts\/export_board\.py/u);
    assert.deepEqual(board.statuses, STATUSES);
    assert.deepEqual([board.tickets.length, board.events.length], [0, 0]);
    // Without its deliverables, a board with nothing on it passes every check of the audit.
    const release = json<{ deliverables: { id: string; title: string }[] }>("world/release-2.json");
    assert.deepEqual(board.deliverables, release.deliverables);
  });

  it("has twelve questions about the board's history, whose evidence is in the board's file", () => {
    const questions = lines<FlowQuestion>("world/flow-questions.jsonl");
    assert.deepEqual(questions.map(({ id }) => id), Array.from({ length: 12 }, (_, place) => `f${String(place + 1).padStart(2, "0")}`));
    const file = text("world/board/release-1.json");
    const ids = new Set(json<Board>("world/board/release-1.json").tickets.map(({ id }) => id));
    for (const { id, question, measure, of, expect, evidence } of questions) {
      assert.match(question, /\?$/u, `${id}: a question ends with a question mark`);
      assert.ok(MEASURES.includes(measure), `${id}: there is no measure "${measure}"`);
      assert.ok(ids.has(of) || /^\d{4}-W\d{2}$/u.test(of), `${id}: "${of}" is no ticket and no week`);
      assert.ok(Object.keys(expect).length > 0, `${id} needs an expected answer`);
      assert.ok(evidence.length > 0, `${id} needs evidence, or nobody can check it by hand`);
      for (const line of evidence) {
        assert.ok(file.includes(line), `${id}: the board's file does not hold ${line}`);
      }
    }
  });

  it("has an export of traces in which people and other annotators marked some answers as failing", () => {
    const spans = json<{ name: string; context: { trace_id: string; span_id: string } }[]>("world/findings/spans.json");
    const marks = json<{ span_id: string; annotator_kind: string; result: { label: string } }[]>("world/findings/marks.json");
    const known = new Set(spans.map(({ context }) => context.span_id));
    assert.equal(known.size, spans.length, "a span's id is used twice");
    for (const { span_id: span, annotator_kind: kind, result } of marks) {
      assert.ok(known.has(span), `a mark names span ${span}, which is not in spans.json`);
      assert.ok(["HUMAN", "CODE", "LLM"].includes(kind), `span ${span}: annotator_kind ${kind}`);
      assert.ok(["pass", "fail"].includes(result.label), `span ${span}: label ${result.label}`);
    }
    const failsBy = (person: boolean): number => marks.filter(({ annotator_kind: kind, result }) => (kind === "HUMAN") === person && result.label === "fail").length;
    assert.ok(failsBy(true) > 0, "at least one answer that a person marked as failing");
    assert.ok(failsBy(false) > 0, "at least one answer that code or a model marked as failing");
  });
});

function hasUv(): boolean {
  return spawnSync("uv", ["--version"], { encoding: "utf8" }).status === 0;
}

const needsUv = waitsForKit() !== false ? waitsForKit() : hasUv() ? false : "uv was not found";

describe("the kit's own tests", { skip: needsUv }, () => {
  let made = "";
  /** The folder for all of it. Made when a test first needs it, so that a run that picks other tests leaves none behind. */
  const work = (): string => (made ||= mkdtempSync(join(tmpdir(), "apm-kit-")));
  after(() => {
    if (made !== "") {
      rmSync(made, { recursive: true, force: true });
    }
  });

  /** Copy a project to a temporary folder, without what running it leaves behind, and run a command there. */
  function run(source: string, name: string, command: string[]): { status: number | null; output: string } {
    const folder = join(work(), name);
    if (!existsSync(folder)) {
      cpSync(source, folder, { recursive: true, filter: (path) => path === source || !/[\\/](?:\.venv|__pycache__|\.pytest_cache|\.env)$/u.test(path) });
    }
    // The kit's tests must hold with nobody signed in to GitHub, so `gh` gets an empty settings folder and no token.
    const signedOut = join(work(), "gh-signed-out");
    mkdirSync(signedOut, { recursive: true });
    const env: NodeJS.ProcessEnv = {
      ...process.env,
      PYTHONDONTWRITEBYTECODE: "1",
      PYTHONUTF8: "1",
      GH_CONFIG_DIR: signedOut,
      // One environment for every run, outside the folders under test.
      UV_PROJECT_ENVIRONMENT: join(work(), "environment"),
    };
    for (const token of ["GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN"]) {
      delete env[token];
    }
    const result = spawnSync("uv", ["run", "--frozen", ...command], { cwd: folder, encoding: "utf8", env });
    return { status: result.status, output: `${result.stdout}${result.stderr}`.slice(-4000) };
  }
  // --basetemp keeps pytest's own temporary files in the folder that is deleted at the end.
  const pytest = (source: string, name: string, files: string[]): { status: number | null; output: string } =>
    run(source, name, ["pytest", "-q", "-p", "no:cacheprovider", "--basetemp", join(work(), "pytest"), ...files.map((file) => `tests/${file}`)]);

  it("the untouched kit passes the tests that check the kit itself", () => {
    // Every test file but the three of the tickets, the ones with more than the blueprint lists included.
    const own = readdirSync(join(STARTER_KIT_DIR, "tests")).filter((name) => /^test_.*\.py$/u.test(name) && !(TICKET_TESTS as readonly string[]).includes(name));
    const { status, output } = pytest(STARTER_KIT_DIR, "kit", own);
    assert.equal(status, 0, output);
  });

  for (const file of TICKET_TESTS) {
    it(`the untouched kit fails ${file}, because that ticket is still to be built`, () => {
      const { status, output } = pytest(STARTER_KIT_DIR, "kit", [file]);
      // 1 means that the tests ran and some failed; 2 to 5 mean that pytest could not run them.
      assert.equal(status, 1, output);
    });
  }

  it("what GitHub runs on a pull request passes on the untouched kit, so that a pull request of week 1 is green", () => {
    assert.match(text(".github/workflows/tests.yml"), /run: uv run python tools\/check\.py tests$/mu);
    const { status, output } = run(STARTER_KIT_DIR, "kit", ["python", "tools/check.py", "tests"]);
    assert.equal(status, 0, output);
    assert.equal([...output.matchAll(/^\[NOTE\] {2}ticket \d.*: not started/gmu)].length, 3, output);
  });

  it("the untouched kit does not pass its own hand-in check, for any of the six assignments", () => {
    for (const folder of ASSIGNMENTS) {
      const { status, output } = run(STARTER_KIT_DIR, "kit", ["python", "tools/check.py", folder.slice(0, 2), "--offline"]);
      assert.equal(status, 1, `${folder}: ${output}`);
      assert.doesNotMatch(output, /Traceback/u, `${folder}: the check should end with a message and not with a crash`);
    }
  });

  it("the reference build passes every test", { skip: existsSync(REFERENCE) ? false : "the reference build is instructor material" }, () => {
    const { status, output } = pytest(REFERENCE, "reference", []);
    assert.equal(status, 0, output);
  });
});
