#!/usr/bin/env bash
# Aether static-check harness.
# Runs the anti-pattern and static checks across all 4 phases.
# Usage: ./scripts/check.sh [1|2|3|4|all]   (default: all)
# Exit 0 = all checks passed. Exit 1 = any failure.

set -u
SCOPE="${1:-all}"

# ---------- plumbing ----------
RED=$'\e[31m'; GRN=$'\e[32m'; YEL=$'\e[33m'; DIM=$'\e[2m'; RST=$'\e[0m'
PASS=0; FAIL=0; SKIP=0
FAILED_CHECKS=()

ck() {  # ck "<id>" "<description>" <command...>
  local id="$1" desc="$2"; shift 2
  if "$@" >/dev/null 2>&1; then
    printf "  ${GRN}PASS${RST}  %-6s %s\n" "$id" "$desc"
    PASS=$((PASS+1))
  else
    printf "  ${RED}FAIL${RST}  %-6s %s\n" "$id" "$desc"
    FAIL=$((FAIL+1))
    FAILED_CHECKS+=("$id  $desc")
  fi
}

skip() { printf "  ${YEL}SKIP${RST}  %-6s %s ${DIM}(%s)${RST}\n" "$1" "$2" "$3"; SKIP=$((SKIP+1)); }

header() { printf "\n${DIM}----------${RST} %s ${DIM}----------${RST}\n" "$1"; }

# Negated check: passes if command finds NOTHING
absent() { ! "$@" >/dev/null 2>&1; }

has() { command -v "$1" >/dev/null 2>&1; }

# ---------- PHASE 1: supabase/ ----------
check_phase1() {
  header "Phase 1 - Schema & Auth"
  if [[ ! -d supabase ]]; then skip "P1" "phase dir" "supabase/ missing"; return; fi

  ck P1-01 "schema.sql exists" test -f supabase/schema.sql
  ck P1-02 "README.md exists"  test -f supabase/README.md
  ck P1-03 "only 2 files under supabase/" \
    bash -c '[[ $(find supabase -maxdepth 1 -type f | wc -l) -eq 2 ]]'

  ck P1-04 "enables pgcrypto"   grep -qi "create extension.*pgcrypto"   supabase/schema.sql
  ck P1-05 "enables pgsodium"   grep -qi "create extension.*pgsodium"   supabase/schema.sql

  ck P1-06 "public.users table"      grep -qE "create table[[:space:]]+(if not exists[[:space:]]+)?public\.users"      supabase/schema.sql
  ck P1-07 "public.projects table"   grep -qE "create table[[:space:]]+(if not exists[[:space:]]+)?public\.projects"   supabase/schema.sql
  ck P1-08 "public.agent_logs table" grep -qE "create table[[:space:]]+(if not exists[[:space:]]+)?public\.agent_logs" supabase/schema.sql

  # CHECK constraints may span lines in readable SQL; flatten first
  ck P1-09 "status CHECK constraint" \
    bash -c "tr '\n' ' ' < supabase/schema.sql | grep -qE 'status.*check.*idle.*building.*success.*error'"
  ck P1-10 "agent CHECK constraint" \
    bash -c "tr '\n' ' ' < supabase/schema.sql | grep -qE 'agent.*check.*architect.*developer.*debugger.*system'"
  ck P1-11 "type CHECK constraint" \
    bash -c "tr '\n' ' ' < supabase/schema.sql | grep -qE 'type.*check.*thinking.*code.*log.*error.*status'"

  ck P1-12 "RLS enabled (3 tables)" \
    bash -c '[[ $(grep -cE "alter table[[:space:]]+public\.(users|projects|agent_logs)[[:space:]]+enable row level security" supabase/schema.sql) -ge 3 ]]'

  ck P1-13 "updated_at trigger"    grep -qiE "trigger.*updated_at" supabase/schema.sql
  ck P1-14 "auth.users->public.users trigger" grep -qE "on auth\.users" supabase/schema.sql

  ck P1-15 "set_github_token fn"   grep -qE "function public\.set_github_token" supabase/schema.sql
  ck P1-16 "get_github_token fn"   grep -qE "function public\.get_github_token" supabase/schema.sql
  ck P1-17 "functions security definer" \
    bash -c '[[ $(grep -cE "security[[:space:]]+definer" supabase/schema.sql) -ge 2 ]]'

  # anti-pattern: no plaintext token assignment
  ck P1-18 "no plaintext github_access_token writes" \
    absent grep -nE "github_access_token[[:space:]]*=[[:space:]]*[\"'\''][^\"'\'']" supabase/schema.sql

  # README checks
  ck P1-19 "README mentions Google provider" grep -qi "google"  supabase/README.md
  ck P1-20 "README mentions GitHub scopes"   grep -qE "repo.*read:user|read:user.*repo" supabase/README.md
}

