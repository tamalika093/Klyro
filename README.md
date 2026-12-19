# Memo

Failure-aware shared engineering memory for AI coding agents.

## Vision

Memo helps coding agents remember what failed, reuse what worked,
and continue engineering work across different tools and sessions.

## Technology Stack

- Python
- FastAPI
- Pydantic
- SQLite
- Geniffy
- React + TypeScript (frontend)

## Architecture

Geniffy is the source of truth for shared engineering memory.

SQLite is reserved for supporting application data and evaluation.

## Backend Setup

Open PowerShell inside the backend directory.

Create a virtual environment:

python -m venv .venv

Activate it:

.\.venv\Scripts\Activate.ps1

Install dependencies:

python -m pip install -r requirements.txt

Copy environment template:

Copy-Item ..\.env.example .env

Start the development server:

python -m uvicorn app.main:app --reload

## API Documentation

http://127.0.0.1:8000/docs

## Health Check

http://127.0.0.1:8000/health

## Tests

python -m pytest -v

## Development Phases

1. Project Foundation
2. Structured Memory System
3. Failure Intelligence Engine
4. Evidence and Memory Lifecycle
5. Session Handoff and API Integration
6. Evaluation and Analytics
7. Security and Reliability