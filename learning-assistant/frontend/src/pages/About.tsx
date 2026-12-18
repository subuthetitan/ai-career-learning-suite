import { useEffect, useState } from "react";
import { api } from "../api";
import { useApp } from "../store";
import { PageHead } from "../components/ui";

export default function About() {
  const { status } = useApp();
  const [a, setA] = useState<any>(null);
  useEffect(() => { api("/about").then(setA); }, []);
  const ai = status?.ai, r = status?.retrieval;
  return (
    <div className="space-y-5">
      <PageHead eyebrow="SYNAPSE" title="About this project" tone="ink" seed={8} sub="Who built it, what is running, and what it honestly cannot do." />
      <section className="card space-y-1 p-5"><h2 className="text-lg">{a?.project}</h2>
        {a && <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm"><dt className="text-muted">Student</dt><dd>{a.student} ({a.usn})</dd><dt className="text-muted">Section</dt><dd>{a.section}, Agentic AI, {a.academic_year}</dd><dt className="text-muted">Institution</dt><dd>{a.institution}</dd></dl>}
        <p className="pt-2 text-sm text-muted">{a?.auth_note}</p></section>
      <section className="card space-y-2 p-5"><h2 className="text-lg">Runtime status</h2>
        <p className="text-sm"><b>AI mode:</b> {ai?.label}</p><p className="text-sm text-muted">{ai?.note}</p>
        {ai?.configured && <p className="text-sm text-muted">Calls this session: {ai.calls}, failures: {ai.failures}{ai.last_error ? `, last error: ${ai.last_error}` : ""}</p>}
        <p className="text-sm"><b>Retrieval:</b> {r?.method} {r?.embedding_model ? `(${r.embedding_model})` : ""}</p>{r?.fallback_reason && <p className="text-sm text-warn">Fallback reason: {r.fallback_reason}</p>}</section>
      <section className="card space-y-2 p-5"><h2 className="text-lg">Honest limitations</h2><ul className="list-disc space-y-1 pl-5 text-sm text-muted">
        <li>Live AI mode was unit-tested with mocked HTTP only; it was never run against a real provider by the author.</li>
        <li>Offline answers are extractive (sentences copied from retrieved text) and offline written-answer grading is keyword coverage, not understanding.</li>
        <li>Practice questions are illustrative VTU-style, not official previous-year papers.</li>
        <li>Scanned PDFs without a text layer are rejected (no OCR). Mastery numbers are a transparent heuristic, not a validated psychometric model.</li>
        <li>The profile selector is local convenience, not authentication.</li></ul></section>
    </div>
  );
}
