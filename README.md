# Agentic AI Research Assistant

Ten specialised agents write a research paper from your project and real literature.
You approve every command before it runs and the outline before any section is written.
The design documents are in `docs/`.

## The agents

| # | Agent | What it adds to the paper |
|---|-------|---------------------------|
| 1 | Literature Search | Papers from OpenAlex, arXiv, CrossRef, Semantic Scholar, and pages of your PDFs |
| 2 | Paper Analysis | Method, finding and limitation of each source, checked against its text |
| 3 | Literature Review | One checked, cited sentence per source |
| 4 | Research Gap | Gaps, labelled as interpretation |
| 5 | Outline Generation | A section plan that you edit and approve |
| 6 | Academic Writing | The sections, then a revision after review |
| 7 | Citation | Checks every marker and formats the references |
| 8 | Reviewer Simulation | Weak sections, which the writer then revises |
| 9 | Conference Recommendation | Venues from publication records |
| 10 | Journal Recommendation | Journals from publication records |

A code analysis step runs first when the paper is about your own project.

## Run it

Needs Python 3.12+, Node 20+, [Ollama](https://ollama.com) and PostgreSQL
(or set `USE_EMBEDDED_DB=1` to use SQLite).

```powershell
ollama pull qwen3.5:4b
```

```powershell
ollama pull llama3.1:8b
```

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --port 8000
```

```powershell
npm run frontend:dev
```

The first visit asks you to create the account. Model, API key and a "is it running"
check are behind the gear icon in the agent panel.

## What you can ask

- "Write a research paper about my project. Run evaluate.py to get the results."
- "Write a survey paper on federated learning."
- Tick **Quick question** to ask about your files without a research run.

Drafts open in the editor, changes show before and after, and export gives `.docx`,
`.tex` and `.bib`.

## What the checker can and cannot do

It removes citations that match no source and figures that appear in no evidence, and
flags paper claims the abstract does not support. It matches words, not meaning, so it
misses some invented sentences. Measure it with:

```powershell
.venv\Scripts\python.exe backend\evaluation\run_checker_eval.py
```

## Tests

```powershell
.venv\Scripts\python.exe -m pytest backend/tests
```
