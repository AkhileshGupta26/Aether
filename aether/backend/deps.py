from fastapi import Header, HTTPException, status
from jose import JWTError, jwt as jose_jwt

from config import get_settings


async def current_user_id(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing bearer token")
    token = authorization.split(" ", 1)[1]
    uid = await _verify(token)
    if not uid:
        print(f"DEBUG: invalid token for auth header {authorization[:20]}...")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token")
    return uid


async def ws_authenticate(token: str) -> str:
    return await _verify(token)


async def _verify(token: str) -> str:
    try:
        payload = jose_jwt.decode(
            token,
            get_settings().supabase_jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
    except JWTError as e:
        print(f"DEBUG: JWT Decode Error: {e}")
        return ""
    sub = payload.get("sub")
    return sub if isinstance(sub, str) else ""
