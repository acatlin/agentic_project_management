# Notes

Working notes for whoever teaches from, or extends, this workspace. See `MISSION.md` for the why.

## Who the learners are

- Graduate students in data science on a course in agentic coding. Claude Code writes all the code; they
  specify, direct and check. They see code to understand it, never to write it.
- They arrive with Claude Code signed in with a subscription, a GitHub account and the `gh` command line,
  git, Python and `uv`, the Pocock skills, and the habit of issue, branch and pull request.
- They have never planned work for anyone but themselves, used a project board, sized or routed a ticket,
  limited work in progress, read a measure of flow, written a status report, or seen a trace.
- The site is written to the student ("you"). Instructor-only material lives in `instructor/`, which Git
  ignores and which is never published.

## Teaching decisions

- **One argument.** Agents make building cheap and leave checking as dear as ever, so a project with agents
  in it is managed by what waits for a person. Every part of the module comes back to that: routing, the
  limit on review, evidence before done, and measures of waiting rather than of output.
- **A person answers for every ticket.** An agent can be responsible for building and is never accountable.
  No page says otherwise, and no page says that an agent owns a ticket.
- **The routing words are the skills' own.** `ready-for-agent` marks an unattended agent's ticket and nothing
  else. A ticket that a person builds, alone or with an attended agent, carries `ready-for-human`, and its
  `Worker` line says which of the two.
- **Nothing new to install, no key, no cost.** Nothing that students build here calls a model. Phoenix appears
  in the demonstrations, and in the kit as exported files.
- **Failures are data.** Board checks and flow questions are files of claims with their evidence. Some of them
  are wrong on purpose, because sorting out a wrong check is part of the homework.
- **Durations are hours by the clock.** They are simple, and what they hide, a weekend for example, is
  something to teach.
- **Separate problems.** The lessons use Saltmere Ferries, the assignments Quillon Espresso, the
  demonstrations Velorie Cycles, and the tutor's practice cases sixteen other invented businesses, so that
  seeing one worked never gives away another.
- **Verified and dated.** What a tracker offers its agents changes from month to month. Every fact about a
  product says the day it was read. The comparison of the three trackers stands on lesson 5,
  `reference/trackers.html`, `reference/integration.html` and the cheat sheet. The glossary says what staffs
  each kind of agent and gives the trackers' own words. Another lesson states a fact about GitHub or Claude
  Code only where a gate, a limit or a rule rests on it, as lessons 6, 7 and 10 do. When something moves, read
  the product's page again before you edit.
