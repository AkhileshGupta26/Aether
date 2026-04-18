from fastapi import APIRouter, Depends, HTTPException, status

from db.supabase_client import get_service_client
from deps import current_user_id
from models.schemas import (
    AgentLog,
    CreateProjectBody,
    OkResponse,
    Project,
    ProjectWithLogs,
)

router = APIRouter()


@router.post("", response_model=Project, status_code=status.HTTP_201_CREATED)
async def create_project(body: CreateProjectBody, uid: str = Depends(current_user_id)) -> Project:
    db = get_service_client()
    row = {"user_id": uid, "name": body.name, "description": body.description}
    res = db.table("projects").insert(row).execute()
    if not res.data:
        raise HTTPException(status_code=500, detail="insert failed")
    return Project.model_validate(res.data[0])


@router.get("", response_model=list[Project])
async def list_projects(uid: str = Depends(current_user_id)) -> list[Project]:
    db = get_service_client()
    res = (
        db.table("projects")
        .select("*")
        .eq("user_id", uid)
        .order("updated_at", desc=True)
        .execute()
    )
    return [Project.model_validate(r) for r in (res.data or [])]


@router.get("/{project_id}", response_model=ProjectWithLogs)
async def get_project(project_id: str, uid: str = Depends(current_user_id)) -> ProjectWithLogs:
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
    logs = (
        db.table("agent_logs")
        .select("*")
        .eq("project_id", project_id)
        .order("created_at", desc=True)
        .limit(50)
        .execute()
    )
    return ProjectWithLogs(
        **pr.data[0],
        logs=[AgentLog.model_validate(r) for r in (logs.data or [])],
    )


@router.delete("/{project_id}", response_model=OkResponse)
async def delete_project(project_id: str, uid: str = Depends(current_user_id)) -> OkResponse:
    db = get_service_client()
    pr = (
        db.table("projects")
        .select("id")
        .eq("id", project_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    if not pr.data:
        raise HTTPException(status_code=404, detail="not found")
    db.table("projects").delete().eq("id", project_id).execute()
    return OkResponse()
