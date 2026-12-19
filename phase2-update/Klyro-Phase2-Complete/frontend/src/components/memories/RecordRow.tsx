import { Link } from "react-router-dom";
import type { Memory } from "../../types/memory";
import { typeMeta } from "../../utils/memoryMeta";
import { absoluteTime, excerpt, relativeTime } from "../../utils/format";
import { StatusPill, TypeGlyph } from "./Badges";

/** One memory as a ledger row. The rail on the left encodes the type: hatched = failure, solid = verified/other. */
export function RecordRow({ memory: m, showExcerpt = true }: { memory: Memory; showExcerpt?: boolean }) {
  const meta = typeMeta(m.memory_type);
  return (
    <Link to={`/memories/${m.id}`} className={`row rail-${meta.tone}`}>
      <span className="rail" aria-hidden />
      <TypeGlyph type={m.memory_type} />
      <span className="row-main">
        <span className="row-title">{m.title}</span>
        {showExcerpt && m.content && <span className="row-excerpt">{excerpt(m.content)}</span>}
        <span className="row-meta mono">
          {m.project && <span title="Project">{m.project}</span>}
          {m.agent_id && <span title="Agent">{m.agent_id}</span>}
          {m.session_id && <span title="Session">{m.session_id}</span>}
          {m.tags.slice(0, 4).map((t) => (
            <span key={t} className="tag">
              #{t}
            </span>
          ))}
        </span>
      </span>
      <span className="row-side">
        <StatusPill status={m.status} />
        <time className="mono small muted" dateTime={m.created_at} title={absoluteTime(m.created_at)}>
          {relativeTime(m.created_at)}
        </time>
      </span>
    </Link>
  );
}

export function Ledger({ memories, showExcerpt }: { memories: Memory[]; showExcerpt?: boolean }) {
  return (
    <div className="ledger">
      {memories.map((m) => (
        <RecordRow key={m.id} memory={m} showExcerpt={showExcerpt} />
      ))}
    </div>
  );
}
