import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { PlugZap, RefreshCw, SearchX, ServerCrash, TriangleAlert } from "lucide-react";
import { ApiError } from "../../api/client";
import { API_BASE_URL } from "../../api/client";

export function LedgerSkeleton({ rows = 5 }: { rows?: number }) {
  return (
    <div className="ledger" aria-busy="true" aria-label="Loading records">
      {Array.from({ length: rows }).map((_, i) => (
        <div className="skel-row" key={i}>
          <span className="skel skel-glyph" />
          <span className="skel-col">
            <span className="skel skel-line" style={{ width: `${48 + ((i * 13) % 30)}%` }} />
            <span className="skel skel-line short" style={{ width: `${70 - ((i * 9) % 25)}%` }} />
          </span>
        </div>
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  children,
  action,
}: {
  title: string;
  children?: ReactNode;
  action?: { to: string; label: string };
}) {
  return (
    <div className="state">
      <SearchX size={22} aria-hidden />
      <h3>{title}</h3>
      {children && <p>{children}</p>}
      {action && (
        <Link className="btn btn-primary" to={action.to}>
          {action.label}
        </Link>
      )}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const e = error instanceof ApiError ? error : null;
  let title = "Something went wrong";
  let body = e?.message ?? (error instanceof Error ? error.message : "Unknown error.");
  let Icon = TriangleAlert;

  if (e?.kind === "network") {
    title = "Backend not reachable";
    Icon = PlugZap;
    body = `${e.message}`;
  } else if (e?.kind === "unavailable") {
    title = "Backend or Geniffy unavailable";
    Icon = ServerCrash;
  } else if (e?.kind === "not_found") {
    title = "Not found";
  } else if (e?.kind === "validation") {
    title = "Request rejected";
  } else if (e?.kind === "shape") {
    title = "Unexpected response";
  }

  return (
    <div className="state state-error" role="alert">
      <Icon size={22} aria-hidden />
      <h3>{title}</h3>
      <p>{body}</p>
      {e?.kind === "network" && (
        <p className="mono small muted">
          Start the FastAPI backend, then confirm <code>{API_BASE_URL}/health</code> responds.
        </p>
      )}
      {onRetry && (
        <button className="btn" onClick={onRetry}>
          <RefreshCw size={14} aria-hidden /> Try again
        </button>
      )}
    </div>
  );
}
