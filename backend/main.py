"""
FastAPI application entry point.
Serves the frontend SPA on / and the API on /api/...
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.routes.generate import router as generate_router
from backend.routes.gallery import router as gallery_router
from backend.model import load_stylegan_model, load_clip_model

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("anime_gan")

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"


# ── Lifespan (model loading at startup) ───────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Loading models …")
    try:
        G, device = load_stylegan_model()
        app.state.G = G
        app.state.device = device
    except Exception as e:
        logger.error(f"Failed to load StyleGAN2 model: {e}")
        app.state.G = None
        app.state.device = None

    try:
        clip_model, clip_device = load_clip_model()
        app.state.clip_model = clip_model
        app.state.clip_device = clip_device
    except Exception as e:
        logger.warning(f"CLIP not loaded: {e}")
        app.state.clip_model = None
        app.state.clip_device = None

    logger.info("Server ready ✓")
    yield
    # Shutdown (nothing to clean up)


# ── App ────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Anime StyleGAN2 API",
    description="REST API for StyleGAN2-ADA anime face generation",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routers
app.include_router(generate_router)
app.include_router(gallery_router)

# Serve frontend static files (css, js, assets)
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

# Serve demo images too (used by hero section)
DEMO_DIR = Path(__file__).parent.parent / "demo_images"
if DEMO_DIR.exists():
    app.mount("/static/demo_images", StaticFiles(directory=str(DEMO_DIR)), name="demo_images")


# ── SPA catch-all ─────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
async def serve_index():
    index = FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return {"message": "Frontend not found — place files in frontend/"}


@app.get("/{full_path:path}", include_in_schema=False)
async def serve_spa(full_path: str):
    """Fallback: serve index.html for any unmatched route (SPA routing)."""
    requested = FRONTEND_DIR / full_path
    if requested.exists() and requested.is_file():
        return FileResponse(str(requested))
    index = FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return {"error": "Not found"}