# ---------- PHASE 2: backend/ ----------
check_phase2() {
  header "Phase 2 - Backend"
  if [[ ! -d backend ]]; then skip "P2" "phase dir" "backend/ missing"; return; fi

  # file presence
  for f in main.py config.py deps.py requirements.txt .env.example \
           db/supabase_client.py routes/projects.py routes/github.py routes/ws_build.py \
           agents/orchestrator.py agents/architect.py agents/developer.py agents/debugger.py agents/llm.py \
           sandbox/e2b_manager.py github/github_client.py models/schemas.py; do
    ck "P2-f" "exists: backend/$f" test -f "backend/$f"
  done

  # env vars present in .env.example
  for v in SUPABASE_URL SUPABASE_SERVICE_ROLE_KEY SUPABASE_JWT_SECRET E2B_API_KEY \
           ANTHROPIC_API_KEY OPENAI_API_KEY GITHUB_OAUTH_CLIENT_ID GITHUB_OAUTH_CLIENT_SECRET \
           FRONTEND_ORIGIN BUILD_TIMEOUT_SECONDS MAX_DEBUG_ITERATIONS MAX_BUILDS_PER_USER_PER_DAY; do
    ck "P2-e" ".env.example has $v" grep -qE "^${v}=" backend/.env.example
  done

  # model pins
  ck P2-m1 "Architect uses claude-sonnet-4-5" grep -q "claude-sonnet-4-5" backend/agents/architect.py
  ck P2-m2 "Developer uses claude-sonnet-4-5" grep -q "claude-sonnet-4-5" backend/agents/developer.py
  ck P2-m3 "Debugger uses gpt-5.2"            grep -q "gpt-5.2"            backend/agents/debugger.py

  # streaming granularity: developer parser references END sentinel
  ck P2-s1 "Developer parser keys on ===END===" grep -q "===END===" backend/agents/developer.py
  ck P2-s2 "Developer emits type='code'"        grep -qE "['\"]?type['\"]?[[:space:]]*[=:][[:space:]]*['\"]code['\"]" backend/agents/developer.py

  # orchestrator safety
  ck P2-o1 "orchestrator wraps asyncio.wait_for" grep -q "wait_for" backend/agents/orchestrator.py
  ck P2-o2 "sandbox cleanup in finally"          bash -c "grep -qE 'finally:' backend/sandbox/e2b_manager.py || grep -qE 'finally:' backend/agents/orchestrator.py"
  ck P2-o3 "MAX_DEBUG_ITERATIONS referenced"     grep -rq "MAX_DEBUG_ITERATIONS" backend/agents
  ck P2-o4 "rate limit by MAX_BUILDS_PER_USER_PER_DAY" grep -rq "MAX_BUILDS_PER_USER_PER_DAY" backend

  # WS handshake
  ck P2-w1 "WS close code 4401 on auth fail" grep -q "4401" backend/routes/ws_build.py
  ck P2-w2 "WS close code 4429 on rate limit" grep -q "4429" backend/routes/ws_build.py
  ck P2-w3 "WS auth_ok acknowledgment"        grep -q "auth_ok" backend/routes/ws_build.py

  # anti-patterns
  ck P2-a1 "no TODO/FIXME/XXX" \
    absent grep -rnE "TODO|FIXME|XXX" backend --include="*.py"
  ck P2-a2 "no bare 'pass' function bodies" \
    absent grep -rnE "^[[:space:]]{4,}pass[[:space:]]*$" backend --include="*.py"
  ck P2-a3 "no hardcoded sk- keys" \
    absent grep -rnE "sk-[A-Za-z0-9]{20,}" backend --include="*.py"
  ck P2-a4 "no old model names (gpt-4, claude-3)" \
    absent grep -rnE "\"(gpt-4[^.]|claude-3)" backend --include="*.py"
  ck P2-a5 "no print() debugging" \
    absent grep -rnE "^[[:space:]]*print\(" backend --include="*.py"

  # python compiles
  if has python3; then
    ck P2-py "all .py files compile" \
      bash -c 'python3 -m compileall -q backend 2>&1 | grep -qE "error|fail" && exit 1 || exit 0'
  else
    skip P2-py "python compile" "python3 not installed"
  fi
}

