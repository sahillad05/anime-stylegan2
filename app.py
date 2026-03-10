import streamlit as st
import torch
import numpy as np
from PIL import Image, ImageEnhance
import io
import os
import base64
from pathlib import Path

# ── StyleGAN2-ADA path ─────────────────────────────────────────────────
STYLEGAN2_ADA_PATH = os.environ.get(
    "STYLEGAN2_ADA_PATH",
    "/home/sahil/stylegan2-ada-pytorch"
)
import sys
sys.path.insert(0, STYLEGAN2_ADA_PATH)

import dnnlib
import legacy

try:
    import clip
    CLIP_AVAILABLE = True
except ImportError:
    CLIP_AVAILABLE = False

# ========================================================================
# PAGE CONFIG — wide layout, NO sidebar
# ========================================================================
st.set_page_config(
    page_title="StyleGAN2 ✦ Anime Generator",
    page_icon="🌸",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ========================================================================
# FULL CSS THEME — Cyberpunk Anime Glassmorphism
# ========================================================================
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;600;800;900&family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">

<style>
/* ── ROOT VARIABLES ──────────────────────────────────── */
:root {
    --bg-void:      #050210;
    --bg-deep:      #0a0520;
    --glass:        rgba(14, 8, 36, 0.65);
    --glass-hi:     rgba(22, 12, 52, 0.78);
    --glass-border: rgba(139, 92, 246, 0.18);
    --neon-v:       #8b5cf6;
    --neon-p:       #ec4899;
    --neon-a:       #f59e0b;
    --neon-c:       #06b6d4;
    --neon-g:       #10b981;
    --txt:          #e8e2f8;
    --txt-dim:      #9a8fc0;
    --radius:       18px;
    --font-hero:    'Orbitron', sans-serif;
    --font-body:    'Inter', sans-serif;
}

/* ── GLOBAL ──────────────────────────────────────────── */
html { scroll-behavior: smooth; }
#MainMenu, footer, header, .stDeployButton { display:none !important; }

/* Hide sidebar completely */
section[data-testid="stSidebar"] { display: none !important; }
button[data-testid="stSidebarCollapsedControl"] { display: none !important; }

.main {
    background:
        radial-gradient(ellipse 900px 600px at 20% 20%, rgba(139,92,246,0.06), transparent),
        radial-gradient(ellipse 700px 500px at 80% 70%, rgba(236,72,153,0.05), transparent),
        radial-gradient(ellipse 500px 400px at 50% 90%, rgba(6,182,212,0.04), transparent),
        linear-gradient(170deg, var(--bg-void) 0%, var(--bg-deep) 100%);
    font-family: var(--font-body);
    color: var(--txt);
}

.block-container {
    padding: 0 !important;
    max-width: 100% !important;
}

/* ── ANIMATIONS ──────────────────────────────────────── */
@keyframes fadeUp {
    from { opacity:0; transform:translateY(40px); }
    to   { opacity:1; transform:translateY(0); }
}
@keyframes fadeDown {
    from { opacity:0; transform:translateY(-24px); }
    to   { opacity:1; transform:translateY(0); }
}
@keyframes scaleIn {
    from { opacity:0; transform:scale(0.85); }
    to   { opacity:1; transform:scale(1); }
}
@keyframes slideLeft {
    from { opacity:0; transform:translateX(60px); }
    to   { opacity:1; transform:translateX(0); }
}
@keyframes slideRight {
    from { opacity:0; transform:translateX(-60px); }
    to   { opacity:1; transform:translateX(0); }
}
@keyframes gradientFlow {
    0%   { background-position: 0% center; }
    50%  { background-position: 100% center; }
    100% { background-position: 0% center; }
}
@keyframes neonPulse {
    0%, 100% { box-shadow: 0 0 20px rgba(139,92,246,0.15); }
    50%      { box-shadow: 0 0 40px rgba(139,92,246,0.35), 0 0 80px rgba(236,72,153,0.12); }
}
@keyframes float {
    0%, 100% { transform: translateY(0px); }
    50%      { transform: translateY(-8px); }
}
@keyframes heroBgPulse {
    0%   { opacity: 0.5; transform: scale(1); }
    100% { opacity: 1;   transform: scale(1.1); }
}
@keyframes bounce {
    0%,20%,50%,80%,100% { transform:translateY(0); }
    40% { transform:translateY(-12px); }
    60% { transform:translateY(-6px); }
}
@keyframes shimmer {
    0%   { background-position: -200% center; }
    100% { background-position: 200% center; }
}

/* ── HERO SECTION ────────────────────────────────────── */
.hero {
    position: relative;
    min-height: 88vh;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    padding: 3rem 2rem;
    overflow: hidden;
}
.hero::before {
    content: '';
    position: absolute;
    inset: 0;
    background:
        radial-gradient(circle 350px at 25% 35%, rgba(139,92,246,0.15), transparent),
        radial-gradient(circle 300px at 75% 55%, rgba(236,72,153,0.12), transparent),
        radial-gradient(circle 250px at 50% 85%, rgba(6,182,212,0.10), transparent);
    animation: heroBgPulse 7s ease-in-out infinite alternate;
    pointer-events: none;
}

.hero-badge {
    display: inline-block;
    padding: 0.4rem 1.6rem;
    margin-bottom: 1.6rem;
    border-radius: 100px;
    border: 1px solid rgba(139,92,246,0.30);
    background: rgba(139,92,246,0.06);
    color: var(--neon-v);
    font-family: var(--font-body);
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    animation: fadeDown 0.7s ease both;
}

.hero-title {
    position: relative;
    font-family: var(--font-hero);
    font-size: clamp(2.4rem, 6vw, 4.5rem);
    font-weight: 900;
    line-height: 1.08;
    margin-bottom: 1.4rem;
    background: linear-gradient(135deg, #c084fc 0%, #f472b6 25%, #fb923c 50%, #34d399 75%, #22d3ee 100%);
    background-size: 300% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    animation: gradientFlow 8s ease infinite, fadeUp 1s ease 0.1s both;
}

.hero-sub {
    font-size: clamp(0.95rem, 1.8vw, 1.2rem);
    color: var(--txt-dim);
    max-width: 580px;
    line-height: 1.8;
    margin-bottom: 2rem;
    animation: fadeUp 1s ease 0.3s both;
}

.hero-chips {
    display: flex;
    gap: 0.8rem;
    flex-wrap: wrap;
    justify-content: center;
    margin-bottom: 2.5rem;
    animation: fadeUp 1s ease 0.5s both;
}
.hero-chip {
    padding: 0.35rem 1rem;
    border-radius: 100px;
    font-size: 0.78rem;
    font-weight: 500;
    border: 1px solid rgba(255,255,255,0.08);
    background: rgba(255,255,255,0.03);
    color: var(--txt-dim);
    transition: all 0.3s ease;
}
.hero-chip:hover {
    border-color: var(--neon-v);
    color: var(--txt);
    background: rgba(139,92,246,0.08);
}

.hero-scroll {
    color: var(--neon-v);
    font-size: 0.8rem;
    letter-spacing: 0.1em;
    font-weight: 500;
    animation: bounce 2.5s ease infinite;
}

/* ── DIVIDERS ────────────────────────────────────────── */
.neon-hr {
    height: 1px;
    border: none;
    margin: 0;
    background: linear-gradient(90deg, transparent, var(--neon-v), var(--neon-p), transparent);
    opacity: 0.5;
}

/* ── SECTION HEADINGS ────────────────────────────────── */
.sec-title {
    font-family: var(--font-hero);
    font-size: clamp(1.3rem, 3vw, 2rem);
    font-weight: 700;
    text-align: center;
    padding: 3.5rem 1rem 2rem;
    background: linear-gradient(135deg, var(--neon-v), var(--neon-p));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    animation: fadeUp 0.8s ease both;
}

/* ── GLASSMORPHISM CARDS ─────────────────────────────── */
.g-card {
    background: var(--glass);
    backdrop-filter: blur(20px) saturate(1.3);
    -webkit-backdrop-filter: blur(20px) saturate(1.3);
    border: 1px solid var(--glass-border);
    border-radius: var(--radius);
    padding: 2.2rem;
    box-shadow: 0 8px 40px rgba(0,0,0,0.35);
    animation: neonPulse 5s ease-in-out infinite;
    transition: border-color 0.4s ease;
}
.g-card:hover {
    border-color: rgba(139,92,246,0.35);
}

.g-card-flat {
    background: rgba(14, 8, 36, 0.40);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(139,92,246,0.10);
    border-radius: var(--radius);
    padding: 2rem;
    text-align: center;
}
.g-card-flat h3 {
    font-family: var(--font-hero);
    font-size: 1.15rem;
    color: var(--txt);
    margin: 0 0 0.8rem;
}
.g-card-flat p {
    color: var(--txt-dim);
    line-height: 1.75;
    font-size: 0.92rem;
    margin: 0;
}

/* ── IMAGE CARDS ─────────────────────────────────────── */
.img-card {
    position: relative;
    border-radius: 14px;
    overflow: hidden;
    border: 1px solid rgba(139,92,246,0.15);
    background: rgba(10,5,25,0.7);
    transition:
        transform 0.4s cubic-bezier(.25,.8,.25,1),
        box-shadow 0.4s cubic-bezier(.25,.8,.25,1),
        border-color 0.4s ease,
        filter 0.4s ease;
    cursor: pointer;
}
.img-card img {
    display: block;
    width: 100%;
    height: auto;
    image-rendering: pixelated;
    image-rendering: -moz-crisp-edges;
    image-rendering: crisp-edges;
}

/* ✦ HOVER — demo images only: subtle glow highlight ✦ */
.gallery-grid .img-card:hover {
    transform: translateY(-6px);
    box-shadow:
        0 0 24px rgba(139,92,246,0.45),
        0 0 48px rgba(236,72,153,0.15);
    border-color: rgba(139,92,246,0.50);
}

/* No hover effect on generated images */
.gen-grid .img-card {
    cursor: default;
}
.gen-grid .img-card:hover {
    transform: none;
    box-shadow: none;
    border-color: rgba(139,92,246,0.15);
    filter: none;
}

/* ── STAGGER ANIMATION CLASSES ───────────────────────── */
.stagger-1  { animation: scaleIn 0.6s ease 0.00s both; }
.stagger-2  { animation: scaleIn 0.6s ease 0.08s both; }
.stagger-3  { animation: scaleIn 0.6s ease 0.16s both; }
.stagger-4  { animation: scaleIn 0.6s ease 0.24s both; }
.stagger-5  { animation: scaleIn 0.6s ease 0.32s both; }
.stagger-6  { animation: scaleIn 0.6s ease 0.40s both; }
.stagger-7  { animation: scaleIn 0.6s ease 0.48s both; }
.stagger-8  { animation: scaleIn 0.6s ease 0.56s both; }
.stagger-9  { animation: scaleIn 0.6s ease 0.64s both; }
.stagger-10 { animation: scaleIn 0.6s ease 0.72s both; }
.stagger-11 { animation: scaleIn 0.6s ease 0.80s both; }
.stagger-12 { animation: scaleIn 0.6s ease 0.88s both; }

.anim-fade-up  { animation: fadeUp 0.7s ease both; }
.anim-scale    { animation: scaleIn 0.7s ease both; }
.anim-slide-l  { animation: slideLeft 0.7s ease both; }
.anim-slide-r  { animation: slideRight 0.7s ease both; }

/* ── GALLERY GRID ────────────────────────────────────── */
.gallery-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(155px, 1fr));
    gap: 1.1rem;
    max-width: 1100px;
    margin: 0 auto 2.5rem;
    padding: 0 1.5rem;
}

