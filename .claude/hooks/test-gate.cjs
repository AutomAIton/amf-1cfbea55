#!/usr/bin/env node
'use strict';
// test-gate.cjs — Claude Code hook: a red test run blocks a "done" claim.
//
// Wired in .claude/settings.json on two events:
//   TaskCompleted — a task is being marked completed → always run the gate; red = exit 2 (completion refused).
//   Stop          — Claude is ending its turn → run the gate only when the last message claims the work is
//                   done AND the tree changed since the last green run; red = exit 2 (Claude must keep going).
//                   On the re-entered stop (stop_hook_active) it never blocks twice — no infinite loop.
// stderr on exit 2 is what Claude (and the operator) sees.
//
// Green runs are cached by a fingerprint of HEAD + every changed/untracked file's content, stored under
// the worktree's git dir, so an unchanged tree never pays for a second run.
//
// Ported from aios-youtube .claude/hooks/test-gate.cjs (brakes wave 2). Per-repo knobs are in GATE below; the rest
// of the file is identical across the wave-2 repos. GATE.cmd(root) returns null for a repo with no suite → never blocks.
// Self-check: `node .claude/hooks/test-gate.cjs --self-test` (pure helpers only, runs no suite).

const fs = require('fs');
const path = require('path');
const cp = require('child_process');
const crypto = require('crypto');

// The repo's own venv when it has one (a broken system Python must not turn every done-claim red), else `python`.
// Pass the worktree root and the main checkout: a lane worktree has no .venv of its own (it is gitignored).
function resolvePython(...roots) {
  for (const root of roots) {
    for (const rel of [['.venv', 'Scripts', 'python.exe'], ['.venv', 'bin', 'python']]) {
      const p = path.join(root, ...rel);
      if (fs.existsSync(p)) return p;
    }
  }
  return 'python';
}

// The main checkout's root, also from inside a linked worktree.
function mainCheckout(root) {
  try { return path.dirname(git(root, ['rev-parse', '--path-format=absolute', '--git-common-dir']).trim()); }
  catch { return root; }
}

function pytestRed(code, out) {
  if (code === 0) return null; // exit 5 (no tests collected) is red on purpose: a gate that tested nothing has not passed
  const fails = out.split(/\r?\n/).filter(l => /^(FAILED|ERROR) /.test(l));
  return fails.length ? fails : [`pytest exited ${code}`];
}

// ── per-repo config ─────────────────────────────────────────────────────────────────────────────
const GATE = {
  name: 'ai-morning-podcast self-check (tests/selfcheck.py)',
  cmd: (/** @type {string} */ _root) => ['python', ['tests/selfcheck.py']],
  // selfcheck.py is plain asserts (it imports builder_check, roster_check, public_check): non-zero = red.
  isRed(code, out) {
    if (code === 0) return null;
    const fails = out.split(/\r?\n/).filter(l => /^(\w+Error\b|Traceback)/.test(l));
    return fails.length ? fails : [`tests/selfcheck.py exited ${code}`];
  },
  selfTest(assert) {
    assert.equal(this.isRed(0, ''), null);
    assert.deepEqual(this.isRed(1, 'Traceback (most recent call last):\n  x\nAssertionError: banned'), ['Traceback (most recent call last):', 'AssertionError: banned']);
    assert.ok(this.isRed(2, ''));
  },
};
// ────────────────────────────────────────────────────────────────────────────────────────────────

const DONE_CLAIM = /\b(done|complete[d]?|finished|ready (to|for) (merge|ship|review)|all (tests? )?pass(es|ing)?|gate[- ]green|shipped|merged|fixed|implemented|committed|pushed|resolved|works|good to go|lgtm)\b/i;

function claimsDone(msg) {
  if (typeof msg !== 'string' || !msg.trim()) return true; // no message text available → treat as a claim
  return DONE_CLAIM.test(msg);
}

