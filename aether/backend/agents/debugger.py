"""Debugger agent — fixes build errors by patching only failing files.

Key design decisions:
- NEVER sends the full codebase; context-window overflow is the #1 failure mode.
- Parses build logs to identify erroring file paths, sends only those.
- Caps total context to ~40KB to stay within free-tier limits.
- Returns None (LGTM) only if the LLM explicitly says LGTM.
"""

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from agents.llm import smart_send
MODEL = "llama-3.1-8b-instant"
SYSTEM = (
    "You are the Debugger agent for Aether. Inputs: (1) the spec summary, (2) the "
    "files that contain errors, (3) build logs showing the errors. "
    "Fix ONLY the errors shown in the logs (TypeScript, missing imports, broken routes, "
    "invalid JSX, ESLint). Return only the files you changed, using the format:\n"
    "===FILE: relative/path.tsx===\n"
    "<complete file contents>\n"
    "===END===\n"
    "If no fixes are needed, return the single token LGTM on its own line. "
    "Do not explain. Do not add new features."
)

_PATCH_RE = re.compile(r"===FILE:\s*(.+?)\s*===\n(.*?)\n===END===", re.DOTALL)

# Patterns to extract file paths from TypeScript/Next.js build logs
_ERROR_FILE_RE = re.compile(
    r"(?:error TS\d+|Type error|SyntaxError|Cannot find module|Module not found).*?['\"]?([./][^\s'\"]+\.[tj]sx?)['\"]?",
    re.IGNORECASE,
)
_NEXT_FILE_RE = re.compile(r"\./([^\s:]+\.[tj]sx?)", re.IGNORECASE)

# Max bytes to send to LLM per debug call
MAX_CONTEXT_BYTES = 40_000


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()


def _strip_fences(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw
        if raw.endswith("```"):
            raw = raw[:-3]
    return raw.strip()


def _extract_error_files(build_logs: str, files: dict[str, str]) -> dict[str, str]:
    """Parse build logs and return only the files that have errors."""
    error_paths: set[str] = set()

    for m in _ERROR_FILE_RE.finditer(build_logs):
        path = m.group(1).lstrip("./")
        error_paths.add(path)

    for m in _NEXT_FILE_RE.finditer(build_logs):
        path = m.group(1).lstrip("./")
        if path in files:
            error_paths.add(path)

    # Match against actual file keys
    matched: dict[str, str] = {}
    for ep in error_paths:
        for key in files:
            if key.endswith(ep) or ep.endswith(key.lstrip("./")):
                matched[key] = files[key]

    return matched


def _select_files_for_debug(
    build_logs: str,
    files: dict[str, str],
) -> dict[str, str]:
    """Return a context-limited subset of files relevant to the build errors."""
    # Try to identify exactly which files have errors
    erroring = _extract_error_files(build_logs, files)

    if erroring:
        # Use erroring files, but check total size
        total = sum(len(v) for v in erroring.values())
        if total <= MAX_CONTEXT_BYTES:
            return erroring

    # Fallback: pick the smallest files until we hit the cap
    selected: dict[str, str] = {}
    used = 0
    # Prioritise tsx/ts over config files
    priority_order = sorted(
        files.items(),
        key=lambda kv: (
            0 if kv[0].endswith((".tsx", ".ts")) else 1,
            len(kv[1]),
        ),
    )
    for path, content in priority_order:
        chunk = len(content.encode("utf-8"))
        if used + chunk > MAX_CONTEXT_BYTES:
            continue
        selected[path] = content
        used += chunk

    return selected


async def run_debugger(
    spec: dict[str, Any],
    files: dict[str, str],
    build_logs: str,
    stream: Callable[[dict], Awaitable[None]],
) -> dict[str, str] | None:
    """Returns a dict of patched files, or None when the debugger returns LGTM."""
    session_id = f"debugger-{uuid.uuid4()}"

    debug_files = _select_files_for_debug(build_logs, files)

    await stream({
        "agent": "debugger",
        "type": "log",
        "content": (
            f"Analysing {len(debug_files)} file(s) for errors "
            f"(context: {sum(len(v) for v in debug_files.values())//1024}KB)..."
        ),
        "timestamp": _ts(),
    })

    file_blob = "\n\n".join(
        f"===FILE: {p}===\n{c}\n===END===" for p, c in debug_files.items()
    )

    user = (
        f"Spec summary: {spec.get('description', 'N/A')}\n\n"
        f"Erroring files:\n{file_blob}\n\n"
        f"Build logs (last 4000 chars):\n{build_logs[-4000:]}"
    )

    raw = (await smart_send(session_id, SYSTEM, user, MODEL)).strip()

    if raw == "LGTM" or raw.startswith("LGTM"):
        await stream({
            "agent": "debugger",
            "type": "log",
            "content": "Debugger: LGTM — no fixes needed.",
            "timestamp": _ts(),
        })
        return None

    patches: dict[str, str] = {}
    for m in _PATCH_RE.finditer(raw):
        path = m.group(1).strip()
        body = _strip_fences(m.group(2))
        patches[path] = body
        await stream({
            "agent": "debugger",
            "type": "code",
            "content": {"path": path, "code": body, "language": "typescript"},
            "timestamp": _ts(),
        })

    if not patches:
        await stream({
            "agent": "debugger",
            "type": "log",
            "content": "Debugger returned no patches (no ===FILE=== blocks found).",
            "timestamp": _ts(),
        })

    return patches or None
