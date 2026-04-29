import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from agents.schemas import AppSpec
from agents.llm import smart_send

MODEL = "llama-3.1-8b-instant"
SYSTEM = (
    "You are the Lead Architect for Aether. Given a user's intent, produce a "
    "technical specification. Target Next.js 15 App Router, TypeScript, Tailwind, "
    "and Supabase. Include 'lucide-react' and 'framer-motion'.\n"
    "CRITICAL: Return ONLY the JSON object. Output MUST contain: "
    "name, description, pages, api_routes, data_models, tech_decisions, file_structure."
)

ONESHOT = (
    'Example output for the intent "a simple todo app":\n'
    '{"name":"QuickTodo","description":"A minimal todo list with local storage.",'
    '"pages":[{"name":"Home","route":"/","components":["TodoInput","TodoList"],"data_requirements":["todos"]}],'
    '"api_routes":[],"data_models":[{"name":"Todo","fields":[{"name":"id","type":"string"},{"name":"text","type":"string"},{"name":"done","type":"boolean"}]}],'
    '"tech_decisions":["Next.js 15","Tailwind","Supabase"],"file_structure":["app/page.tsx","app/layout.tsx","package.json"]}'
)

def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()

def _clean_json(raw: str) -> str:
    raw = raw.strip()
    # Remove markdown code blocks if present
    if "```" in raw:
        # Extract content between the first and last triple backticks
        parts = raw.split("```")
        if len(parts) >= 3:
            content = parts[1]
            if "\n" in content:
                content = content.split("\n", 1)[1]
            raw = content.strip()
    
    # Sometimes LLMs wrap the JSON in another object or add text before/after
    # Find the first { and last }
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1:
        raw = raw[start : end + 1]
    
    return raw.strip()

async def run_architect(
    prompt: str,
    stream: Callable[[dict], Awaitable[None]],
) -> dict[str, Any]:
    session_id = f"architect-{uuid.uuid4()}"
    
    system = SYSTEM + "\n\n" + ONESHOT
    raw = await smart_send(session_id, system, prompt, MODEL)
    await stream({
        "agent": "architect",
        "type": "thinking",
        "content": raw,
        "timestamp": _ts(),
    })

    try:
        spec = AppSpec.model_validate_json(_clean_json(raw))
        return spec.model_dump()
    except Exception as e:
        retry_prompt = (
            f"Fix the following JSON error: {e}\n\n"
            f"Previous output:\n{raw}\n\n"
            "Return ONLY the valid JSON object following the AppSpec schema."
        )
        retry = await smart_send(session_id, system, retry_prompt, MODEL)
        return AppSpec.model_validate_json(_clean_json(retry)).model_dump()

async def run_iterative_architect(
    old_spec: dict[str, Any],
    prompt: str,
    stream: Callable[[dict], Awaitable[None]],
) -> dict[str, Any]:
    session_id = f"architect-iter-{uuid.uuid4()}"
    system = SYSTEM + "\n\nUpdate the existing spec while maintaining consistency."

    user_prompt = (
        f"EXISTING SPEC:\n{json.dumps(old_spec, indent=2)}\n\n"
        f"NEW REQUEST:\n{prompt}\n\n"
        "Return the full UPDATED JSON spec."
    )

    raw = await smart_send(session_id, system, user_prompt, MODEL)
    await stream({
        "agent": "architect",
        "type": "thinking",
        "content": f"Updating architecture: {raw[:200]}...",
        "timestamp": _ts(),
    })

    try:
        spec = AppSpec.model_validate_json(_clean_json(raw))
        return spec.model_dump()
    except:
        return old_spec

