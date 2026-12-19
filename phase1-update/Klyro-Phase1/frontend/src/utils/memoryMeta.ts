import {
  ArrowRightToLine,
  CircleCheck,
  CircleX,
  Layers,
  Lock,
  Undo2,
  type LucideIcon,
} from "lucide-react";
import type { MemoryType } from "../types/memory";

export type Tone = "fail" | "ok" | "arch" | "constraint" | "regress" | "handoff";
export type BandKey = "failed" | "verified" | "context" | "continuation";

export interface TypeMeta {
  label: string;
  icon: LucideIcon;
  tone: Tone;
  band: BandKey;
}

export const TYPE_META: Record<MemoryType, TypeMeta> = {
  failed_attempt: { label: "Failed attempt", icon: CircleX, tone: "fail", band: "failed" },
  regression: { label: "Regression", icon: Undo2, tone: "regress", band: "failed" },
  verified_solution: { label: "Verified solution", icon: CircleCheck, tone: "ok", band: "verified" },
  architecture_decision: { label: "Architecture decision", icon: Layers, tone: "arch", band: "context" },
  project_constraint: { label: "Project constraint", icon: Lock, tone: "constraint", band: "context" },
  session_handoff: { label: "Session handoff", icon: ArrowRightToLine, tone: "handoff", band: "continuation" },
};

export const BANDS: { key: BandKey; title: string; hint: string }[] = [
  { key: "failed", title: "Failed approaches", hint: "What was tried and why it failed" },
  { key: "verified", title: "Verified solutions", hint: "What worked, with the evidence" },
  { key: "context", title: "Engineering context", hint: "Constraints and decisions that apply" },
  { key: "continuation", title: "Continuation", hint: "What the next agent should know first" },
];

export function typeMeta(type: string): TypeMeta {
  return (
    TYPE_META[type as MemoryType] ?? {
      label: type,
      icon: Layers,
      tone: "arch" as Tone,
      band: "context" as BandKey,
    }
  );
}

/** Prompts for the adaptive create form. Each answer becomes a "## label" section in `content`. */
export interface FormPrompt {
  key: string;
  label: string;
  hint?: string;
}
export interface TypeForm {
  prompts: FormPrompt[];
  evidenceLabel: string;
}

export const TYPE_FORMS: Record<MemoryType, TypeForm> = {
  failed_attempt: {
    prompts: [
      { key: "attempted", label: "What was attempted?" },
      { key: "error", label: "What error occurred?", hint: "Paste the exact message if you have it." },
      { key: "why", label: "Why did it fail?" },
      { key: "avoid", label: "What should another agent avoid?" },
    ],
    evidenceLabel: "Evidence, such as logs or command output",
  },
  verified_solution: {
    prompts: [
      { key: "problem", label: "What was the problem?" },
      { key: "fix", label: "What fixed it?" },
      { key: "tests", label: "Which tests passed?" },
    ],
    evidenceLabel: "What evidence proves the fix?",
  },
  architecture_decision: {
    prompts: [
      { key: "decided", label: "What was decided?" },
      { key: "why", label: "Why was it decided?" },
      { key: "alternatives", label: "What alternatives were considered?" },
      { key: "consequences", label: "What are the consequences?" },
    ],
    evidenceLabel: "Supporting links or references",
  },
  project_constraint: {
    prompts: [
      { key: "constraint", label: "What is the constraint?" },
      { key: "why", label: "Why does it exist?" },
      { key: "ignored", label: "What breaks if it is ignored?" },
    ],
    evidenceLabel: "Supporting links or references",
  },
  regression: {
    prompts: [
      { key: "regressed", label: "What regressed?" },
      { key: "lastworked", label: "When did it last work?" },
      { key: "before", label: "What fixed it before?" },
      { key: "check", label: "What should be checked next time?" },
    ],
    evidenceLabel: "Evidence, such as commits or logs",
  },
  session_handoff: {
    prompts: [
      { key: "done", label: "Done" },
      { key: "failed", label: "Failed approaches" },
      { key: "verified", label: "Verified solutions" },
      { key: "broken", label: "Broken" },
      { key: "next", label: "Next" },
    ],
    evidenceLabel: "Supporting links or references",
  },
};

export function composeContent(type: MemoryType, answers: Record<string, string>): string {
  return TYPE_FORMS[type].prompts
    .map((p) => ({ label: p.label, value: (answers[p.key] ?? "").trim() }))
    .filter((p) => p.value)
    .map((p) => `## ${p.label}\n${p.value}`)
    .join("\n\n");
}

/** Split "## heading" sections back out. Content without headings returns one untitled section. */
export function parseSections(content: string): { heading: string | null; body: string }[] {
  const text = content ?? "";
  if (!/^##\s+/m.test(text)) return [{ heading: null, body: text.trim() }];
  const out: { heading: string | null; body: string }[] = [];
  const parts = text.split(/^##\s+(.+)$/m);
  if (parts[0].trim()) out.push({ heading: null, body: parts[0].trim() });
  for (let i = 1; i < parts.length; i += 2) {
    out.push({ heading: parts[i].trim(), body: (parts[i + 1] ?? "").trim() });
  }
  return out;
}
