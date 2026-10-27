// Houdt de issues automatisch bij. Wordt aangeroepen vanuit .github/workflows/taken-bijwerken.yml.
//
// 1. PR gemerged met "Closes #N" → de regel van de PR-auteur in "Wie doet wat" van #N wordt afgevinkt.
//    "Hoort bij #N" / "Deel van #N" → alleen een reactie op #N, niets afgevinkt.
// 2. Alle vinkjes in een issue af → issue wordt gesloten (en gaat op het bord naar Done).
// 3. De overzichten "📋 Leeruitkomsten <naam>" krijgen een vinkje per indicator zodra alle gekoppelde
//    taken af zijn voor die persoon (issue gesloten, of zijn/haar eigen regel afgevinkt).
//
// Leest alleen tekst uit de PR (titel/body); er wordt geen code uit de PR uitgevoerd.

const PEOPLE = { joranf: 'Joran', leviven2: 'Levi', issamam: 'Issam' };
const OVERVIEW_PREFIX = '📋 Leeruitkomsten ';
const BOX = /^(\s*[-*]\s+\[)([ xX])(\]\s*)(.*)$/;
const LIST = '((?:#\\d+(?:\\s*(?:,|\\ben\\b|\\band\\b|&)\\s*)?)+)';
const CLOSING = new RegExp(`\\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|sluit)\\b:?\\s+${LIST}`, 'gi');
const RELATED = new RegExp(`\\b(?:hoort bij|deel van|refs?|related to)\\b:?\\s+${LIST}`, 'gi');

