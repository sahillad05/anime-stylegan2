"""
StyleGAN2-ADA model loading and generation helpers.
All heavy computation happens here; FastAPI routes call these functions.
Torch and dnnlib/legacy are imported lazily inside functions so the
FastAPI server can start even if torch isn't installed yet.
"""

import os
import sys
import io
import base64
import logging
import pickle
from pathlib import Path

logger = logging.getLogger("anime_gan.model")

# ── StyleGAN2-ADA repo path (dnnlib lives here) ────────────────────────────
# We cloned stylegan2-ada-pytorch directly into our project tree
_PROJECT_ROOT = Path(__file__).parent.parent
_LOCAL_ADA    = _PROJECT_ROOT / "stylegan2-ada-pytorch"

# Allow environment override, else use the local folder
STYLEGAN2_ADA_PATH = os.environ.get("STYLEGAN2_ADA_PATH", str(_LOCAL_ADA))

# ── Model path ─────────────────────────────────────────────────────────────
MODEL_PATH = _PROJECT_ROOT / "reduce_model" / "network-slim.pkl"

# ── CLIP availability flag ─────────────────────────────────────────────────
_clip_checked  = False
CLIP_AVAILABLE = False


def _ensure_sys_path():
    """Add StyleGAN2-ADA dir to sys.path so torch custom ops resolve."""
    if STYLEGAN2_ADA_PATH and STYLEGAN2_ADA_PATH not in sys.path:
        sys.path.insert(0, STYLEGAN2_ADA_PATH)
        logger.debug(f"Added to sys.path: {STYLEGAN2_ADA_PATH}")


def _check_clip():
    global _clip_checked, CLIP_AVAILABLE
    if not _clip_checked:
        try:
            import clip  # noqa: F401
            CLIP_AVAILABLE = True
        except ImportError:
            CLIP_AVAILABLE = False
        _clip_checked = True
    return CLIP_AVAILABLE


# ═══════════════════════════════════════════════════════════════════════════
# Model loaders
# ═══════════════════════════════════════════════════════════════════════════

def load_stylegan_model():
    """Load and return (G_ema, device) from the slim .pkl file.

    The slim model was created with the 'combined' strategy:
      - Only G_ema is stored (Discriminator stripped)
      - Weights saved in FP16 for smaller file size

    We use plain pickle.load() instead of legacy.load_network_pkl()
    because the slim pkl only contains {'G_ema': <Generator>} and
    legacy.load_network_pkl() expects a full training checkpoint with
    a 'G' key (raises KeyError otherwise).
    
    After loading we cast back to FP32 for numerically stable CPU inference.
    """
    import torch

    # Add dnnlib to path BEFORE loading — the Generator's state_dict
    # references custom op classes that must be importable during unpickling
    _ensure_sys_path()

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Slim model not found at: {MODEL_PATH}\n"
            f"Expected: reduce_model/network-slim.pkl"
        )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Loading slim model ({MODEL_PATH.name})  device={device}  path={STYLEGAN2_ADA_PATH}")

    with open(MODEL_PATH, "rb") as f:
        data = pickle.load(f)

    # Slim pkl structure: {'G_ema': generator} — direct access, no legacy wrapper
    if isinstance(data, dict):
        G = data.get("G_ema") or data.get("G")
        if G is None:
            raise RuntimeError(f"No 'G_ema' or 'G' key in pkl. Keys found: {list(data.keys())}")
    else:
        G = data  # stored as the object itself

    G = G.to(device)
    G = G.float()   # FP16 -> FP32 for stable inference
    G.eval()

    size_mb = MODEL_PATH.stat().st_size / 1024 ** 2
    logger.info(f"Model loaded OK — {size_mb:.1f} MB  z_dim={G.z_dim}  device={device}")
    return G, device


