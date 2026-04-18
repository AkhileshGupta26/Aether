from typing import AsyncIterator

from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from config import get_settings


def _anthropic() -> AsyncAnthropic:
    return AsyncAnthropic(api_key=get_settings().anthropic_api_key)


def _openai() -> AsyncOpenAI:
    return AsyncOpenAI(api_key=get_settings().openai_api_key)


async def stream_claude(
    model: str,
    system: str,
    messages: list[dict],
    max_tokens: int = 4096,
) -> AsyncIterator[str]:
    client = _anthropic()
    async with client.messages.stream(
        model=model,
        system=system,
        messages=messages,
        max_tokens=max_tokens,
    ) as s:
        async for text in s.text_stream:
            yield text


async def complete_openai(
    model: str,
    system: str,
    user: str,
    max_tokens: int = 4096,
) -> str:
    client = _openai()
    resp = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        max_tokens=max_tokens,
    )
    return resp.choices[0].message.content or ""
