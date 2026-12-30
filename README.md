# Agentic project management

A two-week module for graduate students who direct a coding agent and have never managed a project:
ten short lessons, six assignments on one invented company, an AI tutor prompt for sixteen concepts,
a comparison of three trackers, and an annotated list of sources.

**The site:** `https://YOUR-NAME.github.io/agentic_project_management/`, once it is published from an
account of that name.

The module's argument, in one line: agents make building cheap and leave checking as dear as ever, so
a project with agents in it is managed by what waits for a person. Route each ticket by what it would
cost to be wrong, limit the work that waits for review, and close nothing without evidence.

- **Week 1, plan and staff the work.** Before anyone starts, every ticket has a worker, a reviewer, an
  order and a proof.
- **Week 2, run and measure the work.** A ticket is done when its evidence says so, and a team of
  people and agents is measured by what waits for a person, not by what the agents produce.

## What is here

| Path | What it is |
| --- | --- |
| `index.html` | Home page: who the module is for, what it needs, the ten wins, how the two weeks run and where the hours go |
| `lessons/` | Ten lessons, five a week. Each has one win, cited sources, an exercise where you write before you see an answer, and a quiz |
| `assignments.html` | Six assignments on one invented company, specify, direct and check in each week, with their rubrics |
| `starter-kit/` | The folder students work in: the invented company's brief, team, policies and board, the tools that audit and measure a board, with the parts for three tickets left open, templates, a hand-in check, and rules for Claude Code |
| `tutor.html` | A prompt that turns an AI assistant into a tutor for one of sixteen concepts |
| `resources.html` | The sources behind the module, with a note on how far to trust each |
| `reference/` | A glossary, a one-page cheat sheet, a comparison of GitHub, Linear and ClickUp for work with agents, a page on how four tools fit around one ticket, and a page on what the module leaves out |
| `assets/`, `src/` | One shared stylesheet, and the TypeScript behind the quizzes and exercises |
| `scripts/`, `tests/` | The build, the checks on links, and the rules that every page and the kit must meet |
| `MISSION.md`, `RESOURCES.md`, `NOTES.md`, `learning-records/` | The teaching workspace: why the module exists, its sources, and how to extend it |

The worked solutions, the finished tools, the slides for the two class meetings, the demonstration
scripts and the research notes are not in this repository. They stay in `instructor/`, which Git
ignores.

## For students

Start at the site. The assignments page has the kit as a download. Unpack it, make the folder a
repository of your own, and follow its `README.md`.

Three rules hold throughout:

1. A person answers for every ticket. An agent may build it, and may comment on it. It never approves
   and never merges.
2. Claude Code writes the code. You write the plan, route the tickets, read each pull request against
   its acceptance criteria, and decide what is merged.
3. A ticket is done when its evidence is linked and a person has closed it. That somebody says so, or
   that an agent says so, is not evidence.

The kit needs Claude Code signed in with a subscription, Git, the GitHub command line (`gh`) signed in,
and `uv`, which fetches the right Python. It uses Matt Pocock's skills, the plugin `mattpocock-skills`.
It needs no key and calls no model.

## Building and testing

Needs Node 24 or later. The kit's own tests also need `uv`; without it they are skipped.

```sh
npm ci
npm run check        # type-check, build, unit and content tests, HTML validation, internal links
npm run serve        # the built site at http://localhost:4173
npm run check:links  # every external link (slow; run before a release)
```

`npm run check` stops at the first step that fails. While pages are being written, run the five steps one
by one: `npm run typecheck`, `npm run build`, `npm test`, `npm run lint:html`, `npm run check:site`.

What the tests hold in place:

- the site has exactly the pages it should, and every lesson states its one win, has four to six
  sections, cites at least five sources, recommends what to read next, points to the tutor, ends with a
  quiz of six questions, and links to the glossary and its neighbours;
- every quiz question has options with the same number of words and nearly the same length;
- the navigation is identical on every page, and every internal link and anchor resolves;
- the rubrics on the assignments page match the ones in the kit, line for line;
- the glossary defines the module's terms and no others, in two sentences at most;
- each invented company appears only on the pages where it belongs, and those pages say it is invented;
- `resources.html` and `RESOURCES.md` list the same sources;
- the kit ships no `.env`, no key and no solutions; every check on its board, and every question about the
  board's history, rests on words that are really in the kit's files;
- the kit's tests fail on the kit as it ships, ticket by ticket, and pass on the finished build (the second
  half runs only where the instructor's folder is);
- no public file holds a name on the test's private list, a home folder or a real email address, and no
  page holds an unfinished marker.

GitHub Actions runs the same checks on each pull request and publishes the site from `main`. It needs
no secret, but the site can be published only after one setting is made, once: in the repository's
**Settings**, **Pages**, under "Build and deployment", "Source", select **GitHub Actions**. Nothing is
published yet.

## Versions

Written on 29 December 2026 with Node 24.15, TypeScript 7.0 and uv 0.11.28. The packages that build the site
are pinned in `package-lock.json`, and the kit's in `starter-kit/uv.lock`.

## Sources

A claim about a product or a study has its source beside it, and a fact about a product says the day it
was read. The Resources page lists the main sources, each with a note on how far to trust it. The
companies, people, tickets and figures in the examples are invented, and each page says so.

## Reuse

No open licence has been applied yet. Until one is, please link to the site rather than copying it.
The design system is shared with the module's sibling sites.
