import json
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from agents.llm import claude_send

MODEL = "claude-sonnet-4-5-20250929"

SYSTEM = (
    "You are the Lead Architect for Aether. Given a user's intent, produce a "
    "technical specification as a single JSON object (no markdown, no prose, "
    "no code fences). Schema: { app_name, description, "
    "pages[{name,route,components,data_requirements}], "
    "api_routes[{method,path,description}], "
    "data_models[{name,fields[{name,type}]}], tech_decisions[string], "
    "file_structure[string] }. Be practical and exhaustive enough that a "
    "developer can implement without asking questions. Target Next.js 15 App "
    "Router, TypeScript, Tailwind. Do not invent external services."
)

ONESHOT = (
    'Example output for the intent "a simple todo app":\n'
    '{"app_name":"QuickTodo","description":"A minimal todo list with local storage.",'
    '"pages":[{"name":"Home","route":"/","components":["TodoInput","TodoList"],'
    '"data_requirements":["todos[]"]}],"api_routes":[],'
    '"data_models":[{"name":"Todo","fields":[{"name":"id","type":"string"},'
    '{"name":"text","type":"string"},{"name":"done","type":"boolean"}]}],'
    '"tech_decisions":["Client-only","localStorage persistence"],'
    '"file_structure":["app/page.tsx","app/layout.tsx","components/TodoInput.tsx",'
    '"components/TodoList.tsx","lib/storage.ts","package.json","tailwind.config.ts",'
    '"tsconfig.json"]}'
)


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()


def _strip_fences(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        # Drop optional language hint on the opening fence.
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw
        if raw.endswith("```"):
            raw = raw[: -3]
    return raw.strip()


async def run_architect(
    prompt: str,
    stream: Callable[[dict], Awaitable[None]],
) -> dict[str, Any]:
    session_id = f"architect-{uuid.uuid4()}"
    system = SYSTEM + "\n\n" + ONESHOT

    raw = await claude_send(session_id, MODEL, system, prompt)
    await stream(
        {
            "agent": "architect",
            "type": "thinking",
            "content": raw,
            "timestamp": _ts(),
        }
    )

    try:
        return json.loads(_strip_fences(raw))
    except json.JSONDecodeError:
        retry_prompt = (
            f"{prompt}\n\nPrevious output was not valid JSON:\n{raw}\n\n"
            "Return only the JSON object, no prose, no code fences."
        )
        retry = await claude_send(session_id, MODEL, system, retry_prompt)
        await stream(
            {
                "agent": "architect",
                "type": "thinking",
                "content": retry,
                "timestamp": _ts(),
            }
        )
        return json.loads(_strip_fences(retry))
