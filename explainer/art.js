// Art styles for the 3D explainer: a material / outline pass on the world, then a 2D filter on each
// rendered frame. Cards, labels and captions are drawn afterwards, so text stays sharp.
const W = 1080, H = 1920;
const canvas = (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h });
const small = canvas(270, 480), sg = small.getContext('2d', { willReadFrequently: true });
const mid = canvas(540, 960), mg = mid.getContext('2d');
let noise, dots, T;

export const ART = {
  standard: {},
  cartoon: { gloss: 0.32, rim: 0xffb070, filter: 'saturate(1.3) contrast(1.06) brightness(1.03)', bloom: 0.28, vignette: 0.32 },
  anime: { toon: [110, 190, 255], line: [0x1a1426, 0.035], filter: 'saturate(1.55) brightness(1.08)', bloom: 0.3, sparkle: true },
  pixel: { pixel: 7, levels: 11 },
  clay: { gloss: 1, lumpy: 0.028, filter: 'saturate(0.82) brightness(1.06) sepia(0.14)', vignette: 0.25 },
  comic: { toon: [90, 200, 255], line: [0x000000, 0.065], filter: 'saturate(1.6) contrast(1.2)', halftone: true },
  sketch: { line: [0x000000, 0.028], sketch: true },
  neonglow: { night: true, line: [0x35f0ff, 0.05], filter: 'brightness(0.7) saturate(1.5) contrast(1.15)', bloom: 0.65, vignette: 0.35 },
  lowpoly: { flat: true, facet: true, filter: 'saturate(1.2) contrast(1.08)' },
  retro: { filter: 'saturate(1.35) contrast(0.95) sepia(0.28)', scan: true, shift: 5 },
  noir: { filter: 'grayscale(1) contrast(1.45) brightness(0.95)', grain: true, vignette: 0.6 },
};

// Rebuild a round shape with very few sides (low poly).
function facet(T, g) {
  const p = g.parameters || {};
  if (g.type === 'SphereGeometry') return new T.SphereGeometry(p.radius, 7, 5, p.phiStart, p.phiLength, p.thetaStart, p.thetaLength);
  if (g.type === 'CylinderGeometry') return new T.CylinderGeometry(p.radiusTop, p.radiusBottom, p.height, Math.min(p.radialSegments, 6));
  if (g.type === 'ConeGeometry') return new T.ConeGeometry(p.radius, p.height, Math.min(p.radialSegments, 6));
  if (g.type === 'CapsuleGeometry') return new T.CapsuleGeometry(p.radius, p.height ?? p.length, 2, 6);
  if (g.type === 'TorusGeometry') return new T.TorusGeometry(p.radius, p.tube, 4, 9, p.arc);
  return g;
}
// Push the surface in and out a little, like a hand-rolled lump of clay. Equal points move equally, so no seams open.
function lumpy(g, k) {
  const c = g.clone(), a = c.attributes.position;
  for (let i = 0; i < a.count; i++) {
    const x = a.getX(i), y = a.getY(i), z = a.getZ(i);
    a.setXYZ(i, x + Math.sin(y * 9 + z * 7) * k, y + Math.sin(z * 8 + x * 6) * k, z + Math.sin(x * 9 + y * 7) * k);
  }
  c.computeVertexNormals(); return c;
}

const toon = (T, o, ramp) => new T.MeshToonMaterial({ color: o.color, map: o.map, emissive: o.emissive, emissiveIntensity: o.emissiveIntensity, transparent: o.transparent, alphaTest: o.alphaTest, opacity: o.opacity, depthWrite: o.depthWrite, side: o.side, gradientMap: ramp });
function outline(T, colour, push) {
  const line = new T.MeshBasicMaterial({ color: colour, side: T.BackSide });
  line.onBeforeCompile = (s) => { s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\n transformed += normalize(normal) * ${push.toFixed(5)};`); };
  line.customProgramCacheKey = () => `line${colour}_${push.toFixed(5)}`;
  return line;
}
// Animated people share one skeleton with their outline. Model units differ, so size the line in world units.
function skinned(T, m, art, ramp) {
  if (ramp) m.material = toon(T, m.material, ramp);
  if (!art.line) return;
  // model units per world unit: longest side of the raw mesh against the person's height on screen
  m.updateWorldMatrix(true, false); m.geometry.computeBoundingBox();
  const raw = m.geometry.boundingBox.getSize(new T.Vector3()), seen = new T.Box3().setFromObject(m, true).getSize(new T.Vector3());
  const unit = Math.max(raw.x, raw.y, raw.z) / Math.max(seen.x, seen.y, seen.z);
  const o = new T.SkinnedMesh(m.geometry, outline(T, art.line[0], art.line[1] * 0.45 * unit)); o.bind(m.skeleton, m.bindMatrix); o.frustumCulled = false;
  o.position.copy(m.position); o.quaternion.copy(m.quaternion); o.scale.copy(m.scale); m.parent.add(o);
}

// Swap materials and add outlines. Call once, after every set has been built.
export function dress(THREE, scene, groups, art) {
  T = THREE;
  let ramp;
  if (art.toon) { ramp = new THREE.DataTexture(new Uint8Array(art.toon), art.toon.length, 1, THREE.RedFormat); ramp.minFilter = ramp.magFilter = THREE.NearestFilter; ramp.needsUpdate = true; }
  let line;
  if (art.line) {
    line = new THREE.MeshBasicMaterial({ color: art.line[0], side: THREE.BackSide });
    line.onBeforeCompile = (s) => { s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\n transformed += normalize(normal) * ${art.line[1].toFixed(3)};`); };
  }
  for (const group of groups) {
    const meshes = []; group.traverse((o) => { if (o.isMesh) meshes.push(o); });
    for (const m of meshes) {
      const old = m.material; if (Array.isArray(old)) continue;
      if (m.isSkinnedMesh) { skinned(THREE, m, art, ramp); continue; }
      if (art.facet) m.geometry = facet(THREE, m.geometry);
      if (art.lumpy && m.geometry.type !== 'PlaneGeometry') m.geometry = lumpy(m.geometry, art.lumpy);
      if (ramp && old.isMeshStandardMaterial) m.material = toon(THREE, old, ramp);
      else if (art.gloss !== undefined && old.isMeshStandardMaterial) { old.roughness = art.gloss; old.metalness = art.gloss === 1 ? 0 : old.metalness; }
      if (art.flat && m.material.flatShading === false) { m.material.flatShading = true; m.material.needsUpdate = true; }
      m.geometry.computeBoundingSphere();
      if (line && !old.transparent && m.geometry.boundingSphere.radius > 0.3) { const o = new THREE.Mesh(m.geometry, line); o.raycast = () => {}; m.add(o); }
    }
  }
  if (art.rim) { const rim = new THREE.DirectionalLight(art.rim, 1.6); rim.position.set(30, 8, -20); scene.add(rim); }
}

