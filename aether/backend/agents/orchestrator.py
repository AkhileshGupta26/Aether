"""Build pipeline orchestrator.

Coordinates: Architect → Planner → Developer → Reviewer → Sandbox
Supports iterative refinement of existing projects.
"""

import asyncio
from datetime import datetime, timezone
from typing import Awaitable, Callable

from agents.architect import run_architect, run_iterative_architect
from agents.debugger import run_debugger
from agents.developer import run_developer
from agents.planner import run_planner
from agents.refiner import run_refiner
from agents.reviewer import run_reviewer
from config import get_settings
from sandbox.e2b_manager import AetherSandbox


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()


async def run_pipeline(
    project_id: str,
    prompt: str,
    stream: Callable[[dict], Awaitable[None]],
) -> str:
    """Run the full build pipeline with a hard timeout."""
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
    s = get_settings()
    max_debug_iterations = s.max_debug_iterations

    mgr = AetherSandbox()
    sb = None
    keep_alive = False

    try:
        from db import db_manager
        db = db_manager.get_database()
        project = await db.projects.find_one({"id": project_id})

        # ----------------------------------------------------------------
        # Phase 1: Architecture & Planning
        # ----------------------------------------------------------------
        is_refinement = bool(project and project.get("source_files"))

        if is_refinement:
            await stream({
                "agent": "system",
                "type": "status",
                "content": {"phase": "architect", "progress": 0.05},
                "timestamp": _ts(),
            })
            existing_spec = project.get("spec", {})
            spec = await run_iterative_architect(existing_spec, prompt, stream)
        else:
            await stream({
                "agent": "system",
                "type": "status",
                "content": {"phase": "architect", "progress": 0.05},
                "timestamp": _ts(),
            })
            spec = await run_architect(prompt, stream)

        # ----------------------------------------------------------------
        # Phase 2: Implementation Planning
        # ----------------------------------------------------------------
        await stream({
            "agent": "system",
            "type": "status",
            "content": {"phase": "planning", "progress": 0.12},
            "timestamp": _ts(),
        })
        plan = await run_planner(spec, stream)

        # ----------------------------------------------------------------
        # Phase 3: Code Generation / Refinement
        # ----------------------------------------------------------------
        await stream({
            "agent": "system",
            "type": "status",
            "content": {"phase": "developer", "progress": 0.18},
            "timestamp": _ts(),
        })

        if is_refinement:
            files = await run_refiner(spec, project["source_files"], prompt, stream, plan=plan)
        else:
            files = await run_developer(spec, stream, plan=plan)

        if not files:
            raise RuntimeError(
                "Code generation agent produced no files. "
                "The AI may have returned an empty or unparseable response."
            )

        # ----------------------------------------------------------------
        # Phase 4: Code Review (lightweight — review only key files)
        # ----------------------------------------------------------------
        await stream({
            "agent": "system",
            "type": "status",
            "content": {"phase": "reviewing", "progress": 0.45},
            "timestamp": _ts(),
        })
        review_patches = await run_reviewer(spec, files, stream)
        if review_patches:
            files.update(review_patches)

        # ----------------------------------------------------------------
        # Phase 5: Sandbox creation
        # ----------------------------------------------------------------
        await stream({
            "agent": "system",
            "type": "status",
            "content": {"phase": "sandbox_create", "progress": 0.55},
            "timestamp": _ts(),
        })

        # Inject Supabase env vars if present
        env_lines: list[str] = []
        if s.supabase_url:
            env_lines.append(f"NEXT_PUBLIC_SUPABASE_URL={s.supabase_url}")
        if s.supabase_anon_key:
            env_lines.append(f"NEXT_PUBLIC_SUPABASE_ANON_KEY={s.supabase_anon_key}")
        if env_lines:
            files[".env.local"] = "\n".join(env_lines) + "\n"

        sb = await mgr.create()
        await mgr.write_files(sb, files)

        # ----------------------------------------------------------------
        # Phase 6: npm install
        # ----------------------------------------------------------------
        await stream({
            "agent": "system",
            "type": "status",
            "content": {"phase": "install", "progress": 0.65},
            "timestamp": _ts(),
        })
        install_success = False
        async for line, exit_code in mgr.npm_install(sb):
            if exit_code is not None:
                install_success = (exit_code == 0)
            await stream({
                "agent": "system",
                "type": "log",
                "content": line,
                "timestamp": _ts(),
            })

        if not install_success:
            raise RuntimeError(
                "npm install failed. Check the logs above for missing packages "
                "or version conflicts."
            )

        # ----------------------------------------------------------------
        # Phase 7: Build (with debug loop)
        # ----------------------------------------------------------------
        success = False
        build_logs = ""
        last_patch_hash: int | None = None

        for i in range(max_debug_iterations + 1):
            build_progress = 0.75 + i * 0.04
            await stream({
                "agent": "system",
                "type": "status",
                "content": {"phase": "build", "progress": min(build_progress, 0.90)},
                "timestamp": _ts(),
            })
            success, build_logs = await mgr.run_build(sb)
            if success:
                break

            if i >= max_debug_iterations:
                break

            await stream({
                "agent": "system",
                "type": "status",
                "content": {"phase": "debugger", "progress": min(0.80 + i * 0.04, 0.93)},
                "timestamp": _ts(),
            })
            await stream({
                "agent": "debugger",
                "type": "log",
                "content": f"Build failed (iteration {i + 1}/{max_debug_iterations}). Analysing errors...",
                "timestamp": _ts(),
            })

            patches = await run_debugger(spec, files, build_logs, stream)
            if patches is None:
                # Debugger says LGTM but build still failed — stop
                raise RuntimeError(
                    "Debugger returned LGTM but the build still fails. "
                    f"Build errors:\n{build_logs[-3000:]}"
                )

            patch_hash = hash(tuple(sorted(patches.items())))
            if patch_hash == last_patch_hash:
                raise RuntimeError(
                    "Debugger produced the same patch twice in a row — "
                    "stuck in a loop. Build errors:\n{build_logs[-2000:]}"
                )
            last_patch_hash = patch_hash
            files.update(patches)
            await mgr.write_files(sb, patches)

        if not success:
            raise RuntimeError(
                f"Build failed after {max_debug_iterations} debug iteration(s).\n"
                f"Last build output:\n{build_logs[-3000:]}"
            )

        # ----------------------------------------------------------------
        # Phase 8: Persist files and start dev server
        # ----------------------------------------------------------------
        db = db_manager.get_database()
        await db.projects.find_one_and_update(
            {"id": project_id},
            {
                "$set": {
                    "source_files": files,
                    "spec": spec,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )

        # Kick off the dev server (we only need the first line to confirm it started)
        async for _line in mgr.run_dev(sb):
            break

        keep_alive = True
        return await mgr.preview_url(sb)

    except asyncio.TimeoutError:
        friendly = (
            f"Build timed out after {s.build_timeout_seconds // 60} minutes. "
            "The application may be too complex. Try a simpler description or "
            "break it into smaller pieces."
        )
        await stream({
            "agent": "system",
            "type": "error",
            "content": {"message": friendly},
            "timestamp": _ts(),
        })
        keep_alive = False
        raise RuntimeError(friendly)

    except Exception as e:  # noqa: BLE001
        error_msg = str(e)
        # Friendly messages for common API errors
        if "RateLimitError" in error_msg or "429" in error_msg:
            error_msg = (
                "API rate limit reached. The system will automatically retry "
                "on your next build attempt. Consider waiting 30 seconds."
            )
        elif "EMERGENT_LLM_KEY" in error_msg:
            error_msg = (
                "LLM API key is not configured. "
                "Add EMERGENT_LLM_KEY to backend/.env and restart the server."
            )

        await stream({
            "agent": "system",
            "type": "error",
            "content": {"message": error_msg},
            "timestamp": _ts(),
        })
        keep_alive = False
        raise RuntimeError(error_msg) from e

    finally:
        if sb is not None and not keep_alive:
            try:
                await mgr.close(sb)
            except Exception:  # noqa: BLE001
                pass
