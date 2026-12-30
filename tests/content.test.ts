/**
 * Rules that every published page must meet. These run in CI, so a lesson
 * that forgets its primary source, or a quiz whose answer options give the
 * game away by their length, cannot be merged.
 */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { describe, it } from "node:test";
import { JSDOM } from "jsdom";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { basename, join } from "node:path";
import { lintQuiz, parseQuiz, type QuizData } from "../src/quiz-core.ts";
import { ROOT, STARTER_KIT_DIR, posixRelative, sourcePages, staysOutOfKit, waitsForKit, walk } from "../scripts/site-files.ts";

/** The ten lessons, five a week, in the order in which they are read. */
const LESSONS = [
  "0001-two-kinds-of-worker.html",
  "0002-break-the-work-down.html",
  "0003-route-each-ticket.html",
  "0004-a-board-that-says-who-acts.html",
  "0005-three-trackers.html",
  "0006-the-life-of-a-ticket.html",
  "0007-review-is-the-work.html",
  "0008-findings-become-tickets.html",
  "0009-measure-the-flow.html",
  "0010-people-in-the-loop.html",
];
const LESSONS_A_WEEK = 5;

/** Every page of the site. A page that is added, renamed or dropped changes here too. */
const PAGES = [
  "index.html",
  "assignments.html",
  "tutor.html",
  "resources.html",
  ...LESSONS.map((name) => `lessons/${name}`),
  "reference/cheat-sheet.html",
  "reference/glossary.html",
  "reference/integration.html",
  "reference/looking-ahead.html",
  "reference/trackers.html",
];

/** The three invented companies' people. Lessons use Saltmere's alone; the tutor's practice cases use none. */
const QUILLON_PEOPLE = ["Ines", "Rahel", "Tobias", "Linh", "Oskar", "Petra"];
const VELORIE_PEOPLE = ["Marit", "Sunita", "Callum"];
const SALTMERE_PEOPLE = ["Greta", "Bashir", "Yolanda", "Mateo", "Noor"];
const namedIn = (words: string, people: string[]): string[] => people.filter((name) => new RegExp(`\\b${name}\\b`, "u").test(words));

const pages = sourcePages().map((file) => {
  const html = readFileSync(file, "utf8");
  return { file, name: posixRelative(ROOT, file), html, document: new JSDOM(html).window.document };
});

const lessons = pages.filter((page) => page.name.startsWith("lessons/"));

/** Every text file that a visitor to the site or to the repository can read; lock files and font licences left out. */
const publicFiles = (() => {
  const files = readdirSync(ROOT, { withFileTypes: true })
    .filter((entry) => entry.isFile() && !/^package-lock\.json$|\.docx$|^\.env/u.test(entry.name))
    .map((entry) => join(ROOT, entry.name));
  for (const dir of ["lessons", "reference", "src", "scripts", "tests", "learning-records", ".github", ".claude", "assets/css"]) {
    if (existsSync(join(ROOT, dir))) {
      files.push(...walk(join(ROOT, dir)));
    }
  }
  if (existsSync(STARTER_KIT_DIR)) {
    files.push(
      ...walk(STARTER_KIT_DIR).filter((file) => {
        const name = posixRelative(STARTER_KIT_DIR, file);
        return !staysOutOfKit(name) && basename(file) !== "uv.lock";
      }),
    );
  }
  return files.map((file) => ({ name: posixRelative(ROOT, file), body: readFileSync(file, "utf8") }));
})();

function quizzesOf(document: Document): QuizData[] {
  return [...document.querySelectorAll('section.quiz script[type="application/json"]')].map((script) =>
    parseQuiz(JSON.parse(script.textContent ?? "")),
  );
}

