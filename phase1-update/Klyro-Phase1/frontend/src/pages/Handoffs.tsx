import { useMemo } from "react";
import { Link } from "react-router-dom";
import { Plus } from "lucide-react";
import { getMemories } from "../api/memories";
import { useAsync } from "../hooks/useAsync";
import { PageHead } from "../components/layout/PageHead";
import { Ledger } from "../components/memories/RecordRow";
import { StatusPill } from "../components/memories/Badges";
import { EmptyState, ErrorState, LedgerSkeleton } from "../components/common/States";
import { absoluteTime, byNewest, relativeTime } from "../utils/format";
import { parseSections } from "../utils/memoryMeta";
import type { Memory } from "../types/memory";

function Handoff({ h, all }: { h: Memory; all: Memory[] }) {
  const sections = parseSections(h.content);
  const fromSession = h.session_id
    ? all.filter((m) => m.id !== h.id && m.session_id === h.session_id && ["failed_attempt", "verified_solution", "regression"].includes(m.memory_type)).sort(byNewest)
    : [];
  return (
    <article className="handoff rail-handoff">
      <span className="rail rail-wide" aria-hidden />
      <div className="handoff-body">
        <header className="handoff-head">
          <h2><Link to={`/memories/${h.id}`}>{h.title}</Link></h2>
          <StatusPill status={h.status} />
        </header>
        <dl className="kv kv-inline mono">
          <div><dt>Previous agent</dt><dd>{h.agent_id || "none"}</dd></div>
          <div><dt>Session</dt><dd>{h.session_id || "none"}</dd></div>
          <div><dt>Project</dt><dd>{h.project || "none"}</dd></div>
          <div><dt>Handed off</dt><dd><time dateTime={h.created_at} title={absoluteTime(h.created_at)}>{relativeTime(h.created_at)}</time></dd></div>
        </dl>

        <div className="handoff-sections">
          {sections.map((s, i) => (
            <section key={i} className="content-block">
              {s.heading && <h3>{s.heading}</h3>}
              <p className="prose">{s.body}</p>
            </section>
          ))}
        </div>

        {fromSession.length > 0 && (
          <div className="handoff-linked">
            <h3>Recorded in this session</h3>
            <Ledger memories={fromSession} showExcerpt={false} />
          </div>
        )}
      </div>
    </article>
  );
}

export default function Handoffs() {
  const list = useAsync(() => getMemories(), []);
  const handoffs = useMemo(() => (list.data ?? []).filter((m) => m.memory_type === "session_handoff").sort(byNewest), [list.data]);

  return (
    <div className="page">
      <PageHead
        title="Agent handoffs"
        sub="Where the previous session stopped, and what the next one should do first."
        actions={
          <Link className="btn btn-primary" to="/memories/new?type=session_handoff">
            <Plus size={16} aria-hidden /> New handoff
          </Link>
        }
      />
      {list.loading ? (
        <LedgerSkeleton rows={3} />
      ) : list.error ? (
        <ErrorState error={list.error} onRetry={list.reload} />
      ) : handoffs.length === 0 ? (
        <EmptyState title="No handoffs yet" action={{ to: "/memories/new?type=session_handoff", label: "Write a handoff" }}>
          At the end of a session, record the work completed, open issues and next steps so the next agent can continue.
        </EmptyState>
      ) : (
        <div className="handoff-list">
          {handoffs.map((h) => (
            <Handoff key={h.id} h={h} all={list.data ?? []} />
          ))}
        </div>
      )}
    </div>
  );
}
