// Tests for .github/check-brakes.mjs (the guard). Run: node --test .github/check-brakes.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const CHECK = fileURLToPath(new URL('./check-brakes.mjs', import.meta.url));
const run = (records, args = []) =>
  spawnSync(process.execPath, [CHECK, ...args], { input: records.map(r => JSON.stringify(r)).join('\n'), encoding: 'utf8' });

test('a PR touching .claude/ is refused', () => {
  assert.equal(run([['.claude/settings.json', '']]).status, 2);
});

test('a rename OUT of a brake path is refused (previous name counts)', () => {
  assert.equal(run([['notes/x.txt', '.github/workflows/ci.yml']]).status, 2);
});

test('an ordinary source file passes', () => {
  assert.equal(run([['workflow_audit/x.py', '']]).status, 0);
});

test('fewer records than --expect is refused', () => {
  assert.equal(run([['workflow_audit/x.py', '']], ['--expect', '3']).status, 2);
});

test('the requirements file is a brake', () => {
  assert.equal(run([['requirements.txt', '']]).status, 2);
});

test('the gate script (tests/selfcheck.py) is a brake', () => {
  assert.equal(run([['tests/selfcheck.py', '']]).status, 2);
});

test('an odd (8.3 short) name is refused', () => {
  assert.equal(run([['CLAUDE~1/settings.json', '']]).status, 2);
});

// Files that change how Python or pytest start, even when added fresh (security review 2026-12-05).
for (const f of ['pyproject.toml', 'pytest.toml', '.pytest.toml', 'src/sitecustomize.py', 'usercustomize.py', 'evil.pth', '.python-version']) {
  test(`${f} is a brake`, () => {
    assert.equal(run([[f, '']]).status, 2);
  });
}

// Review 2026-12-05: a module or config that pytest/pip would load ahead of the real one.
for (const f of ['pytest.py', '_pytest/main.py', 'setup.py', 'tests/pytest.ini', 'tests/pyproject.toml', 'tests/setup.cfg', 'tests/tox.ini']) {
  test(`${f} is a brake`, () => {
    assert.equal(run([[f, '']]).status, 2);
  });
}
