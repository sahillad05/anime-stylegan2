/**
 * app.js — Main application logic
 * • Navbar scroll effects
 * • Scroll-reveal animations (IntersectionObserver)
 * • Counter animations for stats
 * • Tab switching
 * • Slider live value display
 * • Generation API calls (random / text / adjust)
 * • Loading overlay
 * • Download helpers
 * • Result lightbox
 */
(function () {
    'use strict';

    // ════════════════════════════════════════════════════════════════
    // NAVBAR
    // ════════════════════════════════════════════════════════════════
    const navbar = document.getElementById('navbar');
    const hamburger = document.getElementById('hamburger');
    const navMobile = document.getElementById('nav-mobile');

    window.addEventListener('scroll', () => {
        if (window.scrollY > 30) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
        highlightNavLink();
    }, { passive: true });

    hamburger?.addEventListener('click', () => {
        hamburger.classList.toggle('open');
        navMobile.classList.toggle('open');
    });

    // close nav-mobile when a link is clicked
    navMobile?.querySelectorAll('.nm-link').forEach(a =>
        a.addEventListener('click', () => {
            hamburger.classList.remove('open');
            navMobile.classList.remove('open');
        })
    );

    function highlightNavLink() {
        const sections = ['hero', 'gallery', 'generate', 'about'];
        let current = 'hero';
        sections.forEach(id => {
            const el = document.getElementById(id);
            if (el && window.scrollY >= el.offsetTop - 120) current = id;
        });
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.toggle('active', link.dataset.section === current);
        });
    }

    // ════════════════════════════════════════════════════════════════
    // SCROLL REVEAL (IntersectionObserver)
    // ════════════════════════════════════════════════════════════════
    const revealObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
                revealObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });

    document.querySelectorAll('.reveal, .reveal-section').forEach(el =>
        revealObserver.observe(el)
    );

    // also observe timeline items
    const tlObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateX(0)';
                tlObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.15 });

    document.querySelectorAll('.tl-item').forEach(el => {
        el.style.opacity = '0';
        el.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        tlObserver.observe(el);
    });

    // ════════════════════════════════════════════════════════════════
    // COUNTER ANIMATION
    // ════════════════════════════════════════════════════════════════
    const statsObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.querySelectorAll('[data-count]').forEach(el => animateCount(el));
                statsObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.3 });

    const statsBar = document.querySelector('.stats-bar');
    if (statsBar) statsObserver.observe(statsBar);

    function animateCount(el) {
        const target = parseInt(el.dataset.count, 10);
        const duration = 1400;
        const start = performance.now();
        const fmt = n => n >= 1_000_000
            ? (n / 1_000_000).toFixed(0) + 'M+'
            : n >= 1000
                ? n.toLocaleString()
                : n.toString();

        function step(now) {
            const p = Math.min((now - start) / duration, 1);
            const ease = 1 - Math.pow(1 - p, 3); // ease-out-cubic
            el.textContent = fmt(Math.round(ease * target));
            if (p < 1) requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
    }

    // ════════════════════════════════════════════════════════════════
    // HERO 3D TILT (mouse parallax on the floating cards)
    // ════════════════════════════════════════════════════════════════
    const hero3d = document.getElementById('hero3d');
    if (hero3d) {
        window.addEventListener('mousemove', e => {
            const cx = window.innerWidth / 2;
            const cy = window.innerHeight / 2;
            const dx = (e.clientX - cx) / cx;
            const dy = (e.clientY - cy) / cy;
            hero3d.style.transform = `rotateX(${-dy * 6}deg) rotateY(${dx * 8}deg)`;
            hero3d.style.transition = 'transform 0.1s ease';
        });
    }

    // ════════════════════════════════════════════════════════════════
    // MODEL STATUS
    // ════════════════════════════════════════════════════════════════
    async function fetchStatus() {
        const navDot = document.getElementById('status-dot');
        const navTxt = document.getElementById('status-text');
        const msModel = document.getElementById('ms-model');
        const msClip = document.getElementById('ms-clip');
        const msDev = document.getElementById('ms-device');

        try {
            const res = await fetch('/api/generate/status');
            const data = await res.json();

            // Navbar
            if (navDot) { navDot.className = 'status-dot ok'; }
            if (navTxt) navTxt.textContent = data.device.toUpperCase();

            // Section badges
            if (msModel) {
                msModel.className = `ms-item ${data.model_loaded ? 'ok' : 'err'}`;
                msModel.innerHTML = `<span class="ms-dot"></span> Model ${data.model_loaded ? 'Loaded ✓' : 'Not Found ✗'}`;
            }
            if (msClip) {
                msClip.className = `ms-item ${data.clip_available ? 'ok' : 'warn'}`;
                msClip.innerHTML = `<span class="ms-dot"></span> CLIP ${data.clip_available ? 'Ready ✓' : 'Not Installed'}`;
            }
            if (msDev) {
                msDev.className = `ms-item ok`;
                msDev.innerHTML = `<span class="ms-dot"></span> ${data.device.toUpperCase()}`;
            }

            // Show CLIP warning in text tab
            const clipWarn = document.getElementById('clip-warning');
            if (clipWarn && !data.clip_available) clipWarn.style.display = 'block';

        } catch (err) {
            if (navDot) { navDot.className = 'status-dot error'; }
            if (navTxt) navTxt.textContent = 'Offline';
            if (msModel) msModel.innerHTML = `<span class="ms-dot" style="background:#f87171"></span> Server Offline`;
        }
    }

    fetchStatus();

    // ════════════════════════════════════════════════════════════════
    // TAB SWITCHING
    // ════════════════════════════════════════════════════════════════
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
            btn.classList.add('active');
            document.getElementById(`panel-${btn.dataset.tab}`)?.classList.add('active');
        });
    });

    // ════════════════════════════════════════════════════════════════
    // SLIDER LIVE VALUES
    // ════════════════════════════════════════════════════════════════
    function bindSlider(sliderId, labelId, decimals = 2) {
        const s = document.getElementById(sliderId);
        const l = document.getElementById(labelId);
        if (!s || !l) return;
        const update = () => { l.textContent = parseFloat(s.value).toFixed(decimals); };
        s.addEventListener('input', update);
        update();
    }

    bindSlider('r-trunc', 'r-trunc-val', 2);
    bindSlider('r-count', 'r-count-val', 0);
    bindSlider('t-steps', 't-steps-val', 0);
    bindSlider('t-lr', 't-lr-val', 3);
    bindSlider('t-trunc', 't-trunc-val', 2);
    bindSlider('sl-br', 'sl-br-val', 1);
    bindSlider('sl-co', 'sl-co-val', 1);
    bindSlider('sl-sa', 'sl-sa-val', 1);
    bindSlider('sl-sh', 'sl-sh-val', 1);

    // live-update adjust on slider change (if base exists)
    ['sl-br', 'sl-co', 'sl-sa', 'sl-sh'].forEach(id => {
        document.getElementById(id)?.addEventListener('change', () => {
            if (window._baseSeed !== undefined) triggerAdjust();
        });
    });

    // ════════════════════════════════════════════════════════════════
    // LOADING OVERLAY
    // ════════════════════════════════════════════════════════════════
    let loaderTimer = null;

    function showLoader(msg = 'Generating…') {
        const ov = document.getElementById('loader-overlay');
        const txt = document.getElementById('loader-text');
        if (txt) txt.textContent = msg;

        // Prevent instant flashing if request is very fast (wait 300ms before showing)
        loaderTimer = setTimeout(() => {
            if (ov) {
                ov.style.transition = 'opacity 0.2s ease';
                ov.style.display = 'flex';
                // tiny delay to allow display flex to apply before opacity transition
                setTimeout(() => ov.style.opacity = '1', 20);
            }
        }, 300);
    }

    function hideLoader() {
        clearTimeout(loaderTimer);
        const ov = document.getElementById('loader-overlay');
        if (ov) {
            ov.style.opacity = '0';
            setTimeout(() => { ov.style.display = 'none'; }, 200); // match transition
        }
    }

    // ════════════════════════════════════════════════════════════════
    // RESULT RENDERING HELPERS
    // ════════════════════════════════════════════════════════════════
    function renderResultGrid(containerId, items, promptText = null) {
        const container = document.getElementById(containerId);
        if (!container) return;

        const single = items.length === 1 ? 'single' : '';
        let html = `<div class="result-grid ${single}">`;

        items.forEach((item, i) => {
            const label = item.seed !== undefined ? `Seed ${item.seed}` : 'Generated';
            html += `
        <div class="result-item stagger-${Math.min(i + 1, 12)}" onclick="openLightbox('data:image/png;base64,${item.b64}')">
          <img src="data:image/png;base64,${item.b64}" alt="${label}" />
          <div class="result-seed">${label}</div>
        </div>`;
        });

        html += `</div><div class="result-downloads">`;
        items.forEach((item, i) => {
            const fname = item.seed !== undefined ? `anime_seed_${item.seed}.png` : `anime_gen_${i}.png`;
            html += `<button class="btn-download" onclick="downloadB64('${item.b64}','${fname}')">⬇ ${item.seed !== undefined ? `Seed ${item.seed}` : 'Download'}</button>`;
        });
        html += `</div>`;

        if (promptText) {
            html += `<div class="result-prompt">Prompt: "${promptText}"</div>`;
        }

        container.innerHTML = html;
        container.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    // ════════════════════════════════════════════════════════════════
    // DOWNLOAD HELPER
    // ════════════════════════════════════════════════════════════════
    window.downloadB64 = function (b64, filename) {
        const a = document.createElement('a');
        a.href = `data:image/png;base64,${b64}`;
        a.download = filename;
        a.click();
    };

    // ════════════════════════════════════════════════════════════════
    // RANDOM GENERATION
    // ════════════════════════════════════════════════════════════════
    document.getElementById('btn-random')?.addEventListener('click', async () => {
        const seed = parseInt(document.getElementById('r-seed').value, 10);
        const trunc = parseFloat(document.getElementById('r-trunc').value);
        const count = parseInt(document.getElementById('r-count').value, 10);

        showLoader(`Generating ${count} image${count > 1 ? 's' : ''}…`);
        try {
            const res = await fetch('/api/generate/random', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ seed, truncation: trunc, count }),
            });
            if (!res.ok) throw new Error(await res.text());
            const data = await res.json();
            renderResultGrid('result-random', data.images);
        } catch (err) {
            showError('result-random', err);
        } finally {
            hideLoader();
        }
    });

    // ════════════════════════════════════════════════════════════════
    // TEXT GENERATION
    // ════════════════════════════════════════════════════════════════
    document.getElementById('btn-text')?.addEventListener('click', async () => {
        const prompt = document.getElementById('t-prompt').value.trim();
        const steps = parseInt(document.getElementById('t-steps').value, 10);
        const lr = parseFloat(document.getElementById('t-lr').value);
        const trunc = parseFloat(document.getElementById('t-trunc').value);

        if (!prompt) { alert('Please enter a text prompt.'); return; }

        showLoader(`Optimizing latent space (${steps} steps)… this may take a minute.`);
        try {
            const res = await fetch('/api/generate/text', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ prompt, steps, lr, truncation: trunc }),
            });
            if (!res.ok) throw new Error(await res.text());
            const data = await res.json();
            renderResultGrid('result-text', [{ b64: data.image }], data.prompt);
        } catch (err) {
            showError('result-text', err);
        } finally {
            hideLoader();
        }
    });

    // ════════════════════════════════════════════════════════════════
    // ATTRIBUTE SLIDERS
    // ════════════════════════════════════════════════════════════════
    const btnBase = document.getElementById('btn-base');
    const btnAdjust = document.getElementById('btn-adjust');

    btnBase?.addEventListener('click', async () => {
        const seed = parseInt(document.getElementById('s-seed').value, 10);
        window._baseSeed = seed;

        showLoader('Generating base image…');
        try {
            const res = await fetch('/api/generate/adjust', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    seed,
                    truncation: 0.7,
                    brightness: 1.0,
                    contrast: 1.0,
                    saturation: 1.0,
                    sharpness: 1.0,
                }),
            });
            if (!res.ok) throw new Error(await res.text());
            const data = await res.json();
            renderResultGrid('result-sliders', [{ b64: data.image, seed: data.seed }]);
            if (btnAdjust) btnAdjust.disabled = false;
        } catch (err) {
            showError('result-sliders', err);
        } finally {
            hideLoader();
        }
    });

    async function triggerAdjust() {
        const seed = window._baseSeed;
        if (seed === undefined) return;

        const payload = {
            seed,
            truncation: 0.7,
            brightness: parseFloat(document.getElementById('sl-br').value),
            contrast: parseFloat(document.getElementById('sl-co').value),
            saturation: parseFloat(document.getElementById('sl-sa').value),
            sharpness: parseFloat(document.getElementById('sl-sh').value),
        };

        showLoader('Applying adjustments…');
        try {
            const res = await fetch('/api/generate/adjust', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });
            if (!res.ok) throw new Error(await res.text());
            const data = await res.json();
            renderResultGrid('result-sliders', [{ b64: data.image, seed: data.seed }]);
        } catch (err) {
            showError('result-sliders', err);
        } finally {
            hideLoader();
        }
    }

    btnAdjust?.addEventListener('click', triggerAdjust);

    // ════════════════════════════════════════════════════════════════
    // ERROR DISPLAY
    // ════════════════════════════════════════════════════════════════
    function showError(containerId, err) {
        const c = document.getElementById(containerId);
        if (!c) return;
        const msg = typeof err === 'string' ? err : err.message || 'Unknown error';
        c.innerHTML = `
      <div class="glass-card" style="border-left:3px solid #f87171;color:#fca5a5;margin-top:1rem">
        ⚠️ Error: ${msg}
      </div>`;
    }

    // ════════════════════════════════════════════════════════════════
    // SMOOTH SCROLL for anchor links
    // ════════════════════════════════════════════════════════════════
    document.querySelectorAll('a[href^="#"]').forEach(a => {
        a.addEventListener('click', e => {
            const target = document.querySelector(a.getAttribute('href'));
            if (target) {
                e.preventDefault();
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    });

    // ════════════════════════════════════════════════════════════════
    // INITIAL NAVBAR HIGHLIGHT
    // ════════════════════════════════════════════════════════════════
    highlightNavLink();

    // ════════════════════════════════════════════════════════════════
    // LOCAL NAV HIGHLIGHT FUNCTION (hoisted from scroll handler)
    // ════════════════════════════════════════════════════════════════
    function highlightNavLink() {
        const sections = ['hero', 'gallery', 'generate', 'about'];
        let current = 'hero';
        sections.forEach(id => {
            const el = document.getElementById(id);
            if (el && window.scrollY >= el.offsetTop - 120) current = id;
        });
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.toggle('active', link.dataset.section === current);
        });
    }

})();
