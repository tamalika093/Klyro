import { request } from "./client";
import type {
  BriefingResponse,
  ContextResponse,
  CorrectionResponse,
} from "../types/memory";

const PREFIX = "/api/v1/memory";

export function getBriefing(cue: string, project?: string): Promise<BriefingResponse> {
  const qs = new URLSearchParams({ cue });
  if (project?.trim()) qs.set("project", project.trim());

  return request<BriefingResponse>(`${PREFIX}/briefing?${qs.toString()}`);
}

export function getContext(question: string, limit = 12): Promise<ContextResponse> {
  const qs = new URLSearchParams({ question, limit: String(limit) });

  return request<ContextResponse>(`${PREFIX}/context?${qs.toString()}`);
}

export function correctMemory(id: string, text: string): Promise<CorrectionResponse> {
  return request<CorrectionResponse>(
    `/api/v1/memories/${encodeURIComponent(id)}/correct`,
    { method: "POST", body: JSON.stringify({ text }) },
  );
}
