import json
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from agents.llm import stream_claude

MODEL = "claude-sonnet-4-5"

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


async def run_architect(
    prompt: str,
    stream: Callable[[dict], Awaitable[None]],
) -> dict[str, Any]:
    system = SYSTEM + "\n\n" + ONESHOT

    async def _collect(messages: list[dict]) -> str:
        buf = ""
        async for tok in stream_claude(MODEL, system, messages, max_tokens=4096):
            buf += tok
            await stream(
                {
                    "agent": "architect",
                    "type": "thinking",
                    "content": tok,
                    "timestamp": _ts(),
                }
            )
        return buf

    raw = await _collect([{"role": "user", "content": prompt}])
    try:
        return json.loads(raw.strip())
    except json.JSONDecodeError:
        raw2 = await _collect(
            [
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": raw},
                {
                    "role": "user",
                    "content": (
                        "Your previous output was not valid JSON. Return only "
                        "the JSON object, no prose, no code fences."
                    ),
                },
            ]
        )
        return json.loads(raw2.strip())
