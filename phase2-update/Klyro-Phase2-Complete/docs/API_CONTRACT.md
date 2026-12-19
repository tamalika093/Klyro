# Memo API Contract

Version: 0.3.0

Base URL: http://127.0.0.1:8000

## System endpoints

### GET /

Returns API status and version.

### GET /health

Returns backend and Geniffy configuration status.

## Memory endpoints

All memory endpoints use the prefix:

/api/v1/memories

### POST /api/v1/memories

Creates a memory.

Example request:

{
  "memory_type": "failed_attempt",
  "title": "Incorrect router prefix",
  "content": "The endpoint returned 404 because the router prefix was wrong.",
  "project": "Memo",
  "agent_id": "agent-a",
  "session_id": "session-001",
  "status": "pending",
  "evidence": [],
  "tags": ["fastapi", "routing"]
}

Supported memory_type values:

- failed_attempt
- verified_solution
- architecture_decision
- project_constraint
- regression
- session_handoff

Supported status values:

- pending
- verified
- rejected
- archived

A verified_solution with status verified must contain at least one evidence item.

Returns 201 with a MemoryResponse.

### GET /api/v1/memories

Lists memories.

Optional query parameters:

- project
- memory_type
- status
- query
- limit (1-100; default 20)
- offset (default 0)

Example:

GET /api/v1/memories?project=Memo&memory_type=failed_attempt&limit=20

Returns:

{
  "items": [],
  "total": 0,
  "limit": 20,
  "offset": 0
}

### GET /api/v1/memories/{memory_id}

Retrieves one memory using its UUID.

Returns 404 if the record does not exist.

### PATCH /api/v1/memories/{memory_id}

Updates memory metadata.

Example request:

{
  "status": "verified",
  "evidence": [
    "The corrected endpoint returned HTTP 200.",
    "Automated API test passed."
  ]
}

Only status, evidence and tags can be updated.

Returns the updated MemoryResponse.

## MemoryResponse

{
  "id": "UUID",
  "memory_type": "failed_attempt",
  "title": "Incorrect router prefix",
  "content": "The endpoint returned 404 because the router prefix was wrong.",
  "project": "Memo",
  "agent_id": "agent-a",
  "session_id": "session-001",
  "status": "pending",
  "evidence": [],
  "tags": ["fastapi", "routing"],
  "created_at": "ISO-8601 timestamp",
  "updated_at": "ISO-8601 timestamp"
}

## Error responses

- 404: Memory not found.
- 422: Invalid request or failed validation.
- 503: Geniffy is unavailable or a memory operation failed.

## Update 

- Ordinary listing follows Geniffy's cursor pagination until all source pages are read.
- offset and limit are applied to the filtered Memo records.
- Semantic search uses Geniffy's bounded top-50 result set; total reflects the unique valid Memo records in that result set.
- Non-Memo Geniffy sources are excluded.
- An empty PATCH request returns HTTP 422.

## Architecture

- Geniffy is the source of truth for shared engineering memories.
- Each Memo project uses its own configured Geniffy space.
- Both coding agents use the same project space.
- Labels distinguish project, memory type, status, agent and session.
- SQLite is reserved for supporting application data and evaluation metadata.
- Geniffy API keys must never be sent to the frontend.

## Geniffy briefing endpoints

### GET /api/v1/memory/briefing

Calls Geniffy `briefing()` with the task as the cue. This is the first call an agent should make in a session.

Query parameters:

- cue: required task or problem (3-1000 characters).
- project: optional project filter.

Returns:

```json
{
  "cue": "FastAPI endpoint returns 404 because of router prefix",
  "project": "Memo",
  "briefing": "..."
}
```

### GET /api/v1/memory/context

Calls Geniffy `context()` and returns readable memories that bear on a question.

Query parameters:

- question: required (3-1000 characters).
- limit: 1-50 (default 12).

Returns:

```json
{
  "question": "what fixed the router prefix 404",
  "context": "..."
}
```

### POST /api/v1/memories/{memory_id}/correct

Calls Geniffy `correct()` on learned memories linked to the record, then marks the Memo record `rejected`.

Request:

```json
{
  "text": "This fix stopped working after the router refactor."
}
```

Returns:

```json
{
  "memory_id": "UUID",
  "status": "rejected",
  "corrected": true
}
```

## Intelligence endpoints

### GET /api/v1/intelligence/health

Checks whether the intelligence engine is registered and reports
whether the Geniffy integration is configured.

Example response:

{
  "status": "available",
  "engine": "deterministic",
  "memory_source": "Geniffy",
  "memory_service_configured": true
}

### POST /api/v1/intelligence/analyze

Analyzes a coding problem against relevant memories stored in Geniffy.

Example request:

{
  "problem": "FastAPI endpoint returns 404 due to router prefix",
  "error_message": "HTTP 404 Not Found",
  "task": "Fix the API router registration",
  "project": "Memo",
  "technologies": ["Python", "FastAPI"],
  "environment": {
    "python": "3.14",
    "framework": "FastAPI"
  },
  "agent_id": "agent-b",
  "session_id": "debug-session-002"
}

Request fields:

- problem: required description of the current problem.
- error_message: optional error or traceback summary.
- task: optional description of the intended task.
- project: project name used to scope retrieval.
- technologies: technologies involved in the problem.
- environment: optional environment metadata.
- agent_id: identity of the calling agent.
- session_id: optional current session identifier.

Response fields:

- memories_analyzed: number of unique candidate memories retrieved.
- relevant_memories: number that passed the relevance threshold.
- confidence: aggregate deterministic relevance score, from 0 to 1.
- avoid: relevant recorded failed approaches.
- try_recommendations: evidence-backed verified solutions.
- review: related memories that need manual inspection.
- matches: scored memories with explanations and source IDs.
- potential_conflicts: similar failure and solution records that may
  describe different outcomes.
- warnings: limitations or missing evidence.

Recommendation rules:

- A failed_attempt can appear in avoid only when it passes
  the actionable recommendation threshold and is not rejected
  or archived.
- Related failed attempts below the actionable threshold are
  sent to review rather than recommended as warnings.
- A verified_solution appears in try_recommendations only when
  its status is verified, it contains evidence, and it passes
  the actionable recommendation threshold.
- A verified_solution appears in try_recommendations only when its
  status is verified and it contains evidence.
- A solution without verified status or evidence is sent to review,
  not recommended as proven.
- Potential conflicts are warnings for human review, not automatic
  declarations that one memory is wrong.
- Memories below the relevance threshold are excluded from matches
  and recommendations.

The engine uses deterministic scoring and Geniffy retrieval.
It does not generate or invent a fix when no supporting memory exists.

### Intelligence error responses

- 422: Invalid request.
- 503: The intelligence engine could not retrieve or analyze memories.