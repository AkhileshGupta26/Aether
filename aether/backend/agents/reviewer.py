"""Senior Code Reviewer agent.

Reviews ONLY the most important generated files to avoid context-window
overflow and unnecessary rate-limit consumption on free-tier keys.
"""

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from agents.schemas import ReviewOutput
from agents.llm import smart_send

MODEL = "llama-3.3-70b-versatile"

SYSTEM = (
    "You are the Senior Code Reviewer for Aether. Analyze the provided source files "
    "and apply production-level improvements. Focus on correctness, accessibility, "
    "and TypeScript safety. Return ONLY the JSON object populated with data. "
    "DO NOT return the JSON Schema or class definitions."
)

def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()

def _clean_json(raw: str) -> str:
    raw = raw.strip()
    if "```json" in raw:
        raw = raw.split("```json")[1].split("```")[0]
    elif "```" in raw:
        raw = raw.split("```")[1].split("```")[0]
    return raw.strip()

async def run_reviewer(
    spec: dict[str, Any],
    files: dict[str, str],
    stream: Callable[[dict], Awaitable[None]],
) -> dict[str, str] | None:
    session_id = f"reviewer-{uuid.uuid4()}"
    
    # Simple selection for now (top 5 files)
    review_files = {p: c for p, c in list(files.items())[:5] if p.endswith((".ts", ".tsx"))}
    if not review_files:
        return None

    file_blob = json.dumps(review_files, indent=2)
    user_prompt = f"Spec: {spec.get('description')}\nFiles: {file_blob}"

    try:
        raw = await smart_send(session_id, SYSTEM, user_prompt, MODEL)
        res = ReviewOutput.model_validate_json(_clean_json(raw))
        
        if res.lgtm or not res.patches:
            await stream({"agent": "reviewer", "type": "log", "content": "Code review passed: LGTM ✓", "timestamp": _ts()})
            return None

        patches = {p.file_path: p.updated_content for p in res.patches}
        await stream({"agent": "reviewer", "type": "log", "content": f"Review improvements: {res.summary}", "timestamp": _ts()})
        return patches
    except Exception as e:
        await stream({"agent": "reviewer", "type": "log", "content": f"Review skipped: {e}", "timestamp": _ts()})
        return None