/* ── GENERATED IMAGE GRID — same size as demo ────────── */
.gen-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(155px, 1fr));
    gap: 1.1rem;
    max-width: 1100px;
    margin: 1.5rem auto 2rem;
    padding: 0 1.5rem;
}

/* Fix single image centering */
.gen-grid.single {
    grid-template-columns: 180px;
    justify-content: center;
}

/* ── STREAMLIT OVERRIDES ─────────────────────────────── */
/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, var(--neon-v), var(--neon-p)) !important;
    color: #fff !important;
    border: none !important;
    padding: 0.75rem 2.2rem;
    border-radius: 14px;
    font-weight: 600;
    font-family: var(--font-body);
    font-size: 1rem;
    letter-spacing: 0.02em;
    transition: all 0.35s cubic-bezier(.4,0,.2,1);
    box-shadow: 0 4px 24px rgba(139,92,246,0.30);
}
.stButton > button:hover {
    transform: translateY(-3px) scale(1.03);
    box-shadow: 0 0 40px rgba(139,92,246,0.50), 0 0 80px rgba(236,72,153,0.18);
}
.stButton > button:active {
    transform: translateY(0) scale(0.97);
}

/* Download */
.stDownloadButton > button {
    background: linear-gradient(135deg, #06b6d4, #8b5cf6) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 12px;
    font-weight: 600;
    transition: all 0.3s ease;
    box-shadow: 0 4px 20px rgba(6,182,212,0.18);
}
.stDownloadButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 0 30px rgba(6,182,212,0.40);
}

