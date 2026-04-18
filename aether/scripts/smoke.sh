#!/usr/bin/env bash
# Aether runtime smoke tests — the behavioural checks.
# Runs alongside scripts/check.sh (static). This one actually boots things.
#
# Usage:
#   ./scripts/smoke.sh              # fast: DB + REST + WS handshake   (~20s)
#   ./scripts/smoke.sh --full       # + end-to-end build through E2B   (~5min, costs $)
#   ./scripts/smoke.sh --phase 2    # scope to one phase (1|2|3)
#
# Prereqs (auto-detected, skipped if missing):
#   - psql for Phase 1 DB checks
#   - python3 with websockets, pyjwt, httpx (auto-installed in .smoke-venv)
#   - yarn for Phase 3 frontend build
#   - A live Supabase project with schema.sql applied
#   - backend/.env populated

set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

FULL=0
PHASE="all"
while (($#)); do
  case "$1" in
    --full)  FULL=1; shift ;;
    --phase) PHASE="$2"; shift 2 ;;
    -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
    *) echo "unknown flag: $1"; exit 2 ;;
  esac
done

RED=$'\e[31m'; GRN=$'\e[32m'; YEL=$'\e[33m'; DIM=$'\e[2m'; RST=$'\e[0m'
PASS=0; FAIL=0; SKIP=0; FAILED=()

ok()   { printf "  ${GRN}PASS${RST} %-10s %s\n" "$1" "$2"; PASS=$((PASS+1)); }
bad()  { printf "  ${RED}FAIL${RST} %-10s %s\n  ${DIM}  -> %s${RST}\n" "$1" "$2" "$3"; FAIL=$((FAIL+1)); FAILED+=("$1 $2"); }
skip() { printf "  ${YEL}SKIP${RST} %-10s %s ${DIM}(%s)${RST}\n" "$1" "$2" "$3"; SKIP=$((SKIP+1)); }
header(){ printf "\n${DIM}----------${RST} %s ${DIM}----------${RST}\n" "$1"; }

load_env() { local f="$1"; [[ -f "$f" ]] || return 1; set -a; . "$f"; set +a; }

VENV="$ROOT/.smoke-venv"
bootstrap_venv() {
  [[ -d "$VENV" ]] && return 0
  python3 -m venv "$VENV" >/dev/null 2>&1 || return 1
  "$VENV/bin/pip" install -q --disable-pip-version-check \
    'websockets>=12' 'pyjwt>=2.8' 'httpx>=0.27' >/dev/null 2>&1 || return 1
}
PY() { "$VENV/bin/python" "$@"; }

mint_jwt() {
  PY - "$1" "$2" "${3:-3600}" <<'PYEOF'
import sys, jwt, time
sub, secret, exp = sys.argv[1], sys.argv[2], int(sys.argv[3])
now = int(time.time())
print(jwt.encode({"sub": sub, "role": "authenticated", "aud": "authenticated",
                  "iat": now, "exp": now + exp}, secret, algorithm="HS256"))
PYEOF
}

# ---------- Phase 1: DB ----------
phase1() {
  header "Phase 1 - DB runtime"
  load_env backend/.env || { skip P1 "env" "backend/.env not found"; return; }
  : "${SUPABASE_DB_URL:=}"
  [[ -z "$SUPABASE_DB_URL" ]] && { skip P1 "url" "SUPABASE_DB_URL unset"; return; }
  command -v psql >/dev/null || { skip P1 "psql" "psql not installed"; return; }

  q() { psql "$SUPABASE_DB_URL" -At -c "$1" 2>/dev/null; }

  local v
  v=$(q "select count(*) from pg_extension where extname in ('pgcrypto','pgsodium');")
  [[ "$v" == "2" ]] && ok P1-ext "extensions present" || bad P1-ext "extensions missing" "got $v/2"

  v=$(q "select count(*) from pg_tables where schemaname='public' and tablename in ('users','projects','agent_logs');")
  [[ "$v" == "3" ]] && ok P1-tab "3 public tables" || bad P1-tab "tables missing" "got $v/3"

  v=$(q "select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='public' and relname in ('users','projects','agent_logs') and relrowsecurity='t';")
  [[ "$v" == "3" ]] && ok P1-rls "RLS on all 3" || bad P1-rls "RLS not enabled" "got $v/3"

  v=$(q "select count(*) from pg_policies where schemaname='public';")
  [[ -n "$v" && "$v" -ge 6 ]] && ok P1-pol "policies >= 6 ($v)" || bad P1-pol "too few policies" "$v"

  v=$(q "select count(*) from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='public' and proname in ('set_github_token','get_github_token') and prosecdef='t';")
  [[ "$v" == "2" ]] && ok P1-fn "token helpers SECURITY DEFINER" || bad P1-fn "helpers not definer" "$v/2"

  if q "set role anon; insert into public.agent_logs (project_id,session_id,agent,type,content) values (gen_random_uuid(),gen_random_uuid(),'system','log','{}'::jsonb); reset role;" 2>&1 | grep -q "permission denied\|violates"; then
    ok P1-iso "anon cannot insert agent_logs"
  else
    bad P1-iso "anon insert leaked" "policy too permissive"
  fi
}

