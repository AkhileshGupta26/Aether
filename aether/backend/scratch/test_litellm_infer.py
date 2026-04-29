
import asyncio
import litellm

async def test():
    try:
        litellm.completion(model="gemini-1.5-flash", messages=[{"role": "user", "content": "hi"}], api_key="test")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test())