/* Inputs */
.stTextInput > div > div > input,
.stNumberInput > div > div > input {
    background: rgba(16,8,40,0.70) !important;
    border: 1px solid var(--glass-border) !important;
    color: var(--txt) !important;
    border-radius: 12px;
    font-family: var(--font-body);
    transition: all 0.3s ease;
}
.stTextInput > div > div > input:focus,
.stNumberInput > div > div > input:focus {
    border-color: var(--neon-v) !important;
    box-shadow: 0 0 20px rgba(139,92,246,0.25);
}

/* Sliders */
.stSlider > div > div > div[role="slider"] {
    background: var(--neon-v) !important;
    box-shadow: 0 0 12px rgba(139,92,246,0.4);
}
div[data-baseweb="slider"] > div > div {
    background: linear-gradient(90deg, var(--neon-v), var(--neon-p)) !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 0;
    justify-content: center;
    background: var(--glass-hi);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-radius: 16px;
    padding: 5px;
    border: 1px solid var(--glass-border);
    max-width: 700px;
    margin: 0 auto 2rem;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 12px;
    padding: 0.65rem 1.8rem;
    font-weight: 600;
    font-size: 0.9rem;
    color: var(--txt-dim);
    transition: all 0.3s ease;
    font-family: var(--font-body);
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, rgba(139,92,246,0.28), rgba(236,72,153,0.18)) !important;
    color: #fff !important;
    border-bottom-color: transparent !important;
    box-shadow: 0 4px 20px rgba(139,92,246,0.15);
}
.stTabs [data-baseweb="tab-border"],
.stTabs [data-baseweb="tab-highlight"] {
    display: none !important;
}