# ---------- Phase 2: Backend ----------
BACKEND_PID=""
boot_backend() {
  [[ -d backend ]] || return 1
  load_env backend/.env || return 1
  (cd backend && python3 -m venv .venv >/dev/null 2>&1 || true)
  (cd backend && .venv/bin/pip install -q -r requirements.txt) >/dev/null 2>&1 || return 1
  (cd backend && .venv/bin/uvicorn main:app --host 127.0.0.1 --port 8765 --log-level warning) \
    >/tmp/aether-backend.log 2>&1 &
  BACKEND_PID=$!
  for i in {1..40}; do
    curl -sf http://127.0.0.1:8765/docs >/dev/null && return 0
    sleep 0.25
  done
  return 1
}
kill_backend() { [[ -n "$BACKEND_PID" ]] && kill "$BACKEND_PID" 2>/dev/null; wait "$BACKEND_PID" 2>/dev/null; }

phase2() {
  header "Phase 2 - Backend runtime"
  [[ -d backend ]] || { skip P2 "dir" "backend/ missing"; return; }
  load_env backend/.env || { skip P2 "env" "backend/.env missing"; return; }
  [[ -z "${SUPABASE_JWT_SECRET:-}" ]] && { skip P2 "env" "SUPABASE_JWT_SECRET unset"; return; }
  bootstrap_venv || { skip P2 "venv" "pip install failed"; return; }

  if boot_backend; then ok P2-boot "uvicorn on :8765"
  else bad P2-boot "uvicorn failed" "see /tmp/aether-backend.log"; kill_backend; return; fi
  trap kill_backend EXIT

  local BASE="http://127.0.0.1:8765"
  local code
  code=$(curl -s -o /dev/null -w "%{http_code}" "$BASE/api/projects")
  [[ "$code" == "401" ]] && ok P2-401 "missing auth -> 401" || bad P2-401 "missing auth not 401" "$code"

  code=$(curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer garbage" "$BASE/api/projects")
  [[ "$code" == "401" ]] && ok P2-jwt "bad JWT rejected" || bad P2-jwt "bad JWT accepted" "$code"

  local TOK_A TOK_B
  TOK_A=$(mint_jwt "00000000-0000-0000-0000-00000000000a" "$SUPABASE_JWT_SECRET")
  TOK_B=$(mint_jwt "00000000-0000-0000-0000-00000000000b" "$SUPABASE_JWT_SECRET")
  code=$(curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $TOK_A" "$BASE/api/projects")
  [[ "$code" == "200" ]] && ok P2-ok "valid JWT accepted" || bad P2-ok "valid JWT rejected" "$code"

  local PROJ_ID
  PROJ_ID=$(curl -s -X POST "$BASE/api/projects" \
    -H "Authorization: Bearer $TOK_A" -H "Content-Type: application/json" \
    -d '{"name":"smoke","description":"runtime test"}' \
    | PY -c 'import sys,json;print(json.load(sys.stdin).get("id",""))')

  if [[ -z "$PROJ_ID" ]]; then
    bad P2-mk "create failed" "POST /api/projects"
  else
    ok P2-mk "project created"
    code=$(curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $TOK_B" "$BASE/api/projects/$PROJ_ID")
    [[ "$code" == "404" ]] && ok P2-iso "cross-user -> 404" || bad P2-iso "isolation broken" "$code"
  fi

  # WS: silent client -> 4401
  local ws_code
  ws_code=$(PY - "$BASE" "${PROJ_ID:-00000000-0000-0000-0000-000000000000}" <<'PYEOF'
import asyncio, sys, websockets
base, pid = sys.argv[1].replace("http","ws"), sys.argv[2]
async def main():
    try:
        async with websockets.connect(f"{base}/ws/build/{pid}") as ws:
            try: await asyncio.wait_for(ws.recv(), timeout=8)
            except asyncio.TimeoutError: pass
            print(ws.close_code or "open")
    except websockets.exceptions.ConnectionClosedError as e: print(e.code)
    except Exception: print("err")
asyncio.run(main())
PYEOF
)
  [[ "$ws_code" == "4401" ]] && ok P2-ws1 "silent -> 4401" || bad P2-ws1 "5s auth timeout not enforced" "$ws_code"

  # WS: bad auth -> 4401
  ws_code=$(PY - "$BASE" "${PROJ_ID:-00000000-0000-0000-0000-000000000000}" <<'PYEOF'
import asyncio, json, sys, websockets
base, pid = sys.argv[1].replace("http","ws"), sys.argv[2]
async def main():
    async with websockets.connect(f"{base}/ws/build/{pid}") as ws:
        await ws.send(json.dumps({"type":"auth","token":"garbage"}))
        try: await asyncio.wait_for(ws.recv(), timeout=3)
        except Exception: pass
        print(ws.close_code or "open")
asyncio.run(main())
PYEOF
)
  [[ "$ws_code" == "4401" ]] && ok P2-ws2 "bad auth -> 4401" || bad P2-ws2 "bad auth not rejected" "$ws_code"

  # WS: good auth -> auth_ok
  if [[ -n "$PROJ_ID" ]]; then
    ws_code=$(PY - "$BASE" "$PROJ_ID" "$TOK_A" <<'PYEOF'
import asyncio, json, sys, websockets
base, pid, tok = sys.argv[1].replace("http","ws"), sys.argv[2], sys.argv[3]
async def main():
    async with websockets.connect(f"{base}/ws/build/{pid}") as ws:
        await ws.send(json.dumps({"type":"auth","token":tok}))
        msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=5))
        print(msg.get("type","?"))
        await ws.close()
asyncio.run(main())
PYEOF
)
    [[ "$ws_code" == "auth_ok" ]] && ok P2-ws3 "valid auth -> auth_ok" || bad P2-ws3 "no auth_ok" "$ws_code"
  else
    skip P2-ws3 "WS ok" "no project id"
  fi

  # Full build
  if (( FULL == 1 )) && [[ -n "$PROJ_ID" ]]; then
    header "Phase 2 - End-to-end build (--full)"
    local preview
    preview=$(PY - "$BASE" "$PROJ_ID" "$TOK_A" <<'PYEOF'
import asyncio, json, sys, uuid, websockets
base, pid, tok = sys.argv[1].replace("http","ws"), sys.argv[2], sys.argv[3]
async def main():
    async with websockets.connect(f"{base}/ws/build/{pid}", max_size=2**24) as ws:
        await ws.send(json.dumps({"type":"auth","token":tok}))
        ack = json.loads(await ws.recv())
        assert ack.get("type") == "auth_ok", f"no auth_ok: {ack}"
        await ws.send(json.dumps({"type":"build","prompt":"a minimal hello world page with a button showing current time","session_id":str(uuid.uuid4())}))
        preview = None
        async for raw in ws:
            m = json.loads(raw)
            t, c = m.get("type"), m.get("content", {})
            if t == "status" and isinstance(c, dict) and c.get("phase") == "ready":
                preview = c.get("preview_url"); break
            if t == "error":
                print(f"BUILD_ERROR: {c}"); break
        print(preview or "NO_PREVIEW")
asyncio.run(main())
PYEOF
)
    if [[ "$preview" == https://* ]]; then
      ok P2-e2e "build completed"
      code=$(curl -s -o /dev/null -w "%{http_code}" -L --max-time 10 "$preview")
      [[ "$code" =~ ^(200|301|302)$ ]] && ok P2-prv "preview reachable ($code)" || bad P2-prv "unreachable" "$code"
    else
      bad P2-e2e "build failed" "$preview"
    fi
  else
    skip P2-e2e "end-to-end" "pass --full to run"
  fi

  [[ -n "$PROJ_ID" ]] && curl -s -X DELETE -H "Authorization: Bearer $TOK_A" "$BASE/api/projects/$PROJ_ID" >/dev/null
  kill_backend; trap - EXIT
}

# ---------- Phase 3: Frontend build ----------
phase3() {
  header "Phase 3 - Frontend build"
  [[ -d frontend ]] || { skip P3 "dir" "frontend/ missing"; return; }
  command -v yarn >/dev/null || { skip P3 "yarn" "yarn not installed"; return; }

  (cd frontend && yarn install --frozen-lockfile) >/tmp/aether-yarn-install.log 2>&1 \
    && ok P3-inst "yarn install" || { bad P3-inst "yarn install failed" "see /tmp/aether-yarn-install.log"; return; }

  (cd frontend && yarn tsc --noEmit) >/tmp/aether-tsc.log 2>&1 \
    && ok P3-tsc "tsc --noEmit clean" || bad P3-tsc "TypeScript errors" "see /tmp/aether-tsc.log"

  (cd frontend && yarn build) >/tmp/aether-build.log 2>&1 \
    && ok P3-build "yarn build" || bad P3-build "build failed" "see /tmp/aether-build.log"
}

printf "${DIM}Aether runtime smoke tests${RST}\n"
case "$PHASE" in
  1)   phase1 ;;
  2)   phase2 ;;
  3)   phase3 ;;
  all) phase1; phase2; phase3 ;;
  *)   echo "unknown phase: $PHASE"; exit 2 ;;
esac

printf "\n${DIM}----------${RST} Summary ${DIM}----------${RST}\n"
printf "  %spassed:  %d%s\n"  "$GRN" "$PASS" "$RST"
printf "  %sfailed:  %d%s\n"  "$RED" "$FAIL" "$RST"
printf "  %sskipped: %d%s\n" "$YEL" "$SKIP" "$RST"

if (( FAIL > 0 )); then
  printf "\n${RED}Failed:${RST}\n"
  for c in "${FAILED[@]}"; do printf "  - %s\n" "$c"; done
  exit 1
fi
exit 0
