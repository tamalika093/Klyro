import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { Search as SearchIcon } from "lucide-react";
import { getMemories } from "../api/memories";
import { useAsync } from "../hooks/useAsync";
import { PageHead } from "../components/layout/PageHead";
import { Findings } from "../components/memories/Findings";
import { ErrorState, LedgerSkeleton } from "../components/common/States";

export default function Search() {
  const [sp, setSp] = useSearchParams();
  const q = sp.get("q")?.trim() ?? "";
  const [text, setText] = useState(q);
  useEffect(() => setText(q), [q]);

  const res = useAsync(() => (q ? getMemories({ query: q }) : Promise.resolve(undefined)), [q]);

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    setSp(text.trim() ? { q: text.trim() } : {});
  };

  return (
    <div className="page">
      <PageHead title="Search" sub="Find what earlier sessions learned about a problem." />
      <form className="prompt" onSubmit={onSubmit} role="search">
        <label htmlFor="s-q" className="sr-only">
          Search memories
        </label>
        <div className="prompt-box">
          <SearchIcon size={20} className="prompt-caret" aria-hidden />
          <input
            id="s-q"
            className="prompt-input"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Error message, file, endpoint or tag"
            autoComplete="off"
          />
          <button className="btn btn-primary" type="submit" disabled={!text.trim()}>
            Search memory
          </button>
        </div>
      </form>

      <section className="results" aria-live="polite">
        {!q ? (
          <p className="muted">Enter a problem to see failed approaches, verified solutions and context grouped together.</p>
        ) : res.loading ? (
          <LedgerSkeleton />
        ) : res.error ? (
          <ErrorState error={res.error} onRetry={res.reload} />
        ) : (
          <Findings results={res.data ?? []} query={q} />
        )}
      </section>
    </div>
  );
}