describe("every page", () => {
  it("the site has exactly the pages that the module names", () => {
    assert.deepEqual(pages.map((page) => page.name).sort(), [...PAGES].sort());
  });

  for (const page of pages) {
    describe(page.name, () => {
      it("has the basics: language, title, viewport, one h1, a main landmark, a skip link", () => {
        const { document } = page;
        assert.equal(document.documentElement.getAttribute("lang"), "en");
        assert.ok((document.title ?? "").trim().length > 0, "missing <title>");
        assert.ok(document.querySelector('meta[name="viewport"]'), "missing viewport meta");
        assert.ok(document.querySelector('meta[name="description"]'), "missing meta description");
        assert.equal(document.querySelectorAll("h1").length, 1, "expected exactly one <h1>");
        assert.ok(document.querySelector("main#main"), "missing <main id=\"main\">");
        assert.ok(document.querySelector('a.skip-link[href="#main"]'), "missing skip link");
      });

      it("uses the shared stylesheet and script", () => {
        const { document } = page;
        const prefix = page.name.includes("/") ? "../" : "";
        assert.ok(
          document.querySelector(`link[rel="stylesheet"][href="${prefix}assets/css/course.css"]`),
          "must link the shared stylesheet",
        );
        assert.ok(document.querySelector(`script[src="${prefix}assets/js/course.js"]`), "must load the shared script");
        assert.equal(document.querySelectorAll("style").length, 0, "no inline <style>: put rules in course.css");
      });

      it("opens external links safely and gives images alt text", () => {
        const { document } = page;
        for (const link of document.querySelectorAll('a[target="_blank"]')) {
          assert.match(link.getAttribute("rel") ?? "", /noopener/u, `add rel="noopener" to ${link.getAttribute("href")}`);
        }
        for (const image of document.querySelectorAll("img")) {
          assert.ok(image.hasAttribute("alt"), `image ${image.getAttribute("src")} needs alt text`);
        }
        for (const svg of document.querySelectorAll("figure svg")) {
          assert.ok(
            svg.getAttribute("role") === "img" && (svg.hasAttribute("aria-labelledby") || svg.hasAttribute("aria-label")),
            "figure SVGs need role=\"img\" and an accessible name",
          );
        }
      });

      it("gives every table a caption, and every reveal a case, a label and an id of its own", () => {
        const { document } = page;
        for (const table of document.querySelectorAll("table")) {
          assert.ok((table.caption?.textContent ?? "").trim().length > 0, `a table needs a <caption>: ${table.textContent?.trim().slice(0, 40)}`);
        }
        for (const reveal of document.querySelectorAll<HTMLElement>(".reveal")) {
          assert.ok(reveal.id.length > 0, "a .reveal needs an id");
          assert.equal(document.querySelectorAll(`[id="${reveal.id}"]`).length, 1, `${reveal.id} is used twice`);
          assert.ok(Number(reveal.dataset["minChars"]) >= 40, `${reveal.id} needs data-min-chars of 40 or more`);
          const area = reveal.querySelector("textarea");
          assert.ok(area && reveal.querySelector(`label[for="${area.id}"]`), `${reveal.id} needs a labelled textarea`);
          assert.ok(reveal.querySelector(".reveal-answer") && reveal.querySelector("button[data-reveal][hidden]"), `${reveal.id} is missing a part`);
        }
      });

      it("has fair, well-formed quizzes", () => {
        for (const quiz of quizzesOf(page.document)) {
          const errors = lintQuiz(quiz).filter((issue) => issue.severity === "error");
          assert.deepEqual(errors, [], `quiz ${quiz.id}`);
          const warnings = lintQuiz(quiz).filter((issue) => issue.severity === "warning");
          assert.deepEqual(warnings, [], `quiz ${quiz.id}`);
        }
      });

      it("explains quiz answers without pointing at a position, because options are shuffled", () => {
        const place =
          /\b(?:the )?(?:first|second|third|fourth|last) (?:one|two|three|option|options|answer|choice)\b|\bthe other (?:two|three)\b|\boption [A-D1-4]\b/iu;
        for (const quiz of quizzesOf(page.document)) {
          for (const question of quiz.questions) {
            assert.doesNotMatch(question.why, place, `${question.id}: say what the option says, not where it stands`);
          }
        }
      });
    });
  }

  it("uses each quiz id and question id only once across the site", () => {
    const quizIds = new Map<string, string>();
    const questionIds = new Map<string, string>();
    for (const page of pages) {
      for (const quiz of quizzesOf(page.document)) {
        assert.equal(quizIds.get(quiz.id), undefined, `quiz id "${quiz.id}" is used twice`);
        quizIds.set(quiz.id, page.name);
        for (const question of quiz.questions) {
          assert.equal(questionIds.get(question.id), undefined, `question id "${question.id}" is used twice`);
          questionIds.set(question.id, page.name);
        }
      }
    }
  });
});

