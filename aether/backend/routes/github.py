from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse

from config import get_settings
from db import db_manager
from deps import current_user_id, ws_authenticate
from github_service.github_client import GitHubClient
from models.schemas import GithubPushResponse

router = APIRouter()


@router.get(
    "/oauth/callback",
    response_class=RedirectResponse,
    summary="GitHub OAuth callback",
    description="Handle GitHub OAuth callback and connect user's GitHub account",
    responses={
        302: {"description": "Redirect to dashboard"},
        400: {"description": "Invalid OAuth state or token"},
    },
)
async def github_oauth_callback(
    code: str = Query(..., description="OAuth authorization code"),
    state: str = Query(..., description="OAuth state parameter containing JWT")
) -> RedirectResponse:
    """
    Complete GitHub OAuth flow and connect user's GitHub account.

    - **code**: OAuth authorization code from GitHub
    - **state**: State parameter containing the user's JWT token

    Redirects to dashboard upon successful connection.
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

    db = db_manager.get_database()
    await db.users.update_one(
        {"id": uid},
        {"$set": {"github_token": token, "updated_at": datetime.now(timezone.utc)}},
        upsert=True
    )

    client = GitHubClient()
    gh_user = await client.get_user(token)
    await db.users.update_one(
        {"id": uid},
        {"$set": {"github_username": gh_user.get("login")}}
    )

    return RedirectResponse(url=f"{s.frontend_origin}/dashboard")


@router.post(
    "/push/{project_id}",
    response_model=GithubPushResponse,
    summary="Push project to GitHub",
    description="Push project source files to GitHub repository",
    responses={
        200: {"description": "Files pushed successfully"},
        400: {"description": "Project has no source files or GitHub not connected"},
        404: {"description": "Project not found"},
    },
)
async def push_to_github(
    project_id: str,
    uid: str = Depends(current_user_id)
) -> GithubPushResponse:
    """
    Push project source files to GitHub.

    - **project_id**: The UUID of the project to push

    Creates a new repository if one doesn't exist, then pushes all source files.
    Returns the repository URL and commit SHA.
    """
    db = db_manager.get_database()
    project = await db.projects.find_one({"id": project_id, "user_id": uid})
    
    if not project:
        raise HTTPException(status_code=404, detail="not found")
    
    files = project.get("source_files") or {}
    if not files:
        raise HTTPException(status_code=400, detail="project has no source files; build first")

    user = await db.users.find_one({"id": uid})
    token = user.get("github_token") if user else None
    
    if not token:
        raise HTTPException(status_code=400, detail="GitHub not connected")

    client = GitHubClient()
    repo_url = project.get("git_repo_url")
    if not repo_url:
        safe_name = f"aether-{project['name'].lower().replace(' ', '-')[:40]}-{project_id[:8]}"
        repo_url = await client.get_or_create_repo(token, safe_name)
        await db.projects.update_one(
            {"id": project_id},
            {"$set": {"git_repo_url": repo_url, "updated_at": datetime.now(timezone.utc)}}
        )

    full_name = repo_url.replace("https://github.com/", "").strip("/")
    ts = datetime.now(timezone.utc).isoformat()
    sha = await client.push_files(token, full_name, files, f"feat: Aether build {ts}")
    return GithubPushResponse(repo_url=repo_url, commit_sha=sha)