- **Retrieval over re-reading.** Each lesson ends with a quiz whose last two questions come from earlier
  lessons (in lesson 1, from the course's first week), and has one exercise where the learner writes before
  seeing a worked answer.

## Conventions

- Lessons: `lessons/000N-dash-case.html`, ten of them, five a week. A lesson is 900 to 1,100 words all told
  and is labelled about 10 minutes. `instructor/tools/lesson_minutes.py` measures it and reads the label from
  the eyebrow, whose form a test fixes: `Lesson N of 10 · week W · about M minutes`.
- The progress bar on a lesson shows the week's five lessons, not all ten, because ten of the stylesheet's
  bars are wider than a phone.
- Shared look: `assets/css/course.css`, the same design system as the sibling sites. No inline `<style>` and
  no `style=""` attributes. A class that the stylesheet does not have fails a test.
- Interactive pieces are TypeScript in `src/`, bundled to one script so that pages open from disk.
- What a visitor's browser remembers is stored under the prefix `apm:`. Each sibling site has its own,
  because sites under one GitHub Pages account share a browser's storage.
- The navigation is the same six links on every page. Change it everywhere or nowhere. The two long
  reference pages, `trackers.html` and `integration.html`, are not in it: the home page, the cheat sheet and
  lessons 5 and 6 link them, and a test holds those links.
- British spelling in running text; quotations keep the spelling of the original. No long dashes.
- `TODO` in a page means that the page is unfinished, and a test names the page. "Todo", spelt so, is the
  name of a status in GitHub Projects and in Linear, and passes. In the kit's templates `TODO` is a blank for
  the student to fill, so the test does not look there.
- One glossary. Terms follow `reference/glossary.html` everywhere. A new term needs an entry there and a line
  in the list in `tests/content.test.ts`. Assignee, delegate and Status field are the trackers' words: the
  glossary explains them, and no page uses them as the module's own.
- Invented people have first names only. Every page that uses an invented company says so.
- No page names an instructor, an institution or a course. `tests/content.test.ts` checks for private names
  by their fingerprints, and a comment there shows how to add one.

## The kit

- `starter-kit/` is zipped into `downloads/apm-kit.zip` by the build. What stays out of the zip is one list,
  `staysOutOfKit` in `scripts/site-files.ts`: a real `.env`, a person's own Claude Code settings, runs,
  environments, caches, and anything named a solution. `board/export.json` goes in, as an empty board.
- The kit counts as built when its `README.md` and its `pyproject.toml` are there. Until then the tests that
  need it are skipped with a message. On GitHub they are never skipped, so a site without its kit cannot be
  published.
- `tests/kit.test.ts` runs the kit in a temporary folder, with nobody signed in to GitHub. The kit as it ships
  fails the tests of each ticket; the finished build in `instructor/assignment-solutions/reference/` passes
  them all. Without `uv` all of them are skipped; without that folder, which is not in the public repository,
  only the last.
- Each rubric is a Markdown table in the kit, one row a line: `| **Name of the line** | Met when ... |`, three
  to five rows. `assignments.html` shows the same lines in the same order, in tables with the ids `rubric-a1`
  to `rubric-a6`, and a test compares both columns, word for word.

## Where the tooling came from

This site follows its sibling on building a first RAG chatbot, file for file.

| Files | What was done |
| --- | --- |
| `assets/css/course.css`, `assets/fonts/`, `src/quiz-ui.ts`, `scripts/check-site.ts`, `scripts/check-links.ts`, `scripts/serve.ts`, `tests/quiz-core.test.ts`, `tsconfig.json`, `.htmlvalidate.json`, `.gitattributes`, `.github/workflows/links.yml` | Copied unchanged. Mend a fault in the sibling too |
| `src/main.ts`, `src/quiz-core.ts`, `src/widgets.ts`, `tests/quiz-ui.test.ts` | Only the storage prefix changed, to `apm:` |
| `scripts/build.ts`, `scripts/site-files.ts`, `package.json`, `.gitignore`, `.github/workflows/ci.yml` | Names, what stays out of the kit, and a message while the kit is unfinished |
| `tests/content.test.ts` | This module's counts, names, companies, navigation and glossary. New: the exact list of pages, the form of a lesson's eyebrow, four to six sections, the ten cards on the home page, the links to the two long reference pages, where each company may appear, and whose words the trackers' words are. The test for unfinished markers now names every unfinished page and not only the first, and refuses links to `.example` addresses |
| `tests/kit.test.ts` | Rewritten for this kit. The points at its top are for the kit's builder to confirm |

Tests of the sibling's that are gone, because they have nothing to act on here:

| Test | Why it went | What stands in its place |
| --- | --- | --- |
| The embedding model's files are left out of the checks on wording (`isModelData`) | This kit ships no model | Nothing |
| The kit has an `.env.example` and its settings protect an API key | This kit needs no key | `.env` is still ignored and still closed to Claude Code. A new test says that no file of the kit asks for a key |
| The help centre has about 48 articles with the right front matter, which refer only to articles that exist | This kit has no help centre | The board's tickets, events and statuses are well formed, and the release's deliverables are the brief's |
| Golden questions are well formed, and their evidence is in the articles they cite | This kit has no golden questions | Each board check quotes its document, and each flow question quotes the board's file |
| The Python tests run without `ANTHROPIC_API_KEY` | Nothing reads it | The Python tests run with nobody signed in to GitHub |

## Adding a lesson

Copy a finished lesson. Keep: the progress bar, eyebrow, one `h1`, lede, the win box, four to six sections
with ids, an in-your-language box, one reveal exercise, the source box, the tutor box, a quiz of six
questions, the meta line, the pager. Then:

1. Give the quiz and its questions new ids: `lesson-N`, `lN-q1` and so on.
2. Point both neighbours' pagers at it, and mark its place in the progress bar.
3. Add it to the cards and the wins on `index.html`, with its `data-quiz-id`.
4. Add its file name to `LESSONS` in `tests/content.test.ts`. A week holds five lessons there
   (`LESSONS_A_WEEK`), so a sixth in one week needs that rule changed as well.
5. Run `npm run check`.

## What a push would do

Nothing has been pushed, and this folder has no remote.

- **A pull request** runs the checks in `.github/workflows/ci.yml` and publishes nothing.
- **A push to `main`** runs the same checks and then, if they pass, publishes `_site/` to GitHub Pages, where
  anybody can read it. That needs one setting, made once: Settings, Pages, Source, GitHub Actions. Until it is
  made the deploy job fails, and nothing is published.
- **To keep `main` from publishing,** give the `deploy` job the line `if: false`, or leave the Pages setting
  unmade.
- `links.yml` checks the outside links on its own schedule, and changes nothing.
