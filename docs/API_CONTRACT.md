# Memo API Contract

Version: 0.2.0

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
