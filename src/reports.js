const text = value => typeof value === 'string' ? value.trim() : '';

function finding(item) {
  if (!text(item?.title)) throw new Error('A finding is missing its title.');
  return {
    title: text(item.title),
    status: text(item.severity).toUpperCase() || 'UNRATED',
    body: text(item.description),
    remediation: text(item.remediation) || text(item.recommendation),
  };
}

function sarifResults(run) {
  if (!Array.isArray(run?.results)) throw new Error('Invalid SARIF results.');
  return run.results.map(result => {
    const message = text(result?.message?.text) || text(result?.message?.markdown);
    if (!message) throw new Error('A SARIF result is missing its message.');
    return finding({
      title: text(result.ruleId) || 'SARIF result',
      severity: text(result.properties?.severity) || text(result.level) || 'warning',
      description: message,
      remediation: result.properties?.remediation,
    });
  });
}

export async function readReport(file) {
  if (file.size > 5 * 1024 * 1024) throw new Error('Select a file up to 5 MiB.');
  const raw = (await file.text()).trim();
  if (!raw) throw new Error('The report is empty.');
  if (/\.md$/i.test(file.name)) {
    return [{ title: 'Markdown report', status: 'TEXT', body: raw }];
  }
  if (!/\.(json|sarif)$/i.test(file.name)) throw new Error('Unsupported file extension.');
  let data;
  try {
    data = JSON.parse(raw);
  } catch {
    throw new Error('The report contains invalid JSON.');
  }
  if (Array.isArray(data?.runs)) return data.runs.flatMap(sarifResults);
  if (text(data?.challenge_id) && typeof data.passed === 'boolean') {
    return [{
      title: [text(data.challenge_id), text(data.challenge_name)].filter(Boolean).join(' · '),
      status: data.passed ? 'PASSED' : 'FAILED',
      body: [text(data.agent_summary), text(data.error)].filter(Boolean).join('\n\n'),
    }];
  }
  if (Array.isArray(data?.findings)) return data.findings.map(finding);
  if (Array.isArray(data)) return data.map(finding);
  if (text(data?.title) && (text(data.severity) || text(data.description))) return [finding(data)];
  throw new Error('Expected Decepticon findings, a benchmark report or SARIF results.');
}

export function filterEntries(entries, { source, status, query }) {
  const search = query.trim().toLowerCase();
  return entries.filter(item =>
    (!source || item.source === source) &&
    (!status || item.status === status) &&
    (!search || [item.name, item.title, item.status, item.body, item.remediation]
      .some(value => value?.toLowerCase().includes(search)))
  );
}
