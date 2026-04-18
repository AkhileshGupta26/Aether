import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from agents.llm import claude_send

MODEL = "claude-sonnet-4-5-20250929"

SYSTEM = (
    "You are the Developer agent for Aether. Given a technical spec, output "
    "every source file needed to build a working Next.js 15 app. Use "
    "TypeScript and Tailwind. Always include package.json, tsconfig.json, "
    "next.config.ts, tailwind.config.ts, postcss.config.mjs, app/layout.tsx, "
    "app/globals.css. No placeholders. No markdown.\n\n"
    "Format each file exactly:\n"
    "===FILE: relative/path.tsx===\n"
    "<complete file contents>\n"
    "===END===\n"
    "Nothing outside these blocks."
)

_FILE_RE = re.compile(r"===FILE:\s*(.+?)\s*===\n(.*?)\n===END===", re.DOTALL)


def _lang(path: str) -> str:
    ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
    return {
        "tsx": "typescriptreact",
        "ts": "typescript",
        "jsx": "javascriptreact",
        "js": "javascript",
        "mjs": "javascript",
        "json": "json",
        "css": "css",
        "md": "markdown",
        "html": "html",
    }.get(ext, "plaintext")


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()


async def run_developer(
    spec: dict[str, Any],
    stream: Callable[[dict], Awaitable[None]],
) -> dict[str, str]:
    """Returns files dict. Emits one type='code' message per parsed file.

    emergentintegrations' public API is single-response (no token streaming),
    so we stream at the file-granularity after parsing the full output.
    The ===END=== sentinel in the model output preserves the contract the
    static harness checks for.
    """
    session_id = f"developer-{uuid.uuid4()}"
    user = f"Technical spec:\n{json.dumps(spec, indent=2)}"

    raw = await claude_send(session_id, MODEL, SYSTEM, user)

    files: dict[str, str] = {}
    for m in _FILE_RE.finditer(raw):
        path = m.group(1).strip()
        body = m.group(2)
        files[path] = body
        await stream(
            {
                "agent": "developer",
                "type": "code",
                "content": {"path": path, "code": body, "language": _lang(path)},
                "timestamp": _ts(),
            }
        )
    return files
