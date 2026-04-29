import json
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from agents.llm import smart_send
from agents.schemas import ImplementationPlan
from agents.llm import smart_send

MODEL = "llama-3.1-8b-instant"
SYSTEM = (
    "You are the Implementation Planner for Aether. Break down "
    "a technical specification into a detailed execution plan. "
    "For each file, describe purpose, logic, and dependencies. "
    "Return ONLY the JSON object. Example: {\"plan\": [{\"file_path\": \"app/page.tsx\", \"purpose\": \"entry point\", \"logic_summary\": \"render landing\", \"dependencies\": []}]}"
)

def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()

def _clean_json(raw: str) -> str:
    raw = raw.strip()
    if "```" in raw:
        parts = raw.split("```")
        if len(parts) >= 3:
            content = parts[1]
            if "\n" in content:
                content = content.split("\n", 1)[1]
            raw = content.strip()
    
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1:
        raw = raw[start : end + 1]
    return raw.strip()

async def run_planner(
    spec: dict[str, Any],
    stream: Callable[[dict], Awaitable[None]],
) -> dict[str, Any]:
    session_id = f"planner-{uuid.uuid4()}"
    user_prompt = f"Technical Spec:\n{json.dumps(spec, indent=2)}"
    
    raw = await smart_send(session_id, SYSTEM, user_prompt, MODEL)
    
    try:
        plan = ImplementationPlan.model_validate_json(_clean_json(raw))
        await stream({
            "agent": "planner",
            "type": "log",
            "content": f"Created implementation plan with {len(plan.plan)} steps.",
            "timestamp": _ts(),
        })
        return plan.model_dump()
    except Exception as e:
        # Fallback to simple file list if planning fails
        file_list = spec.get("file_structure", [])
        return {"plan": [{"file_path": f, "purpose": "Standard file generation", "logic_summary": "", "dependencies": []} for f in file_list]}
