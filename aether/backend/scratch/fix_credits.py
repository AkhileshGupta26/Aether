import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

async def fix():
    url = os.getenv("MONGO_URL", "mongodb://localhost:27017")
    db_name = os.getenv("DB_NAME", "aether")
    client = AsyncIOMotorClient(url)
    db = client[db_name]
    
    print(f"Repairing all user balances to 5000 credits...")
    res = await db.users.update_many({}, {"$set": {"credits": 5000}})
    print(f"Modified {res.modified_count} users.")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(fix())
