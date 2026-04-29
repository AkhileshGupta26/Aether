
import asyncio
import os
from emergentintegrations.llm.chat import LlmChat, UserMessage

async def test():
    key = "AIzaSyAnKT_CRcO3faCjMCRyOo-0xrsjCCf-EPU" # The user's key
    chat = LlmChat(
        api_key=key,
        session_id="test",
        system_message="You are a helpful assistant",
    ).with_model(None, "gemini-1.5-flash")
    
    try:
        res = await chat.send_message(UserMessage(text="Hello"))
        print(f"Response: {res}")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())
