import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

async def check():
    url = os.getenv("MONGO_URL", "mongodb://localhost:27017")
    db_name = os.getenv("DB_NAME", "aether")
    client = AsyncIOMotorClient(url)
    db = client[db_name]
    
    print(f"Connecting to {url} / {db_name}")
    
    users = await db.users.find().to_list(length=100)
    print(f"Found {len(users)} users:")
    for u in users:
        print(f"User ID: {u.get('id')} | Email: {u.get('email')} | Credits: {u.get('credits')}")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(check())
