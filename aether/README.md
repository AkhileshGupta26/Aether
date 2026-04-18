# Aether

> An AI app builder that turns a natural-language prompt into a running Next.js 15 application inside an E2B sandbox, with live multi-agent streaming, an in-browser code editor, and one-click GitHub push.

**Status:** Complete reference implementation. 3,457 LOC across 50 files, gated by a 159-check static harness. All gates green. TypeScript strict passes.

---

## What's in here

```
aether/
├── supabase/                 # Phase 1 — Postgres schema + auth
│   ├── schema.sql            #   tables, RLS, triggers, pgsodium encryption
│   └── README.md             #   Supabase project setup runbook
├── backend/                  # Phase 2 — FastAPI + agents + E2B + GitHub
│   ├── main.py               #   app entry
│   ├── config.py             #   Pydantic settings
│   ├── deps.py               #   JWT auth dependency
│   ├── routes/               #   /api/projects, /api/github, /ws/build
│   ├── agents/               #   architect · developer · debugger · orchestrator
│   ├── sandbox/e2b_manager.py
│   ├── github/github_client.py
│   └── models/schemas.py
├── frontend/                 # Phases 3 & 4 — Next.js 15 App Router
│   ├── app/                  #   /, /dashboard, /project/[id], /auth/callback
│   ├── components/           #   10 components, all Lucide, all data-testid'd
│   ├── lib/                  #   api, websocket, supabase, zustand stores
│   ├── middleware.ts
│   └── tests/                #   Playwright E2E specs
├── scripts/
│   ├── check.sh              # Static harness — 159 gates, ~1s
│   └── smoke.sh              # Runtime harness — boots services, WS handshake
├── .github/workflows/ci.yml  # Pull-request gates + post-merge E2E
└── README.md                 # You are here
```

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                       Browser                                │
│   Next.js 15 App Router · Zustand · Monaco · Supabase SSR   │
└────────────┬───────────────────────────────┬────────────────┘
             │ HTTPS                          │ WebSocket
             │                                │
┌────────────▼────────────┐    ┌──────────────▼──────────────┐
│  FastAPI REST           │    │  FastAPI WebSocket           │
│  /api/projects          │    │  /ws/build/{project_id}      │
│  /api/github/push       │    │  streams agent actions       │
└────────────┬────────────┘    └──────────────┬──────────────┘
             │                                │
             │                  ┌─────────────┴─────────────┐
             │                  │   Orchestrator             │
             │                  │   ┌─────┐  ┌─────┐  ┌────┐│
             │                  │   │Arch.│→ │Dev. │→ │Dbg.││
             │                  │   └─────┘  └─────┘  └────┘│
             │                  │  Claude 4.5  Claude 4.5  GPT-5.2
             │                  └─────────────┬─────────────┘
             │                                │
             ▼                                ▼
   ┌─────────────────┐              ┌──────────────────┐
   │   Supabase      │              │    E2B Sandbox    │
   │   Postgres+Auth │              │    Node 20 · pnpm │
   │   RLS + pgsodium│              │    next build/dev │
   └─────────────────┘              └──────────────────┘
