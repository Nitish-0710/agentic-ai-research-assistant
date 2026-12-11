# Frontend

The research workbench: React 19, TypeScript and Vite, with the Monaco editor bundled so
it works offline.

## Setup

Start the [backend](../backend/README.md) first. Then, from the repository root:

```powershell
npm install --prefix frontend
```

```powershell
npm run frontend:dev
```

Open `http://localhost:5173`. The backend allows this origin only, so keep the port.

## Scripts

Run these inside `frontend/`.

| Command | What it does |
|---------|--------------|
| `npm run dev` | Development server |
| `npm run build` | Type check and production build into `dist/` |
| `npm run lint` | ESLint with no warnings allowed |
| `npm run format` | Prettier check |

## Configuration

| Variable | Default |
|----------|---------|
| `VITE_API_BASE_URL` | `http://localhost:8000` |

## Layout

| Path | Contents |
|------|----------|
| `src/api` | Typed calls to the backend |
| `src/auth` | Session handling |
| `src/context` | Workspace and run state |
| `src/components/research` | Centre view: Paper, Agents, Sources and the editor |
| `src/components/workbench` | Menus, explorer, search, chat and dialogs |
| `src/components/workspaces` | Workspace management |
| `src/utils` | Shared helpers |

## The screen

- **Left:** project files and search.
- **Centre:** the paper with clickable citations, each agent's result, the sources, or an
  open file.
- **Right:** your requests, quick questions and approvals.

## Shortcuts

| Keys | Action |
|------|--------|
| `Ctrl+B` | Show or hide the explorer |
| `Ctrl+J` | Show or hide the chat |
| `Ctrl+S` | Save the open file |
| `Ctrl+N` | New workspace |
| `Ctrl+Shift+F` | Search in files |
