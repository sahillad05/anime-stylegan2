"""
Generate routes — random, text-guided, and attribute-adjusted generation.
Model (G, clip_model) is stored in app.state by main.py on startup.
"""

from typing import Optional
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from backend.model import (
    generate_random_anime,
    generate_text_to_anime,
    apply_adjustments,
    upscale,
    pil_to_b64,
    _check_clip,
)

router = APIRouter(prefix="/api/generate", tags=["generate"])


# ── Request schemas ────────────────────────────────────────────────────────

class RandomRequest(BaseModel):
    seed: int = Field(42, ge=0, le=9_999_999)
    truncation: float = Field(0.7, ge=0.1, le=1.5)
    count: int = Field(1, ge=1, le=9)


class TextRequest(BaseModel):
    prompt: str = "anime girl with blue hair"
    steps: int = Field(50, ge=10, le=150)
    lr: float = Field(0.08, ge=0.005, le=0.2)
    truncation: float = Field(0.7, ge=0.1, le=1.5)


class AdjustRequest(BaseModel):
    seed: int = Field(42, ge=0, le=9_999_999)
    truncation: float = Field(0.7, ge=0.1, le=1.5)
    brightness: float = Field(1.0, ge=0.5, le=2.0)
    contrast: float = Field(1.0, ge=0.5, le=2.0)
    saturation: float = Field(1.0, ge=0.0, le=2.0)
    sharpness: float = Field(1.0, ge=0.0, le=2.0)


# ── Endpoints ──────────────────────────────────────────────────────────────

@router.post("/random")
async def random_generate(req: RandomRequest, request: Request):
    """Generate 1–9 images from consecutive seeds."""
    G = request.app.state.G
    if G is None:
        raise HTTPException(503, "Model not loaded")

    images = []
    for i in range(req.count):
        s = req.seed + i
        img = generate_random_anime(G, s, req.truncation)
        img = upscale(img, 256)
        images.append({"seed": s, "b64": pil_to_b64(img)})

    return JSONResponse({"images": images})


@router.post("/text")
async def text_generate(req: TextRequest, request: Request):
    """CLIP-guided text-to-anime generation (slow)."""
    G = request.app.state.G
    clip_model = request.app.state.clip_model
    clip_device = request.app.state.clip_device

    if G is None:
        raise HTTPException(503, "Model not loaded")
    if not _check_clip() or clip_model is None:
        raise HTTPException(422, "CLIP is not available — install it first")

    img = generate_text_to_anime(
        G, clip_model, clip_device, req.prompt,
        steps=req.steps, lr=req.lr, truncation_psi=req.truncation,
    )
    img = upscale(img, 256)
    return JSONResponse({"image": pil_to_b64(img), "prompt": req.prompt})


@router.post("/adjust")
async def adjust_generate(req: AdjustRequest, request: Request):
    """Generate base image then apply post-processing adjustments."""
    G = request.app.state.G
    if G is None:
        raise HTTPException(503, "Model not loaded")

    img = generate_random_anime(G, req.seed, req.truncation)
    img = apply_adjustments(
        img,
        brightness=req.brightness,
        contrast=req.contrast,
        saturation=req.saturation,
        sharpness=req.sharpness,
    )
    img = upscale(img, 256)
    return JSONResponse({"image": pil_to_b64(img), "seed": req.seed})


@router.get("/status")
async def model_status(request: Request):
    """Return model & device status."""
    try:
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        device = "cpu"

    return JSONResponse({
        "model_loaded": getattr(request.app.state, "G", None) is not None,
        "clip_available": _check_clip(),
        "device": device,
    })
