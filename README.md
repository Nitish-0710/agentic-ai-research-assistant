# Agentic AI Research Assistant

A desktop workbench in which ten specialised agents draft a research paper from your
own project and from published literature. You approve every command before it runs,
and you approve the outline before any section is written.

**[Download for Windows](https://github.com/Nitish-0710/agentic-ai-research-assistant/releases/latest)**

## Highlights

- **Ten-agent pipeline** that runs from literature search to venue recommendation.
- **Grounded drafting:** citations must match a recorded source, and figures must appear
  in your files, command output or a cited source.
- **Read behind every claim:** click a citation to see the source and the matching passage.
- **Two kinds of paper:** about your own software or ML project, or a literature survey.
- **Local first:** runs on Ollama models; no paid API key is needed.
- **Export** to Word (`.docx`) and LaTeX (`.tex` with `.bib`).

## The agents

| # | Agent | What it adds to the paper |
|---|-------|---------------------------|
| 1 | Literature Search | Papers from OpenAlex, arXiv, CrossRef and Semantic Scholar, and pages of your PDFs |
| 2 | Paper Analysis | Method, finding and limitation of each source, checked against its text |
| 3 | Literature Review | One checked, cited sentence per source |
| 4 | Research Gap | Gaps, labelled as interpretation |
| 5 | Outline Generation | A section plan that you edit and approve |
| 6 | Academic Writing | The sections, then a revision after review |
| 7 | Citation | Checks every marker and formats the references |
| 8 | Reviewer Simulation | Flags weak sections for the writer to revise |
| 9 | Conference Recommendation | Venues drawn from publication records |
| 10 | Journal Recommendation | Journals drawn from publication records |

A code analysis step runs first when the paper is about your own project.

```
Search → Analysis → Review → Gaps → Outline ─(you approve)→ Writing
      → Citations → Peer review → Revision → Conferences → Journals
```

## Install the app (Windows)

1. Install [Ollama](https://ollama.com), then download the two models:

   ```powershell
   ollama pull qwen3.5:4b
   ```

   ```powershell
   ollama pull llama3.1:8b
   ```

2. Run the installer (`.exe` or `.msi`) from the
   [Releases page](https://github.com/Nitish-0710/agentic-ai-research-assistant/releases).
3. Start the app and create your account. It is stored only on your computer.

The installers are not code-signed, so Windows SmartScreen may warn you before running
them. The app needs an internet connection for literature search and, the first time,
to download the embedding model. Keep port 8000 free: the bundled backend uses it.

**Recommended hardware:** 16 GB RAM and a GPU with 6 GB of memory. A full paper takes
about six minutes on such a machine.

## Run from source

Requirements: Python 3.12+, Node.js 20+ and Ollama.

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -e "backend[dev]"
```

```powershell
npm install --prefix frontend
```

Start the backend with the built-in SQLite database:

```powershell
$env:USE_EMBEDDED_DB = "1"; .venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --port 8000
```

In a second terminal, start the frontend and open `http://localhost:5173`:

```powershell
npm run frontend:dev
```

## Using it

- "Write a research paper about my project. Run evaluate.py to get the results."
- "Write a survey paper on federated learning."
- Tick **Quick question** to ask about your files without a research run.

The paper, each agent's work and the sources appear in the centre. Follow-up requests
such as "make the conclusion shorter" show before and after, and nothing changes until
you accept.

## Limits

The checker removes citations that match no source and figures that appear in no
evidence, and flags claims that a paper's abstract does not support. It compares words,
not meaning, so some wrong sentences get through, including some small counts. **Read
every draft before you use it,** and verify any recommended venue yourself.

To measure the checker on the bundled examples:

```powershell
.venv\Scripts\python.exe backend\evaluation\run_checker_eval.py
```

## Project layout

| Folder | Contents |
|--------|----------|
| [`backend/`](backend/README.md) | FastAPI service, agents, evidence checking, export |
| [`frontend/`](frontend/README.md) | React and TypeScript workbench |
| [`src-tauri/`](src-tauri/README.md) | Desktop shell and installer build |
| `docs/` | Requirements, architecture and design documents |

## Technology

Python, FastAPI, LangGraph, SQLAlchemy, ChromaDB, Ollama · React 19, TypeScript, Vite,
Monaco · Tauri 2
