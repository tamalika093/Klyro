import { ApiError, request } from "./client";
import type { HealthResponse, Memory, MemoryCreate, MemoryUpdate } from "../types/memory";

const PREFIX = "/api/v1/memories";
const activeProject = () => localStorage.getItem("klyro_project") || "";

export function getBackendHealth(): Promise<HealthResponse> {
  return request<HealthResponse>("/health");
}

/**
 * The list endpoint's exact envelope is defined by backend/docs/API_CONTRACT.md.
 * Accept a bare array or a single wrapper key; anything else is reported, not guessed.
 */
function toList(raw: unknown): Memory[] {
  if (Array.isArray(raw)) return raw as Memory[];
  if (raw && typeof raw === "object") {
    for (const key of ["items", "results", "memories", "data"]) {
      const v = (raw as Record<string, unknown>)[key];
      if (Array.isArray(v)) return v as Memory[];
    }
  }
  throw new ApiError(
    "shape",
    200,
    "The list endpoint returned a shape this frontend does not recognise. Compare it with API_CONTRACT.md."
  );
}

export async function getMemories(params: { query?: string } = {}): Promise<Memory[]> {
  const qs = new URLSearchParams();
  if (params.query?.trim()) qs.set("query", params.query.trim());
  qs.set("project", activeProject());
  const suffix = qs.toString() ? `?${qs}` : "";
  const raw = await request<unknown>(`${PREFIX}${suffix}`);
  return toList(raw).map(normalise);
}

export async function getMemoryById(id: string): Promise<Memory> {
  return normalise(await request<Memory>(`${PREFIX}/${encodeURIComponent(id)}`));
}

export async function createMemory(body: MemoryCreate): Promise<Memory> {
  return normalise(await request<Memory>(PREFIX, { method: "POST", body: JSON.stringify({ ...body, project: activeProject() }) }));
}

export async function updateMemory(id: string, patch: MemoryUpdate): Promise<Memory> {
  return normalise(
    await request<Memory>(`${PREFIX}/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify(patch) })
  );
}

/** Backend may return null for optional lists; keep the UI total. */
function normalise(m: Memory): Memory {
  return { ...m, evidence: m.evidence ?? [], tags: m.tags ?? [] };
}