/* Pixelated for st.image */
div[data-testid="stImage"] img {
    image-rendering: pixelated !important;
    image-rendering: -moz-crisp-edges !important;
    image-rendering: crisp-edges !important;
    border-radius: 14px;
}

/* Warning box */
.warn-box {
    background: rgba(245,158,11,0.06);
    border-left: 3px solid var(--neon-a);
    padding: 0.9rem 1.4rem;
    border-radius: 10px;
    color: #fbbf24;
    font-size: 0.88rem;
    margin-bottom: 1.5rem;
}

/* Status badge */
.status-badge {
    display: inline-block;
    padding: 0.25rem 0.9rem;
    border-radius: 100px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.06em;
}
.status-ok {
    background: rgba(16,185,129,0.10);
    color: var(--neon-g);
    border: 1px solid rgba(16,185,129,0.25);
}
.status-warn {
    background: rgba(245,158,11,0.10);
    color: var(--neon-a);
    border: 1px solid rgba(245,158,11,0.25);
}

/* Footer */
.app-footer {
    text-align: center;
    padding: 2.5rem 1rem 3rem;
    color: var(--txt-dim);
    font-size: 0.78rem;
    letter-spacing: 0.04em;
    opacity: 0.7;
}
.app-footer span {
    background: linear-gradient(135deg, var(--neon-v), var(--neon-p));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    font-weight: 600;
}

