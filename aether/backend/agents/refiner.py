import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from agents.llm import smart_send
MODEL = "llama-3.1-8b-instant"
SYSTEM = (
    "You are the Lead Refiner for Aether. You receive an existing technical spec, "
    "current file contents, and a new user request. Your goal is to apply the "
    "changes perfectly while maintaining production-ready standards.\n"
    "NEVER include `tailwindcss-loader`. For Tailwind CSS, ONLY use `tailwindcss`, `postcss`, and `autoprefixer`.\n"
    "NEVER include `@types/next` in package.json (Next.js provides its own types)."
)

_FILE_RE = re.compile(r"===FILE:\s*(.+?)\s*===\n(.*?)\n===END===", re.DOTALL)


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()

def _strip_fences(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw
        if raw.endswith("```"):
            raw = raw[: -3]
    return raw.strip()


async def run_refiner(
    spec: dict[str, Any],
    files: dict[str, str],
    prompt: str,
    stream: Callable[[dict], Awaitable[None]],
    plan: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Modular Refiner: Identifies changed files and updates them individually using the plan."""
    
    session_id = f"refiner-plan-{uuid.uuid4()}"
    plan_system = (
        "You are the Lead Refiner for Aether. Analyze the new request against the "
        "existing spec and files. Identify which files need to be created or "
        "modified. Return a JSON list of file paths. No prose."
    )
    plan_user = (
        f"Spec: {json.dumps(spec)}\n"
        f"Files: {list(files.keys())}\n"
        f"Request: {prompt}"
    )
    
    # If a detailed plan was passed from the orchestrator, use it to determine file list
    if plan and plan.get("plan"):
        to_update = [step["file_path"] for step in plan["plan"]]
    else:
        plan_raw = await smart_send(session_id, plan_system, plan_user, MODEL)
        try:
            to_update = json.loads(_strip_fences(plan_raw))
        except:
            to_update = list(files.keys())
    
    # Ensure essentials are present if this is an early-stage project
    if "package.json" not in files and "package.json" not in to_update:
        to_update.append("package.json")

    updated_files = files.copy()
    plan_steps = {step["file_path"]: step for step in (plan or {}).get("plan", [])}
    
    for path in to_update:
        await stream({
            "agent": "refiner",
            "type": "log",
            "content": f"Refining {path}...",
            "timestamp": _ts(),
        })
        
        step_info = plan_steps.get(path, {})
        purpose = step_info.get("purpose", "Update according to request.")
        logic = step_info.get("logic_summary", "")

        file_session = f"refiner-file-{uuid.uuid4()}"
        file_prompt = (
            f"Technical Spec: {json.dumps(spec)}\n"
            f"Current Code for {path}: {files.get(path, 'New File')}\n"
            f"Implementation Plan for this file: {purpose}. {logic}\n"
            f"New Request: {prompt}\n\n"
            f"Task: Generate the complete updated source code for `{path}`.\n"
            "Requirements: Output ONLY the source code. No markdown fences. No prose."
        )
        
        body = await smart_send(file_session, SYSTEM, file_prompt, MODEL)
        body = _strip_fences(body)
        
        updated_files[path] = body
        await stream({
            "agent": "refiner",
            "type": "code",
            "content": {"path": path, "code": body, "language": "typescript"},
            "timestamp": _ts(),
        })
        
    return updated_files