function random(seed) { return () => (seed = (seed * 16807) % 2147483647) / 2147483647; }

// Draw the rendered 3D frame onto g with the style's filter.
export function paint(g, src, art, t) {
  g.save();
  if (art.pixel) {
    const w = Math.round(W / art.pixel), h = Math.round(H / art.pixel), step = 255 / (art.levels - 1);
    small.width = w; small.height = h; sg.drawImage(src, 0, 0, w, h);
    const d = sg.getImageData(0, 0, w, h);
    for (let i = 0; i < d.data.length; i += 4) for (let k = 0; k < 3; k++) d.data[i + k] = Math.round(d.data[i + k] / step) * step;
    sg.putImageData(d, 0, 0); g.imageSmoothingEnabled = false; g.drawImage(small, 0, 0, W, H);
  } else if (art.sketch) {
    mg.globalCompositeOperation = 'source-over'; mg.filter = 'grayscale(1)'; mg.drawImage(src, 0, 0, 540, 960); mg.filter = 'none';
    mg.globalCompositeOperation = 'difference'; mg.drawImage(mid, 2, 2);
    g.fillStyle = '#000'; g.fillRect(0, 0, W, H); g.filter = 'brightness(3.2) invert(1) contrast(1.3)'; g.drawImage(mid, 0, 0, W, H);
    g.filter = 'none'; g.globalCompositeOperation = 'multiply'; g.fillStyle = '#F4EBD6'; g.fillRect(0, 0, W, H);
    g.globalAlpha = 0.28; g.filter = 'saturate(0.7) brightness(1.25)'; g.drawImage(src, 0, 0);
  } else {
    g.filter = art.filter || 'none'; g.drawImage(src, 0, 0);
    if (art.shift) { g.globalAlpha = 0.3; g.globalCompositeOperation = 'lighten'; g.drawImage(src, art.shift, 0); }
  }
  g.restore();
  if (art.bloom) {
    sg.canvas.width = 270; sg.canvas.height = 480; sg.filter = `blur(6px) brightness(${art.line && art.line[0] === 0x35f0ff ? 1.6 : 1.05})`; sg.drawImage(g.canvas, 0, 0, 270, 480); sg.filter = 'none';
    g.save(); g.globalCompositeOperation = 'screen'; g.globalAlpha = art.bloom; g.drawImage(small, 0, 0, W, H); g.restore();
  }
  g.save();
  if (art.halftone) {
    if (!dots) { const c = canvas(14, 14), d = c.getContext('2d'); d.fillStyle = 'rgba(20,10,40,.22)'; d.beginPath(); d.arc(7, 7, 3.6, 0, 7); d.fill(); dots = g.createPattern(c, 'repeat'); }
    g.fillStyle = dots; g.fillRect(0, 0, W, H);
  }
  if (art.scan) { g.fillStyle = 'rgba(0,0,0,.18)'; for (let y = 0; y < H; y += 8) g.fillRect(0, y, W, 3); g.fillStyle = 'rgba(255,255,255,.07)'; g.fillRect(0, (t * 420) % H, W, 90); }
  if (art.grain) {
    if (!noise) { noise = canvas(256, 256); const n = noise.getContext('2d'), d = n.createImageData(256, 256), r = random(7); for (let i = 0; i < d.data.length; i += 4) { d.data[i] = d.data[i + 1] = d.data[i + 2] = r() * 255; d.data[i + 3] = 34; } n.putImageData(d, 0, 0); }
    const r = random(1 + Math.floor(t * 30)); g.translate(-r() * 256, -r() * 256); g.fillStyle = g.createPattern(noise, 'repeat'); g.fillRect(0, 0, W + 256, H + 256); g.setTransform(1, 0, 0, 1, 0, 0);
  }
  if (art.sparkle) {
    const r = random(11); g.fillStyle = '#fff';
    for (let i = 0; i < 26; i++) { const x = r() * W, y = r() * H * 0.6, s = 18 * Math.max(0, Math.sin(t * 2.4 + r() * 6.3)); g.beginPath(); g.moveTo(x, y - s); g.quadraticCurveTo(x, y, x + s, y); g.quadraticCurveTo(x, y, x, y + s); g.quadraticCurveTo(x, y, x - s, y); g.quadraticCurveTo(x, y, x, y - s); g.fill(); }
  }
  if (art.vignette) { const v = g.createRadialGradient(540, 960, 500, 540, 960, 1250); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, `rgba(0,0,0,${art.vignette})`); g.fillStyle = v; g.fillRect(0, 0, W, H); }
  g.restore();
}
