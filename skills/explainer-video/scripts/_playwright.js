// Finds Playwright without a hard-coded path: $PLAYWRIGHT_PATH, then the working directory, then this folder.
const { createRequire } = require('module');
const path = require('path');
module.exports = function loadPlaywright() {
  const tries = [];
  if (process.env.PLAYWRIGHT_PATH) tries.push(() => require(path.resolve(process.env.PLAYWRIGHT_PATH)));
  tries.push(() => createRequire(path.join(process.cwd(), 'x.js'))('playwright'));
  tries.push(() => require('playwright'));
  for (const t of tries) { try { return t(); } catch (e) { /* next */ } }
  console.error('Playwright not found. In the project folder: npm i playwright && npx playwright install chromium (ask the user first: it downloads a browser), or set PLAYWRIGHT_PATH to an installed playwright package.');
  process.exit(1);
};
