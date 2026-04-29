
import asyncio
import os
import litellm
from emergentintegrations.llm.chat import LlmChat, UserMessage

original_completion = litellm.completion

def mocked_completion(**kwargs):
    print(f"DEBUG: litellm.completion called with model={kwargs.get('model')}")
    # We don't actually need to call the real one for this test
    return None

litellm.completion = mocked_completion

async def test():
    key = "AIzaSyAnKT_CRcO3faCjMCRyOo-0xrsjCCf-EPU"
    
    print("Testing with provider='gemini', model='gemini-1.5-flash'")
    chat = LlmChat(
        api_key=key,
        session_id="test",
        system_message="sys",
    ).with_model("gemini", "gemini-1.5-flash")
    
    try:
        await chat.send_message(UserMessage(text="Hello"))
    except:
        pass

if __name__ == "__main__":
    asyncio.run(test())
