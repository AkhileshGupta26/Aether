import asyncio
import json
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, WebSocket

from agents.orchestrator import run_pipeline
from config import get_settings
from db.supabase_client import get_service_client
from deps import ws_authenticate

router = APIRouter()

HANDSHAKE_TIMEOUT = 5.0
BUILD_MESSAGE_TIMEOUT = 30.0


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()


@router.websocket("/ws/build/{project_id}")
async def ws_build(ws: WebSocket, project_id: str) -> None:
    await ws.accept()
    s = get_settings()
    db = get_service_client()

    try:
        raw = await asyncio.wait_for(ws.receive_text(), timeout=HANDSHAKE_TIMEOUT)
    except asyncio.TimeoutError:
        await ws.close(code=4401, reason="auth timeout")
        return

    try:
        msg = json.loads(raw)
    except json.JSONDecodeError:
        await ws.close(code=4401, reason="invalid json")
        return

    if msg.get("type") != "auth" or not isinstance(msg.get("token"), str):
        await ws.close(code=4401, reason="bad handshake")
        return

    uid = await ws_authenticate(msg["token"])
    if not uid:
        await ws.close(code=4401, reason="invalid token")
        return

    pr = (
        db.table("projects")
        .select("id")
        .eq("id", project_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    if not pr.data:
        await ws.close(code=4401, reason="not owned")
        return

    await ws.send_json({"type": "auth_ok"})

    day_ago = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    builds = (
        db.table("projects")
        .select("id", count="exact")
        .eq("user_id", uid)
        .gte("last_built_at", day_ago)
        .execute()
    )
    if (builds.count or 0) >= s.max_builds_per_user_per_day:
        await ws.send_json(
            {
                "agent": "system",
                "type": "error",
                "content": {"message": "daily build quota exceeded"},
                "timestamp": _ts(),
            }
        )
        await ws.close(code=4429, reason="rate limited")
        return

    try:
        build_raw = await asyncio.wait_for(ws.receive_text(), timeout=BUILD_MESSAGE_TIMEOUT)
        build = json.loads(build_raw)
        if build.get("type") != "build" or not isinstance(build.get("prompt"), str):
            await ws.close(code=4400, reason="expected build message")
            return
        prompt = build["prompt"]
        session_id = build.get("session_id") or str(uuid.uuid4())
    except (asyncio.TimeoutError, json.JSONDecodeError):
        await ws.close(code=4400, reason="bad build message")
        return

    async def stream(msg_out: dict) -> None:
        await ws.send_json(msg_out)
        db.table("agent_logs").insert(
            {
                "project_id": project_id,
                "session_id": session_id,
                "agent": msg_out["agent"],
                "type": msg_out["type"],
                "content": msg_out["content"],
            }
        ).execute()

    db.table("projects").update(
        {"status": "building", "last_prompt": prompt}
    ).eq("id", project_id).execute()

    try:
        preview_url = await run_pipeline(project_id=project_id, prompt=prompt, stream=stream)
        await stream(
            {
                "agent": "system",
                "type": "status",
                "content": {"phase": "ready", "preview_url": preview_url, "success": True},
                "timestamp": _ts(),
            }
        )
        db.table("projects").update(
            {
                "status": "success",
                "preview_url": preview_url,
                "last_built_at": _ts(),
            }
        ).eq("id", project_id).execute()
    except Exception as e:  # noqa: BLE001
        await stream(
            {
                "agent": "system",
                "type": "error",
                "content": {"message": str(e)},
                "timestamp": _ts(),
            }
        )
        db.table("projects").update({"status": "error"}).eq("id", project_id).execute()
    finally:
        try:
            await ws.close(code=1000)
        except Exception:  # noqa: BLE001
            return
