import json
import re
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from agents.llm import stream_claude

MODEL = "claude-sonnet-4-5"
MAX_TOKENS = 8000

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

_FILE_HEADER_RE = re.compile(r"===FILE:\s*(.+?)\s*===")
_END_MARKER = "===END==="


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
    files: dict[str, str] = {}
    buffer = ""
    current_path: str | None = None

    user = f"Technical spec:\n{json.dumps(spec, indent=2)}"

    async for tok in stream_claude(MODEL, SYSTEM, [{"role": "user", "content": user}], max_tokens=MAX_TOKENS):
        buffer += tok
        while True:
            if current_path is None:
                m = _FILE_HEADER_RE.search(buffer)
                if not m:
                    break
                current_path = m.group(1).strip()
                buffer = buffer[m.end():]
            else:
                idx = buffer.find(_END_MARKER)
                if idx < 0:
                    break
                body = buffer[:idx].strip("\n")
                files[current_path] = body
                await stream(
                    {
                        "agent": "developer",
                        "type": "code",
                        "content": {
                            "path": current_path,
                            "code": body,
                            "language": _lang(current_path),
                        },
                        "timestamp": _ts(),
                    }
                )
                buffer = buffer[idx + len(_END_MARKER):]
                current_path = None

    return files
