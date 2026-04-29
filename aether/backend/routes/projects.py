import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List

from db import db_manager
from deps import current_user_id
from models.schemas import (
    AgentLog,
    CreateProjectBody,
    OkResponse,
    Project,
    ProjectWithLogs,
)

router = APIRouter()


@router.post(
    "",
    response_model=Project,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
    description="Create a new AI-powered project with the given name and description",
    responses={
        201: {"description": "Project created successfully"},
        500: {"description": "Internal server error"},
    },
)
async def create_project(body: CreateProjectBody, uid: str = Depends(current_user_id)) -> Project:
    """
    Create a new project for the authenticated user.

    - **name**: The name of the project
    - **description**: A detailed description of what the project should build
    """
    db = db_manager.get_database()
    pid = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    
    row = {
        "id": pid,
        "user_id": uid,
        "name": body.name,
        "description": body.description,
        "status": "idle",
        "created_at": now,
        "updated_at": now,
        "last_prompt": None,
        "preview_url": None,
        "git_repo_url": None,
        "source_files": {},
        "last_built_at": None,
    }
    
    await db.projects.insert_one(row)
    return Project.model_validate(row)


@router.get(
    "",
    response_model=List[Project],
    summary="List all projects",
    description="Get all projects belonging to the authenticated user, sorted by update time",
    responses={
        200: {"description": "List of projects"},
    },
)
async def list_projects(uid: str = Depends(current_user_id)) -> List[Project]:
    """
    Retrieve all projects for the authenticated user.

    Returns projects sorted by most recently updated.
    """
    db = db_manager.get_database()
    cursor = db.projects.find({"user_id": uid}).sort("updated_at", -1)
    projects = await cursor.to_list(length=100)
    return [Project.model_validate(p) for p in projects]


@router.get(
    "/{project_id}",
    response_model=ProjectWithLogs,
    summary="Get project details",
    description="Get detailed information about a specific project including recent agent logs",
    responses={
        200: {"description": "Project details with logs"},
        404: {"description": "Project not found"},
    },
)
async def get_project(project_id: str, uid: str = Depends(current_user_id)) -> ProjectWithLogs:
    """
    Get detailed information about a specific project.

    - **project_id**: The UUID of the project to retrieve

    Returns project details along with the 50 most recent agent logs.
    """
    db = db_manager.get_database()
    project = await db.projects.find_one({"id": project_id, "user_id": uid})
    
    if not project:
        raise HTTPException(status_code=404, detail="not found")
        
    logs_cursor = (
        db.agent_logs.find({"project_id": project_id})
        .sort("created_at", -1)
        .limit(50)
    )
    logs = await logs_cursor.to_list(length=50)
    
    return ProjectWithLogs(
        **Project.model_validate(project).model_dump(),
        logs=[AgentLog.model_validate(l) for l in logs],
    )


@router.delete(
    "/{project_id}",
    response_model=OkResponse,
    summary="Delete a project",
    description="Permanently delete a project and all associated data",
    responses={
        200: {"description": "Project deleted successfully"},
        404: {"description": "Project not found"},
    },
)
async def delete_project(project_id: str, uid: str = Depends(current_user_id)) -> OkResponse:
    """
    Delete a project permanently.

    - **project_id**: The UUID of the project to delete

    This action cannot be undone.
    """
    db = db_manager.get_database()
    res = await db.projects.delete_one({"id": project_id, "user_id": uid})
    
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="not found")
        
    # Also delete logs
    await db.agent_logs.delete_many({"project_id": project_id})
    
    return OkResponse()
