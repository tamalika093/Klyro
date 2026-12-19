// Mirrors the memory model in the KLYRO brief. Verify against
// backend/app/schemas/memory.py once the backend repo is available.

export const MEMORY_TYPES = [
  "failed_attempt",
  "verified_solution",
  "architecture_decision",
  "project_constraint",
  "regression",
  "session_handoff",
] as const;
export type MemoryType = (typeof MEMORY_TYPES)[number];

export const MEMORY_STATUSES = ["pending", "verified", "rejected", "archived"] as const;
export type MemoryStatus = (typeof MEMORY_STATUSES)[number];

export interface Memory {
  id: string;
  memory_type: MemoryType;
  title: string;
  content: string;
  project: string | null;
  agent_id: string | null;
  session_id: string | null;
  status: MemoryStatus;
  evidence: string[];
  tags: string[];
  created_at: string;
  updated_at: string;
}

/** Body for POST /api/v1/memories. Only fields from the documented request. */
export interface MemoryCreate {
  memory_type: MemoryType;
  title: string;
  content: string;
  project?: string;
  agent_id?: string;
  session_id?: string;
  status?: MemoryStatus;
  evidence?: string[];
  tags?: string[];
}

/** Body for PATCH /api/v1/memories/{id}. The UI currently only sends `status`. */
export type MemoryUpdate = Partial<Pick<MemoryCreate, "status" | "tags" | "evidence">>;

export type HealthResponse = Record<string, unknown>;
export interface IntelligenceRequest {
  problem: string;
  error_message?: string;
  task?: string;
  project?: string;
  technologies?: string[];
  environment?: Record<string, string>;
  agent_id?: string;
  session_id?: string;
}

export type RecommendationKind = "avoid" | "try" | "review";

export interface IntelligenceRecommendation {
  kind: RecommendationKind;
  memory_id: string;
  title: string;
  recommendation: string;
  confidence: number;
  evidence: string[];
}

export interface MemoryMatch {
  memory_id: string;
  memory_type: string;
  title: string;
  status: string;
  relevance_score: number;
  confidence: number;
  reasons: string[];
  evidence: string[];
}

export interface PotentialConflict {
  memory_ids: string[];
  titles: string[];
  explanation: string;
}

export interface IntelligenceResponse {
  project?: string;
  query_summary: string;
  memories_analyzed: number;
  relevant_memories: number;
  confidence: number;
  avoid: IntelligenceRecommendation[];
  try_recommendations: IntelligenceRecommendation[];
  review: IntelligenceRecommendation[];
  matches: MemoryMatch[];
  potential_conflicts: PotentialConflict[];
  warnings: string[];
}

export interface IntelligenceHealthResponse {
  status: string;
  engine: string;
  memory_source: string;
  memory_service_configured: boolean;
}

export interface BriefingResponse {
  cue: string;
  project: string | null;
  briefing: string;
}

export interface ContextResponse {
  question: string;
  context: string;
}

export interface CorrectionResponse {
  memory_id: string;
  status: MemoryStatus;
  corrected: boolean;
}
