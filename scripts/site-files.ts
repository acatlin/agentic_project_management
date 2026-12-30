/**
 * Shared knowledge about which files make up the public site, used by the
 * build, the content checks and the link checkers.
 */
import { existsSync, readdirSync, statSync } from "node:fs";
import { dirname, join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

export const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
export const SITE_DIR = join(ROOT, "_site");

/** Folders that are published as they are. */
export const PUBLIC_DIRS = ["lessons", "reference", "assets"] as const;

/** Folder whose contents are zipped into a download for students. */
export const STARTER_KIT_DIR = join(ROOT, "starter-kit");
export const STARTER_KIT_ZIP = "downloads/apm-kit.zip";
export const STARTER_KIT_FOLDER_IN_ZIP = "apm-kit";

/**
 * What never goes into the download, given a path inside starter-kit/ with forward slashes:
 * a real .env (.env.example is safe and ships), one person's own Claude Code settings, anything
 * named "solution", and whatever running the kit leaves behind, so that a local build and a clean
 * checkout make the same archive. runs/.gitkeep is the one exception: it is what makes the empty
 * runs/ folder exist for a student. board/export.json ships: the kit holds an empty board there, and
 * a student's own export replaces it in the student's own copy.
 */
export function staysOutOfKit(name: string): boolean {
  if (name === "runs/.gitkeep") {
    return false;
  }
  return (
    /(^|\/)(out|runs|__pycache__|\.venv|\.pytest_cache|\.ruff_cache|[^/]+\.egg-info)\//u.test(name) ||
    /\.pyc$|(^|\/)\.env$|(^|\/)\.env\.(?!example$)[^/]*$|(^|\/)\.claude\/settings\.local\.json$/u.test(name) ||
    /solution/iu.test(name)
  );
}

/**
 * The kit counts as built once its README and its Python project are there. Its templates and its
 * invented company are written first, so the folder alone says nothing. Until then the tests that need
 * the whole kit are skipped with a message.
 */
export function starterKitIsBuilt(): boolean {
  return ["README.md", "pyproject.toml"].every((name) => existsSync(join(STARTER_KIT_DIR, name)));
}

/**
 * For a test that needs the whole kit: false when it can run, or else the reason why it is skipped.
 * On GitHub it always runs, so that a site whose kit is missing cannot be published.
 */
export function waitsForKit(): false | string {
  return starterKitIsBuilt() || process.env["CI"] === "true"
    ? false
    : "waits for the starter kit: starter-kit/README.md or starter-kit/pyproject.toml is not there yet";
}

/** Every file under `dir`, as absolute paths, in a stable order. */
export function walk(dir: string): string[] {
  const found: string[] = [];
  for (const name of readdirSync(dir).sort()) {
    const full = join(dir, name);
    if (statSync(full).isDirectory()) {
      found.push(...walk(full));
    } else {
      found.push(full);
    }
  }
  return found;
}

/** A path relative to `from`, always with forward slashes. */
export function posixRelative(from: string, to: string): string {
  return relative(from, to).split(sep).join("/");
}

/** Root-level HTML pages of the site (index.html, resources.html, ...). */
export function rootPages(): string[] {
  return readdirSync(ROOT)
    .filter((name) => name.endsWith(".html"))
    .sort()
    .map((name) => join(ROOT, name));
}

/** Every HTML page in the source tree that is published. */
export function sourcePages(): string[] {
  const pages = rootPages();
  for (const dir of ["lessons", "reference"]) {
    const full = join(ROOT, dir);
    try {
      pages.push(...walk(full).filter((file) => file.endsWith(".html")));
    } catch {
      // The folder may not exist yet in a fresh workspace.
    }
  }
  return pages;
}
