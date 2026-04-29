"""
Security middleware for production hardening
"""
from fastapi import Request, status
from fastapi.middleware import Middleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response
import time
import logging
from collections import defaultdict
from typing import Dict, Optional
import os

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware to prevent abuse"""

    def __init__(self, app, calls: int = 100, period: int = 60):
        super().__init__(app)
        self.calls = calls
        self.period = period
        self.clients: Dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        client_ip = self._get_client_ip(request)
        now = time.time()

        # Clean old requests
        # Include the path in the key so one hot endpoint
        # does not block unrelated API traffic for the same client.
        client_key = f"{client_ip}:{request.url.path}"
        self.clients[client_key] = [
            timestamp for timestamp in self.clients[client_key]
            if now - timestamp < self.period
        ]

        if len(self.clients[client_key]) >= self.calls:
            logger.warning(f"Rate limit exceeded for {client_ip}")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Rate limit exceeded"},
                headers={"Retry-After": str(self.period)},
            )

        self.clients[client_key].append(now)
        return await call_next(request)

    def _get_client_ip(self, request: Request) -> str:
        """Get client IP from request headers"""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses"""

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)

        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        # Relaxed CSP for API functionality and docs
        # In production, this should be more restrictive but allow required origins
        csp = "default-src 'self'; "
        csp += "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
        csp += "style-src 'self' 'unsafe-inline'; "
        csp += "img-src 'self' data: https:; "
        csp += "connect-src 'self' https://*.supabase.co wss://*.supabase.co;"
        
        response.headers["Content-Security-Policy"] = csp
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

        return response


class RequestSizeMiddleware(BaseHTTPMiddleware):
    """Limit request size to prevent DoS attacks"""

    def __init__(self, app, max_size: int = 10 * 1024 * 1024):  # 10MB default
        super().__init__(app)
        self.max_size = max_size

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > self.max_size:
            return JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={"detail": f"Request too large. Maximum size is {self.max_size} bytes"},
            )
        return await call_next(request)


def get_security_middleware() -> list[Middleware]:
    """Get all security middleware for production"""
    middleware = []

    # Only add HTTPS redirect in production
    if os.getenv("ENVIRONMENT") == "production":
        middleware.append(
            Middleware(HTTPSRedirectMiddleware)
        )

    # Trusted host middleware
    allowed_hosts = os.getenv("ALLOWED_HOSTS", "*").split(",")
    if allowed_hosts != ["*"]:
        middleware.append(
            Middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)
        )

    # Rate limiting
    middleware.append(
        Middleware(
            RateLimitMiddleware,
            calls=int(os.getenv("RATE_LIMIT_CALLS", "100")),
            period=int(os.getenv("RATE_LIMIT_PERIOD", "60"))
        )
    )

    # Security headers
    middleware.append(
        Middleware(SecurityHeadersMiddleware)
    )

    # Request size limiting
    middleware.append(
        Middleware(
            RequestSizeMiddleware,
            max_size=int(os.getenv("MAX_REQUEST_SIZE", str(10 * 1024 * 1024)))
        )
    )

    return middleware


def get_cors_middleware():
    """Get CORS middleware configuration for production settings"""
    # Prefer CORS_ORIGINS env var, fall back to FRONTEND_ORIGIN
    origins_str = os.getenv("CORS_ORIGINS") or os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
    origins = [o.strip() for o in origins_str.split(",") if o.strip()]
    
    print(f"DEBUG: CORS Origins: {origins}")
    
    return {
        "allow_origins": origins if origins else ["http://localhost:3000"],
        "allow_credentials": True,
        "allow_methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
        "allow_headers": ["*"],
        "max_age": 600,
    }
