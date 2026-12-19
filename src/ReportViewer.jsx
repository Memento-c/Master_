import React, { useMemo, useRef, useState } from 'react';
import {
  AlertTriangle, ChevronRight, Files, FileText, List, Lock, Search, ShieldCheck, Upload, X,
} from 'lucide-react';
import { filterEntries, readReport } from './reports';

const PAGE_SIZE = 20;
const defaults = { query: '', source: '', status: '' };
const urgent = item => ['CRITICAL', 'HIGH'].includes(item.status);

function Overview({ reports, entries }) {
  const stats = [
    ['Reports', reports.length, Files, 'text-sky-300'],
    ['Total entries', entries.length, List, 'text-violet-300'],
    ['High or critical', entries.filter(urgent).length, AlertTriangle, 'text-red-400'],
    ['With remediation', entries.filter(item => item.remediation).length, ShieldCheck, 'text-emerald-300'],
  ];
  return (
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4 sm:gap-4">
      {stats.map(([label, count, Icon, color]) => (
        <div key={label} className="rounded-xl border border-white/10 bg-[#15161b] p-4 sm:p-5">
          <dt className="flex items-center justify-between gap-1 text-xs sm:text-sm text-zinc-400">
            {label}<Icon size={17} className={color} />
          </dt>
          <dd className="mt-3 text-3xl font-semibold tabular-nums">{count.toLocaleString()}</dd>
        </div>
      ))}
    </dl>
  );
}

function Entry({ item }) {
  return (
    <details className="group border-t border-white/10 [overflow-wrap:anywhere]">
      <summary className="flex list-none cursor-pointer items-center gap-3 p-4 hover:bg-white/5">
        <ChevronRight className="shrink-0 text-zinc-400 group-open:rotate-90" size={16} />
        <div className="min-w-0 flex-1">
          <h3 className="font-medium">{item.title}</h3>
          <p className="mt-1 text-xs text-zinc-400">{item.name}</p>
        </div>
        <span className={'max-w-[35%] rounded px-2 py-1 text-xs font-mono ' +
          (urgent(item) ? 'text-red-300 bg-red-400/10' : 'text-zinc-200 bg-white/10')}>{item.status}</span>
      </summary>
      <div className="px-5 pb-5 sm:pl-11 whitespace-pre-wrap text-sm leading-6 text-zinc-300">
        {item.body || 'No description provided.'}
        {item.remediation && <section><h4 className="mt-4 font-semibold text-emerald-300">Remediation</h4>{item.remediation}</section>}
      </div>
    </details>
  );
}

function Entries({ reports, entries }) {
  const [filters, setFilters] = useState(defaults);
  const [page, setPage] = useState(0);
  const update = change => { setFilters({ ...filters, ...change }); setPage(0); };
  const statuses = useMemo(() => [...new Set(entries.map(item => item.status))].sort(), [entries]);
  const matches = useMemo(() => filterEntries(entries, filters), [entries, filters]);
  const start = page * PAGE_SIZE;
  const end = Math.min(start + PAGE_SIZE, matches.length);

  return (
    <section className="rounded-xl border border-white/10 bg-[#15161b]">
      <div className="p-4 sm:p-5 space-y-4">
        <h2 className="font-semibold">Report entries <span className="ml-1 text-zinc-400">{matches.length}</span></h2>
        <div className="grid gap-3 sm:grid-cols-[2fr_1fr_1fr_auto]">
          <label className="report-control flex items-center gap-2">
            <Search size={16} className="text-zinc-400" />
            <input type="search" className="min-w-0 w-full bg-transparent" aria-label="Search entries"
              placeholder="Search reports and remediation" value={filters.query} onChange={e => update({ query: e.target.value })} />
          </label>
          <select className="report-control" aria-label="Report source" value={filters.source} onChange={e => update({ source: e.target.value })}>
            <option value="">All reports</option>
            {reports.map(r => <option key={r.id} value={r.id}>{r.name} ({r.items.length})</option>)}
          </select>
          <select className="report-control" aria-label="Severity or status" value={filters.status} onChange={e => update({ status: e.target.value })}>
            <option value="">All statuses</option>
            {statuses.map(status => <option key={status}>{status}</option>)}
          </select>
          <button className="text-sm text-red-300" onClick={() => update(defaults)}>Reset filters</button>
        </div>
      </div>
      {matches.slice(start, end).map(item => <Entry key={item.id} item={item} />)}
      {!matches.length && <p className="p-6 text-center text-zinc-400">{entries.length ? 'No matching entries.' : 'These reports contain no entries.'}</p>}
      {matches.length > PAGE_SIZE && (
        <div className="flex items-center justify-between p-4 border-t border-white/10 text-sm">
          <button disabled={!page} className="disabled:opacity-40" onClick={() => setPage(page - 1)}>Previous</button>
          {start + 1}–{end} of {matches.length}
          <button disabled={end === matches.length} className="disabled:opacity-40" onClick={() => setPage(page + 1)}>Next</button>
        </div>
      )}
    </section>
  );
}

