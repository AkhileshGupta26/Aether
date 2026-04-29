import asyncio
import uuid
from datetime import datetime, timezone
from models.schemas import Project, CreateProjectBody
import bson

def test():
    pid = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    uid = "test-uid"
    
    body = CreateProjectBody(name="test", description="test desc")
    
    row = {
        "id": pid,
        "user_id": uid,
        "name": body.name,
        "description": body.description,
        "status": "idle",
        "created_at": now,
        "updated_at": now,
        "last_prompt": None,
        "preview_url": None,
        "git_repo_url": None,
        "source_files": {},
        "last_built_at": None,
    }
    
    # Simulate motor inserting the ObjectId
    row["_id"] = bson.ObjectId()
    
    try:
        p = Project.model_validate(row)
        print("Success:", p)
    except Exception as e:
        print("Error validating:", e)

if __name__ == "__main__":
    test()
