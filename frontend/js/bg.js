/**
 * bg.js — Three.js animated starfield + floating geometry background
 * Runs on the #bg-canvas element. Lightweight, GPU-accelerated.
 */
(function () {
  'use strict';

  // Only run if THREE is loaded
  if (typeof THREE === 'undefined') return;

  const canvas  = document.getElementById('bg-canvas');
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: false });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.setClearColor(0x000000, 0);

  const scene  = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.1, 500);
  camera.position.z = 80;

  // ── Stars ──────────────────────────────────────────────────────
  const STAR_COUNT = 1800;
  const starGeo  = new THREE.BufferGeometry();
  const positions = new Float32Array(STAR_COUNT * 3);
  const sizes     = new Float32Array(STAR_COUNT);
  const colors    = new Float32Array(STAR_COUNT * 3);

  const palette = [
    [0.55, 0.36, 0.96], // violet
    [0.93, 0.29, 0.60], // pink
    [0.04, 0.71, 0.83], // cyan
    [0.06, 0.73, 0.51], // teal
    [1.00, 1.00, 1.00], // white
  ];

  for (let i = 0; i < STAR_COUNT; i++) {
    positions[i * 3 + 0] = (Math.random() - 0.5) * 300;
    positions[i * 3 + 1] = (Math.random() - 0.5) * 300;
    positions[i * 3 + 2] = (Math.random() - 0.5) * 300;
    sizes[i] = Math.random() * 2.5 + 0.5;
    const c = palette[Math.floor(Math.random() * palette.length)];
    colors[i * 3 + 0] = c[0];
    colors[i * 3 + 1] = c[1];
    colors[i * 3 + 2] = c[2];
  }

  starGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  starGeo.setAttribute('size',     new THREE.BufferAttribute(sizes, 1));
  starGeo.setAttribute('color',    new THREE.BufferAttribute(colors, 3));

  const starMat = new THREE.PointsMaterial({
    size: 1.2,
    vertexColors: true,
    transparent: true,
    opacity: 0.75,
    sizeAttenuation: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });

  const stars = new THREE.Points(starGeo, starMat);
  scene.add(stars);

  // ── Floating torus knots ────────────────────────────────────────
  function makeFloater(radius, color, x, y, z, speed) {
    const geo = new THREE.TorusKnotGeometry(radius, radius * 0.35, 64, 8, 2, 3);
    const mat = new THREE.MeshBasicMaterial({
      color,
      wireframe: true,
      transparent: true,
      opacity: 0.06,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(x, y, z);
    mesh.userData = { speed, phase: Math.random() * Math.PI * 2 };
    scene.add(mesh);
    return mesh;
  }

  const floaters = [
    makeFloater(12, 0x8b5cf6, -40,  20, -60, 0.0005),
    makeFloater( 8, 0xec4899,  45, -15, -50, 0.0007),
    makeFloater( 6, 0x06b6d4, -20, -35, -40, 0.0009),
  ];

  // ── Nebula rings ─────────────────────────────────────────────────
  function makeRing(radius, color, x, y, z) {
    const geo = new THREE.RingGeometry(radius, radius + 0.4, 64);
    const mat = new THREE.MeshBasicMaterial({
      color,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.04,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(x, y, z);
    mesh.rotation.x = Math.PI / 4;
    scene.add(mesh);
    return mesh;
  }

  const rings = [
    makeRing(25, 0x8b5cf6, 0, 0, -80),
    makeRing(18, 0xec4899, 30, -10, -70),
  ];

  // ── Mouse parallax ───────────────────────────────────────────────
  let mouseX = 0, mouseY = 0;
  document.addEventListener('mousemove', e => {
    mouseX = (e.clientX / window.innerWidth  - 0.5) * 2;
    mouseY = (e.clientY / window.innerHeight - 0.5) * 2;
  });

  // ── Scroll drift ─────────────────────────────────────────────────
  let scrollY = 0;
  document.addEventListener('scroll', () => { scrollY = window.scrollY; }, { passive: true });

  // ── Animation loop ───────────────────────────────────────────────
  let time = 0;
  function animate() {
    requestAnimationFrame(animate);
    time += 0.005;

    // Stars slow rotation
    stars.rotation.x += 0.0001;
    stars.rotation.y += 0.0002;

    // Camera parallax
    camera.position.x += (mouseX * 8 - camera.position.x) * 0.035;
    camera.position.y += (-mouseY * 6 - camera.position.y) * 0.035;

    // Camera scroll drift
    camera.position.z = 80 - scrollY * 0.04;

    // Floaters spin
    floaters.forEach(f => {
      f.rotation.x += f.userData.speed * 3;
      f.rotation.y += f.userData.speed * 2;
      f.rotation.z += f.userData.speed;
      // gentle float
      f.position.y += Math.sin(time + f.userData.phase) * 0.02;
    });

    // Rings pulse
    rings.forEach((r, i) => {
      r.rotation.z += 0.0003 * (i % 2 === 0 ? 1 : -1);
      r.material.opacity = 0.03 + Math.sin(time * 0.8 + i) * 0.015;
    });

    renderer.render(scene, camera);
  }
  animate();

  // ── Resize ───────────────────────────────────────────────────────
  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });
})();
