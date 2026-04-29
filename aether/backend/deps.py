from fastapi import Header, HTTPException, status
import os

from config import get_settings


async def current_user_id(authorization: str | None = Header(default=None)) -> str:
    env = os.getenv("ENVIRONMENT")
    is_test = env == "test" or os.getenv("TEST_MODE") == "true"

    if not authorization or not authorization.lower().startswith("bearer "):
        if is_test:
            return "test-user"
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing bearer token")
    token = authorization.split(" ", 1)[1]

    if is_test and (token.startswith("test-") or not token):
        return token or "test-user"

    uid = await _verify(token)
    if not uid:
        print(f"DEBUG: invalid token for auth header {authorization[:20]}...")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token")
    return uid


async def ws_authenticate(token: str) -> str:
    """Authenticate WebSocket connection. In test mode, any 'test-*' token or
    empty string resolves to 'test-user' without hitting Supabase."""
    is_test = os.getenv("ENVIRONMENT") == "test" or os.getenv("TEST_MODE") == "true"
    if is_test and (not token or token.startswith("test-")):
        return token or "test-user"

    return await _verify(token)


def _auth_bypass_enabled() -> bool:
    return os.getenv("ENVIRONMENT") == "test" or os.getenv("TEST_MODE") == "true"


async def _verify(token: str) -> str:
    """
    Verify the Supabase JWT token.
    Uses the Supabase client to validate the token against the Auth server.
    This is more robust than manual JWT decoding as it handles JWKS and rotation automatically.
    """
    try:
        from db import get_service_client
        supabase = get_service_client()
        
        # supabase.auth.get_user(token) validates the JWT and returns user info
        # Note: In supabase-py v2, this is a sync call by default.
        # We wrap it in a try-except to handle invalid tokens.
        response = supabase.auth.get_user(token)
        
        if response and response.user:
            return response.user.id
            
        return ""
    except Exception as e:
        # Log the error for debugging
        print(f"DEBUG: Supabase Auth Error: {e}")
        return ""
