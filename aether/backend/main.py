from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from routes.github import router as github_router
from routes.projects import router as projects_router
from routes.ws_build import router as ws_router

settings = get_settings()

app = FastAPI(title="Aether API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects_router, prefix="/api/projects", tags=["projects"])
app.include_router(github_router, prefix="/api/github", tags=["github"])
app.include_router(ws_router)


@app.get("/api/health")
async def health() -> dict:
    return {"ok": True}
