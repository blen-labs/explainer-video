// Finds the drawing library: $CANVAS_PATH, then its install folder. See references/film.md for the install.
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
export const HERE = dirname(fileURLToPath(import.meta.url));
export const FONTS = join(HERE, "..", "..", "fonts");
export const CANVAS_HOME = process.env.CANVAS_PATH || join(process.env.XDG_CACHE_HOME || join(homedir(), ".cache"), "explainer-video", "canvas");
export function loadCanvas() {
  try { return createRequire(resolve(CANVAS_HOME, "x.js"))("@napi-rs/canvas"); }
  catch (e) {
    console.error(`The drawing library is not installed in ${CANVAS_HOME} (${e.code || e.message}). Ask the user first: it downloads about 29 MB from npm. Then:
  mkdir -p "${CANVAS_HOME}" && cp "${join(HERE, "..", "canvas")}"/package*.json "${CANVAS_HOME}/"
  npm ci --ignore-scripts --no-audit --no-fund --prefix "${CANVAS_HOME}"`);
    process.exit(1);
  }
}
