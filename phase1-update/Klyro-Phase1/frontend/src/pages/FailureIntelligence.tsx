import { useMemo, useState, type FormEvent } from "react";
import { AlertTriangle, CheckCircle2, Loader2, ShieldAlert } from "lucide-react";
import { analyzeProblem, getIntelligenceHealth } from "../api/intelligence";
import { getMemories } from "../api/memories";
import { useAsync } from "../hooks/useAsync";
import { PageHead } from "../components/layout/PageHead";
import { Ledger } from "../components/memories/RecordRow";
import { EmptyState, ErrorState, LedgerSkeleton } from "../components/common/States";
import { byNewest } from "../utils/format";
import type { IntelligenceResponse } from "../types/memory";

const DEMO = {
  problem: "FastAPI endpoint returns 404 because of router prefix",
  error_message: "HTTP 404 Not Found",
  task: "Register the API router correctly",
  project: "Memo",
  technologies: "Python, FastAPI",
  agent_id: "agent-b",
  session_id: "debug-session-002",
};

function pct(v: number) {
  return `${Math.round(v * 100)}%`;
}

const DEMO_BASELINE_STEPS = 4;
const DEMO_MEMORY_STEPS = 2;

function DemoCounter({ hasGuidance }: { hasGuidance: boolean }) {
  if (!hasGuidance) return null;
  const saved = DEMO_BASELINE_STEPS - DEMO_MEMORY_STEPS;

  return (
    <div className="demo-counter tone-ok" aria-live="polite">
      <strong>{saved} steps saved</strong>
      <span className="muted small">
        Demo scenario: {DEMO_BASELINE_STEPS} steps without memory vs {DEMO_MEMORY_STEPS} with memory.
        {' '}Baseline is the scripted Agent A path, not live telemetry.
      </span>
    </div>
  );
}

