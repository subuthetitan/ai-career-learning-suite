import { Activity } from "lucide-react";
export function Events({ events, title = "Agent activity (real events from this run)" }: { events?: any[]; title?: string }) {
  if (!events?.length) return null;
  return (
    <details className="card p-3" open>
      <summary className="flex cursor-pointer items-center gap-2 text-sm font-medium"><Activity className="h-4 w-4 text-teal" aria-hidden />{title}</summary>
      <ol className="mt-3 space-y-2" data-testid="events">
        {events.map((e, i) => (
          <li key={i} className="rounded-lg border border-line bg-sunk p-2 text-sm">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-medium">{e.agent}</span>
              <span className={`chip ${e.status === "ok" ? "" : "border-bad/50 text-bad"}`}>{e.status}</span>
              <span className="chip mono">{e.tool}</span>
              <span className="ml-auto text-xs text-muted">{e.duration_ms} ms</span>
            </div>
            <p className="mt-1 text-muted">{e.summary}</p>
          </li>
        ))}
      </ol>
    </details>
  );
}
