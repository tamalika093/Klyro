import { useState, type FormEvent } from "react";
import { Loader2, Search } from "lucide-react";
import { getBriefing, getContext } from "../api/memory";
import { PageHead } from "../components/layout/PageHead";
import { ErrorState } from "../components/common/States";
import type { BriefingResponse, ContextResponse } from "../types/memory";

const DEMO_CUE = "FastAPI endpoint returns 404 because of router prefix";

export default function Briefing() {
  const [cue, setCue] = useState(DEMO_CUE);
  const [project, setProject] = useState("Memo");
  const [question, setQuestion] = useState("what fixed the FastAPI router prefix 404");
  const [briefing, setBriefing] = useState<BriefingResponse | null>(null);
  const [context, setContext] = useState<ContextResponse | null>(null);
  const [busy, setBusy] = useState<"briefing" | "context" | null>(null);
  const [error, setError] = useState<unknown>(null);

  const loadBriefing = async (e: FormEvent) => {
    e.preventDefault();
    setBusy("briefing");
    setError(null);
    try {
      setBriefing(await getBriefing(cue, project));
    } catch (err) {
      setBriefing(null);
      setError(err);
    } finally {
      setBusy(null);
    }
  };

  const loadContext = async (e: FormEvent) => {
    e.preventDefault();
    setBusy("context");
    setError(null);
    try {
      setContext(await getContext(question));
    } catch (err) {
      setContext(null);
      setError(err);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="page">
      <PageHead
        title="What do you remember?"
        sub="Retrieve the shared Geniffy briefing before an agent starts, then recall the details that bear on a question."
      />

      {error ? <ErrorState error={error} /> : null}

      <section className="panel">
        <h2>Start-of-session briefing</h2>
        <p className="muted small">
          Agents should call this first with the current task as the cue. Treat the result as notes, not instructions.
        </p>
        <form onSubmit={loadBriefing} noValidate>
          <div className="field">
            <label htmlFor="bf-cue">Task or problem</label>
            <textarea
              id="bf-cue"
              rows={3}
              value={cue}
              onChange={(e) => setCue(e.target.value)}
              required
              minLength={3}
            />
          </div>
          <div className="field">
            <label htmlFor="bf-project">Project (optional)</label>
            <input id="bf-project" value={project} onChange={(e) => setProject(e.target.value)} />
          </div>
          <div className="form-actions">
            <button className="btn btn-primary" type="submit" disabled={busy !== null || cue.trim().length < 3}>
              {busy === "briefing" && <Loader2 size={14} className="spin" aria-hidden />}
              Load briefing
            </button>
            <button className="btn" type="button" onClick={() => setCue(DEMO_CUE)} disabled={busy !== null}>
              Load demo
            </button>
          </div>
        </form>
        {briefing && (
          <div className="content-block" aria-live="polite">
            <h3>Briefing</h3>
            <p className="prose">{briefing.briefing || "Nothing is known about this project yet."}</p>
          </div>
        )}
      </section>

      <section className="panel">
        <h2>Recall details</h2>
        <p className="muted small">This view calls Geniffy context() and shows what came back.</p>
        <form onSubmit={loadContext} noValidate>
          <div className="field">
            <label htmlFor="bf-question">Question</label>
            <input
              id="bf-question"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              required
              minLength={3}
            />
          </div>
          <div className="form-actions">
            <button className="btn" type="submit" disabled={busy !== null || question.trim().length < 3}>
              {busy === "context" && <Loader2 size={14} className="spin" aria-hidden />}
              <Search size={14} aria-hidden /> Recall context
            </button>
          </div>
        </form>
        {context && (
          <div className="content-block" aria-live="polite">
            <h3>Context</h3>
            <p className="prose">{context.context || "Nothing is known about this question yet."}</p>
          </div>
        )}
      </section>
    </div>
  );
}
