import { useState } from "react";
import { api } from "../api";
import { useApp } from "../store";

/** One MCQ check question. Answers go through the real quiz/grading/mastery pipeline. */
export function MiniQuestion({ q }: { q: any }) {
  const { profile, subject, bump } = useApp();
  const [sel, setSel] = useState<number | null>(null);
  const [res, setRes] = useState<any>(null);
  const check = async () => {
    setRes(await api("/quiz/check", { body: { profile_id: profile, subject_id: subject, qid: q.id, answer: sel } })); bump();
  };
  return (
    <div className="card p-4" data-testid="check-question">
      <p className="font-medium">{q.question}</p>
      <div className="mt-2 space-y-2" role="radiogroup" aria-label="Options">
        {q.options.map((o: string, i: number) => (
          <label key={i} className={`flex cursor-pointer items-start gap-2 rounded-lg border p-2 text-sm ${res ? (i === res.correct_index ? "border-good bg-good/10" : i === sel ? "border-bad bg-bad/10" : "border-line") : sel === i ? "border-teal bg-teal-soft" : "border-line hover:bg-sunk"}`}>
            <input type="radio" name={q.id} checked={sel === i} disabled={!!res} onChange={() => setSel(i)} className="mt-1" />{o}</label>))}
      </div>
      {!res && <button className="btn btn-primary mt-3" disabled={sel === null} onClick={check}>Check answer</button>}
      {res && <p className="mt-3 text-sm" role="status"><b>{res.correct ? "Correct." : "Not quite."}</b> {res.explanation} <span className="text-muted">Mastery updated: {`${Math.round(res.mastery_before * 100)}% to ${Math.round(res.mastery_after * 100)}%`}</span></p>}
    </div>
  );
}