export default function ReportViewer() {
  const input = useRef(null);
  const [reports, setReports] = useState([]);
  const [errors, setErrors] = useState([]);
  const [busy, setBusy] = useState(false);
  const entries = useMemo(() => reports.flatMap(r => r.items), [reports]);

  async function addFiles(files) {
    if (!files.length || busy) return;
    if (files.length + reports.length > 50) {
      setErrors(['Select up to 50 reports in total.']);
      return;
    }
    setBusy(true);
    const added = [];
    const issues = [];
    let size = reports.reduce((sum, r) => sum + r.size, 0);
    for (const file of files) {
      try {
        if (size + file.size > 25 * 1024 * 1024) throw new Error('Dashboard limit of 25 MiB exceeded.');
        const items = await readReport(file);
        const id = String(reports.length + added.length + 1);
        const name = id + ' · ' + file.name;
        added.push({ id, name, size: file.size, items: items.map((item, index) => ({
          ...item, source: id, name, id: id + '-' + index,
        })) });
        size += file.size;
      } catch (error) {
        issues.push(file.name + ' — ' + error.message);
      }
    }
    setReports([...reports, ...added]);
    setErrors(issues);
    setBusy(false);
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-8 sm:py-12 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="font-mono text-xs uppercase tracking-[.18em] text-red-400">Decepticon</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">Report dashboard</h1>
        </div>
        <input hidden ref={input} type="file" multiple accept=".json,.md,.sarif" aria-label="Open saved reports"
          onChange={e => { addFiles(Array.from(e.target.files)); e.target.value = ''; }} />
        {reports.length > 0 && <div className="flex items-center gap-4">
          <button className="text-sm text-zinc-300" disabled={busy} onClick={() => { setReports([]); setErrors([]); }}>Clear all</button>
          <button className="report-button" disabled={busy} onClick={() => input.current.click()}><Upload size={16} /> Add reports</button>
        </div>}
      </div>
      <Overview reports={reports} entries={entries} />
      {busy && <p role="status">Reading reports…</p>}
      {errors.length > 0 && <div role="alert" className="rounded-lg bg-amber-400/10 p-4 text-sm text-amber-200 break-words">
        <button className="float-right" aria-label="Dismiss errors" onClick={() => setErrors([])}><X size={18} /></button>
        {errors.map((error, index) => <p key={index}>{error}</p>)}
      </div>}
      {reports.length ? <Entries key={reports.length} reports={reports} entries={entries} /> : (
        <section className="rounded-xl border border-dashed border-zinc-700 bg-[#121318] px-4 py-16 text-center"
          onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); addFiles(Array.from(e.dataTransfer.files)); }}>
          <div className="mx-auto mb-6 relative w-24 h-20 text-red-300" aria-hidden="true">
            <FileText size={64} strokeWidth={1.2} className="absolute left-1 top-1 -rotate-12 text-zinc-600" />
            <FileText size={72} strokeWidth={1.2} className="absolute right-0 rotate-12 fill-[#291c22]" />
          </div>
          <h2 className="text-xl font-semibold">Drop saved reports here</h2>
          <p className="mt-2 text-sm text-zinc-400">Review findings, benchmark results and remediation together.</p>
          <button disabled={busy} className="report-button my-6" onClick={() => input.current.click()}><Upload size={16} /> Import reports</button>
          <p className="text-xs text-zinc-400">JSON, SARIF or Markdown · 5 MiB per file</p>
        </section>
      )}
      <p className="flex items-start gap-2 text-xs leading-5 text-zinc-400">
        <Lock size={14} className="mt-0.5 shrink-0" />Reports stay in this tab until cleared or refreshed. Up to 50 files and 25 MiB total.
      </p>
    </div>
  );
}
