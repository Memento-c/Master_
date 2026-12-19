import test from 'node:test';
import assert from 'node:assert/strict';
import { readReport, filterEntries } from '../src/reports.js';

const json = data => readReport(new File([JSON.stringify(data)], 'report.json'));

test('benchmark summary excludes captured flags and trace fields', async () => {
  const data = { challenge_id: 'sample', passed: false, error: 'Timeout', flag_captured: 'secret', trace_id: 'private' };
  assert.deepEqual(await json(data), [{ title: 'sample', status: 'FAILED', body: 'Timeout' }]);
});

test('single and grouped findings retain remediation', async () => {
  const item = { title: 'Check', severity: 'low', remediation: 'Update' };
  for (const data of [item, [item], { findings: [item] }]) {
    const [result] = await json(data);
    assert.equal(result.remediation, 'Update');
    assert.equal(result.status, 'LOW');
  }
});

test('SARIF includes results across runs', async () => {
  const result = { ruleId: 'Rule', level: 'note', message: { text: 'Review' } };
  const items = await json({ runs: [{ results: [] }, { results: [result] }] });
  assert.equal(items.length, 1);
  assert.equal(items[0].body, 'Review');
});

test('Markdown stays literal', async () => {
  const raw = '<img src="https://example.invalid">';
  assert.equal((await readReport(new File([raw], 'report.md')))[0].body, raw);
});

test('rejects invalid input and checks size before reading', async () => {
  await assert.rejects(json({}), /Expected/);
  await assert.rejects(json({ findings: [null] }), /missing its title/);
  await assert.rejects(readReport(new File(['{'], 'report.json')), /invalid JSON/);
  await assert.rejects(readReport({ size: 5242881 }), /5 MiB/);
});

test('dashboard combines source, status and text filters', () => {
  const high = { status: 'HIGH', name: 'report.json', remediation: 'Upgrade' };
  const entries = [
    { ...high, source: '1' },
    { ...high, source: '2' },
    { ...high, source: '2', status: 'LOW' },
  ];
  assert.deepEqual(filterEntries(entries, { source: '2', status: 'HIGH', query: ' UPGRADE ' }), [entries[1]]);
  assert.equal(filterEntries(entries, { query: 'report.json' }).length, 3);
  assert.deepEqual(filterEntries(entries, { query: 'unknown' }), []);
});
