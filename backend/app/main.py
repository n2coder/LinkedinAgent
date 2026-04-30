import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import create_tables
from .routes import campaigns, leads, tasks, agent, auth, usage

_STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "static")
_STATIC_ASSETS_DIR = os.path.join(_STATIC_DIR, "assets")
_INDEX_HTML = os.path.join(_STATIC_DIR, "index.html")
_FRONTEND_BUILT = os.path.isfile(_INDEX_HTML)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    yield


app = FastAPI(
    title="LinkedIn Outreach Agent API",
    description="Cloud control plane for AI-assisted LinkedIn outreach",
    version="1.0.0",
    lifespan=lifespan,
)

# Parse comma-separated CORS origins from settings
cors_origins = [
    origin.strip()
    for origin in settings.CORS_ORIGINS.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(campaigns.router, prefix="/api")
app.include_router(leads.router, prefix="/api")
app.include_router(tasks.router, prefix="/api")
app.include_router(agent.router, prefix="/api")
app.include_router(usage.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok"}


# Serve the React frontend when built assets are present.
# The /assets mount must be registered after all API routes so API paths win.
if _FRONTEND_BUILT:
    if os.path.isdir(_STATIC_ASSETS_DIR):
        app.mount("/assets", StaticFiles(directory=_STATIC_ASSETS_DIR), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(_: str):
        return FileResponse(_INDEX_HTML)