/* ── RESPONSIVE ──────────────────────────────────────── */
@media (max-width: 768px) {
    .gallery-grid { grid-template-columns: repeat(3, 1fr); gap: 0.7rem; }
    .gen-grid     { grid-template-columns: repeat(2, 1fr); gap: 0.8rem; }
    .g-card       { padding: 1.2rem; }
    .hero         { min-height: 75vh; padding: 2rem 1rem; }
}
</style>
""", unsafe_allow_html=True)


# ========================================================================
# MODEL LOADING
# ========================================================================
@st.cache_resource
def load_stylegan_model():
    model_path = "models/network-snapshot-000100.pkl"
    if not os.path.exists(model_path):
        return None
    try:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        with open(model_path, "rb") as f:
            data = legacy.load_network_pkl(f)
            G = data["G_ema"].to(device)
        G.eval()
        return G
    except Exception as e:
        st.error(f"Model load error: {e}")
        return None


@st.cache_resource
def load_clip_model():
    if not CLIP_AVAILABLE:
        return None, None
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, _ = clip.load("ViT-B/32", device=device)
    model.eval()
    return model, device


# ========================================================================
# GENERATION HELPERS
# ========================================================================
def generate_random_anime(G, seed, truncation_psi=0.7):
    device = next(G.parameters()).device
    torch.manual_seed(seed)
    z = torch.randn([1, G.z_dim], device=device)
    with torch.no_grad():
        img = G(z, None, truncation_psi=truncation_psi, noise_mode="const")
    img = (img.clamp(-1, 1) + 1) / 2
    img = (img * 255).to(torch.uint8)
    return Image.fromarray(img[0].permute(1, 2, 0).cpu().numpy())


def generate_text_to_anime(G, clip_model, device, text_prompt,
                           steps=50, lr=0.08, truncation_psi=0.7):
    tokens = clip.tokenize([text_prompt]).to(device)
    with torch.no_grad():
        text_features = clip_model.encode_text(tokens)
        text_features = text_features / text_features.norm(dim=-1, keepdim=True)
    z = torch.randn([1, G.z_dim], device=device, requires_grad=True)
    optimizer = torch.optim.Adam([z], lr=lr)
    for _ in range(steps):
        optimizer.zero_grad()
        img = G(z, None, truncation_psi=truncation_psi,
                noise_mode="const", force_fp32=True)
        img_01 = (img + 1) / 2
        img_224 = torch.nn.functional.interpolate(
            img_01, size=(224, 224), mode="bilinear", align_corners=False)
        image_features = clip_model.encode_image(img_224)
        image_features = image_features / image_features.norm(dim=-1, keepdim=True)
        loss = 1 - torch.cosine_similarity(image_features, text_features).mean()
        loss.backward()
        optimizer.step()
    with torch.no_grad():
        final = G(z, None, truncation_psi=truncation_psi, noise_mode="const")
    final = (final.clamp(-1, 1) + 1) / 2
    final = (final * 255).to(torch.uint8)
    return Image.fromarray(final[0].permute(1, 2, 0).cpu().numpy())


def apply_adjustments(img, brightness=1.0, contrast=1.0,
                      saturation=1.0, sharpness=1.0):
    if brightness != 1.0:
        img = ImageEnhance.Brightness(img).enhance(brightness)
    if contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(contrast)
    if saturation != 1.0:
        img = ImageEnhance.Color(img).enhance(saturation)
    if sharpness != 1.0:
        img = ImageEnhance.Sharpness(img).enhance(sharpness)
    return img


def upscale(img, size=256):
    return img.resize((size, size), Image.BICUBIC)


def pil_b64(img, fmt="PNG"):
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return base64.b64encode(buf.getvalue()).decode()


# ========================================================================
#  ██╗  ██╗███████╗██████╗  ██████╗
#  ██║  ██║██╔════╝██╔══██╗██╔═══██╗
#  ███████║█████╗  ██████╔╝██║   ██║
#  ██╔══██║██╔══╝  ██╔══██╗██║   ██║
#  ██║  ██║███████╗██║  ██║╚██████╔╝
#  ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝ ╚═════╝
# ========================================================================
st.markdown("""
<div class="hero">
    <div class="hero-badge">✦ AI-Powered Generative Art ✦</div>
    <div class="hero-title">StyleGAN2<br>Anime Generator</div>
    <div class="hero-sub">
        Create stunning, unique anime characters powered by deep learning.
        Generate from random seeds, text descriptions, or sculpt every
        attribute with precision controls.
    </div>
    <div class="hero-chips">
        <span class="hero-chip">StyleGAN2-ADA</span>
        <span class="hero-chip">64×64 Faces</span>
        <span class="hero-chip">CLIP Guided</span>
        <span class="hero-chip">PyTorch</span>
    </div>
    <div class="hero-scroll">▼ &ensp; SCROLL TO CREATE &ensp; ▼</div>