# ---------- PHASE 3: frontend/ (shell) ----------
check_phase3() {
  header "Phase 3 - Frontend Shell"
  if [[ ! -d frontend ]]; then skip "P3" "phase dir" "frontend/ missing"; return; fi

  # shell files
  for f in app/layout.tsx app/page.tsx app/auth/callback/route.ts app/dashboard/page.tsx \
           components/ProjectCard.tsx components/NewProjectModal.tsx components/StatusBadge.tsx components/GithubSyncButton.tsx \
           lib/supabase/client.ts lib/supabase/server.ts lib/api.ts lib/types.ts lib/store.ts \
           middleware.ts next.config.ts tailwind.config.ts package.json .env.local.example; do
    ck "P3-f" "exists: frontend/$f" test -f "frontend/$f"
  done

  # env vars
  for v in NEXT_PUBLIC_SUPABASE_URL NEXT_PUBLIC_SUPABASE_ANON_KEY NEXT_PUBLIC_BACKEND_HTTP NEXT_PUBLIC_BACKEND_WS; do
    ck "P3-e" ".env.local.example has $v" grep -qE "^${v}=" frontend/.env.local.example
  done

  # required data-testids (shell)
  for t in sign-in-google-button sign-in-github-button sign-out-button \
           new-project-button new-project-submit new-project-name-input \
           new-project-description-input status-badge github-sync-button; do
    ck "P3-t" "data-testid: $t" grep -rq "data-testid=\"${t}\"" frontend/app frontend/components
  done

  # anti-patterns
  ck P3-a1 "no emoji in source" \
    absent bash -c "LC_ALL=C grep -rnP '[\x{1F300}-\x{1FAFF}]|[\x{2600}-\x{27BF}]' frontend/app frontend/components frontend/lib 2>/dev/null"
  ck P3-a2 "no 'transition-all' Tailwind" \
    absent grep -rn "transition-all" frontend/app frontend/components
  ck P3-a3 "no 'transition: all' CSS" \
    absent grep -rnE "transition:[[:space:]]*all" frontend/app frontend/components
  ck P3-a4 "no bg-gradient-*" \
    absent grep -rn "bg-gradient-" frontend/app frontend/components
  ck P3-a5 "no linear-gradient(" \
    absent grep -rn "linear-gradient(" frontend/app frontend/components
  ck P3-a6 "no Inter/Roboto/Arial font imports" \
    absent grep -rniE "font-family.*(Inter|Roboto|Arial)" frontend/app frontend/components
  ck P3-a7 "no TODO/FIXME" \
    absent grep -rnE "TODO|FIXME" frontend/app frontend/components frontend/lib

  # scope creep: workspace files must NOT exist yet (unless Phase 4 is done)
  if [[ ! -f "frontend/app/project/[id]/page.tsx" ]]; then
    ck P3-sc1 "no workspace page yet" absent test -f "frontend/app/project/[id]/page.tsx"
    ck P3-sc2 "no websocket.ts yet"   absent test -f "frontend/lib/websocket.ts"
  else
    skip P3-sc1 "scope creep (P4 present)" "phase 4 complete, check inactive"
    skip P3-sc2 "scope creep (P4 present)" "phase 4 complete, check inactive"
  fi

  # auth wiring
  ck P3-au1 "api.ts sends Authorization Bearer" grep -qE "Bearer" frontend/lib/api.ts
  ck P3-au2 "middleware.ts protects /dashboard"  grep -q "dashboard" frontend/middleware.ts
  ck P3-au3 "github OAuth scopes repo + read:user" grep -qE "repo.*read:user|read:user.*repo" frontend/components/GithubSyncButton.tsx

  # package.json sanity
  ck P3-pkg "package.json has zustand"   grep -q '"zustand"' frontend/package.json
  ck P3-sup "package.json has @supabase/ssr" grep -q '"@supabase/ssr"' frontend/package.json
  ck P3-luc "package.json has lucide-react" grep -q '"lucide-react"' frontend/package.json
}