function git(root, args) {
  return cp.execFileSync('git', args, { cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
}

function fingerprint(root) {
  const h = crypto.createHash('sha256');
  h.update(git(root, ['rev-parse', 'HEAD']));
  const status = git(root, ['status', '--porcelain', '-z', '--untracked-files=all']);
  h.update(status);
  const entries = status.split('\0').filter(Boolean);
  for (let i = 0; i < entries.length; i++) {
    const entry = entries[i];
    if (entry[0] === 'R' || entry[0] === 'C') i++; // -z rename/copy: "R  new\0old" — the old path has no XY prefix
    const file = entry.slice(3);
    const abs = path.join(root, file);
    try { if (fs.statSync(abs).isFile()) h.update(file + '\0').update(fs.readFileSync(abs)); }
    catch { h.update(file + '\0<gone>'); }
  }
  return h.digest('hex');
}

function cachePath(root) {
  const p = git(root, ['rev-parse', '--git-path', 'claude-test-gate.json']).trim();
  return path.isAbsolute(p) ? p : path.join(root, p);
}

function readCache(root) { try { return JSON.parse(fs.readFileSync(cachePath(root), 'utf8')); } catch { return {}; } }
function writeCache(root, c) { try { fs.writeFileSync(cachePath(root), JSON.stringify(c)); } catch { /* cache is an optimisation */ } }

function runGate(root, cmd) {
  const [bin, args] = cmd;
  const exe = bin === 'node' ? process.execPath : bin;
  // No shell: args go straight to the binary. A timeout (status null → code -1) counts as RED on purpose —
  // a gate that did not finish has not passed.
  const r = cp.spawnSync(exe, args, { cwd: root, encoding: 'utf8', timeout: 270000 });
  const out = (r.stdout || '') + (r.stderr || '');
  const code = r.status === null ? -1 : r.status;
  const red = r.error ? [`could not run: ${r.error.message}`] : GATE.isRed(code, out);
  return { red, out, code };
}

function block(lines) {
  process.stderr.write(lines.join('\n') + '\n');
  process.exit(2);
}

function main(input) {
  const event = input.hook_event_name || '';
  let root;
  try { root = git(input.cwd || process.cwd(), ['rev-parse', '--show-toplevel']).trim(); }
  catch { process.exit(0); } // not in a git repo → nothing to gate

  const cmd = GATE.cmd(root);
  if (!cmd) process.exit(0); // no test suite in this repo → the gate never blocks (and never fakes a test)

  if (event === 'Stop') {
    if (input.stop_hook_active) process.exit(0);
    if (!claimsDone(input.last_assistant_message)) process.exit(0);
  }

  const fp = fingerprint(root);
  const cache = readCache(root);
  if (cache.green === fp) process.exit(0);

  const { red, out, code } = runGate(root, cmd);
  if (!red) { writeCache(root, { green: fp, at: new Date().toISOString() }); process.exit(0); }

  const what = event === 'TaskCompleted'
    ? `task "${input.task_subject || input.task_id || '?'}" cannot be marked completed`
    : 'the done-claim is blocked — fix the failures (or say plainly that the work is NOT done)';
  const tail = out.split(/\r?\n/).filter(Boolean).slice(-15);
  block([
    `TEST GATE RED: ${GATE.name} — ${what}.`,
    `command: ${[cmd[0], ...cmd[1]].join(' ')} (exit ${code})`,
    'failing:', ...red.slice(0, 10).map(l => '  ' + l.trim()),
    'last output:', ...tail.map(l => '  ' + l),
  ]);
}

if (process.argv[2] === '--self-test') {
  const assert = require('assert');
  const os = require('os');
  assert.equal(claimsDone('All done — tests pass.'), true);
  assert.equal(claimsDone('Ready to merge.'), true);
  assert.equal(claimsDone('I need you to log in first.'), false);
  assert.equal(claimsDone(undefined), true);
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'gate-'));
  assert.equal(resolvePython(tmp), 'python');
  fs.mkdirSync(path.join(tmp, '.venv', 'Scripts'), { recursive: true });
  fs.writeFileSync(path.join(tmp, '.venv', 'Scripts', 'python.exe'), '');
  assert.equal(resolvePython(tmp), path.join(tmp, '.venv', 'Scripts', 'python.exe'));
  const lane = fs.mkdtempSync(path.join(os.tmpdir(), 'lane-'));
  assert.equal(resolvePython(lane, tmp), path.join(tmp, '.venv', 'Scripts', 'python.exe')); // worktree without .venv → main checkout's
  fs.rmSync(lane, { recursive: true, force: true });
  fs.rmSync(tmp, { recursive: true, force: true });
  GATE.selfTest(assert);
  console.log('test-gate self-test: ok');
  process.exit(0);
}

let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', d => { raw += d; });
process.stdin.on('end', () => {
  let input = {};
  try { input = raw.trim() ? JSON.parse(raw) : {}; } catch { /* malformed input → run as a plain gate */ }
  main(input);
});
