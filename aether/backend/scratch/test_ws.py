import asyncio
import json
import websockets
from motor.motor_asyncio import AsyncIOMotorClient

async def test_ws():
    db = AsyncIOMotorClient("mongodb://localhost:27017").test_aether
    # insert dummy project
    await db.projects.insert_one({"id": "test-ws-123", "user_id": "test-user-123"})
    await db.users.insert_one({"id": "test-user-123", "credits": 100})
    
    uri = "ws://localhost:8000/api/ws/build/test-ws-123"
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({"type": "auth", "token": "test-user-123"}))
        auth_ok = await ws.recv()
        print("Auth response:", auth_ok)
        
        await ws.send(json.dumps({
            "type": "build",
            "prompt": "Make a simple todo list app",
            "session_id": "session-123"
        }))
        
        while True:
            try:
                msg = await ws.recv()
                print("Received:", msg)
                data = json.loads(msg)
                if data.get("type") == "status" and data.get("content", {}).get("phase") == "ready":
                    break
            except websockets.exceptions.ConnectionClosed:
                print("Connection closed")
                break

if __name__ == "__main__":
    asyncio.run(test_ws())