</div>
""", unsafe_allow_html=True)

st.markdown('<hr class="neon-hr">', unsafe_allow_html=True)


# ========================================================================
#  DEMO GALLERY
# ========================================================================
st.markdown('<div class="sec-title">✨ Demo Gallery</div>', unsafe_allow_html=True)

demo_folder = Path("demo_images")
if demo_folder.exists():
    image_files = sorted([
        f for f in demo_folder.iterdir()
        if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
    ])[:12]

    if image_files:
        gallery_html = '<div class="gallery-grid">'
        for idx, fpath in enumerate(image_files):
            img = Image.open(fpath).convert("RGB")
            b64 = pil_b64(img)
            gallery_html += f'''
            <div class="img-card stagger-{idx+1}">
                <img src="data:image/png;base64,{b64}" alt="demo {idx+1}" />
            </div>'''
        gallery_html += '</div>'
        st.markdown(gallery_html, unsafe_allow_html=True)

        # Info card
        _, c2, _ = st.columns([1, 2, 1])
        with c2:
            st.markdown("""
            <div class="g-card-flat anim-fade-up" style="margin-top:0.5rem;">
                <h3>About These Samples</h3>
                <p>
                    Generated by <b>StyleGAN2-ADA</b> trained on <b>anime faces at 64×64</b>.
                    The model captures facial structure, hair styles, eye patterns & anime-style
                    shading. Displayed with <code>image-rendering: pixelated</code> for crisp upscale.
                </p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No images found in `demo_images/`. Add `.png` or `.jpg` files.")
else:
    st.info("Create a `demo_images/` folder with sample images to display the gallery.")

st.markdown('<hr class="neon-hr">', unsafe_allow_html=True)


# ========================================================================
#  GENERATOR SECTION
# ========================================================================
st.markdown('<div class="sec-title">🎨 Generate Anime</div>', unsafe_allow_html=True)

# Model status
G = load_stylegan_model()
device_name = "CUDA" if torch.cuda.is_available() else "CPU"