const numbersIn = (text, re) =>
  [...new Set([...text.matchAll(re)].flatMap((m) => [...m[1].matchAll(/#(\d+)/g)].map((x) => Number(x[1]))))];

const boxes = (body) =>
  (body || '').split(/\r?\n/).map((l) => l.match(BOX)).filter(Boolean).map((m) => ({ checked: m[2] !== ' ', text: m[4] }));

const isPersonLine = (text, name) => new RegExp(`^\\*\\*\\s*${name}\\s*:?\\s*\\*\\*`, 'i').test(text.trim());

const isOverview = (issue) => issue.title.startsWith(OVERVIEW_PREFIX);

const allChecked = (issue) => {
  const b = boxes(issue.body);
  return b.length > 0 && b.every((x) => x.checked);
};

// Is het deel van `name` in dit issue af?
function doneFor(issue, name) {
  if (!issue) return false;
  if (issue.state === 'closed') return true;
  const own = boxes(issue.body).filter((b) => isPersonLine(b.text, name));
  return own.length > 0 && own.every((b) => b.checked);
}

// Zet de vinkjes van `name` aan. Geeft de nieuwe body terug (of null als er geen regel van `name` is).
function tickPerson(body, name) {
  const eol = body.includes('\r\n') ? '\r\n' : '\n';
  let found = false;
  const lines = body.split(/\r?\n/).map((line) => {
    const m = line.match(BOX);
    if (!m || !isPersonLine(m[4], name)) return line;
    found = true;
    return `${m[1]}x${m[3]}${m[4]}`;
  });
  return found ? lines.join(eol) : null;
}

module.exports = async ({ github, context, core, dryRun = false }) => {
  const { owner, repo } = context.repo;
  const log = (msg) => core.info(msg);

  const all = await github.paginate(github.rest.issues.listForRepo, { owner, repo, state: 'all', per_page: 100 });
  const issues = new Map(all.filter((i) => !i.pull_request).map((i) => [i.number, i]));

  const updateBody = async (issue, body) => {
    log(`#${issue.number}: body bijwerken`);
    if (!dryRun) await github.rest.issues.update({ owner, repo, issue_number: issue.number, body });
    issue.body = body;
  };
  const comment = async (issue, body) => {
    log(`#${issue.number}: reactie → ${body.split('\n')[0]}`);
    if (!dryRun) await github.rest.issues.createComment({ owner, repo, issue_number: issue.number, body });
  };
  const close = async (issue, why) => {
    log(`#${issue.number}: sluiten (${why})`);
    if (!dryRun) {
      await github.rest.issues.createComment({ owner, repo, issue_number: issue.number, body: `🏁 ${why} → issue automatisch gesloten.` });
      await github.rest.issues.update({ owner, repo, issue_number: issue.number, state: 'closed', state_reason: 'completed' });
    }
    issue.state = 'closed';
  };

  const event = context.eventName;

  // 1. Gemergde PR
  if (event === 'pull_request_target') {
    const pr = context.payload.pull_request;
    if (!pr.merged) return;
    const text = `${pr.title}\n${pr.body || ''}`.replace(/<!--[\s\S]*?-->/g, '');
    const name = PEOPLE[pr.user.login.toLowerCase()];
    const closing = numbersIn(text, CLOSING);
    const related = numbersIn(text, RELATED).filter((n) => !closing.includes(n));
    const logLine = (text.match(/\*\*Logregel:\*\*\s*(.+)/) || [])[1]?.trim();
    const where = `PR #${pr.number} van @${pr.user.login} is gemerged in \`${pr.base.ref}\``;
    const extra = logLine ? `\n\nLogregel: ${logLine}` : '';

    for (const n of closing) {
      const issue = issues.get(n);
      if (!issue || isOverview(issue)) continue;
      const newBody = name ? tickPerson(issue.body || '', name) : null;
      if (newBody !== null) {
        if (newBody !== issue.body) await updateBody(issue, newBody);
        await comment(issue, `✅ ${where}. Deel van **${name}** afgevinkt.${extra}`);
      } else {
        await comment(issue, `ℹ️ ${where}, maar er staat geen regel voor ${name ? `**${name}**` : `@${pr.user.login}`} in dit issue. Vink het juiste deel zelf af.${extra}`);
      }
      if (issue.state === 'open' && allChecked(issue)) await close(issue, 'Alle onderdelen zijn af');
    }
    for (const n of related) {
      const issue = issues.get(n);
      if (!issue || isOverview(issue)) continue;
      await comment(issue, `🔗 ${where} (hoort bij dit issue, nog niets afgevinkt).${extra}`);
    }
  }

  // 2. Iemand heeft de vinkjes in een issue aangepast
  if (event === 'issues' && context.payload.action === 'edited' && context.payload.changes?.body) {
    const issue = issues.get(context.payload.issue.number);
    if (issue && !isOverview(issue) && issue.state === 'open' && allChecked(issue)) {
      await close(issue, 'Alle onderdelen zijn afgevinkt');
    }
  }

  // Handmatig of 's ochtends: alles nalopen
  if (event === 'workflow_dispatch' || event === 'schedule') {
    for (const issue of issues.values()) {
      if (!isOverview(issue) && issue.state === 'open' && allChecked(issue)) {
        await close(issue, 'Alle onderdelen zijn afgevinkt');
      }
    }
  }

  // 3. Overzichten per persoon bijwerken
  for (const overview of issues.values()) {
    if (!isOverview(overview)) continue;
    const name = overview.title.slice(OVERVIEW_PREFIX.length).trim();
    const eol = (overview.body || '').includes('\r\n') ? '\r\n' : '\n';
    const lines = (overview.body || '').split(/\r?\n/).map((line) => {
      const m = line.match(BOX);
      if (!m || /nog geen taak/i.test(m[4])) return line;
      const target = m[4].includes('→') ? m[4].split('→').slice(1).join('→') : m[4];
      const refs = [...target.matchAll(/#(\d+)/g)].map((x) => Number(x[1]));
      if (refs.length === 0) return line;
      const done = refs.every((n) => doneFor(issues.get(n), name));
      return `${m[1]}${done ? 'x' : ' '}${m[3]}${m[4]}`;
    });
    const body = lines.join(eol);
    if (body !== overview.body) await updateBody(overview, body);
  }
};
