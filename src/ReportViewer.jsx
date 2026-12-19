import React, { useRef, useState } from 'react';
import { FileText, X } from 'lucide-react';
import { readReport } from './reports';

function Review({ report }) {
  const [query, setQuery] = useState('');
  const [page, setPage] = useState(0);
  const items = report.items.filter(item =>
    [item.title, item.status, item.body, item.remediation].some(value =>
      value?.toLowerCase().includes(query.toLowerCase().trim())
    )
  );
  const start = page * 20;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3 justify-between items-center">
        <p className="break-all">{report.name} · {items.length} of {report.items.length} entries</p>
        <input type="search" aria-label="Filter reports" placeholder="Filter by text or severity"
          className="max-w-full bg-black border border-zinc-700 rounded px-3 py-2"
          value={query} onChange={event => { setQuery(event.target.value); setPage(0); }} />
      </div>
      {items.length > 20 && <div className="flex gap-4">
        <button disabled={!page} className="disabled:opacity-40" onClick={() => setPage(page - 1)}>Previous</button>
        <span>{start + 1}–{Math.min(start + 20, items.length)}</span>
        <button disabled={start + 20 >= items.length} className="disabled:opacity-40" onClick={() => setPage(page + 1)}>Next</button>
      </div>}
      {!items.length && <p>{report.items.length ? 'No matching entries.' : 'No findings in this report.'}</p>}
      {items.slice(start, start + 20).map((item, index) => (
        <article key={index} className="rounded border border-zinc-800 bg-black p-4 space-y-3 [overflow-wrap:anywhere]">
          <h3 className="font-bold text-white"><span className="text-red-400 mr-3">{item.status}</span>{item.title}</h3>
          {item.body && <p className="whitespace-pre-wrap leading-relaxed">{item.body}</p>}
          {item.remediation && <div className="whitespace-pre-wrap"><h4 className="text-emerald-400 mb-1">Remediation</h4>{item.remediation}</div>}
        </article>
      ))}
    </div>
  );
}

export default function ReportViewer() {
  const dialog = useRef(null);
  const request = useRef(0);
  const [report, setReport] = useState(null);
  const [notice, setNotice] = useState('');

  function clear() {
    request.current++;
    setReport(null);
    setNotice('');
  }

  async function openFile(event) {
    const file = event.target.files[0];
    if (!file) return;
    event.target.value = '';
    clear();
    const id = request.current;
    setNotice('Reading report…');
    try {
      const items = await readReport(file);
      if (id !== request.current) return;
      setReport({ name: file.name, items });
      setNotice('');
    } catch (error) {
      if (id === request.current) setNotice(error.message);
    }
  }

  return (
    <>
      <button onClick={() => dialog.current.showModal()} aria-haspopup="dialog"
        className="flex items-center gap-2 rounded border border-red-800 px-3 py-2 text-red-300 hover:bg-red-950">
        <FileText size={15} /> Decepticon reports
      </button>
      <dialog ref={dialog} onClose={clear} aria-labelledby="report-heading"
        className="w-[min(94vw,52rem)] max-h-[85vh] overflow-y-auto rounded-lg border border-zinc-700 bg-zinc-950 text-zinc-200 select-text font-normal text-sm tracking-normal backdrop:bg-black/80">
        <div className="sticky top-0 bg-zinc-950 flex justify-between items-center border-b border-zinc-800 p-4">
          <h2 id="report-heading" className="font-bold text-white">Decepticon reports</h2>
          <button aria-label="Close reports" onClick={() => dialog.current.close()} className="p-1 hover:text-red-400"><X size={20} /></button>
        </div>
        <div className="p-5 space-y-4">
          <p className="text-zinc-400">Open a saved finding, benchmark JSON, SARIF or Markdown file up to 5 MiB. Files stay in this tab and clear when you close the viewer.</p>
          <input type="file" accept=".json,.md,.sarif" aria-label="Open saved report" onChange={openFile}
            className="max-w-full file:cursor-pointer file:bg-red-950 file:text-red-200 file:rounded file:border-0 file:p-2 file:mr-3" />
          <p role="status" className="text-amber-300">{notice}</p>
          {report && <Review report={report} />}
        </div>
      </dialog>
    </>
  );
}