if G is None:
    st.markdown("""
    <div class="warn-box">
        <b>Model not loaded.</b> Place your <code>.pkl</code> at
        <code>models/network-snapshot-000100.pkl</code>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

_, status_col, _ = st.columns([1, 2, 1])
with status_col:
    st.markdown(f"""
    <div style="text-align:center;margin-bottom:1.8rem;">
        <span class="status-badge status-ok">✦ Model Loaded</span>
        &ensp;
        <span class="status-badge {'status-ok' if device_name=='CUDA' else 'status-warn'}">
            {device_name}
        </span>
        &ensp;
        <span class="status-badge status-ok">64×64</span>
    </div>
    """, unsafe_allow_html=True)


# ── TABS ─────────────────────────────────────────────────────────────────
tab_random, tab_text, tab_sliders = st.tabs([
    "🎲  Random Generate",
    "📝  Text → Anime",
    "🎚️  Attribute Sliders"
])


# ╔═══════════════════════════════════════════════════════════════════════╗
# ║  TAB 1 — RANDOM GENERATION                                          ║
# ╚═══════════════════════════════════════════════════════════════════════╝
with tab_random:
    st.markdown("")

    # Controls in glass card
    _, ctrl_col, _ = st.columns([1, 3, 1])
    with ctrl_col:
        st.markdown('<div class="g-card anim-fade-up">', unsafe_allow_html=True)

        c1, c2, c3 = st.columns([1, 1, 1])
        with c1:
            seed = st.number_input("Seed", 0, 9999999, 42, 1, key="rand_seed")
        with c2:
            truncation = st.slider("Truncation ψ", 0.1, 1.5, 0.7, 0.05,
                                   key="rand_trunc",
                                   help="Lower = quality, Higher = variety")
        with c3:
            num_images = st.slider("How many?", 1, 9, 1, key="rand_num",
                                   help="Generate a batch of images")

        _, btn_col, _ = st.columns([1, 1, 1])
        with btn_col:
            gen_rand = st.button("🎲  Generate", use_container_width=True,
                                 key="btn_rand")

        st.markdown('</div>', unsafe_allow_html=True)

    # Generate
    if gen_rand:
        with st.spinner("Generating..."):
            imgs = []
            for i in range(num_images):
                img = generate_random_anime(G, int(seed) + i, truncation)
                imgs.append((upscale(img, 256), int(seed) + i))
            st.session_state.rand_imgs = imgs

    # Display results
    if "rand_imgs" in st.session_state and st.session_state.rand_imgs:
        imgs = st.session_state.rand_imgs
        single = "single" if len(imgs) == 1 else ""

        grid_html = f'<div class="gen-grid {single}">'
        for idx, (img, s) in enumerate(imgs):
            b64 = pil_b64(img)
            grid_html += f'''
            <div class="img-card stagger-{idx+1}">
                <img src="data:image/png;base64,{b64}" alt="seed {s}" />
            </div>'''
        grid_html += '</div>'
        st.markdown(grid_html, unsafe_allow_html=True)

        # Download row
        dl_cols = st.columns(min(len(imgs), 5))
        for idx, (img, s) in enumerate(imgs):
            with dl_cols[idx % len(dl_cols)]:
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                st.download_button(
                    f"⬇ Seed {s}", buf.getvalue(),
                    f"anime_seed_{s}.png", "image/png",
                    use_container_width=True, key=f"dl_r_{s}_{idx}")


# ╔═══════════════════════════════════════════════════════════════════════╗
# ║  TAB 2 — TEXT TO ANIME                                               ║
# ╚═══════════════════════════════════════════════════════════════════════╝
with tab_text:
    st.markdown("")

    if not CLIP_AVAILABLE:
        st.markdown("""
        <div class="warn-box">
            <b>CLIP not installed.</b> Run
            <code>pip install git+https://github.com/openai/CLIP.git</code>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="warn-box">
            Model trained at 64×64 — text guidance has limited effect but still
            steers the latent space toward your prompt.
        </div>
        """, unsafe_allow_html=True)

        _, ctrl_col, _ = st.columns([1, 3, 1])
        with ctrl_col:
            st.markdown('<div class="g-card anim-fade-up">', unsafe_allow_html=True)

            text_prompt = st.text_input("Describe your character",
                                        "anime girl with blue hair",
                                        key="txt_prompt")

            c1, c2, c3 = st.columns(3)
            with c1:
                steps = st.slider("Optimization Steps", 10, 150, 50, 10,
                                  key="txt_steps")
            with c2:
                lr = st.slider("Learning Rate", 0.005, 0.200, 0.080, 0.005,
                               key="txt_lr")
            with c3:
                trunc_t = st.slider("Truncation ψ", 0.1, 1.5, 0.7, 0.05,
                                    key="txt_trunc")

            _, btn_col, _ = st.columns([1, 1, 1])
            with btn_col:
                gen_txt = st.button("📝  Generate from Text",
                                    use_container_width=True, key="btn_txt")

            st.markdown('</div>', unsafe_allow_html=True)

        if gen_txt:
            clip_model, clip_dev = load_clip_model()
            if clip_model is None:
                st.error("Failed to load CLIP.")
            else:
                with st.spinner(f"Optimizing latent… ({steps} steps)"):
                    img = generate_text_to_anime(
                        G, clip_model, clip_dev, text_prompt,
                        steps=int(steps), lr=float(lr),
                        truncation_psi=float(trunc_t))
                    st.session_state.txt_img = upscale(img, 256)
                    st.session_state.txt_prompt_saved = text_prompt

        if "txt_img" in st.session_state:
            b64 = pil_b64(st.session_state.txt_img)
            st.markdown(f'''
            <div class="gen-grid single">
                <div class="img-card stagger-1">
                    <img src="data:image/png;base64,{b64}" alt="text generated" />
                </div>
            </div>
            ''', unsafe_allow_html=True)

            _, dl_col, _ = st.columns([1, 1, 1])
            with dl_col:
                st.caption(f'Prompt: "{st.session_state.txt_prompt_saved}"')
                buf = io.BytesIO()
                st.session_state.txt_img.save(buf, format="PNG")
                st.download_button(
                    "⬇ Download", buf.getvalue(),
                    "anime_text.png", "image/png",
                    use_container_width=True, key="dl_txt")


# ╔═══════════════════════════════════════════════════════════════════════╗
# ║  TAB 3 — ATTRIBUTE SLIDERS                                          ║
# ╚═══════════════════════════════════════════════════════════════════════╝
with tab_sliders:
    st.markdown("")

    _, ctrl_col, _ = st.columns([1, 3, 1])
    with ctrl_col:
        st.markdown('<div class="g-card anim-fade-up">', unsafe_allow_html=True)

        c1, c2 = st.columns([1, 1])
        with c1:
            base_seed = st.number_input("Base Seed", 0, 9999999, 42, 1,
                                        key="sl_seed")
        with c2:
            st.markdown("<br>", unsafe_allow_html=True)
            gen_base = st.button("🎚️  Generate Base Image",
                                 use_container_width=True, key="btn_base")

        if gen_base:
            with st.spinner("Generating base..."):
                img = generate_random_anime(G, int(base_seed), 0.7)
                st.session_state.base_img = img
                st.session_state.sl_seed_val = base_seed

        if "base_img" in st.session_state:
            st.markdown("---")
            st.markdown("##### Fine-tune Attributes")

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                bright = st.slider("Brightness", 0.5, 2.0, 1.0, 0.1, key="sl_br")
            with c2:
                contr  = st.slider("Contrast",   0.5, 2.0, 1.0, 0.1, key="sl_co")
            with c3:
                satur  = st.slider("Saturation",  0.0, 2.0, 1.0, 0.1, key="sl_sa")
            with c4:
                sharp  = st.slider("Sharpness",   0.0, 2.0, 1.0, 0.1, key="sl_sh")

            adjusted = apply_adjustments(
                st.session_state.base_img,
                brightness=bright, contrast=contr,
                saturation=satur, sharpness=sharp)
            adjusted = upscale(adjusted, 256)
            st.session_state.adj_img = adjusted

        st.markdown('</div>', unsafe_allow_html=True)

    if "adj_img" in st.session_state:
        b64 = pil_b64(st.session_state.adj_img)
        st.markdown(f'''
        <div class="gen-grid single">
            <div class="img-card stagger-1">
                <img src="data:image/png;base64,{b64}" alt="adjusted" />
            </div>
        </div>
        ''', unsafe_allow_html=True)

        _, dl_col, _ = st.columns([1, 1, 1])
        with dl_col:
            st.caption(f"Seed: {st.session_state.sl_seed_val}")
            buf = io.BytesIO()
            st.session_state.adj_img.save(buf, format="PNG")
            st.download_button(
                "⬇ Download Adjusted", buf.getvalue(),
                f"anime_adj_{st.session_state.sl_seed_val}.png",
                "image/png", use_container_width=True, key="dl_sl")


# ========================================================================
# FOOTER
# ========================================================================
st.markdown('<hr class="neon-hr">', unsafe_allow_html=True)
st.markdown("""
<div class="app-footer">
    Built with <span>StyleGAN2-ADA</span> &ensp;·&ensp; PyTorch &ensp;·&ensp; Streamlit<br>
    64×64 Anime Face Generation &ensp;·&ensp; CLIP Text Guidance
</div>
""", unsafe_allow_html=True)