# ---------- PHASE 4: frontend/ (workspace) ----------
check_phase4() {
  header "Phase 4 - Workspace Page"
  if [[ ! -d frontend ]]; then skip "P4" "phase dir" "frontend/ missing"; return; fi

  for f in "app/project/[id]/page.tsx" \
           components/IntentBar.tsx components/FileTree.tsx components/MonacoPane.tsx \
           components/PreviewPane.tsx components/AgentLogStream.tsx components/WorkspaceHeader.tsx \
           lib/websocket.ts lib/workspace-store.ts lib/monaco-lang.ts; do
    ck "P4-f" "exists: frontend/$f" test -f "frontend/$f"
  done

  # workspace data-testids
  for t in back-to-dashboard project-name-input intent-bar-textarea build-with-aether-button \
           file-tree monaco-pane preview-pane preview-open-new-tab preview-error-card \
           agent-log-stream agent-log-toggle; do
    ck "P4-t" "data-testid: $t" grep -rq "data-testid=\"${t}\"" frontend/app frontend/components
  done

  # WS contract
  ck P4-w1 "ws sends {type:'auth',token}"   grep -qE "type['\"]?[[:space:]]*:[[:space:]]*['\"]auth['\"]" frontend/lib/websocket.ts
  ck P4-w2 "ws awaits auth_ok"              grep -q  "auth_ok" frontend/lib/websocket.ts
  ck P4-w3 "ws handles 4401 (no retry)"     grep -q  "4401"    frontend/lib/websocket.ts
  ck P4-w4 "ws has exponential backoff 1,2,4s" \
    bash -c 'grep -qE "1000.*2000.*4000|\\[1,[[:space:]]*2,[[:space:]]*4\\]" frontend/lib/websocket.ts'

  # iframe security
  ck P4-if "iframe has sandbox attribute with required tokens" \
    grep -qE "sandbox=\"allow-scripts[^\"]*allow-same-origin[^\"]*allow-forms\"" frontend/components/PreviewPane.tsx

  # deps
  ck P4-d1 "monaco dep present"      grep -q '"@monaco-editor/react"' frontend/package.json
  ck P4-d2 "resizable panels dep"    grep -q '"react-resizable-panels"' frontend/package.json

  # anti-patterns (re-run on new files)
  ck P4-a1 "no emoji in new files" \
    absent bash -c "LC_ALL=C grep -rnP '[\x{1F300}-\x{1FAFF}]|[\x{2600}-\x{27BF}]' frontend/app/project frontend/components/IntentBar.tsx frontend/components/FileTree.tsx frontend/components/MonacoPane.tsx frontend/components/PreviewPane.tsx frontend/components/AgentLogStream.tsx frontend/components/WorkspaceHeader.tsx frontend/lib/websocket.ts frontend/lib/workspace-store.ts 2>/dev/null"
  ck P4-a2 "no transition-all"   absent grep -rn "transition-all" frontend/app/project frontend/components
  ck P4-a3 "no bg-gradient-*"    absent grep -rn "bg-gradient-"   frontend/app/project frontend/components
}