describe("every lesson", () => {
  it("there are ten lessons, numbered in order", () => {
    assert.deepEqual(lessons.map((lesson) => basename(lesson.file)), LESSONS);
  });

  for (const [index, lesson] of lessons.entries()) {
    describe(lesson.name, () => {
      const { document } = lesson;
      const number = index + 1;

      it("says where it stands: its number, its week, its minutes, and its place among the week's five", () => {
        const week = Math.ceil(number / LESSONS_A_WEEK);
        const eyebrow = (document.querySelector("main .eyebrow")?.textContent ?? "").trim();
        // instructor/tools/lesson_minutes.py reads the minutes from this line.
        assert.match(eyebrow, new RegExp(`^Lesson ${number} of 10 · week ${week} · about \\d{1,2} minutes$`, "u"));
        const steps = [...document.querySelectorAll(".lesson-steps li")];
        assert.equal(steps.length, LESSONS_A_WEEK, "one step for each lesson of the week");
        const current = steps.map((step, place) => (step.getAttribute("aria-current") === "step" ? place + 1 : 0)).filter((place) => place > 0);
        assert.deepEqual(current, [((number - 1) % LESSONS_A_WEEK) + 1], "the step that is marked as current");
      });

      it("has four to six sections before its quiz", () => {
        const sections = [...document.querySelectorAll("main h2")].filter((heading) => !heading.closest("section.quiz"));
        assert.ok(sections.length >= 4 && sections.length <= 6, `found ${sections.length} sections`);
      });

      it("states one win, recommends a primary source, and points to the tutor", () => {
        assert.equal(document.querySelectorAll(".callout.win").length, 1, "expected exactly one 'by the end you can' box");
        const source = document.querySelector(".callout.source");
        assert.ok(source, "missing the primary source box");
        assert.ok(source.querySelector('a[href^="http"]'), "the primary source box needs a link");
        const ask = document.querySelector(".callout.ask");
        assert.ok(ask, "missing the reminder to ask the AI tutor");
        assert.ok(ask.querySelector('a[href$="tutor.html"]'), "the reminder should link to the tutor page");
      });

      it("has an in-your-language box and one exercise where the reader writes first", () => {
        assert.ok(document.querySelector(".callout.ds"), "missing the 'in your language' box");
        assert.equal(document.querySelectorAll(".reveal").length, 1, "expected exactly one reveal exercise");
      });

      it("gives every section an id, so that the glossary can link to it", () => {
        for (const heading of document.querySelectorAll("main h2")) {
          assert.ok(heading.id.length > 0, `give "${heading.textContent?.trim()}" an id`);
        }
      });

      it("cites its sources", () => {
        const external = document.querySelectorAll('main a[href^="http"]');
        assert.ok(external.length >= 5, `only ${external.length} external citations`);
      });

      it("ends with six questions, the last two of them from earlier lessons, or in lesson 1 from the course's first week", () => {
        const quizzes = quizzesOf(document);
        assert.equal(quizzes.length, 1, "expected exactly one quiz");
        const quiz = quizzes[0];
        assert.ok(quiz);
        assert.equal(quiz.id, `lesson-${number}`, "the quiz id drives the badge on the home page");
        assert.equal(quiz.questions.length, 6, "a lesson quiz has six questions");
        for (const question of quiz.questions.slice(-2)) {
          if (number === 1) {
            assert.match(question.prompt, /^From week one\. /u, `${question.id} should start "From week one."`);
            continue;
          }
          const from = /^From lesson (\d{1,2})\. /u.exec(question.prompt)?.[1];
          assert.ok(from !== undefined && Number(from) < number, `${question.id} should start "From lesson N." with an earlier lesson`);
        }
      });

      it("links onward: glossary, cheat sheet, and the neighbouring lessons", () => {
        assert.ok(document.querySelector('main a[href^="../reference/glossary.html"]'), "link the glossary in the text");
        const pager = [...document.querySelectorAll(".pager a")].map((link) => link.getAttribute("href"));
        const before = lessons[index - 1];
        const after = lessons[index + 1];
        assert.ok(pager.includes(before ? basename(before.file) : "../index.html"), "the pager should link back");
        assert.ok(pager.includes(after ? basename(after.file) : "../assignments.html"), "the pager should link onward");
      });

      it("keeps to its own invented company", () => {
        // The quiz's questions and explanations are text inside <main> too, so they are read here with the rest.
        const words = document.querySelector("main")?.textContent ?? "";
        assert.match(words, /Saltmere/u, "a lesson's examples come from Saltmere Ferries, and it says so");
        assert.doesNotMatch(lesson.html, /Quillon|Velorie|\b(?:QE|VC)-\d/u, "lessons use Saltmere Ferries, so that they give no assignment or demonstration away");
        assert.deepEqual(namedIn(words, [...QUILLON_PEOPLE, ...VELORIE_PEOPLE]), [], "people of the assignments' or the demonstrations' company");
      });
    });
  }
});

