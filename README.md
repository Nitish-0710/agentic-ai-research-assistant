# Agentic AI Research Assistant

This repository implements the Agentic AI Research Assistant according to the approved project documents in `docs/`.

Phase 0 establishes the development and repository foundation only. It does not implement FastAPI application behavior, database schema, agents, orchestration, retrieval, memory, authentication, or user-facing application features.

## Authoritative Baseline

- `docs/PRD.md`: product and requirement baseline
- `docs/FSD.md`: functional baseline
- `docs/AAS.md`: agentic AI and agent behavior baseline
- `docs/SAD.md`: architecture baseline
- `docs/TDD.md`: technical implementation baseline

## Baseline Stack

| Area               | Technology            |
| ------------------ | --------------------- |
| Desktop            | Tauri                 |
| Frontend           | React + TypeScript    |
| Backend            | FastAPI + Python      |
| AI orchestration   | LangGraph             |
| LLM integration    | LangChain             |
| Database           | PostgreSQL            |
| ORM and migrations | SQLAlchemy + Alembic  |
| Vector store       | ChromaDB initially    |
| Embeddings         | Sentence Transformers |
| Backend tests      | Pytest                |
| Frontend tests     | React Testing Library |
| Python quality     | Ruff + Black          |
| Frontend quality   | ESLint + Prettier     |
| Version control    | Git                   |

## Repository Layout

```text
backend/              FastAPI backend foundation
frontend/             React and TypeScript frontend foundation
src-tauri/            Tauri desktop shell foundation
research-workspace/   Local research workspace for development
docs/                 Approved PRD, FSD, AAS, SAD, and TDD
```

## Local Prerequisites

Install these before implementation continues:

- Git
- Python 3.12 or newer
- Node.js 20 or newer with npm working
- Rust stable toolchain with Cargo
- PostgreSQL

## Phase Boundary

Phase 0 answers: can this repository be developed consistently?

Phase 1 should begin with the FastAPI backend foundation, configuration loading, PostgreSQL connectivity, Alembic setup, and a health endpoint.