def load_clip_model():
    """Load CLIP ViT-B/32. Returns (model, device) or (None, None)."""
    if not _check_clip():
        return None, None
    import torch
    import clip
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, _ = clip.load("ViT-B/32", device=device)
    model.eval()
    return model, device


# ═══════════════════════════════════════════════════════════════════════════
# Generation functions
# ═══════════════════════════════════════════════════════════════════════════

def generate_random_anime(G, seed: int, truncation_psi: float = 0.7):
    """Generate a single anime PIL.Image from a random seed."""
    import torch
    from PIL import Image
    device = next(G.parameters()).device
    torch.manual_seed(seed)
    z = torch.randn([1, G.z_dim], device=device)
    with torch.no_grad():
        try:
            img = G(z, None, truncation_psi=truncation_psi, noise_mode="const", force_fp32=True)
        except TypeError:
            img = G(z, None, truncation_psi=truncation_psi, noise_mode="const")
    img = (img.clamp(-1, 1) + 1) / 2
    img = (img * 255).to(torch.uint8)
    return Image.fromarray(img[0].permute(1, 2, 0).cpu().numpy())


def generate_text_to_anime(
    G, clip_model, device, text_prompt: str,
    steps: int = 50, lr: float = 0.05, truncation_psi: float = 0.7,
):
    """CLIP-guided latent optimisation toward a text prompt using W space."""
    import torch
    import clip
    from PIL import Image

    # Encode prompt
    tokens = clip.tokenize([text_prompt]).to(device)
    with torch.no_grad():
        text_features = clip_model.encode_text(tokens)
        text_features = text_features / text_features.norm(dim=-1, keepdim=True)

    # We must optimize the disentangled W space, NOT Z space.
    z = torch.randn([1, G.z_dim], device=device)
    with torch.no_grad():
        # w has shape [1, num_ws, w_dim]
        w = G.mapping(z, None, truncation_psi=truncation_psi)
    
    w.requires_grad = True
    optimizer = torch.optim.Adam([w], lr=lr)

    for _ in range(steps):
        optimizer.zero_grad()
        
        # Generator synthesis expects W
        try:
            img = G.synthesis(w, noise_mode="const", force_fp32=True)
        except TypeError:
            img = G.synthesis(w, noise_mode="const")
            
        img_01 = (img + 1) / 2
        img_224 = torch.nn.functional.interpolate(
            img_01, size=(224, 224), mode="bilinear", align_corners=False)
            
        image_features = clip_model.encode_image(img_224)
        image_features = image_features / image_features.norm(dim=-1, keepdim=True)
        
        loss = 1 - torch.cosine_similarity(image_features, text_features).mean()
        loss.backward()
        optimizer.step()

    with torch.no_grad():
        try:
            final = G.synthesis(w, noise_mode="const", force_fp32=True)
        except TypeError:
            final = G.synthesis(w, noise_mode="const")
            
    final = (final.clamp(-1, 1) + 1) / 2
    final = (final * 255).to(torch.uint8)
    return Image.fromarray(final[0].permute(1, 2, 0).cpu().numpy())


# ═══════════════════════════════════════════════════════════════════════════
# Post-processing helpers
# ═══════════════════════════════════════════════════════════════════════════

def apply_adjustments(img, brightness: float = 1.0, contrast: float = 1.0,
                      saturation: float = 1.0, sharpness: float = 1.0):
    from PIL import ImageEnhance
    if brightness != 1.0:
        img = ImageEnhance.Brightness(img).enhance(brightness)
    if contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(contrast)
    if saturation != 1.0:
        img = ImageEnhance.Color(img).enhance(saturation)
    if sharpness != 1.0:
        img = ImageEnhance.Sharpness(img).enhance(sharpness)
    return img


def upscale(img, size: int = 256):
    from PIL import Image
    return img.resize((size, size), Image.BICUBIC)


def pil_to_b64(img, fmt: str = "PNG") -> str:
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return base64.b64encode(buf.getvalue()).decode()
