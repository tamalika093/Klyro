import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { ChevronRight } from "lucide-react";
import { getMemories } from "../api/memories";
import { useAsync, type AsyncState } from "../hooks/useAsync";
import { byNewest } from "../utils/format";
import { Findings } from "../components/memories/Findings";
import { Ledger } from "../components/memories/RecordRow";
import { ErrorState, LedgerSkeleton, EmptyState } from "../components/common/States";
import type { Memory } from "../types/memory";

const EXAMPLES = [
  "Why did the authentication endpoint return 401?",
  "Which router configuration previously caused 404?",
  "What solution was verified for database connection errors?",
];

function Tally({ list }: { list: AsyncState<Memory[]> }) {
  if (list.loading) return <p className="tally muted mono small">Counting records…</p>;
  if (list.error || !list.data) return <p className="tally muted mono small">Record counts unavailable</p>;
  const d = list.data;
  const n = (f: (m: Memory) => boolean) => d.filter(f).length;
  return (
    <p className="tally mono small">
      <span>{d.length} records</span>
      <span className="tone-fail">{n((m) => m.memory_type === "failed_attempt")} failed attempts</span>
      <span className="tone-ok">{n((m) => m.memory_type === "verified_solution")} verified solutions</span>
      <span>{n((m) => m.status === "pending")} pending</span>
    </p>
  );
}

export default function Workspace() {
  const [text, setText] = useState("");
  const [submitted, setSubmitted] = useState("");

  const recent = useAsync(() => getMemories(), []);
  const found = useAsync(() => (submitted ? getMemories({ query: submitted }) : Promise.resolve(undefined)), [submitted]);

  const run = (q: string) => {
    setText(q);
    setSubmitted(q.trim());
  };
  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    run(text);
  };

  return (
    <div className="page page-workspace">
      <form className="prompt" onSubmit={onSubmit} role="search">
        <label htmlFor="ws-q" className="prompt-label">
          What are you working on?
        </label>
        <div className="prompt-box">
          <ChevronRight size={22} className="prompt-caret" aria-hidden />
          <input
            id="ws-q"
            className="prompt-input"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Error message, file or area"
            autoComplete="off"
            autoFocus
          />
          <button className="btn btn-primary" type="submit" disabled={!text.trim()}>
            Search memory
          </button>
        </div>
        <p className="prompt-help muted small">
          Searches record titles and content through the backend. Nothing is ranked or summarised here.
        </p>
      </form>

      {!submitted && (
        <ul className="examples">
          {EXAMPLES.map((ex) => (
            <li key={ex}>
              <button className="link-btn" onClick={() => run(ex)}>
                {ex}
              </button>
            </li>
          ))}
        </ul>
      )}

      {submitted ? (
        <section className="results" aria-live="polite">
          {found.loading ? (
            <LedgerSkeleton />
          ) : found.error ? (
            <ErrorState error={found.error} onRetry={found.reload} />
          ) : (
            <Findings results={found.data ?? []} query={submitted} />
          )}
        </section>
      ) : (
        <section className="latest">
          <header className="band-head">
            <h2>Latest records</h2>
            <Tally list={recent} />
            <Link to="/memories" className="link-btn push-right">
              Open explorer
            </Link>
          </header>
          {recent.loading ? (
            <LedgerSkeleton rows={6} />
          ) : recent.error ? (
            <ErrorState error={recent.error} onRetry={recent.reload} />
          ) : recent.data && recent.data.length > 0 ? (
            <Ledger memories={[...recent.data].sort(byNewest).slice(0, 8)} />
          ) : (
            <EmptyState title="No memories saved yet" action={{ to: "/memories/new", label: "Save the first memory" }}>
              When an agent hits a bug, record what failed and what fixed it. The next session starts from there.
            </EmptyState>
          )}
        </section>
      )}
    </div>
  );
}
