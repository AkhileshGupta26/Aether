from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from db.database import db_manager
from deps import current_user_id
from models.schemas import User

router = APIRouter()

@router.get("/me", response_model=User)
async def get_me(uid: str = Depends(current_user_id)):
    """Get current user profile and credits. Syncs from Supabase if not in DB."""
    db = db_manager.get_database()
    user = await db.users.find_one({"id": uid})
    
    if not user:
        # In a real app, we'd fetch extra info from Supabase here.
        # For now, we initialize with default credits.
        now = datetime.now(timezone.utc)
        user = {
            "id": uid,
            "email": "user@example.com", # Should be fetched from session
            "credits": 5000,
            "created_at": now,
            "updated_at": now
        }
        await db.users.insert_one(user)
    elif user.get("credits", 0) < 500:
        # Reset/Migrate to the new high-tier default
        await db.users.update_one({"id": uid}, {"$set": {"credits": 5000}})
        user["credits"] = 5000
    
    return User.model_validate(user)

@router.post("/sync")
async def sync_profile(data: dict, uid: str = Depends(current_user_id)):
    """Sync profile data from frontend (Supabase metadata)."""
    db = db_manager.get_database()
    now = datetime.now(timezone.utc)
    
    update = {
        "email": data.get("email"),
        "display_name": data.get("display_name"),
        "avatar_url": data.get("avatar_url"),
        "updated_at": now
    }
    
    # Find existing or create new
    user = await db.users.find_one({"id": uid})
    
    if not user:
        await db.users.insert_one({
            "id": uid,
            "credits": 5000,
            "created_at": now,
            **update
        })
    else:
        # If user exists but has low credits, boost to the new default
        update_op = {"$set": update}
        if user.get("credits", 0) < 500:
            update_op["$set"]["credits"] = 5000
        
        await db.users.update_one({"id": uid}, update_op)
    return {"ok": True}
