import { useMemo, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Loader2 } from "lucide-react";
import { getMemories, getMemoryById, updateMemory } from "../api/memories";
import { correctMemory } from "../api/memory";
import { useAsync } from "../hooks/useAsync";
import { useToast } from "../components/common/Toast";
import { ErrorState, LedgerSkeleton } from "../components/common/States";
import { Ledger } from "../components/memories/RecordRow";
import { StatusPill, TypeLabel } from "../components/memories/Badges";
import { MEMORY_STATUSES, type Memory, type MemoryStatus } from "../types/memory";
import { parseSections, typeMeta } from "../utils/memoryMeta";
import { absoluteTime, byNewest } from "../utils/format";

function Callout({ memory }: { memory: Memory }) {
  const t = memory.memory_type;
  if (t === "failed_attempt" || t === "regression") {
    return (
      <p className="callout tone-fail">
        {t === "regression" ? "This bug was fixed before and came back." : "Another agent already tried this."} Read why before repeating it.
      </p>
    );
  }
  if (t === "verified_solution") {
    return memory.status === "verified" ? (
      <p className="callout tone-ok">Verified. Check the evidence below before relying on it.</p>
    ) : (
      <p className="callout tone-constraint">Status is {memory.status}. Treat this solution as unconfirmed.</p>
    );
  }
  return null;
}

export default function MemoryDetails() {
  const { memoryId = "" } = useParams();
  const toast = useToast();
  const rec = useAsync(() => getMemoryById(memoryId), [memoryId]);
  const all = useAsync(() => getMemories(), [memoryId]);
  const [override, setOverride] = useState<Memory | null>(null);
  const [saving, setSaving] = useState<MemoryStatus | null>(null);
  const [correction, setCorrection] = useState("");
  const [correcting, setCorrecting] = useState(false);

  const memory = override && override.id === memoryId ? override : rec.data;

  const related = useMemo(() => {
    if (!memory || !all.data) return { session: [] as Memory[], project: [] as Memory[] };
    const others = all.data.filter((m) => m.id !== memory.id);
    const session = memory.session_id ? others.filter((m) => m.session_id === memory.session_id) : [];
    const ids = new Set(session.map((m) => m.id));
    const project = memory.project ? others.filter((m) => m.project === memory.project && !ids.has(m.id)) : [];
    return { session: session.sort(byNewest), project: project.sort(byNewest).slice(0, 6) };
  }, [memory, all.data]);

  const setStatus = async (status: MemoryStatus) => {
    if (!memory || status === memory.status) return;
    setSaving(status);
    try {
      const saved = await updateMemory(memory.id, { status });
      setOverride(saved);
      toast.success(`Status set to ${saved.status}`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not update the status.");
    } finally {
      setSaving(null);
    }
  };

  const submitCorrection = async (e: FormEvent) => {
    e.preventDefault();
    if (!memory || correction.trim().length < 5) return;
    setCorrecting(true);
    try {
      const result = await correctMemory(memory.id, correction.trim());
      setOverride({ ...memory, status: result.status });
      setCorrection("");
      toast.success("Geniffy memory corrected; record marked rejected.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not correct this memory.");
    } finally {
      setCorrecting(false);
    }
  };

  if (rec.loading && !memory) return <div className="page"><LedgerSkeleton rows={3} /></div>;
  if (rec.error || !memory) {
    return (
      <div className="page">
        <ErrorState error={rec.error} onRetry={rec.reload} />
        <p><Link to="/memories" className="link-btn">Back to the explorer</Link></p>
      </div>
    );
  }

  const meta = typeMeta(memory.memory_type);
  const sections = parseSections(memory.content);

  return (
    <div className="page page-detail">
      <Link to="/memories" className="back"><ArrowLeft size={14} aria-hidden /> Memory explorer</Link>

      <article className={`record rail-${meta.tone}`}>
        <span className="rail rail-wide" aria-hidden />
        <div className="record-body">
          <header className="record-head">
            <div className="record-kicker">
              <TypeLabel type={memory.memory_type} />
              <StatusPill status={memory.status} />
            </div>
            <h1>{memory.title}</h1>
          </header>

          <Callout memory={memory} />

          <div className="detail-grid">
            <div className="detail-main">
              {sections.map((s, i) => (
                <section key={i} className="content-block">
                  {s.heading && <h2>{s.heading}</h2>}
                  <p className="prose">{s.body}</p>
                </section>
              ))}

              <section className="content-block">
                <h2>Evidence</h2>
                {memory.evidence.length === 0 ? (
                  <p className="muted">No evidence attached.</p>
                ) : (
                  <ul className="evidence">
                    {memory.evidence.map((e, i) => (
                      <li key={i} className="mono">{typeof e === "string" ? e : JSON.stringify(e)}</li>
                    ))}
                  </ul>
                )}
              </section>
            </div>

            <aside className="detail-side" aria-label="Project context">
              <h2>Project context</h2>
              <dl className="kv mono">
                <dt>Project</dt><dd>{memory.project || "none"}</dd>
                <dt>Agent</dt><dd>{memory.agent_id || "none"}</dd>
                <dt>Session</dt><dd>{memory.session_id || "none"}</dd>
                <dt>Created</dt><dd><time dateTime={memory.created_at}>{absoluteTime(memory.created_at)}</time></dd>
                <dt>Updated</dt><dd><time dateTime={memory.updated_at}>{absoluteTime(memory.updated_at)}</time></dd>
                <dt>ID</dt><dd className="break">{memory.id}</dd>
              </dl>

              <h2>Tags</h2>
              {memory.tags.length ? (
                <p className="tags">{memory.tags.map((t) => <span key={t} className="tag mono">#{t}</span>)}</p>
              ) : (
                <p className="muted">No tags.</p>
              )}

              <h2 id="status-h">Status</h2>
              <div className="seg" role="group" aria-labelledby="status-h">
                {MEMORY_STATUSES.map((s) => (
                  <button
                    key={s}
                    className={`seg-btn ${memory.status === s ? "is-on" : ""}`}
                    aria-pressed={memory.status === s}
                    disabled={saving !== null}
                    onClick={() => setStatus(s)}
                  >
                    {saving === s ? "Saving…" : s}
                  </button>
                ))}
              </div>

              <h2>Correct this memory</h2>
              <form onSubmit={submitCorrection} className="correction-form">
                <label htmlFor="correction-text" className="sr-only">Correction</label>
                <textarea
                  id="correction-text"
                  rows={3}
                  value={correction}
                  onChange={(e) => setCorrection(e.target.value)}
                  placeholder="What changed? Why is this no longer reliable?"
                  minLength={5}
                  required
                />
                <button className="btn" type="submit" disabled={correcting || correction.trim().length < 5}>
                  {correcting && <Loader2 size={14} className="spin" aria-hidden />}
                  Correct memory
                </button>
              </form>
              <p className="hint">Calls Geniffy correct() and marks this record rejected.</p>
            </aside>
          </div>
        </div>
      </article>

      {(related.session.length > 0 || related.project.length > 0 || all.loading || !!all.error) && (
        <section className="related">
          {all.loading && <LedgerSkeleton rows={2} />}
          {!!all.error && <p className="muted small">Related records could not be loaded.</p>}
          {related.session.length > 0 && (
            <>
              <h2>Same session</h2>
              <Ledger memories={related.session} showExcerpt={false} />
            </>
          )}
          {related.project.length > 0 && (
            <>
              <h2>Elsewhere in {memory.project}</h2>
              <Ledger memories={related.project} showExcerpt={false} />
            </>
          )}
        </section>
      )}
    </div>
  );
}
