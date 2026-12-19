import { useState, type FormEvent } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { createMemory } from "../api/memories";
import { ApiError } from "../api/client";
import { PageHead } from "../components/layout/PageHead";
import { useToast } from "../components/common/Toast";
import { MEMORY_STATUSES, MEMORY_TYPES, type MemoryCreate, type MemoryStatus, type MemoryType } from "../types/memory";
import { TYPE_FORMS, composeContent, typeMeta } from "../utils/memoryMeta";

const lines = (s: string) => s.split("\n").map((x) => x.trim()).filter(Boolean);
const csv = (s: string) => s.split(/[,\n]/).map((x) => x.trim().replace(/^#/, "")).filter(Boolean);

export default function CreateMemory() {
  const nav = useNavigate();
  const toast = useToast();
  const [sp] = useSearchParams();
  const initial = MEMORY_TYPES.includes(sp.get("type") as MemoryType) ? (sp.get("type") as MemoryType) : "failed_attempt";

  const [type, setType] = useState<MemoryType>(initial);
  const [title, setTitle] = useState("");
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [evidence, setEvidence] = useState("");
  const [project, setProject] = useState("");
  const [agent, setAgent] = useState("");
  const [session, setSession] = useState("");
  const [tags, setTags] = useState("");
  const [status, setStatus] = useState<MemoryStatus>("pending");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);

  const form = TYPE_FORMS[type];

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const content = composeContent(type, answers);
    const local: Record<string, string> = {};
    if (!title.trim()) local.title = "Give the record a title.";
    if (!content) local.content = "Answer at least one question so the next agent has something to read.";
    setErrors(local);
    if (Object.keys(local).length) return;

    const body: MemoryCreate = {
      memory_type: type,
      title: title.trim(),
      content,
      status,
      evidence: lines(evidence),
      tags: csv(tags),
      ...(project.trim() && { project: project.trim() }),
      ...(agent.trim() && { agent_id: agent.trim() }),
      ...(session.trim() && { session_id: session.trim() }),
    };

    setBusy(true);
    try {
      const saved = await createMemory(body);
      toast.success("Memory saved");
      nav(`/memories/${saved.id}`);
    } catch (err) {
      if (err instanceof ApiError && err.kind === "validation") {
        setErrors(err.fieldErrors);
        toast.error(err.message);
      } else {
        toast.error(err instanceof Error ? err.message : "Could not save the memory.");
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page page-form">
      <PageHead title="New memory" sub="Record what happened so the next session does not start from zero." />

      <form onSubmit={onSubmit} noValidate>
        <fieldset className="type-pick">
          <legend>Type</legend>
          <div className="type-grid">
            {MEMORY_TYPES.map((t) => {
              const m = typeMeta(t);
              const Icon = m.icon;
              return (
                <label key={t} className={`type-opt tone-${m.tone} ${type === t ? "is-on" : ""}`}>
                  <input type="radio" name="memory_type" value={t} checked={type === t} onChange={() => setType(t)} />
                  <Icon size={16} aria-hidden />
                  <span>{m.label}</span>
                </label>
              );
            })}
          </div>
          {errors.memory_type && <p className="field-error">{errors.memory_type}</p>}
        </fieldset>

        <div className="field">
          <label htmlFor="f-title">Title</label>
          <input id="f-title" value={title} onChange={(e) => setTitle(e.target.value)} aria-invalid={!!errors.title} aria-describedby={errors.title ? "e-title" : undefined} />
          {errors.title && (
            <p id="e-title" className="field-error">
              {errors.title}
            </p>
          )}
        </div>

        <fieldset className="prompts">
          <legend>{typeMeta(type).label}</legend>
          {form.prompts.map((p) => (
            <div className="field" key={p.key}>
              <label htmlFor={`f-${p.key}`}>{p.label}</label>
              <textarea
                id={`f-${p.key}`}
                rows={3}
                value={answers[p.key] ?? ""}
                onChange={(e) => setAnswers((a) => ({ ...a, [p.key]: e.target.value }))}
              />
              {p.hint && <p className="hint">{p.hint}</p>}
            </div>
          ))}
          {(errors.content) && <p className="field-error">{errors.content}</p>}
        </fieldset>

        <div className="field">
          <label htmlFor="f-evidence">{form.evidenceLabel}</label>
          <textarea id="f-evidence" rows={3} className="mono-input" value={evidence} onChange={(e) => setEvidence(e.target.value)} />
          <p className="hint">One item per line.</p>
          {errors.evidence && <p className="field-error">{errors.evidence}</p>}
        </div>

        <div className="grid-3">
          <div className="field">
            <label htmlFor="f-project">Project</label>
            <input id="f-project" value={project} onChange={(e) => setProject(e.target.value)} />
            {errors.project && <p className="field-error">{errors.project}</p>}
          </div>
          <div className="field">
            <label htmlFor="f-agent">Agent ID</label>
            <input id="f-agent" className="mono-input" value={agent} onChange={(e) => setAgent(e.target.value)} />
            {errors.agent_id && <p className="field-error">{errors.agent_id}</p>}
          </div>
          <div className="field">
            <label htmlFor="f-session">Session ID</label>
            <input id="f-session" className="mono-input" value={session} onChange={(e) => setSession(e.target.value)} />
            {errors.session_id && <p className="field-error">{errors.session_id}</p>}
          </div>
        </div>

        <div className="grid-2">
          <div className="field">
            <label htmlFor="f-tags">Tags</label>
            <input id="f-tags" value={tags} onChange={(e) => setTags(e.target.value)} placeholder="fastapi, routing" />
            <p className="hint">Separate with commas.</p>
            {errors.tags && <p className="field-error">{errors.tags}</p>}
          </div>
          <div className="field">
            <label htmlFor="f-status">Status</label>
            <select id="f-status" value={status} onChange={(e) => setStatus(e.target.value as MemoryStatus)}>
              {MEMORY_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            {errors.status && <p className="field-error">{errors.status}</p>}
          </div>
        </div>

        <div className="form-actions">
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy && <Loader2 size={14} className="spin" aria-hidden />} Save memory
          </button>
        </div>
      </form>
    </div>
  );
}
