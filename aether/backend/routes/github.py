from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse

from config import get_settings
from db.supabase_client import get_service_client
from deps import current_user_id, ws_authenticate
from github_service.github_client import GitHubClient
from models.schemas import GithubPushResponse

router = APIRouter()


@router.get("/oauth/callback")
async def github_oauth_callback(code: str, state: str) -> RedirectResponse:
    """Finishes a standalone GitHub OAuth flow (used for 'Connect GitHub'
    from an already-signed-in session; state carries the Supabase JWT).
    """
    s = get_settings()
    uid = await ws_authenticate(state)
    if not uid:
        raise HTTPException(status_code=400, detail="invalid state")

    async with httpx.AsyncClient() as http:
        r = await http.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": s.github_oauth_client_id,
                "client_secret": s.github_oauth_client_secret,
                "code": code,
            },
        )
        r.raise_for_status()
        token = r.json().get("access_token")

    if not token:
        raise HTTPException(status_code=400, detail="no access_token returned")

    db = get_service_client()
    db.rpc("set_github_token", {"p_user_id": uid, "p_plaintext": token}).execute()

    client = GitHubClient()
    gh_user = await client.get_user(token)
    db.table("users").update({"github_username": gh_user.get("login")}).eq("id", uid).execute()

    return RedirectResponse(url=f"{s.frontend_origin}/dashboard")


@router.post("/push/{project_id}", response_model=GithubPushResponse)
async def push_to_github(project_id: str, uid: str = Depends(current_user_id)) -> GithubPushResponse:
    db = get_service_client()
    pr = (
        db.table("projects")
        .select("*")
        .eq("id", project_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    if not pr.data:
        raise HTTPException(status_code=404, detail="not found")
    project = pr.data[0]
    files = project.get("source_files") or {}
    if not files:
        raise HTTPException(status_code=400, detail="project has no source files; build first")

    tok_res = db.rpc("get_github_token", {"p_user_id": uid}).execute()
    token = tok_res.data
    if not token:
        raise HTTPException(status_code=400, detail="GitHub not connected")

    client = GitHubClient()
    repo_url = project.get("git_repo_url")
    if not repo_url:
        safe_name = f"aether-{project['name'].lower().replace(' ', '-')[:40]}-{project_id[:8]}"
        repo_url = await client.get_or_create_repo(token, safe_name)
        db.table("projects").update({"git_repo_url": repo_url}).eq("id", project_id).execute()

    full_name = repo_url.replace("https://github.com/", "").strip("/")
    ts = datetime.now(timezone.utc).isoformat()
    sha = await client.push_files(token, full_name, files, f"feat: Aether build {ts}")
    return GithubPushResponse(repo_url=repo_url, commit_sha=sha)
