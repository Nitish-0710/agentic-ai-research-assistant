# Backend

FastAPI service that runs the agents, records evidence, checks drafts and exports them.

## Setup

From the repository root:

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -e "backend[dev]"
```

```powershell
$env:USE_EMBEDDED_DB = "1"; .venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --port 8000
```

Interactive API documentation is served at `http://localhost:8000/docs`.

### PostgreSQL instead of SQLite

Copy `.env.example` to `.env` in the repository root, set `DATABASE_URL`, then apply the
migrations from this folder:

```powershell
..\.venv\Scripts\python.exe -m alembic upgrade head
```

## Configuration

Settings come from environment variables, then from `.env`. All are optional.

| Variable | Default | Purpose |
|----------|---------|---------|
| `USE_EMBEDDED_DB` | off | `1` uses SQLite in the data folder |
| `DATABASE_URL` | local PostgreSQL | Overrides the database |
| `APP_DATA_DIR` | `~/.agentic_research` | Signing key, model settings, desktop data |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Ollama server |
| `OLLAMA_COORDINATOR_MODEL` | `qwen3.5:4b` | Planning model |
| `OLLAMA_WRITER_MODEL` | `llama3.1:8b` | Writing model |
| `DEFAULT_LLM_PROVIDER` | `ollama` | `ollama` or a cloud provider |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` | empty | Only for cloud models |
| `SEMANTIC_SCHOLAR_API_KEY` | empty | Higher search rate limit |
| `JWT_SECRET_KEY` | generated on first start | Token signing key |

## Layout

| Path | Contents |
|------|----------|
| `app/api` | HTTP routes and dependencies |
| `app/services` | Application logic |
| `app/ai/orchestrator` | Planner, router and dispatch |
| `app/ai/agents`, `app/ai/team` | The agents and their full-paper behaviour |
| `app/ai/evidence` | Evidence ledger and draft verification |
| `app/ai/export` | Word, LaTeX, BibTeX and charts |
| `app/ai/tools` | Controlled file, command and search tools |
| `app/platform` | Context, memory, knowledge and workspace services |
| `evaluation` | Checker evaluation set |
| `tests` | Test suite |

## API overview

All paths are under `/api/v1`. Everything except health, setup and login needs a bearer
token.

| Area | Endpoints |
|------|-----------|
| Health | `GET /health`, `GET /health/readiness` |
| Account | `GET`/`POST /auth/setup`, `POST /auth/login`, `POST /auth/password` |
| Workspaces | `/workspaces`, `/workspaces/{id}/files/...`, `POST /workspaces/{id}/ask` |
| Runs | `/workflows`, then `execute`, `pause`, `resume`, `cancel`, `events` |
| Drafts | `revise`, `revision`, `sources`, `draft-file`, `export` under `/workflows/{id}` |
| Models | `GET`/`PUT /models` |

## Safety

- A command runs only after you approve it. Only a fixed list of programs is allowed and
  shell operators are rejected. An approved program still runs with your permissions.
- Files that look like secrets are never used as evidence.
- API keys are write-only: the API does not return them.

## Tests

```powershell
.venv\Scripts\python.exe -m pytest backend/tests
```
