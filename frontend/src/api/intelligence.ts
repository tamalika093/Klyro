import { request } from "./client";
import type { IntelligenceHealthResponse, IntelligenceRequest, IntelligenceResponse } from "../types/memory";

const PREFIX = "/api/v1/intelligence";

export function getIntelligenceHealth(): Promise<IntelligenceHealthResponse> {
  return request<IntelligenceHealthResponse>(`${PREFIX}/health`);
}

export function analyzeProblem(body: IntelligenceRequest): Promise<IntelligenceResponse> {
  return request<IntelligenceResponse>(`${PREFIX}/analyze`, {
    method: "POST",
    body: JSON.stringify({ ...body, project: localStorage.getItem("klyro_project") || body.project }),
  });
}
