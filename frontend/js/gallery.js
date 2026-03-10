/**
 * gallery.js — fetches demo images from /api/gallery and renders them
 */
(function () {
    'use strict';

    async function loadGallery() {
        const grid = document.getElementById('gallery-grid');
        if (!grid) return;

        try {
            const res = await fetch('/api/gallery');
            const data = await res.json();

            if (!data.images || data.images.length === 0) {
                grid.innerHTML = '<p style="color:var(--txt-muted);text-align:center;grid-column:1/-1">No demo images found.</p>';
                return;
            }

            grid.innerHTML = '';
            data.images.forEach((item, idx) => {
                const div = document.createElement('div');
                div.className = `gallery-item stagger-${Math.min(idx + 1, 12)}`;
                div.style.animationDelay = `${idx * 0.06}s`;

                const img = document.createElement('img');
                img.src = `data:image/png;base64,${item.b64}`;
                img.alt = item.name;
                img.loading = 'lazy';

                div.appendChild(img);
                grid.appendChild(div);

                // Lightbox click
                div.addEventListener('click', () => openLightbox(img.src));
            });

        } catch (err) {
            console.warn('Gallery load failed:', err);
            grid.innerHTML = '<p style="color:var(--txt-muted);text-align:center;grid-column:1/-1">Could not load gallery.</p>';
        }
    }

    function openLightbox(src) {
        const lb = document.getElementById('lightbox');
        const lbImg = document.getElementById('lightbox-img');
        if (!lb || !lbImg) return;
        lbImg.src = src;
        lb.style.display = 'flex';
        document.body.style.overflow = 'hidden';
    }

    // wire lightbox close
    document.addEventListener('DOMContentLoaded', () => {
        loadGallery();

        const close = document.getElementById('lightbox-close');
        const lb = document.getElementById('lightbox');
        if (close) close.addEventListener('click', closeLightbox);
        if (lb) lb.addEventListener('click', e => { if (e.target === lb) closeLightbox(); });

        document.addEventListener('keydown', e => { if (e.key === 'Escape') closeLightbox(); });
    });

    function closeLightbox() {
        const lb = document.getElementById('lightbox');
        if (lb) { lb.style.display = 'none'; document.body.style.overflow = ''; }
    }

    window.openLightbox = openLightbox;
})();
