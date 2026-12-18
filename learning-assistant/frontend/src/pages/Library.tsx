import { useEffect, useRef, useState } from "react";
import { FileText, RefreshCw, Trash2, Upload, Plus, Wand2 } from "lucide-react";
import { api } from "../api";
import { useApp } from "../store";
import { Empty, ErrorBox, Note, Spinner, useAsync, PageHead } from "../components/ui";

export default function Library() {
  const { subject, subjects, setSubject, refreshAll, refreshStatus, status, bump, tick } = useApp();
  const cur = subjects.find(s => s.id === subject);
  const [docs, setDocs] = useState<any[] | null>(null);
  const [topics, setTopics] = useState<any[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const { busy, err, run, setErr } = useAsync();
  const file = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);
  const [newName, setNewName] = useState("");
  const [tname, setTname] = useState("");
  const load = () => { api(`/subjects/${subject}/documents`).then(setDocs).catch(e => setErr(e.message)); api(`/subjects/${subject}/topics`).then(setTopics).catch(() => {}); };
  useEffect(load, [subject, tick]);

  const upload = (f: File | undefined) => f && run(async () => {
    setMsg(null);
    const fd = new FormData(); fd.append("file", f);
    const d = await api(`/subjects/${subject}/documents`, { form: fd });
    setMsg(d.duplicate ? `"${d.filename}" is already indexed (same content), nothing duplicated.` : `Indexed "${d.filename}": ${d.pages} page(s), ${d.chunk_count} chunks via ${d.indexer}.`);
    load(); refreshAll(); refreshStatus(); bump();
  });
  const del = (id: string) => run(async () => { await api(`/documents/${id}`, { method: "DELETE" }); load(); refreshAll(); });
  const reindex = (id: string) => run(async () => { const d = await api(`/documents/${id}/reindex`, { method: "POST" }); setMsg(`Re-indexed ${d.filename}: ${d.chunk_count} chunks.`); load(); });
  const createSubject = () => run(async () => { const s = await api("/subjects", { body: { name: newName } }); setNewName(""); await refreshAll(); setSubject(s.id); });
  const rm = (t: string) => run(async () => { await api(`/subjects/${subject}/topics/${t}`, { method: "DELETE" }); load(); bump(); });
  const addTopic = () => run(async () => { await api(`/subjects/${subject}/topics`, { body: { name: tname, prereqs: topics.length ? [topics[topics.length - 1].id] : [] } }); setTname(""); load(); bump(); });
  const derive = () => run(async () => { await api(`/subjects/${subject}/derive-topics`, { method: "POST" }); load(); bump(); });
  const delSubject = () => run(async () => { await api(`/subjects/${subject}`, { method: "DELETE" }); setSubject("cn"); refreshAll(); });
  const ret = status?.retrieval;

  return (
    <div className="space-y-6">
      <PageHead eyebrow="Your material" title="Library" tone="teal" seed={2} sub={<>Upload study material for <b>{cur?.name}</b>. PDF, TXT, MD and DOCX up to {status?.max_upload_mb ?? 10} MB. Files stay on this computer.</>} />
      <ErrorBox msg={err} />
      {msg && <div role="status" className="rounded-lg border border-teal/40 bg-teal-soft p-3 text-sm" data-testid="upload-msg">{msg}</div>}
      <section className="card p-5">
        <div onDragOver={e => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={e => { e.preventDefault(); setDrag(false); upload(e.dataTransfer.files[0]); }}
          className={`flex flex-col items-center gap-2 rounded-2xl border-2 border-dashed p-10 text-center transition-colors ${drag ? "border-teal bg-teal-soft" : "border-teal/40 bg-gradient-to-b from-teal-soft/60 to-transparent"}`}>
          <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-teal text-paper shadow-lg"><Upload className="h-7 w-7" aria-hidden /></span>
          <p>Drop a file here, or</p>
          <input ref={file} type="file" accept=".pdf,.txt,.md,.docx" className="sr-only" id="file-input" data-testid="file-input" onChange={e => { upload(e.target.files?.[0]); e.target.value = ""; }} />
          <label htmlFor="file-input" className="btn btn-primary cursor-pointer">Choose file</label>
          {busy && <Spinner label="Extracting, chunking and indexing" />}
          <p className="text-xs text-muted">A sample is provided in <span className="mono">sample_materials/</span> (original TCP/IP, subnetting, DNS and FTP notes).</p>
        </div>
        <p className="mt-3 text-xs text-muted" data-testid="retrieval-status">Retrieval: <b>{ret?.method === "semantic+keyword" ? "semantic (all-MiniLM-L6-v2 + ChromaDB) with keyword BM25" : ret?.method === "keyword-bm25-fallback" ? "keyword BM25 fallback (embedding model unavailable)" : "embedding model loads on first search"}</b>{ret?.fallback_reason ? ` - ${ret.fallback_reason}` : ""}.</p>
      </section>
      <section aria-labelledby="docs"><h2 id="docs" className="mb-3 text-2xl">Documents</h2>
        {docs === null ? <Spinner /> : docs.length === 0 ? <Empty title="No documents yet" hint="Without uploads, answers come from the built-in notes (labelled) and the tutor modes still work." /> :
          <ul className="space-y-2" data-testid="doc-list">{docs.map(d => (
            <li key={d.id} className="card tilt flex flex-wrap items-center gap-3 p-4"><span className="flex h-11 w-11 items-center justify-center rounded-xl bg-coral-soft text-coral"><FileText className="h-5 w-5" aria-hidden /></span>
              <div className="min-w-0 flex-1"><div className="truncate font-medium">{d.filename}</div><div className="text-xs text-muted">{d.pages} page(s) - {d.chunk_count} chunks - {(d.size / 1024).toFixed(0)} KB - {d.indexer}</div></div>
              <button className="btn" onClick={() => reindex(d.id)} aria-label={`Re-index ${d.filename}`}><RefreshCw className="h-4 w-4" />Re-index</button>
              <button className="btn" onClick={() => del(d.id)} aria-label={`Delete ${d.filename}`}><Trash2 className="h-4 w-4" />Delete</button></li>))}</ul>}
      </section>
      <section className="card p-5"><h2 className="text-lg">Topics ({topics.length})</h2>
        {cur?.builtin ? <Note>Built-in subject: the topic graph and notes are fixed. Create your own subject below to edit topics.</Note> : <>
          <p className="mb-3 text-sm text-muted">Topics are derived automatically from headings, or by clustering similar chunks when there are no headings. Edit freely.</p>
          <div className="mb-3 flex flex-wrap gap-2"><button className="btn" onClick={derive}><Wand2 className="h-4 w-4" />Re-derive from material</button>
            <input className="input !w-56" placeholder="New topic name" value={tname} onChange={e => setTname(e.target.value)} aria-label="New topic name" /><button className="btn" disabled={tname.length < 2} onClick={addTopic}><Plus className="h-4 w-4" />Add</button></div></>}
        <ul className="flex flex-wrap gap-2">{topics.map(t => <li key={t.id} className="chip !text-ink">{t.name}{!cur?.builtin && <button className="ml-2 text-muted hover:text-bad" onClick={() => rm(t.id)} aria-label={`Remove topic ${t.name}`}>x</button>}</li>)}</ul>
      </section>
      <section className="card p-5"><h2 className="text-lg">Subjects</h2>
        <p className="mb-3 text-sm text-muted">Create another subject (for example Operating Systems), upload its notes, and Synapse builds a topic graph, a question set and a plan for it.</p>
        <div className="flex flex-wrap gap-2"><input className="input !w-64" placeholder="Subject name" value={newName} onChange={e => setNewName(e.target.value)} aria-label="New subject name" /><button className="btn btn-primary" disabled={newName.length < 2} onClick={createSubject}>Create subject</button>
          {cur && !cur.builtin && <button className="btn" onClick={delSubject}><Trash2 className="h-4 w-4" />Delete this subject</button>}</div></section>
    </div>
  );
}
