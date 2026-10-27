// Draaien: node --test .github/scripts/taken-bijwerken.test.js
const test = require('node:test');
const assert = require('node:assert');
const run = require('./taken-bijwerken.js');

const issue = (number, title, body, state = 'open') => ({ number, title, body, state });

async function simulate(issues, eventName, payload) {
  const github = { paginate: async () => issues, rest: { issues: { listForRepo: null } } };
  const context = { repo: { owner: 'o', repo: 'r' }, eventName, payload };
  await run({ github, context, core: { info: () => {} }, dryRun: true });
  return Object.fromEntries(issues.map((i) => [i.number, i]));
}

const pr = (body, login = 'JoranF') => ({
  pull_request: { merged: true, number: 99, title: 'Iets', body, user: { login }, base: { ref: 'prototype/iteration-2' } },
});

test('Closes vinkt alleen de regel van de PR-auteur af', async () => {
  const r = await simulate(
    [issue(1, 'Word-export', '- [ ] **Joran:** knop\n- [ ] **Issam:** endpoint')],
    'pull_request_target', pr('Closes #1'),
  );
  assert.match(r[1].body, /\[x\] \*\*Joran:/);
  assert.match(r[1].body, /\[ \] \*\*Issam:/);
  assert.equal(r[1].state, 'open');
});

test('issue sluit als alle regels af zijn', async () => {
  const r = await simulate(
    [issue(1, 'Scherm', '- [x] **Levi:** a\n- [ ] **Joran:** b')],
    'pull_request_target', pr('Fixes #1'),
  );
  assert.equal(r[1].state, 'closed');
});

test('Hoort bij vinkt niets af', async () => {
  const r = await simulate([issue(1, 'Scherm', '- [ ] **Joran:** b')], 'pull_request_target', pr('Hoort bij #1'));
  assert.match(r[1].body, /\[ \] \*\*Joran:/);
});

test('Closes in een HTML-commentaar telt niet', async () => {
  const r = await simulate([issue(1, 'Scherm', '- [ ] **Joran:** b')], 'pull_request_target', pr('<!-- Closes #1 -->'));
  assert.match(r[1].body, /\[ \] \*\*Joran:/);
});

test('overzicht: vinkje als eigen deel af is of issue dicht', async () => {
  const r = await simulate(
    [
      issue(1, 'Oud', '', 'closed'),
      issue(2, 'Samen', '- [x] **Joran:** a\n- [ ] **Issam:** b'),
      issue(3, 'Open', '- [ ] **Joran:** c'),
      issue(9, '📋 Leeruitkomsten Joran', '- [ ] **ind. 1** a → #1 #2\n- [x] **ind. 2** b → #3\n- [ ] **ind. 3** → ⚠️ nog geen taak (zie #189)'),
    ],
    'workflow_dispatch', {},
  );
  const lines = r[9].body.split('\n');
  assert.match(lines[0], /^- \[x\]/);
  assert.match(lines[1], /^- \[ \]/); // terug uitgevinkt: #3 is nog niet af
  assert.match(lines[2], /^- \[ \]/);
});

test('handmatig alles afvinken sluit het issue', async () => {
  const r = await simulate(
    [issue(5, 'Taak', '- [x] **Joran:** a')],
    'issues', { action: 'edited', changes: { body: { from: '' } }, issue: { number: 5 } },
  );
  assert.equal(r[5].state, 'closed');
});
