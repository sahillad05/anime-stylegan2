"""
Gallery route — serves the demo images from the demo_images/ folder.
"""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from backend.model import pil_to_b64
from PIL import Image

router = APIRouter(prefix="/api/gallery", tags=["gallery"])

DEMO_DIR = Path(__file__).parent.parent.parent / "demo_images"
SUPPORTED = {".png", ".jpg", ".jpeg", ".webp"}


@router.get("")
async def get_gallery(request: Request):
    """Return list of base64-encoded demo images."""
    if not DEMO_DIR.exists():
        return JSONResponse({"images": []})

    files = sorted([
        f for f in DEMO_DIR.iterdir()
        if f.suffix.lower() in SUPPORTED
    ])[:12]

    images = []
    for fpath in files:
        img = Image.open(fpath).convert("RGB")
        images.append({
            "name": fpath.name,
            "b64": pil_to_b64(img),
        })

    return JSONResponse({"images": images})