describe("the site as a whole", () => {
  it("has no unfinished markers left in any page", () => {
    // "Todo", spelt exactly so, is the name of a status in GitHub Projects and in Linear, so it passes; TODO and todo do not.
    // A link to an address that ends in .example is a placeholder too. Every unfinished page is named, not only the first.
    const unfinished = pages
      .map((page) => {
        const markers = [...page.html.replace(/\bTodo\b/gu, "").matchAll(/TODO|FIXME|\bTK\b|lorem ipsum/giu)].length;
        const links = [...page.document.querySelectorAll('a[href^="http"]')].filter((link) => /^https?:\/\/[^/]*\.example(?:[/:]|$)/u.test(link.getAttribute("href") ?? "")).length;
        return { name: page.name, markers, links };
      })
      .filter(({ markers, links }) => markers + links > 0)
      .map(({ name, markers, links }) => `${name} (markers: ${markers}, placeholder links: ${links})`);
    assert.deepEqual(unfinished, [], `${unfinished.length} pages are still to be written`);
  });

  it("shows the same navigation, in the same order, on every page", () => {
    const NAVIGATION = [
      "Home -> index.html",
      "Lessons -> index.html#lessons",
      "Assignments -> assignments.html",
      "Tutor -> tutor.html",
      "Resources -> resources.html",
      "Glossary -> reference/glossary.html",
    ];
    const navOf = (document: Document): string[] =>
      [...document.querySelectorAll(".site-nav a")].map(
        (link) => `${link.textContent?.trim()} -> ${(link.getAttribute("href") ?? "").replace(/^\.\.\//u, "")}`,
      );
    for (const page of pages) {
      assert.deepEqual(navOf(page.document), NAVIGATION, `${page.name} has a different navigation`);
    }
  });

  it("lists the ten lessons on the home page, in order, each with the badge that its quiz fills in", () => {
    const home = pages.find((page) => page.name === "index.html");
    assert.ok(home, "index.html is missing");
    const cards = [...home.document.querySelectorAll<HTMLElement>("li.card[data-quiz-id]")];
    assert.deepEqual(
      cards.map((card) => `${card.dataset["quizId"]} -> ${card.querySelector("h3 a")?.getAttribute("href")}`),
      LESSONS.map((name, index) => `lesson-${index + 1} -> lessons/${name}`),
    );
    assert.ok(cards.every((card) => card.querySelector(".done-badge")), "each lesson's card needs a .done-badge");
  });

  it("links the two extra reference pages, which the navigation leaves out, from the pages that need them", () => {
    const LINKS = [
      { from: "index.html", to: ["reference/trackers.html", "reference/integration.html"] },
      { from: "reference/cheat-sheet.html", to: ["reference/trackers.html", "reference/integration.html"] },
      { from: "lessons/0005-three-trackers.html", to: ["reference/trackers.html"] },
      { from: "lessons/0006-the-life-of-a-ticket.html", to: ["reference/integration.html"] },
    ];
    for (const { from, to } of LINKS) {
      const page = pages.find((candidate) => candidate.name === from);
      assert.ok(page, `${from} is missing`);
      const targets = [...page.document.querySelectorAll("main a[href]")].map((link) => new URL(link.getAttribute("href") ?? "", `https://site.invalid/${from}`).pathname.slice(1));
      for (const name of to) {
        assert.ok(targets.includes(name), `${from} should link to ${name}`);
      }
    }
  });

  it("marks at most one navigation link as current on each page", () => {
    for (const page of pages) {
      assert.ok(page.document.querySelectorAll(".site-nav a[aria-current]").length <= 1, page.name);
    }
  });

  it("uses only class names that the shared stylesheet knows", () => {
    // An unknown class breaks nothing and styles nothing, so nobody notices it: the usual result of a mistyped name.
    const css = readFileSync(join(ROOT, "assets/css/course.css"), "utf8").replace(/\/\*[\s\S]*?\*\//gu, "");
    const known = new Set([...css.matchAll(/\.(-?[_a-zA-Z][\w-]*)/gu)].map((match) => match[1]));
    for (const page of pages) {
      const unknown = new Set([...page.document.querySelectorAll("[class]")].flatMap((element) => [...element.classList]).filter((name) => !known.has(name)));
      assert.deepEqual([...unknown], [], `${page.name} uses a class that course.css does not define`);
    }
  });

  it("says, on every page that names an invented company, that it is invented", () => {
    for (const page of pages) {
      if (/Saltmere|Quillon|Velorie/u.test(page.html)) {
        assert.match(page.document.querySelector("main")?.textContent ?? "", /invented/iu, page.name);
      }
    }
  });

  it("names the assignments' company and the demonstrations' company only where they belong", () => {
    const PLACES = [
      { company: "Quillon Espresso", words: /Quillon|\bQE-\d/u, on: ["assignments.html"] },
      { company: "Velorie Cycles", words: /Velorie|\bVC-\d/u, on: ["reference/trackers.html", "reference/integration.html"] },
    ];
    for (const { company, words, on } of PLACES) {
      const elsewhere = pages.filter((page) => words.test(page.html) && !on.includes(page.name)).map((page) => page.name);
      assert.deepEqual(elsewhere, [], `${company} belongs only on ${on.join(" and ")}`);
    }
  });

  it("uses no long dash in any public file, as a character or as an entity", () => {
    const longDash = /[\u2012-\u2015]|&(?:mdash|ndash|horbar);|&#(?:821[0-3]|x201[2-5]);/iu;
    for (const { name, body } of publicFiles) {
      const line = body.split("\n").findIndex((text) => longDash.test(text));
      assert.equal(line, -1, `${name}:${line + 1} has a long dash: use a comma, a colon or a full stop`);
    }
  });

  it("names no instructor, account, home folder or email address in any public file", () => {
    // Words that must never appear, kept as hashes so that this public file does not publish them. To add one:
    // node -e "console.log(require('crypto').createHash('sha256').update('the word, in lower case').digest('hex').slice(0,16))"
    const privateWords = new Set(["b0da3ad3f0120553", "273ca055ed4a979a", "47e298ee47817e6c", "6177321eac992341"]);
    const isPrivate = (word: string): boolean => privateWords.has(createHash("sha256").update(word).digest("hex").slice(0, 16));
    const allowedEmail = /@(?:users\.noreply\.github\.com|(?:[a-z0-9-]+\.)*example(?:\.(?:invalid|com|org))?)$|^git@github\.com$/iu;
    const seen = new Map<string, boolean>();
    for (const { name, body } of publicFiles) {
      for (const [word] of body.toLowerCase().matchAll(/[a-z][a-z0-9]{2,}/gu)) {
        if (!seen.has(word)) {
          seen.set(word, isPrivate(word));
        }
        assert.ok(seen.get(word) !== true, `${name} names a real person or account`);
      }
      assert.doesNotMatch(body, /[A-Za-z]:\\+Users\\+(?!you\\)[a-z]|\/Users\/(?!you\/)[a-z]|\/c\/Users\//u, `${name} shows a real home folder`);
      for (const [email] of body.matchAll(/[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+/gu)) {
        assert.match(email, allowedEmail, `${name} shows an email address: ${email}`);
      }
      assert.doesNotMatch(body, /\bBright\s?space\b/iu, `${name} names the course system: say "the course page"`);
    }
  });

  it("lists the same sources in resources.html and in RESOURCES.md", () => {
    const page = pages.find((candidate) => candidate.name === "resources.html");
    assert.ok(page, "resources.html is missing");
    const onPage = [...page.document.querySelectorAll('main a[href^="http"]')].map((link) => link.getAttribute("href") ?? "");
    assert.ok(onPage.length > 0, "resources.html lists no source yet");
    assert.ok(existsSync(join(ROOT, "RESOURCES.md")), "RESOURCES.md is missing: whoever writes resources.html writes both");
    const inNotes = [...readFileSync(join(ROOT, "RESOURCES.md"), "utf8").matchAll(/\]\((https?:\/\/[^)\s]+)\)/gu)].map((match) => match[1] ?? "");
    assert.deepEqual([...new Set(onPage)].sort(), [...new Set(inNotes)].sort());
  });

  const KIT_ASSIGNMENTS = [
    { table: "rubric-a1", folder: "a1-specify-the-plan" },
    { table: "rubric-a2", folder: "a2-direct-the-board" },
    { table: "rubric-a3", folder: "a3-check-the-board" },
    { table: "rubric-a4", folder: "a4-specify-the-run" },
    { table: "rubric-a5", folder: "a5-direct-the-tools" },
    { table: "rubric-a6", folder: "a6-check-the-run" },
  ] as const;

  for (const { table, folder } of KIT_ASSIGNMENTS) {
    it(`keeps the rubric for ${folder} on the assignments page in step with the kit's RUBRIC.md`, { skip: waitsForKit() }, () => {
      const assignments = pages.find((page) => page.name === "assignments.html");
      assert.ok(assignments, "assignments.html is missing");
      const words = (text: string | null | undefined): string => (text ?? "").replace(/\s+/gu, " ").trim();
      const onPage = [...assignments.document.querySelectorAll(`#${table} tbody tr`)].map((row) => ({
        line: words(row.querySelector("th")?.textContent),
        met: words(row.querySelector("td")?.textContent),
      }));
      // One line of the rubric is one table row: | **Name of the line** | Met when ... |
      // Code marks, bold and link addresses are Markdown's own, so they are left out of the comparison.
      const unmarked = (markdown: string | undefined): string => words((markdown ?? "").replace(/\[([^\]]+)\]\([^)]+\)/gu, "$1").replace(/[`*]/gu, ""));
      const rubric = readFileSync(join(ROOT, "starter-kit", "assignments", folder, "RUBRIC.md"), "utf8").replace(/\r\n/gu, "\n");
      const inKit = [...rubric.matchAll(/^\| \*\*(.+?)\*\* \| (\S.*?) \|/gmu)].map((match) => ({ line: unmarked(match[1]), met: unmarked(match[2]) }));
      assert.ok(inKit.length >= 3 && inKit.length <= 5, `RUBRIC.md should have three to five lines, found ${inKit.length}`);
      assert.deepEqual(onPage, inKit);
    });
  }

  it("gives the prompt builder a marker that the prompt contains, and concepts that exist", () => {
    for (const page of pages) {
      for (const builder of page.document.querySelectorAll<HTMLElement>(".prompt-builder")) {
        const pre = page.document.getElementById(builder.dataset["for"] ?? "")?.querySelector("pre");
        assert.ok(pre, `${page.name}: the builder's data-for must name a .prompt block`);
        const marker = builder.dataset["marker"] ?? "";
        assert.ok(marker.length > 0 && (pre.textContent ?? "").includes(marker), `${page.name}: marker not found in the prompt`);
        for (const option of builder.querySelectorAll("option")) {
          if (option.value !== "") {
            assert.ok(page.document.getElementById(option.value), `${page.name}: no element with id ${option.value}`);
          }
        }
      }
    }
  });

  it("gives the tutor its sixteen concepts, each with a practice case from no other part of the module", () => {
    const tutor = pages.find((page) => page.name === "tutor.html");
    assert.ok(tutor, "tutor.html is missing");
    const concepts = [...tutor.document.querySelectorAll('details [id^="concept-"]')];
    assert.equal(concepts.length, 16, `tutor.html holds ${concepts.length} concepts`);
    for (const concept of concepts) {
      const words = concept.textContent ?? "";
      assert.match(words, /Concept: [\s\S]*Lesson \d{1,2}\.[\s\S]*Practice case: /u, concept.id);
      assert.doesNotMatch(words, /Quillon|Velorie|Saltmere/u, concept.id);
      assert.deepEqual(namedIn(words, [...QUILLON_PEOPLE, ...VELORIE_PEOPLE, ...SALTMERE_PEOPLE]), [], `${concept.id} names somebody from another part of the module`);
    }
  });

  it("keeps the kit's tutor skill on the same sixteen concepts and practice cases as the page", () => {
    const tutor = pages.find((page) => page.name === "tutor.html");
    assert.ok(tutor, "tutor.html is missing");
    const plain = (text: string): string => text.replace(/[\u2018\u2019]/gu, "'").replace(/[\u201c\u201d]/gu, '"').replace(/\s+/gu, " ").trim();
    const firstSentence = (text: string): string => plain(text).split(". ")[0] ?? "";
    const skill = readFileSync(join(STARTER_KIT_DIR, ".claude/skills/tutor/SKILL.md"), "utf8");
    const titlesOnPage = [...tutor.document.querySelectorAll('#concept-select option[value^="concept-"]')].map((option) => plain(option.textContent ?? ""));
    const titlesInSkill = [...skill.matchAll(/^### (\d{1,2}\. .+)$/gmu)].map((match) => plain(match[1] ?? ""));
    assert.equal(titlesOnPage.length, 16, `the page's list holds ${titlesOnPage.length} concepts`);
    assert.deepEqual(titlesInSkill, titlesOnPage, "the skill's headings are not the page's sixteen concepts");
    const casesOnPage = [...tutor.document.querySelectorAll('details [id^="concept-"]')].map((concept) => firstSentence((concept.textContent ?? "").split("Practice case: ")[1] ?? ""));
    const casesInSkill = [...skill.matchAll(/^- Practice case: (.+)$/gmu)].map((match) => firstSentence(match[1] ?? ""));
    assert.deepEqual(casesInSkill, casesOnPage, "a practice case begins differently in the skill and on the page");
  });
});

describe("the glossary", () => {
  /** The trackers' own words: explained, because a student meets them there, and never used as the module's terms. */
  const TRACKER_WORDS = ["assignee", "delegate", "status-field"];

  /** One entry for each term the module teaches. A new term needs an entry here and on the page. */
  const TERMS = [
    "agentic-project-management", "worker", "kind-of-worker", "attended-agent", "unattended-agent", "review-agent", "responsible",
    "accountable", "accountable-person", "reviewer",
    "release", "deliverable", "work-breakdown", "hundred-percent-rule", "ticket", "sub-ticket", "acceptance-criteria", "out-of-scope",
    "evidence", "definition-of-ready", "definition-of-done", "size",
    "risk-tier", "routing", "four-routing-questions", "triage-label",
    "board", "status", "backlog", "ready", "in-progress", "in-review", "done", "pull", "limit-on-work-in-progress", "review-queue",
    "review-arithmetic", "dependency", "blocked", "frontier", "stale-ticket", "tracker", "system-of-record", "mcp-server", "webhook",
    ...TRACKER_WORDS,
    "life-of-a-ticket", "gate", "rubber-stamp", "automation-bias", "trace", "span", "mark", "finding", "second-pass",
    "time-in-status", "cycle-time", "lead-time", "review-wait", "rework", "throughput", "cost-of-a-ticket",
    "board-check", "audit", "flow-question", "answers-run", "board-fault", "plan-fault", "record-fault", "tool-fault", "definition-gap",
    "wrong-check",
    "staffing-plan", "working-agreement", "status-report",
    "homework", "assignment", "video-explainer", "class-meeting", "teaching-deck",
  ];

  const glossary = pages.find((page) => page.name === "reference/glossary.html");

  it("defines every term of the module once, and no other", () => {
    assert.ok(glossary, "reference/glossary.html is missing");
    const ids = [...glossary.document.querySelectorAll("dl.glossary dt")].map((term) => term.id);
    assert.deepEqual([...ids].sort(), [...TERMS].sort());
  });

  it("keeps each definition to two sentences", () => {
    assert.ok(glossary);
    for (const term of glossary.document.querySelectorAll("dl.glossary dt")) {
      const definition = term.nextElementSibling?.cloneNode(true) as HTMLElement | undefined;
      assert.equal(definition?.tagName, "DD", `${term.id} has no definition`);
      definition?.querySelectorAll(".see, code").forEach((extra) => extra.remove());
      const sentences = (definition?.textContent ?? "").trim().split(/[.?!](?:\s+|$)/u).filter((part) => part.trim() !== "");
      assert.ok(sentences.length >= 1 && sentences.length <= 2, `${term.id} has ${sentences.length} sentences`);
    }
  });

  it("marks the trackers' own words as theirs, not as terms of this module", () => {
    assert.ok(glossary);
    for (const id of TRACKER_WORDS) {
      const definition = (glossary.document.getElementById(id)?.nextElementSibling?.textContent ?? "").trim();
      assert.match(definition, /^(?:GitHub's|Linear's|GitHub's and Linear's|GitHub's, Linear's and ClickUp's) (?:word|name) for /u, `${id} should open by saying whose word it is`);
    }
  });

  it("is the target of every glossary link on the site", () => {
    for (const page of pages) {
      for (const link of page.document.querySelectorAll('a[href*="glossary.html#"]')) {
        const id = (link.getAttribute("href") ?? "").split("#")[1] ?? "";
        assert.ok(TERMS.includes(id), `${page.name} links to glossary term "${id}", which does not exist`);
      }
    }
  });
});
