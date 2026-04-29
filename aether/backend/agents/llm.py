"""Thin wrapper over the Emergent Universal Key LLM bridge.

One auth path (EMERGENT_LLM_KEY) routes to Anthropic / OpenAI / Gemini under
the hood via the `emergentintegrations` library.
"""

from __future__ import annotations
import asyncio
import random

from emergentintegrations.llm.chat import LlmChat, UserMessage

from config import get_settings


# --- Provider detection ---------------------------------------------------

def _get_provider_for_key(key: str) -> tuple[str, str]:
    """Returns (provider, default_model) based on key prefix."""
    key = key.strip()
    if key.startswith("sk-ant-"):
        return "anthropic", "claude-3-5-sonnet-20241022"
    if key.startswith("sk-"):
        return "openai", "gpt-4o"
    if key.startswith("AIza"):
        # gemini-1.5-flash is stable and fast; gemini-2.0-flash is also valid
        return "gemini", "gemini-1.5-flash"
    if key.startswith("gsk_"):
        # Groq free tier: llama-3.1-8b-instant has 14,400 RPM
        return "groq", "llama-3.1-8b-instant"
    # Default fallback
    return "anthropic", "claude-3-5-sonnet-20241022"


# Model allow-lists per provider so we never send cross-provider model names
_GROQ_MODELS = {"llama-3.1-8b-instant", "llama-3.3-70b-versatile", "llama3-8b-8192"}
_GEMINI_MODELS = {"gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash", "gemini-2.0-flash-lite"}
_ANTHROPIC_MODELS = {"claude-3-5-sonnet-20241022", "claude-3-5-haiku-20241022", "claude-3-haiku-20240307"}
_OPENAI_MODELS = {"gpt-4o", "gpt-4o-mini", "gpt-4-turbo"}


def _resolve_model(provider: str, requested: str | None, default: str) -> str:
    """Return a model that is valid for this provider."""
    if not requested:
        return default

    allow = {
        "groq": _GROQ_MODELS,
        "gemini": _GEMINI_MODELS,
        "anthropic": _ANTHROPIC_MODELS,
        "openai": _OPENAI_MODELS,
    }.get(provider, set())

    if requested in allow:
        return requested
    # requested model belongs to a different provider — use the default
    return default


# --- Chat factory --------------------------------------------------------

def _chat(provider: str, model: str, session_id: str, system: str) -> LlmChat:
    key = get_settings().emergent_llm_key
    if not key:
        raise RuntimeError(
            "EMERGENT_LLM_KEY is not set. Add it to backend/.env."
        )
    return LlmChat(
        api_key=key.strip(),
        session_id=session_id,
        system_message=system,
    ).with_model(provider, model)


# --- Global lock for sequential execution on rate-limited providers ------
# Using a single lock prevents burst requests across all agents.
_PROVIDER_LOCK = asyncio.Lock()


async def smart_send(
    session_id: str,
    system: str,
    user: str,
    model: str | None = None,
) -> str:
    """Sends a message using the best available provider.
    
    - Auto-detects provider from EMERGENT_LLM_KEY prefix.
    - Resolves model to a valid one for that provider.
    - Enforces sequential execution via a global lock (free-tier safe).
    - Retries on rate limit with exponential backoff + jitter.
    """
    key = get_settings().emergent_llm_key

    if key == "mock":
        from agents.mock_responses import get_mock_response
        return await get_mock_response(system, user)

    provider, default_model = _get_provider_for_key(key)
    target_model = _resolve_model(provider, model, default_model)

    # Sequential lock prevents parallel burst regardless of provider
    async with _PROVIDER_LOCK:
        return await _send_with_retry(provider, target_model, session_id, system, user)


async def _send_with_retry(
    provider: str,
    target_model: str,
    session_id: str,
    system: str,
    user: str,
    max_retries: int = 8,
) -> str:
    """Send with exponential backoff + jitter on rate limit errors."""
    chat = _chat(provider, target_model, session_id, system)
    last_exc: Exception | None = None

    for attempt in range(max_retries):
        try:
            result = await chat.send_message(UserMessage(text=user))
            if isinstance(result, str):
                return result
            # Some providers return objects; try to extract text
            return str(result)
        except Exception as e:  # noqa: BLE001
            last_exc = e
            err_str = str(e).lower()
            is_rate_limit = (
                "429" in err_str
                or "rate limit" in err_str
                or "too many requests" in err_str
                or "quota" in err_str
            )
            is_server_error = "500" in err_str or "502" in err_str or "503" in err_str

            if (is_rate_limit or is_server_error) and attempt < max_retries - 1:
                # Exponential backoff: 5, 10, 20, 40 … capped at 120s + jitter
                base_wait = min(5 * (2 ** attempt), 120)
                jitter = random.uniform(0, base_wait * 0.2)
                wait_time = base_wait + jitter
                print(
                    f"[LLM] {'Rate limit' if is_rate_limit else 'Server error'} on "
                    f"{provider}/{target_model} — retrying in {wait_time:.1f}s "
                    f"(attempt {attempt + 1}/{max_retries})"
                )
                await asyncio.sleep(wait_time)
                continue
            raise

    # Should never reach here, but just in case
    raise last_exc or RuntimeError("LLM send failed after all retries")


# Backwards-compatible aliases
async def claude_send(session_id: str, model: str, system: str, user: str) -> str:
    return await smart_send(session_id, system, user, model)


async def openai_send(session_id: str, model: str, system: str, user: str) -> str:
    return await smart_send(session_id, system, user, model)
