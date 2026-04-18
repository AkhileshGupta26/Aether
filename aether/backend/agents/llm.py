"""Thin wrapper over the Emergent Universal Key LLM bridge.

One auth path (EMERGENT_LLM_KEY) routes to Anthropic / OpenAI / Gemini under
the hood via the `emergentintegrations` library. The library's public
interface is single-completion (`await chat.send_message(UserMessage(text))`);
token-level streaming is not exposed, so agents that want to surface progress
emit coarser-grained WebSocket messages (per file for Developer, one block
for Architect thinking).
"""

from __future__ import annotations

from emergentintegrations.llm.chat import LlmChat, UserMessage

from config import get_settings


def _chat(provider: str, model: str, session_id: str, system: str) -> LlmChat:
    key = get_settings().emergent_llm_key
    if not key:
        raise RuntimeError(
            "EMERGENT_LLM_KEY is not set. Add it to backend/.env."
        )
    return LlmChat(
        api_key=key,
        session_id=session_id,
        system_message=system,
    ).with_model(provider, model)


async def claude_send(session_id: str, model: str, system: str, user: str) -> str:
    chat = _chat("anthropic", model, session_id, system)
    return await chat.send_message(UserMessage(text=user))


async def openai_send(session_id: str, model: str, system: str, user: str) -> str:
    chat = _chat("openai", model, session_id, system)
    return await chat.send_message(UserMessage(text=user))
