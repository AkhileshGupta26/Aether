import asyncio
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from agents.llm import smart_send

# llama-3.1-8b-instant: 14,400 RPM on Groq free tier — fastest available
from agents.schemas import BatchFiles
from agents.llm import smart_send

MODEL = "llama-3.3-70b-versatile"

SYSTEM = (
    "You are the Lead Developer for Aether. Output "
    "source files for a Next.js 15 app. Use TypeScript and Tailwind. "
    "For package.json, ensure it is VALID JSON and contains: "
    "next, react, react-dom, tailwindcss, lucide-react, framer-motion. "
    "NEVER include @types/next. Return ONLY the JSON object populated with data."
)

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

def _clean_json(raw: str) -> str:
    raw = raw.strip()
    # Remove markdown code blocks if present
    if "```" in raw:
        # Extract content between the first and last triple backticks
        parts = raw.split("```")
        if len(parts) >= 3:
            content = parts[1]
            if "\n" in content:
                # Handle cases like ```json\n{...}
                content = content.split("\n", 1)[1]
            raw = content.strip()
    
    # Sometimes LLMs wrap the JSON in another object or add text before/after
    # Find the first { and last }
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1:
        raw = raw[start : end + 1]
    
    return raw.strip()


async def run_developer(
    spec: dict[str, Any],
    stream: Callable[[dict], Awaitable[None]],
    plan: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Modular Developer: Plans then generates files individually."""
    
    file_list = spec.get("file_structure", [])
    if not file_list:
        file_list = ["package.json", "tsconfig.json", "next.config.ts", "app/layout.tsx", "app/page.tsx", "app/globals.css"]
    
    # Force essential configs if missing
    for essential in ["package.json", "tsconfig.json", "next.config.ts"]:
        if essential not in file_list:
            file_list.append(essential)

    files: dict[str, str] = {}
    plan_steps = {step["file_path"]: step for step in (plan or {}).get("plan", [])}
    sem = asyncio.Semaphore(1)

    async def generate_batch(batch_paths: list[str], attempt: int = 1):
        async with sem:
            await stream({
                "agent": "developer",
                "type": "log",
                "content": f"Synthesizing: {', '.join(batch_paths)} (attempt {attempt})...",
                "timestamp": _ts(),
            })
            
            batch_prompts = []
            for path in batch_paths:
                step_info = plan_steps.get(path, {})
                batch_prompts.append(
                    f"File: `{path}`\n"
                    f"- Purpose: {step_info.get('purpose', 'Source file')}\n"
                    f"- Logic: {step_info.get('logic_summary', '')}\n"
                )

            session_id = f"developer-{uuid.uuid4()}"
            prompt = (
                f"Technical Spec:\n{json.dumps(spec, indent=2)}\n\n"
                f"Task: Generate complete source code for:\n"
                + "\n".join(batch_prompts) + "\n"
                "CRITICAL: Return ONLY a JSON object with a 'files' key. Each item in 'files' MUST have 'path' and 'content' keys.\n"
                "Example: {\"files\": [{\"path\": \"app/page.tsx\", \"content\": \"...\"}]}"
            )
            
            raw = await smart_send(session_id, SYSTEM, prompt, MODEL)
        
        try:
            cleaned = _clean_json(raw)
            res = BatchFiles.model_validate_json(cleaned)
            
            # Verify all requested files were generated
            generated_paths = {f.path for f in res.files}
            missing = [p for p in batch_paths if p not in generated_paths]
            
            if missing and attempt < 3:
                await stream({
                    "agent": "developer",
                    "type": "log",
                    "content": f"LLM missed files: {', '.join(missing)}. Retrying batch (attempt {attempt + 1})...",
                    "timestamp": _ts()
                })
                await generate_batch(batch_paths, attempt + 1)
                return

            for f in res.files:
                if f.path == "package.json":
                    try:
                        json.loads(f.content)
                    except json.JSONDecodeError:
                        await stream({
                            "agent": "developer",
                            "type": "log",
                            "content": "LLM generated invalid JSON for package.json. Retrying...",
                            "timestamp": _ts()
                        })
                        await generate_batch(batch_paths, attempt + 1)
                        return

                files[f.path] = f.content
                await stream({
                    "agent": "developer",
                    "type": "code",
                    "content": {"path": f.path, "code": f.content, "language": _lang(f.path)},
                    "timestamp": _ts(),
                })
        except Exception as e:
            if attempt < 3:
                await stream({"agent": "developer", "type": "log", "content": f"Retrying batch due to error: {e}", "timestamp": _ts()})
                await generate_batch(batch_paths, attempt + 1)
            else:
                await stream({"agent": "developer", "type": "log", "content": f"Batch failed permanently: {e}", "timestamp": _ts()})

    # Batch size 2 for even more stability on small models
    BATCH_SIZE = 2
    batches = [file_list[i : i + BATCH_SIZE] for i in range(0, len(file_list), BATCH_SIZE)]
    
    for batch in batches:
        await generate_batch(batch)
        await asyncio.sleep(0.1)
    
    # Final safety check for essentials
    essentials = ["package.json", "tsconfig.json", "next.config.ts"]
    for e in essentials:
        if e not in files:
            await stream({
                "agent": "developer",
                "type": "log",
                "content": f"CRITICAL: {e} is missing after generation. Synthesizing default...",
                "timestamp": _ts()
            })
            # If the LLM failed to generate it, we should provide a sane default
            # but for now let's just try to generate it one last time individually
            await generate_batch([e])
        
    return files
