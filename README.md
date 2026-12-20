# Klyro
### Shared Engineering Memory for AI Coding Agents

**Klyro helps AI coding agents learn from previous development work instead of repeating the same mistakes.**

AI coding agents can solve complex engineering problems, but they often lack access to the lessons learned by other agents or previous development sessions. Failed attempts, verified solutions, architectural decisions, and project constraints can get lost between sessions.

Klyro provides a shared engineering memory layer that allows agents to record, retrieve, and apply those lessons across development sessions.

---

## The Problem

AI coding agents frequently work with incomplete historical context.

When an agent encounters a problem, investigates possible solutions, and eventually finds a working fix, that knowledge may not be available to another agent working on the same project.

This leads to:

- Repeated failed approaches.
- Duplicated debugging effort.
- Inconsistent architectural decisions.
- Lost context between development sessions.
- Repeated mistakes across agents.

## The Solution

Klyro creates a shared, project-scoped engineering memory that coding agents can access through an API.

Instead of treating every coding session as a fresh start, agents can build on previously recorded engineering knowledge.

Klyro uses **Geniffy as its shared engineering memory layer** and maintains application metadata, authentication, project membership, and authorization separately.

## How It Works

The central workflow is simple:

1. **Agent A encounters a problem.** It records the failed approach and the evidence behind it.
2. **Agent A discovers a solution.** It stores the verified solution, including relevant evidence.
3. **Klyro preserves the knowledge.** The information becomes available through the shared project memory.
4. **Agent B starts a fresh session.** It retrieves relevant engineering knowledge before attempting the task.
5. **Agent B continues with context.** It can avoid known failures and consider previously verified solutions.

### Example

Imagine Agent A tries to fix a React layout issue using CSS Grid. The attempt causes horizontal overflow.

After investigating, Agent A discovers that the issue is caused by a child element's minimum width and verifies a corrected implementation.

Klyro stores both:

- **What failed:** The original layout approach and the observed overflow.
- **What worked:** The verified correction and supporting evidence.

When Agent B encounters a similar problem, it can retrieve this information and avoid repeating the unsuccessful approach.

---

## Core Features

### 1. Shared Engineering Memory
Store and retrieve project knowledge across coding-agent sessions.

### 2. Structured Memory Types
Klyro supports different kinds of engineering knowledge:

- Failed attempts
- Verified solutions
- Architecture decisions
- Project constraints
- Regressions
- Session handoffs

### 3. Intelligent Recommendations
A deterministic intelligence layer evaluates retrieved memories and ranks relevant engineering recommendations.

It distinguishes between approaches to avoid and solutions worth considering.

### 4. Evidence-Backed Recommendations
Recommendations can include supporting evidence so agents can understand why a particular approach is suggested.

### 5. Conflict Awareness
Klyro can identify potentially conflicting engineering knowledge and surface warnings rather than blindly treating every stored memory as correct.

### 6. Project-Based Access Control
Authentication and project membership checks protect access to project-specific engineering knowledge.

### 7. Context and Handoff
Agents can retrieve relevant project context and use previous session knowledge to continue development.

---

## Architecture

Klyro uses a full-stack architecture with a dedicated shared memory integration.

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | React, TypeScript, Vite | User interface |
| Backend | Python, FastAPI | API and application logic |
| Memory layer | Geniffy | Shared engineering memory |
| Application database | SQLite | Users, projects and memberships |
| Authentication | Signed bearer tokens | User authentication and protected API access |
| Intelligence | Python | Relevance scoring, recommendations and conflict detection |

### Why Geniffy?

Geniffy is central to Klyro's architecture.

It provides the shared memory layer used to preserve and retrieve engineering knowledge across sessions.

Klyro does not use SQLite as a replacement for shared engineering memory.

Instead:

- **Geniffy** stores and retrieves shared engineering knowledge.
- **SQLite** stores application metadata such as users, projects and memberships.
- **FastAPI** coordinates requests, authorization, memory operations and intelligence.
- **React** provides the application interface.

This separation keeps application management independent from the shared memory system.

---

## Project Structure

```text
Klyro/
│
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── routes/
│   │   ├── schemas/
│   │   └── services/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
|   ├── vercel.json
│   └── vite.config.ts
│
├── docs/
│
├── .github/
│   └── workflows/
│
├── .gitignore
├── AGENTS.md
├── render.yaml
└── README.md
```

---

## Getting Started

### Prerequisites

Make sure you have installed:

- Python 3.11 or later (use the version supported by the pinned backend dependencies).
- Node.js and npm.
- Git.
- A Geniffy API key.

### 1. Clone the repository

```bash
git clone https://github.com/tamalika093/Klyro.git
cd Klyro
```

### 2. Configure the backend

```bash
cd backend

python -m venv .venv
```

Activate the virtual environment.

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create your environment file using `.env.example` as a template.

Configure the required environment variables, including:

```env
GENIFFY_API_KEY=your_geniffy_api_key
AUTH_SECRET=your_long_random_secret
```

Also configure the Geniffy space and other settings according to `.env.example`.

**Never commit your real `.env` file or expose API keys in source code.**

### 3. Start the backend

From the `backend` directory:

```bash
python -m uvicorn app.main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 4. Configure the frontend

Open a second terminal:

```bash
cd frontend
npm ci
```

Create the frontend environment file:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

### 5. Start the frontend

```bash
npm run dev
```

Open the local URL printed by Vite, normally:

```text
http://localhost:5173
```

---

## Running Tests

### Backend tests

From the backend directory:

```bash
python -m pytest -v
```

### Frontend production build

From the frontend directory:

```bash
npm run build
```

The frontend build runs TypeScript compilation followed by the Vite production build.

---

## Deployment

Klyro includes deployment configuration for:

- **Backend:** Render
- **Frontend:** Vercel

Before deployment:

1. Push the latest code to GitHub.
2. Configure the backend environment variables in Render.
3. Set the production authentication secret.
4. Configure the allowed frontend CORS origin.
5. Configure the frontend API base URL to point to the deployed backend.
6. Set up the required persistent storage for SQLite application metadata.
7. Verify Geniffy connectivity and authentication after deployment.

Deployment configuration does not itself mean that the application has been deployed. Live deployment and integration checks should be completed before describing the hosted application as production-ready.

---

## Security and Data Isolation

Klyro uses authenticated API access and project membership checks to control access to project resources.

Important security considerations include:

- Protected API endpoints.
- Password hashing.
- Signed authentication tokens.
- Project membership authorization.
- Server-side project scoping for memory operations.
- Environment-based secret management.
- Configurable CORS origins.

Production deployments should also be reviewed for secure token storage, rate limiting, account recovery, monitoring, and database persistence.

---

## Current Development Status

Klyro has an implemented full-stack foundation, Geniffy integration, workspace authentication, project authorization, and an intelligence service.

The current local verification reported:

| Check | Result |
|---|---|
| Backend automated tests | 52 passed |
| Frontend TypeScript compilation | Passed |
| Frontend Vite production build | Passed |
| Live deployed backend | Pending verification |
| Live deployed frontend | Pending verification |
| Independent fresh-session Agent A → Agent B workflow | Pending verification |

These results describe local checks, not a completed production deployment.

---

## Vision

Klyro aims to make engineering knowledge reusable across AI coding agents.

A failed debugging attempt should not need to happen again. A verified solution should not disappear when a session ends. Important project decisions should remain available to the agents working on that project.

**The goal is to move AI coding agents from isolated sessions toward collaborative, knowledge-driven software development.**

---

## License

See the repository for licensing information.
