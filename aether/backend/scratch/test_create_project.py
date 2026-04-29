
import asyncio
import httpx

async def test():
    async with httpx.AsyncClient() as client:
        # Assuming the backend is running on 8000
        # First we need a token. Let's try to bypass auth with 'test-token'
        res = await client.post(
            "http://localhost:8000/api/projects",
            json={"name": "test project", "description": "test"},
            headers={"Authorization": "Bearer test-123"}
        )
        print(res.status_code)
        print(res.text)

if __name__ == "__main__":
    asyncio.run(test())
