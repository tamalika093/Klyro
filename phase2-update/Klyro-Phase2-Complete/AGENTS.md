# Memo - Engineering Guidelines

## Project Purpose

Memo is a failure-aware shared engineering memory system
for AI coding agents.

Its purpose is to help agents avoid repeating failed
debugging attempts and reuse verified engineering solutions.

## Architecture Rules

1. Geniffy is the source of truth for shared engineering memory.
2. SQLite is reserved for application data and evaluation metadata.
3. Never replace Geniffy with a homemade memory database.
4. Keep the backend independent of the frontend.
5. All Geniffy credentials must remain server-side.
6. Never commit API keys or secrets.

## Engineering Rules

1. Use Python and FastAPI for backend development.
2. Use Pydantic for request and response validation.
3. Keep routes, services, schemas and integrations separate.
4. Write tests for important functionality.
5. Do not claim that a solution is verified unless its
   verification evidence exists.
6. Distinguish failed attempts from successful fixes.
7. Avoid introducing dependencies without a clear reason.

## Development Workflow

Before implementing a feature:

1. Understand the existing architecture.
2. Check the API contract.
3. Check relevant project memory and previous failures.
4. Implement the smallest maintainable change.
5. Run relevant tests.
6. Update documentation when behavior changes.

## Current Development Status

Phase 1: Project Foundation.