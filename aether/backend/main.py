from fastapi import FastAPI, Request
from starlette.responses import JSONResponse
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
import time
import os
from datetime import datetime
import uvicorn

from config import get_settings
from routes.github import router as github_router
from routes.projects import router as projects_router
from routes.users import router as users_router
from routes.ws_build import router as ws_router
from routes.test import router as test_router
from middleware import get_security_middleware, get_cors_middleware
from utils import setup_logging, get_logger, metrics, health_checker
from db import init_database, close_database, run_migrations, db_manager

# Setup logging
setup_logging(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format_type=os.getenv("LOG_FORMAT", "json"),
    log_file=os.getenv("LOG_FILE")
)

logger = get_logger(__name__)
settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize database and run migrations
    logger.info("Starting up Aether backend...")
    try:
        await init_database()
        
        # Get MongoDB settings from environment (matching DatabaseConfig defaults)
        mongo_url = os.getenv("MONGO_URL", "mongodb://localhost:27017")
        db_name = os.getenv("DB_NAME", "aether")
        
        logger.info(f"Running migrations on {db_name}...")
        await run_migrations(mongo_url, db_name)
        
        # Register health checks
        health_checker.register("mongodb", db_manager.health_check)
        health_checker.register("system", lambda: True)
        
        logger.info("Startup complete")
    except Exception as e:
        logger.error(f"Error during startup: {e}")
    
    yield
    
    # Shutdown: Close database connection
    logger.info("Shutting down Aether backend...")
    await close_database()
    logger.info("Shutdown complete")

app = FastAPI(
    title="Aether API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)

# Add security middleware
for middleware in get_security_middleware():
    app.add_middleware(middleware.cls, **middleware.kwargs)

# CORS configuration
cors_config = get_cors_middleware()
app.add_middleware(CORSMiddleware, **cors_config)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000

    logger.info(
        "request_processed",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "process_time_ms": round(process_time, 2),
            "client_ip": request.client.host if request.client else "unknown"
        }
    )
    return response


import traceback

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception: {exc}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal Server Error: {str(exc)}", "traceback": traceback.format_exc()}
    )

app.include_router(test_router, prefix="/api/test", tags=["test"])
app.include_router(users_router, prefix="/api/users", tags=["users"])
app.include_router(projects_router, prefix="/api/projects", tags=["projects"])
app.include_router(github_router, prefix="/api/github", tags=["github"])
app.include_router(ws_router)


@app.get("/api/health")
async def health() -> dict:
    """Comprehensive health check endpoint"""
    return {
        "ok": True,
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "environment": os.getenv("ENVIRONMENT", "development")
    }


@app.get("/api/health/detailed")
async def health_detailed() -> dict:
    """Detailed health check with all system components"""
    return await health_checker.check_all()


@app.get("/api/metrics")
async def get_metrics() -> dict:
    """Get application metrics"""
    return metrics.get_all_metrics()


@app.post("/api/metrics/reset")
async def reset_metrics() -> dict:
    """Reset all metrics (use with caution)"""
    metrics.reset()
    return {"status": "metrics reset"}


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
