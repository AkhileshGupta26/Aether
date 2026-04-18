from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


ProjectStatus = Literal["idle", "building", "success", "error"]
AgentName = Literal["architect", "developer", "debugger", "system"]
MsgType = Literal["thinking", "code", "log", "error", "status"]


class CreateProjectBody(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    description: str | None = Field(default=None, max_length=280)


class Project(BaseModel):
    id: str
    user_id: str
    name: str
    description: str | None = None
    status: ProjectStatus = "idle"
    last_prompt: str | None = None
    preview_url: str | None = None
    git_repo_url: str | None = None
    source_files: dict[str, str] | None = None
    created_at: datetime
    updated_at: datetime
    last_built_at: datetime | None = None


class AgentLog(BaseModel):
    id: int
    project_id: str
    session_id: str
    agent: AgentName
    type: MsgType
    content: Any
    created_at: datetime


class ProjectWithLogs(Project):
    logs: list[AgentLog] = []


class AgentMessage(BaseModel):
    agent: AgentName
    type: MsgType
    content: Any
    timestamp: str


class GithubPushResponse(BaseModel):
    repo_url: str
    commit_sha: str


class OkResponse(BaseModel):
    ok: bool = True