```

- **Architect** produces a JSON spec from the user's prompt (streams thinking tokens).
- **Developer** emits every source file in `===FILE:===END===` blocks (streams per-file).
- **Debugger** receives build logs + files and returns patches, or `LGTM`.
- **Orchestrator** runs the pipeline, up to 3 debug iterations, wrapped in a single `asyncio.wait_for`.
- **E2B** runs the generated Next.js app inside a fresh sandbox and exposes a preview URL.
- **WebSocket protocol:** `{type:'auth',token}` → `{type:'auth_ok'}` → `{type:'build',prompt,session_id}` → streamed `{agent,type,content,timestamp}` messages → terminal `{phase:'ready',preview_url}`. Close codes: `4401` auth failed, `4429` rate limited.

---

## Setup

### Prerequisites

- Node 20+, `pnpm` (or `yarn`, used in this repo)
- Python 3.11+
- A Supabase project
- API keys: Anthropic, OpenAI, E2B
- GitHub OAuth app (optional, for "Push to GitHub")

### 1. Database

```bash
# Paste supabase/schema.sql into the Supabase SQL editor and run.
# See supabase/README.md for auth-provider setup (Google + GitHub).
```

### 2. Backend

```bash
cd backend
cp .env.example .env       # fill in all 13 variables
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload  # http://localhost:8000
```

### 3. Frontend

```bash
cd frontend
cp .env.local.example .env.local   # fill Supabase + backend URLs
yarn install
yarn dev                           # http://localhost:3000
```

---

## Running the pipeline against this codebase

The whole point of this repo isn't just the app — it's the **reproducible agent-chain pipeline** used to generate it. Every phase is gated by a static harness and (optionally) a runtime harness.

### Static checks — ~1 second, no cost

```bash
./scripts/check.sh          # all phases (159 gates)
./scripts/check.sh 1        # just Phase 1
./scripts/check.sh 2        # just Phase 2
# ...
```

Exits 0 when green, 1 with a list of failed gates.

### Runtime checks — ~20s fast, ~5min full

```bash
./scripts/smoke.sh          # boots backend, validates WS handshake
./scripts/smoke.sh --full   # also runs a real E2B build (costs money)
```

### Browser checks (Playwright)

```bash
cd frontend
pnpm playwright test              # shell tests (~3 min)
E2E_FULL=1 pnpm playwright test   # includes real build E2E
```

### CI

`.github/workflows/ci.yml` runs static + backend smoke + frontend build + Playwright shell on every PR, and a single real end-to-end build on merges to `main`.

---

## The design of this pipeline

The interesting idea here isn't the app — it's how the repo was built. The workflow is:

1. **Phase prompt** describes exactly what to generate (~15 files, locked contracts).
2. **Static harness** grep-checks the output for file presence, env var names, model pins, WS close codes, anti-patterns (no `transition-all`, no emoji, no legacy fonts, no hardcoded keys).
3. **Runtime harness** boots services, mints real JWTs, opens real WebSockets, optionally drives a full build.
4. **Meta gates** catch cross-phase drift: backend column names match schema, frontend API paths match backend routes, env vars align.
5. Each phase hands locked contracts to the next. If Phase 2 tries to invent a new column, the Meta gates fail immediately.

Three legitimate harness-regex bugs were caught during the live build of this reference implementation — all fixed by tightening the harness, not the artifact. The harness converged: Phases 3 and 4 passed on first run.

---

## Styling rules (enforced by `check.sh`)

- **No emoji** anywhere — Lucide icons only.
- **No gradients** — solid colors with CSS variables.
- **No generic fonts** (Inter, Roboto, Arial) — Geist Sans + Geist Mono.
- **Transitions** specify exact properties (`background-color`, `opacity`, `transform`) — never `transition: all`.
- **Every interactive element** has a kebab-case `data-testid`.

Design tokens:

| Token | Value |
|---|---|
| `--bg` | `#0a0a0f` |
| `--surface` | `#111118` |
| `--surface-2` | `#1a1a24` |
| `--border` | `rgba(255,255,255,0.07)` |
| `--text` | `#e2e8f0` |
| `--text-muted` | `#64748b` |
| `--accent` | `#6ee7b7` (emerald) |
| `--accent-2` | `#818cf8` (indigo) |

---

## Deployment

- **Frontend** → Vercel. Set `NEXT_PUBLIC_*` env vars in project settings.
- **Backend** → Railway / Fly / Render. Long-lived WebSockets supported on all three.
- **Sandbox** → E2B hosts the generated apps; nothing to deploy there.
- **Database** → Supabase (already hosted).

Expected per-build cost: ~$0.10 (LLM + E2B sandbox minutes). Set `MAX_BUILDS_PER_USER_PER_DAY` in backend env to cap.

---

## License

MIT — see [LICENSE](./LICENSE).
