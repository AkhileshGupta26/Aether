import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from agents.llm import openai_send

MODEL = "gpt-5.2"

SYSTEM = (
    "You are the Debugger agent for Aether. Inputs: (1) the spec, (2) current "
    "files, (3) build logs. Identify all errors (TypeScript, missing imports, "
    "broken routes, ESLint). Return only the files you changed, using the "
    "format:\n"
    "===FILE: relative/path.tsx===\n"
    "<complete file contents>\n"
    "===END===\n"
    "If no fixes are needed, return the single token LGTM on its own line. "
    "Do not explain."
)

_PATCH_RE = re.compile(r"===FILE:\s*(.+?)\s*===\n(.*?)\n===END===", re.DOTALL)


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()


async def run_debugger(
    spec: dict[str, Any],
    files: dict[str, str],
    build_logs: str,
    stream: Callable[[dict], Awaitable[None]],
) -> dict[str, str] | None:
    """Returns a dict of patched files, or None when the debugger returns LGTM."""
    session_id = f"debugger-{uuid.uuid4()}"
    file_blob = "\n\n".join(
        f"===FILE: {p}===\n{c}\n===END===" for p, c in files.items()
    )
    user = (
        f"Spec:\n{json.dumps(spec, indent=2)}\n\n"
        f"Current files:\n{file_blob}\n\n"
        f"Build logs (tail):\n{build_logs[-8000:]}"
    )

    raw = (await openai_send(session_id, MODEL, SYSTEM, user)).strip()

    if raw == "LGTM":
        await stream(
            {
                "agent": "debugger",
                "type": "log",
                "content": "LGTM",
                "timestamp": _ts(),
            }
        )
        return None

    patches: dict[str, str] = {}
    for m in _PATCH_RE.finditer(raw):
        path = m.group(1).strip()
        body = m.group(2)
        patches[path] = body
        await stream(
            {
                "agent": "debugger",
                "type": "code",
                "content": {"path": path, "code": body, "language": "typescript"},
                "timestamp": _ts(),
            }
        )

    return patches or None
