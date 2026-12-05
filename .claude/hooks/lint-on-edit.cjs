#!/usr/bin/env node
'use strict';
// lint-on-edit.cjs — Claude Code PostToolUse hook (Edit|Write|MultiEdit): lint the file just written.
//   .py              → ruff, hard errors only (E9 syntax, F63 broken comparisons, F7 misplaced statements, F82 undefined names)
//   .js / .mjs / .cjs → node --check (syntax)
// Findings → exit 2, stderr goes back to Claude to fix. Anything else (other file types, a path outside this repo,
// a deleted file, uvx/ruff not installed) → exit 0: lint is feedback, never a reason to wedge a session.
// Identical across the brakes wave-2 repos. Self-check: `node .claude/hooks/lint-on-edit.cjs --self-test`.

const fs = require('fs');
const path = require('path');
const cp = require('child_process');

const RUFF = 'ruff@0.14.0';
const RUFF_SELECT = 'E9,F63,F7,F82';

function pickLinter(file) {
  const ext = path.extname(file).toLowerCase();
  if (ext === '.py') return { bin: 'uvx', args: ['-q', RUFF, 'check', '--select', RUFF_SELECT, '--no-cache', '--output-format', 'concise', file] };
  if (ext === '.js' || ext === '.mjs' || ext === '.cjs') return { bin: process.execPath, args: ['--check', file] };
  return null;
}

function inside(root, file) {
  const rel = path.relative(root, file);
  return !!rel && !rel.startsWith('..') && !path.isAbsolute(rel);
}

function main(input) {
  const ti = input.tool_input || {};
  const file = ti.file_path;
  if (typeof file !== 'string' || !file) process.exit(0);
  const root = path.resolve(process.env.CLAUDE_PROJECT_DIR || input.cwd || process.cwd());
  const abs = path.resolve(root, file);
  if (!inside(root, abs) || !fs.existsSync(abs)) process.exit(0);
  const lint = pickLinter(abs);
  if (!lint) process.exit(0);
  const r = cp.spawnSync(lint.bin, lint.args, { cwd: root, encoding: 'utf8', timeout: 50000 });
  const out = ((r.stdout || '') + (r.stderr || '')).trim();
  if (r.error || r.status === null) { process.stderr.write(`lint-on-edit: skipped (${r.error ? r.error.message : 'timed out'})\n`); process.exit(0); }
  if (r.status === 0) process.exit(0);
  // ruff: 1 = findings, 2 = ruff itself failed (not the code's fault). node --check: any non-zero = syntax error.
  if (lint.bin === 'uvx' && r.status !== 1) { process.stderr.write(`lint-on-edit: ruff could not run (exit ${r.status})\n`); process.exit(0); }
  process.stderr.write(`LINT RED: ${path.relative(root, abs)} — fix before moving on:\n${out.split(/\r?\n/).slice(0, 20).join('\n')}\n`);
  process.exit(2);
}

if (process.argv[2] === '--self-test') {
  const assert = require('assert');
  const py = pickLinter('a.py');
  assert.equal(py.bin, 'uvx');
  assert.ok(py.args.includes('--select') && py.args.includes(RUFF_SELECT));
  assert.equal(pickLinter('a.mjs').args[0], '--check');
  assert.equal(pickLinter('a.CJS').args[0], '--check');
  assert.equal(pickLinter('a.md'), null);
  assert.equal(inside('/r', '/r/x.py'), true);
  assert.equal(inside('/r', '/other/x.py'), false);
  assert.equal(inside('/r', '/r'), false);
  console.log('lint-on-edit self-test: ok');
  process.exit(0);
}

let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', d => { raw += d; });
process.stdin.on('end', () => {
  let input = {};
  try { input = raw.trim() ? JSON.parse(raw) : {}; } catch { process.exit(0); }
  main(input);
});
