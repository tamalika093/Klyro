import { RefreshCw } from "lucide-react";
import { API_BASE_URL } from "../api/client";
import { getBackendHealth } from "../api/memories";
import { useAsync } from "../hooks/useAsync";
import { PageHead } from "../components/layout/PageHead";
import { ErrorState } from "../components/common/States";

const show = (v: unknown) => (typeof v === "string" ? v : JSON.stringify(v));

export default function Settings() {
  const health = useAsync(getBackendHealth, []);
  return (
    <div className="page page-narrow">
      <PageHead
        title="Settings"
        sub="Connection details for this frontend."
        actions={
          <button className="btn" onClick={health.reload} disabled={health.loading}>
            <RefreshCw size={14} aria-hidden /> Check again
          </button>
        }
      />

      <section className="panel">
        <h2>Backend</h2>
        <dl className="kv mono">
          <dt>Base URL</dt>
          <dd>{API_BASE_URL}</dd>
          <dt>Variable</dt>
          <dd>VITE_API_BASE_URL</dd>
          <dt>API docs</dt>
          <dd><a href={`${API_BASE_URL}/docs`} target="_blank" rel="noreferrer">{API_BASE_URL}/docs</a></dd>
        </dl>
      </section>

      <section className="panel" aria-live="polite">
        <h2>Health</h2>
        {health.loading ? (
          <p className="muted">Checking…</p>
        ) : health.error ? (
          <ErrorState error={health.error} onRetry={health.reload} />
        ) : (
          <dl className="kv mono">
            {Object.entries(health.data ?? {}).map(([k, v]) => (
              <div className="kv-row" key={k}>
                <dt>{k}</dt>
                <dd>{show(v)}</dd>
              </div>
            ))}
          </dl>
        )}
      </section>

      <section className="panel">
        <h2>About</h2>
        <dl className="kv mono">
          <dt>Application</dt>
          <dd>Klyro 0.1.0</dd>
          <dt>Secrets</dt>
          <dd>None are stored or sent from the browser.</dd>
        </dl>
      </section>
    </div>
  );
}
