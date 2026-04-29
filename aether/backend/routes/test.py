"""
Simple test endpoint to verify backend is working without database dependencies
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deps import current_user_id
from datetime import datetime

router = APIRouter()

class TestResponse(BaseModel):
    message: str
    status: str
    timestamp: str
    user_id: Optional[str] = None

@router.get("/test")
async def test_endpoint(uid: str = Depends(current_user_id)) -> TestResponse:
    """Simple test endpoint that doesn't require authentication"""
    return TestResponse(
        message="Backend is working!",
        status="success",
        timestamp=datetime.utcnow().isoformat(),
        user_id=uid
    )

@router.post("/test")
async def test_post() -> dict:
    """Test POST endpoint"""
    return {
        "message": "POST request successful",
        "status": "success"
    }