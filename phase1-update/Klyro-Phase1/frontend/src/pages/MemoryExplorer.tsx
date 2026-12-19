import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Plus, Search as SearchIcon } from "lucide-react";
import { getMemories } from "../api/memories";
import { useAsync, useDebounced } from "../hooks/useAsync";
import { PageHead } from "../components/layout/PageHead";
import { Ledger } from "../components/memories/RecordRow";
import { EmptyState, ErrorState, LedgerSkeleton } from "../components/common/States";
import { MEMORY_STATUSES, MEMORY_TYPES } from "../types/memory";
import { typeMeta } from "../utils/memoryMeta";
import { byNewest } from "../utils/format";

export default function MemoryExplorer() {
  const [sp, setSp] = useSearchParams();
  const q = sp.get("q") ?? "";
  const type = sp.get("type") ?? "";
  const status = sp.get("status") ?? "";
  const project = sp.get("project") ?? "";

  const setParam = (key: string, value: string) =>
    setSp(
      (prev) => {
        const next = new URLSearchParams(prev);
        if (value) next.set(key, value);
        else next.delete(key);
        return next;
      },
      { replace: true }
    );

  const [qInput, setQInput] = useState(q);
  const debounced = useDebounced(qInput, 300);
  useEffect(() => {
    if (debounced !== q) setParam("q", debounced);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debounced]);

  // The URL can change without typing (sidebar link, back button). Pull the box back in line,
  // but not when the change is our own debounced write, or it would eat characters mid-typing.
  useEffect(() => {
    if (q !== debounced) setQInput(q);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q]);

  // Only `query` is sent to the backend. Type, status and project narrow the loaded records here.
  const list = useAsync(() => getMemories({ query: q }), [q]);

  const projects = useMemo(
    () => Array.from(new Set((list.data ?? []).map((m) => m.project).filter((p): p is string => !!p))).sort(),
    [list.data]
  );
  const rows = useMemo(
    () =>
      (list.data ?? [])
        .filter((m) => (!type || m.memory_type === type) && (!status || m.status === status) && (!project || m.project === project))
        .sort(byNewest),
    [list.data, type, status, project]
  );
  const filtering = !!(q || type || status || project);

  return (
    <div className="page">
      <PageHead
        title="Memory explorer"
        sub="Every record the backend holds. Search titles and content, then narrow by type, status or project."
        actions={
          <Link className="btn btn-primary" to="/memories/new">
            <Plus size={16} aria-hidden /> New memory
          </Link>
        }
      />

      <div className="filters" role="search">
        <div className="field field-grow">
          <label htmlFor="x-q">Search</label>
          <div className="input-icon">
            <SearchIcon size={16} aria-hidden />
            <input id="x-q" value={qInput} onChange={(e) => setQInput(e.target.value)} placeholder="Title or content" autoComplete="off" />
          </div>
        </div>
        <div className="field">
          <label htmlFor="x-type">Type</label>
          <select id="x-type" value={type} onChange={(e) => setParam("type", e.target.value)}>
            <option value="">All types</option>
            {MEMORY_TYPES.map((t) => (
              <option key={t} value={t}>
                {typeMeta(t).label}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="x-status">Status</label>
          <select id="x-status" value={status} onChange={(e) => setParam("status", e.target.value)}>
            <option value="">All statuses</option>
            {MEMORY_STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="x-project">Project</label>
          <select id="x-project" value={project} onChange={(e) => setParam("project", e.target.value)}>
            <option value="">All projects</option>
            {projects.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>
      </div>

      {list.loading ? (
        <LedgerSkeleton rows={7} />
      ) : list.error ? (
        <ErrorState error={list.error} onRetry={list.reload} />
      ) : rows.length === 0 ? (
        filtering ? (
          <EmptyState title="No records match these filters">
            <button className="link-btn" onClick={() => {
                setSp({}, { replace: true });
                setQInput("");
              }}>
              Clear search and filters
            </button>
          </EmptyState>
        ) : (
          <EmptyState title="No memories saved yet" action={{ to: "/memories/new", label: "Save the first memory" }}>
            Records saved by agents and developers appear here.
          </EmptyState>
        )
      ) : (
        <>
          <p className="muted small mono count-line">
            Showing {rows.length} of {list.data?.length ?? 0} loaded records
          </p>
          <Ledger memories={rows} />
        </>
      )}
    </div>
  );
}