# ---------- META: cross-phase drift ----------
check_meta() {
  header "Meta - cross-phase drift"

  # M1: columns used in backend match schema
  if [[ -f supabase/schema.sql && -d backend ]]; then
    for col in source_files preview_url git_repo_url last_prompt last_built_at session_id; do
      ck "M1-$col" "column '$col' referenced in backend" grep -rq "$col" backend
    done
  else skip M1 "schema/backend" "phase 1 or 2 missing"; fi

  # M2: frontend API paths match backend routes.
  # Backend composes prefix + path (FastAPI include_router), so we check the
  # frontend for the full literal path, and the backend for the prefix AND
  # a matching route suffix separately.
  if [[ -d backend && -d frontend ]]; then
    ck "M2" "frontend calls /api/projects"         grep -rq "/api/projects" frontend
    ck "M2" "frontend calls /api/github/push"      grep -rq "/api/github/push" frontend
    ck "M2" "backend mounts /api/projects prefix"  grep -rq '"/api/projects"' backend
    ck "M2" "backend mounts /api/github prefix"    grep -rq '"/api/github"' backend
    ck "M2" "backend defines /push route"          grep -rq '"/push/' backend/routes/github.py
  else skip M2 "backend/frontend" "phase 2 or 3 missing"; fi

  # M3: no old model names anywhere
  ck M3 "no gpt-4 / claude-3 anywhere" \
    absent grep -rnE "\"(gpt-4[^.]|claude-3)" backend frontend 2>/dev/null

  # M4: no duplicate component definitions
  if [[ -d frontend ]]; then
    for comp in StatusBadge GithubSyncButton; do
      ck "M4-$comp" "single definition of $comp" \
        bash -c "[[ \$(find frontend -name '${comp}.tsx' 2>/dev/null | wc -l) -eq 1 ]]"
    done
  fi

  # M5: env var names consistent
  if [[ -f backend/.env.example && -f frontend/.env.local.example ]]; then
    ck M5 "FRONTEND_ORIGIN in backend env"       grep -qE "^FRONTEND_ORIGIN="        backend/.env.example
    ck M5 "NEXT_PUBLIC_BACKEND_HTTP in frontend" grep -qE "^NEXT_PUBLIC_BACKEND_HTTP=" frontend/.env.local.example
    ck M5 "NEXT_PUBLIC_BACKEND_WS in frontend"   grep -qE "^NEXT_PUBLIC_BACKEND_WS="   frontend/.env.local.example
  fi
}

# ---------- run ----------
printf "${DIM}Aether static-check harness${RST}\n"
case "$SCOPE" in
  1)   check_phase1 ;;
  2)   check_phase2 ;;
  3)   check_phase3 ;;
  4)   check_phase4 ;;
  all) check_phase1; check_phase2; check_phase3; check_phase4; check_meta ;;
  *)   echo "usage: $0 [1|2|3|4|all]"; exit 2 ;;
esac

# ---------- summary ----------
printf "\n${DIM}----------${RST} Summary ${DIM}----------${RST}\n"
printf "  %spassed:  %d%s\n" "$GRN" "$PASS" "$RST"
printf "  %sfailed:  %d%s\n" "$RED" "$FAIL" "$RST"
printf "  %sskipped: %d%s\n" "$YEL" "$SKIP" "$RST"

if (( FAIL > 0 )); then
  printf "\n${RED}Failed checks:${RST}\n"
  for c in "${FAILED_CHECKS[@]}"; do printf "  - %s\n" "$c"; done
  exit 1
fi
exit 0
