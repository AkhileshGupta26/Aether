import asyncio
from datetime import datetime, timezone
from typing import Awaitable, Callable

from agents.architect import run_architect
from agents.debugger import run_debugger
from agents.developer import run_developer
from config import get_settings
from db.supabase_client import get_service_client
from sandbox.e2b_manager import AetherSandbox

MAX_DEBUG_ITERATIONS = 0  # set from settings at call time


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()


async def run_pipeline(
    project_id: str,
    prompt: str,
    stream: Callable[[dict], Awaitable[None]],
) -> str:
    s = get_settings()
    return await asyncio.wait_for(
        _run_pipeline_inner(project_id, prompt, stream),
        timeout=s.build_timeout_seconds,
    )


async def _run_pipeline_inner(
    project_id: str,
    prompt: str,
    stream: Callable[[dict], Awaitable[None]],
) -> str:
    global MAX_DEBUG_ITERATIONS
    s = get_settings()
    MAX_DEBUG_ITERATIONS = s.max_debug_iterations

    mgr = AetherSandbox()
    sb = None

    try:
        await stream(
            {
                "agent": "system",
                "type": "status",
                "content": {"phase": "architect", "progress": 0.05},
                "timestamp": _ts(),
            }
        )
        spec = await run_architect(prompt, stream)

        await stream(
            {
                "agent": "system",
                "type": "status",
                "content": {"phase": "developer", "progress": 0.15},
                "timestamp": _ts(),
            }
        )
        files = await run_developer(spec, stream)
        if not files:
            raise RuntimeError("developer produced no files")

        await stream(
            {
                "agent": "system",
                "type": "status",
                "content": {"phase": "sandbox_create", "progress": 0.55},
                "timestamp": _ts(),
            }
        )
        sb = await mgr.create()
        await mgr.write_files(sb, files)

        await stream(
            {
                "agent": "system",
                "type": "status",
                "content": {"phase": "install", "progress": 0.65},
                "timestamp": _ts(),
            }
        )
        async for line in mgr.npm_install(sb):
            await stream(
                {
                    "agent": "system",
                    "type": "log",
                    "content": line,
                    "timestamp": _ts(),
                }
            )

        success = False
        build_logs = ""
        last_patch_hash: int | None = None
        for i in range(MAX_DEBUG_ITERATIONS + 1):
            await stream(
                {
                    "agent": "system",
                    "type": "status",
                    "content": {"phase": "build", "progress": 0.75 + i * 0.05},
                    "timestamp": _ts(),
                }
            )
            success, build_logs = await mgr.run_build(sb)
            if success:
                break
            if i >= MAX_DEBUG_ITERATIONS:
                break
            await stream(
                {
                    "agent": "system",
                    "type": "status",
                    "content": {"phase": "debug", "progress": 0.80 + i * 0.05},
                    "timestamp": _ts(),
                }
            )
            patches = await run_debugger(spec, files, build_logs, stream)
            if patches is None:
                raise RuntimeError("debugger returned LGTM but build still fails")
            patch_hash = hash(tuple(sorted(patches.items())))
            if patch_hash == last_patch_hash:
                raise RuntimeError("debugger produced identical patch twice in a row")
            last_patch_hash = patch_hash
            files.update(patches)
            await mgr.write_files(sb, patches)

        if not success:
            raise RuntimeError(
                f"build failed after {MAX_DEBUG_ITERATIONS} debug iterations: "
                f"{build_logs[-2000:]}"
            )

        db = get_service_client()
        db.table("projects").update({"source_files": files}).eq(
            "id", project_id
        ).execute()

        async for _line in mgr.run_dev(sb):
            break
        return await mgr.preview_url(sb)

    finally:
        if sb is not None:
            try:
                await mgr.close(sb)
            except Exception:  # noqa: BLE001
                return
