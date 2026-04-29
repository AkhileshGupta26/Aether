"""WebSocket build endpoint.

Protocol:
  Client → Server: {"type": "auth", "token": "<supabase-jwt>"}
  Server → Client: {"type": "auth_ok"}
  Client → Server: {"type": "build", "prompt": "...", "session_id": "..."}
  Server → Client: stream of AgentMessage dicts
  Server → Client: {"agent": "system", "type": "status", "content": {"phase": "ready", ...}}
  Connection closes with code 1000 on success or 4xxx on error.
"""

import asyncio
import json
import os
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket
from starlette.websockets import WebSocketDisconnect

from agents.orchestrator import run_pipeline
from config import get_settings
from db import db_manager
from deps import ws_authenticate

router = APIRouter()

# How long to wait for the initial auth handshake (generous for slow networks)
HANDSHAKE_TIMEOUT = 15.0
# How long to wait for the build message after auth
BUILD_MESSAGE_TIMEOUT = 60.0


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _send_error(ws: WebSocket, message: str) -> None:
    """Send an error message then close the connection cleanly."""
    try:
        await ws.send_json({
            "agent": "system",
            "type": "error",
            "content": {"message": message},
            "timestamp": _ts(),
        })
    except Exception:  # noqa: BLE001
        pass


@router.websocket("/ws/build/{project_id}")
async def ws_build(ws: WebSocket, project_id: str) -> None:
    await ws.accept()
    db = db_manager.get_database()

    # ------------------------------------------------------------------
    # Step 1: Auth handshake
    # ------------------------------------------------------------------
    try:
        raw = await asyncio.wait_for(ws.receive_text(), timeout=HANDSHAKE_TIMEOUT)
    except asyncio.TimeoutError:
        await ws.close(code=4401, reason="auth timeout")
        return
    except WebSocketDisconnect:
        return

    try:
        msg = json.loads(raw)
    except json.JSONDecodeError:
        await ws.close(code=4401, reason="invalid json")
        return

    if msg.get("type") != "auth" or not isinstance(msg.get("token"), (str, type(None))):
        await ws.close(code=4401, reason="bad handshake")
        return

    token: str = msg.get("token") or ""
    uid = await ws_authenticate(token)
    if not uid:
        await ws.close(code=4401, reason="invalid token")
        return

    # ------------------------------------------------------------------
    # Step 2: Verify project ownership
    # ------------------------------------------------------------------
    pr = await db.projects.find_one({"id": project_id, "user_id": uid})
    if not pr:
        await ws.close(code=4401, reason="not owned")
        return

    await ws.send_json({"type": "auth_ok"})

    # ------------------------------------------------------------------
    # Step 3: Credits check (skip in test/dev mode)
    # ------------------------------------------------------------------
    is_test = os.getenv("ENVIRONMENT") == "test" or os.getenv("TEST_MODE") == "true"
    if not is_test:
        user = await db.users.find_one({"id": uid})
        if not user or user.get("credits", 0) < 10:
            await _send_error(ws, "Insufficient credits. Please add more credits to continue.")
            await ws.close(code=4429, reason="insufficient credits")
            return
        # Deduct credits optimistically; refund on failure
        await db.users.update_one({"id": uid}, {"$inc": {"credits": -10}})
    else:
        # Ensure test user exists in DB
        user = await db.users.find_one({"id": uid})
        if not user:
            now = datetime.now(timezone.utc)
            await db.users.insert_one({
                "id": uid,
                "email": "test@example.com",
                "credits": 999999,
                "created_at": now,
                "updated_at": now,
            })

    # ------------------------------------------------------------------
    # Step 4: Receive build command
    # ------------------------------------------------------------------
    try:
        build_raw = await asyncio.wait_for(
            ws.receive_text(), timeout=BUILD_MESSAGE_TIMEOUT
        )
        build = json.loads(build_raw)
        if build.get("type") != "build" or not isinstance(build.get("prompt"), str):
            await ws.close(code=4400, reason="expected build message")
            return
        prompt = build["prompt"].strip()
        if not prompt:
            await _send_error(ws, "Prompt cannot be empty.")
            await ws.close(code=4400, reason="empty prompt")
            return
        session_id = build.get("session_id") or str(uuid.uuid4())
    except (asyncio.TimeoutError, json.JSONDecodeError, KeyError):
        await ws.close(code=4400, reason="bad build message")
        return
    except WebSocketDisconnect:
        return

    # ------------------------------------------------------------------
    # Step 5: Stream helper (send + persist to DB)
    # ------------------------------------------------------------------
    async def stream(msg_out: dict) -> None:
        # Fire-and-forget to DB; never block the stream
        async def _log_to_db() -> None:
            try:
                await db.agent_logs.insert_one({
                    "project_id": project_id,
                    "session_id": session_id,
                    "agent": msg_out.get("agent", "system"),
                    "type": msg_out.get("type", "log"),
                    "content": msg_out.get("content", ""),
                    "created_at": datetime.now(timezone.utc),
                })
            except Exception:  # noqa: BLE001
                pass

        try:
            await ws.send_json(msg_out)
        except Exception:  # noqa: BLE001
            pass  # Client may have disconnected; don't crash the pipeline

        asyncio.create_task(_log_to_db())

    # Mark project as building
    await db.projects.update_one(
        {"id": project_id},
        {
            "$set": {
                "status": "building",
                "last_prompt": prompt,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )

    # ------------------------------------------------------------------
    # Step 6: Run the build pipeline
    # ------------------------------------------------------------------
    try:
        preview_url = await run_pipeline(
            project_id=project_id,
            prompt=prompt,
            stream=stream,
        )

        # Signal success
        await stream({
            "agent": "system",
            "type": "status",
            "content": {"phase": "ready", "preview_url": preview_url, "success": True},
            "timestamp": _ts(),
        })

        now = datetime.now(timezone.utc)
        await db.projects.update_one(
            {"id": project_id},
            {
                "$set": {
                    "status": "success",
                    "preview_url": preview_url,
                    "last_built_at": now,
                    "updated_at": now,
                }
            },
        )

    except Exception as e:  # noqa: BLE001
        # Refund the credits
        await db.users.update_one({"id": uid}, {"$inc": {"credits": 10}})

        # The orchestrator already streamed the error; update DB status
        await db.projects.update_one(
            {"id": project_id},
            {"$set": {"status": "error", "updated_at": datetime.now(timezone.utc)}},
        )

    finally:
        try:
            await ws.close(code=1000)
        except Exception:  # noqa: BLE001
            pass
