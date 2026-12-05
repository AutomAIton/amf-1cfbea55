#!/usr/bin/env node
// Guard check (.github/workflows/guard.yml): reads a PR's changed files on stdin, one JSON record per line:
// ["name", "previous name or empty"] (jq @json, so a name with a newline is still one record). Exit 0 if none defines the
// brakes; 2 (refused) if any does (a PR could otherwise turn its own brake off), if a line is not a record, or if it saw
// nothing or less than it should (`--expect N` = GitHub's changed-file count; its list stops at 3000). 1 stays "crashed".
// Ported from aios-youtube bin/check-brakes.mjs; only BRAKES is per repo. Matching ignores case (a Windows checkout
// folds .Claude/ into .claude/). Tests: node --test .github/check-brakes.test.mjs
import fs from 'node:fs';

// ── per-repo: the files that define the brakes (ai-morning-podcast) ─────────────────────────────
const BRAKES = /^(\.github\/|\.githooks\/|\.claude\/|requirements[^/]*\.txt$|tests\/selfcheck\.py$|setup\.py$|pytest\.py$|\.python-version$|_?pytest\/|(.*\/)?(setup\.cfg|(pytest|tox)\.ini|\.?pytest\.toml|pyproject\.toml|(conftest|sitecustomize|usercustomize)\.py|[^/]*\.pth)$)/i;
// ────────────────────────────────────────────────────────────────────────────────────────────────
const CONTROL = /[\u0000-\u001f\u007f]/;
// Anything Windows could alias onto a brake is a brake: outside plain ASCII names, an 8.3 short name (CLAUDE~1), a part
// ending in a dot or space. Ordinary repo names pass.
const ODD = (/** @type {string} */ n) => !/^[A-Za-z0-9._/-]+$/.test(n) || n.split('/').some(p => /~\d|[. ]$/.test(p));
const refuse = (/** @type {string} */ why) => { console.error(`check-brakes: refused: ${why}`); process.exit(2); };

const argv = process.argv.slice(2);
let expect;
if (argv.length) {
  if (argv[0] !== '--expect' || argv.length !== 2 || !/^\d+$/.test(argv[1])) refuse('usage: check-brakes.mjs [--expect <count>]');
  expect = Number(argv[1]);
}
const lines = fs.readFileSync(0, 'utf8').split('\n').filter(s => s.trim());
if (!lines.length) refuse('no changed files given');
/** @type {string[]} */
const names = [];
for (const l of lines) {
  let r;
  try { r = JSON.parse(l); } catch { r = undefined; }
  if (!Array.isArray(r) || !r.length || !r.every(x => typeof x === 'string')) refuse(`not a [name, previous] record: ${l.slice(0, 80)}`);
  names.push(...r.filter(Boolean));
}
if (expect !== undefined && lines.length < expect) refuse(`saw ${lines.length} of ${expect} changed files; unseen files are not trusted`);
const hits = names.filter(n => CONTROL.test(n) || ODD(n) || BRAKES.test(n));
if (hits.length) {
  for (const h of hits) console.log(JSON.stringify(h));
  console.error(`check-brakes: this PR changes the brakes (${hits.length} file(s) above). Only the operator merges that, as admin.`);
  process.exit(2);
}
console.error(`check-brakes: no brake files changed (${lines.length} checked)`);