export default function FailureIntelligence() {
  const list = useAsync(() => getMemories(), []);
  const health = useAsync(() => getIntelligenceHealth(), []);
  const [form, setForm] = useState(DEMO);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [result, setResult] = useState<IntelligenceResponse | null>(null);

  const fails = useMemo(
    () => (list.data ?? []).filter((m) => m.memory_type === "failed_attempt" || m.memory_type === "regression"),
    [list.data]
  );

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const payload = {
        problem: form.problem.trim(),
        error_message: form.error_message.trim() || undefined,
        task: form.task.trim() || undefined,
        project: form.project.trim() || "Memo",
        technologies: form.technologies.split(",").map((t) => t.trim()).filter(Boolean),
        agent_id: form.agent_id.trim() || "agent-b",
        session_id: form.session_id.trim() || undefined,
      };
      const res = await analyzeProblem(payload);
      setResult(res);
    } catch (err) {
      setError(err);
      setResult(null);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      <PageHead
        title="Failure intelligence"
        sub="Analyze a problem against shared Geniffy memories. Get evidence-backed avoid/try recommendations before repeating work."
      />

      <section className="panel">
        <h2>Agent B analysis</h2>
        <p className="muted small">
          Engine: {health.data?.engine ?? "unknown"} | Memory source: {health.data?.memory_source ?? "unknown"} | Configured: {health.loading ? "checking..." : String(health.data?.memory_service_configured ?? false)}
        </p>
        <form onSubmit={onSubmit} noValidate>
          <div className="field">
            <label htmlFor="fi-problem">Problem</label>
            <textarea id="fi-problem" rows={2} value={form.problem} onChange={(e) => setForm({ ...form, problem: e.target.value })} required />
          </div>
          <div className="grid-2">
            <div className="field">
              <label htmlFor="fi-error">Error message (optional)</label>
              <input id="fi-error" value={form.error_message} onChange={(e) => setForm({ ...form, error_message: e.target.value })} />
            </div>
            <div className="field">
              <label htmlFor="fi-task">Task (optional)</label>
              <input id="fi-task" value={form.task} onChange={(e) => setForm({ ...form, task: e.target.value })} />
            </div>
          </div>
          <div className="grid-3">
            <div className="field">
              <label htmlFor="fi-project">Project</label>
              <input id="fi-project" value={form.project} onChange={(e) => setForm({ ...form, project: e.target.value })} />
            </div>
            <div className="field">
              <label htmlFor="fi-tech">Technologies (comma separated)</label>
              <input id="fi-tech" value={form.technologies} onChange={(e) => setForm({ ...form, technologies: e.target.value })} />
            </div>
            <div className="field">
              <label htmlFor="fi-agent">Agent ID</label>
              <input id="fi-agent" className="mono-input" value={form.agent_id} onChange={(e) => setForm({ ...form, agent_id: e.target.value })} />
            </div>
          </div>
          <div className="field">
            <label htmlFor="fi-session">Session ID (optional)</label>
            <input id="fi-session" className="mono-input" value={form.session_id} onChange={(e) => setForm({ ...form, session_id: e.target.value })} />
          </div>
          <div className="form-actions">
            <button className="btn btn-primary" type="submit" disabled={busy || form.problem.trim().length < 5}>
              {busy && <Loader2 size={14} className="spin" aria-hidden />} Analyze problem
            </button>
            <button className="btn" type="button" onClick={() => setForm(DEMO)} disabled={busy}>Load demo</button>
          </div>
        </form>
      </section>

      {error ? <ErrorState error={error} /> : null}
      {result && (
        <section className="panel" aria-live="polite">
          <h2>Analysis result</h2>
          <DemoCounter
            hasGuidance={result.avoid.length > 0 || result.try_recommendations.length > 0}
          />
          <dl className="kv mono">
            <dt>Project</dt><dd>{result.project}</dd>
            <dt>Memories analyzed</dt><dd>{result.memories_analyzed}</dd>
            <dt>Relevant memories</dt><dd>{result.relevant_memories}</dd>
            <dt>Confidence (heuristic)</dt><dd>{pct(result.confidence)}</dd>
          </dl>

          {result.warnings.length > 0 && (
            <div className="content-block">
              <h3><AlertTriangle size={14} aria-hidden /> Warnings</h3>
              <ul className="evidence">{result.warnings.map((w, i) => <li key={i}>{w}</li>)}</ul>
            </div>
          )}

          <div className="content-block">
            <h3 className="tone-fail"><ShieldAlert size={14} aria-hidden /> Avoid ({result.avoid.length})</h3>
            {result.avoid.length === 0 ? <p className="muted">No actionable failed approaches found.</p> : (
              <ul className="evidence">{result.avoid.map((r) => (
                <li key={r.memory_id}>
                  <strong>{r.title}</strong> <span className="mono small muted">({pct(r.confidence)})</span>
                  <div>{r.recommendation}</div>
                  {r.evidence.length > 0 && <div className="muted small">Evidence: {r.evidence.join(" | ")}</div>}
                </li>
              ))}</ul>
            )}
          </div>

          <div className="content-block">
            <h3 className="tone-ok"><CheckCircle2 size={14} aria-hidden /> Try ({result.try_recommendations.length})</h3>
            {result.try_recommendations.length === 0 ? <p className="muted">No evidence-backed verified solution found.</p> : (
              <ul className="evidence">{result.try_recommendations.map((r) => (
                <li key={r.memory_id}>
                  <strong>{r.title}</strong> <span className="mono small muted">({pct(r.confidence)})</span>
                  <div>{r.recommendation}</div>
                  {r.evidence.length > 0 && <div className="muted small">Evidence: {r.evidence.join(" | ")}</div>}
                </li>
              ))}</ul>
            )}
          </div>

          <div className="content-block">
            <h3>Review ({result.review.length})</h3>
            {result.review.length === 0 ? <p className="muted">Nothing requires manual review.</p> : (
              <ul className="evidence">{result.review.map((r) => (
                <li key={r.memory_id}><strong>{r.title}</strong> <span className="mono small muted">({pct(r.confidence)})</span><div>{r.recommendation}</div></li>
              ))}</ul>
            )}
          </div>

          {result.potential_conflicts.length > 0 && (
            <div className="content-block">
              <h3>Potential conflicts</h3>
              <ul className="evidence">{result.potential_conflicts.map((c, i) => (
                <li key={i}><strong>{c.titles.join(" vs ")}</strong><div>{c.explanation}</div></li>
              ))}</ul>
            </div>
          )}

          {result.matches.length > 0 && (
            <div className="content-block">
              <h3>Matched memories</h3>
              <ul className="evidence">{result.matches.map((m) => (
                <li key={m.memory_id}>
                  <strong>{m.title}</strong> <span className="mono small muted">[{m.memory_type}, {m.status}, score {m.relevance_score}]</span>
                  {m.reasons.length > 0 && <div className="muted small">{m.reasons.join(" ")}</div>}
                </li>
              ))}</ul>
            </div>
          )}
        </section>
      )}

      <section className="band">
        <header className="band-head">
          <h2>Recorded failures and regressions</h2>
          <span className="muted small">Context from saved memories</span>
        </header>
        {list.loading ? (
          <LedgerSkeleton rows={4} />
        ) : list.error ? (
          <ErrorState error={list.error} onRetry={list.reload} />
        ) : fails.length === 0 ? (
          <EmptyState title="No failures recorded" action={{ to: "/memories/new?type=failed_attempt", label: "Record a failed attempt" }}>
            Failed attempts and regressions saved by agents appear here.
          </EmptyState>
        ) : (
          <Ledger memories={[...fails].sort(byNewest)} />
        )}
      </section>
    </div>
  );
}
