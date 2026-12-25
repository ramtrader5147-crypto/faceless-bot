// Explainer engine: one 3D world with a "station" per scene, a camera that flies between them,
// labels pinned to objects, info cards and word-highlighted captions. draw(t) is a pure function of time.
import * as THREE from './vendor/three.module.min.js';
import { BUILDERS } from './sets.js';
import { ART, dress, paint } from './art.js';
import { load, tick } from './people.js';

const W = 1080, H = 1920, GAP = 26;
const out = document.getElementById('out'), g = out.getContext('2d');
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const eo = (t) => 1 - (1 - clamp(t)) ** 3, eio = (t) => (t = clamp(t), t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
const back = (t) => { t = clamp(t); return 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2; };

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene();
const sky = document.createElement('canvas'); sky.width = 4; sky.height = 512;
scene.background = new THREE.CanvasTexture(sky); scene.background.colorSpace = THREE.SRGBColorSpace;
const hemi = new THREE.HemisphereLight(0xffffff, 0x8a9a6a, 1.5); scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff0d8, 2.0); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024);
Object.assign(sun.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, far: 60 }); scene.add(sun, sun.target);
const camera = new THREE.PerspectiveCamera(36, W / H, 0.1, 400);
const ground = new THREE.Mesh(new THREE.PlaneGeometry(900, 300), new THREE.MeshLambertMaterial({ color: 0x8CC65A }));
ground.rotation.x = -Math.PI / 2; ground.position.set(120, -0.02, 0); ground.receiveShadow = true; scene.add(ground);

let S, stations = [], art = ART.standard;
// ten looks: sky gradient, ground, light, accent and dark card colour
const STYLES = {
  village:   { sky: ['#5FAEE3', '#CBE8F6', '#F6E7CF'], ground: 0x8CC65A, sun: 2.0, hemi: 1.5, acc: '#FFD43B', dark: '#172033' },
  neon:      { sky: ['#07071F', '#1D1052', '#48206E'], ground: 0x14143A, sun: 1.0, hemi: 0.95, acc: '#00E5FF', dark: '#190B3A' },
  studio:    { sky: ['#F7F8FC', '#E8ECF7', '#D6DDF0'], ground: 0xDFE4F0, sun: 1.6, hemi: 1.7, acc: '#FF8A5B', dark: '#22263A' },
  desert:    { sky: ['#4A2C7A', '#F0795A', '#FFD08A'], ground: 0xE3B070, sun: 2.1, hemi: 1.1, acc: '#FFE27A', dark: '#43203B' },
  classroom: { sky: ['#F3E9D2', '#EADCBB', '#DCC99F'], ground: 0xB98F62, sun: 1.7, hemi: 1.4, acc: '#FFE27A', dark: '#1F3F30' },
  space:     { sky: ['#02030D', '#0B1033', '#232B66'], ground: 0x4A4E6A, sun: 1.8, hemi: 0.9, acc: '#9FE8FF', dark: '#141B45' },
  ocean:     { sky: ['#0E6BA8', '#0A4F86', '#08335E'], ground: 0xD9C58E, sun: 1.6, hemi: 1.3, acc: '#7CF5D4', dark: '#062A4A' },
  snow:      { sky: ['#8FB8DE', '#C9DEF0', '#EEF5FB'], ground: 0xF4F8FC, sun: 1.4, hemi: 1.3, acc: '#8EE3FF', dark: '#1E3A5F' },
  blueprint: { sky: ['#0D3B78', '#125199', '#1B66B5'], ground: 0x114583, sun: 1.6, hemi: 1.4, acc: '#FFE27A', dark: '#082B5C' },
  festival:  { sky: ['#FF9A8B', '#FFC3A0', '#FFE9B0'], ground: 0xC9784A, sun: 1.8, hemi: 1.3, acc: '#FFE14D', dark: '#6A1B4D' },
};
let LOOKS_ = STYLES.village;
const card = (x, y, w, h, fill, r = 34) => { g.fillStyle = fill; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
const text = (s, x, y, size, fill = '#fff', align = 'center', max = 960) => { g.font = `900 ${size}px Inter, "Noto Sans Telugu", sans-serif`; g.textAlign = align; g.textBaseline = 'middle'; g.fillStyle = fill; g.fillText(s, x, y, max); };

function drawCard(c, p, lt) {
  if (!c) return; const a = back((lt - 0.45) / 0.45); if (a <= 0) return;
  g.save(); g.translate(540, 430); g.scale(a, a); g.translate(-540, -430); g.shadowColor = 'rgba(0,0,0,.28)'; g.shadowBlur = 40; g.shadowOffsetY = 14;
  const dark = c.type === 'stat' || c.type === 'title', rows = c.rows || c.steps || [];
  const h = c.type === 'list' ? 130 + rows.length * 92 : c.type === 'flow' ? 330 : 370, top = 230;
  card(80, top, 920, h, dark ? LOOKS_.dark : '#FFFDF7'); g.shadowColor = 'transparent';
  text(c.head, 540, top + 66, 42, dark ? '#B9C4DA' : '#6B6257');
  if (c.type === 'stat' || c.type === 'title') {
    const n = c.count ? c.value.replace(/[\d.]+/, (m) => (+m * eo((lt - 0.6) / 1.1)).toFixed(m.includes('.') ? 1 : 0)) : c.value;
    text(n, 540, top + 195, c.type === 'title' ? 116 : 130, LOOKS_.acc, 'center', 860); text(c.sub || '', 540, top + 310, 40, '#fff', 'center', 860);
  } else if (c.type === 'list') {
    rows.forEach(([l, r, col], i) => { const k = eo((lt - 0.8 - i * 0.55) / 0.35); if (k <= 0) return; g.globalAlpha = k; const y = top + 150 + i * 92;
      card(120, y - 30, 58, 58, col || '#2FA56A', 18); text('✓', 149, y, 40); text(l, 210 + (1 - k) * 60, y, 46, '#1D1B18', 'left', 430); text(r, 950, y, 46, col || '#1D1B18', 'right', 320); g.globalAlpha = 1; });
  } else if (c.type === 'flow') {
    const n = c.steps.length, step = 860 / n;
    c.steps.forEach(([icon, label], i) => { const k = back((lt - 0.8 - i * 0.5) / 0.4); if (k <= 0) return; const x = 110 + step * i + step / 2;
      g.save(); g.translate(x, top + 180); g.scale(k, k); g.fillStyle = ['#FFD43B', '#6FD3C1', '#FF9F7A', '#B9A2FF', '#8FCB6B'][i % 5]; g.beginPath(); g.arc(0, 0, 66, 0, 7); g.fill(); text(icon, 0, 4, 46, '#172033'); g.restore();
      text(label, x, top + 285, 34, '#1D1B18', 'center', step - 8); if (i < n - 1) text('➜', x + step / 2, top + 180, 36, '#9A9286'); });
  }
  g.restore();
}
function drawLabels(st, lt) {
  (st.labels || []).forEach(([pos, name], i) => {
    const k = back((lt - 1.0 - i * 0.35) / 0.35); if (k <= 0) return;
    const v = new THREE.Vector3(...pos).add(st.origin).project(camera); if (v.z > 1) return;
    const x = (v.x + 1) / 2 * W, y = (1 - v.y) / 2 * H; g.save(); g.translate(x, y); g.scale(k, k);
    g.strokeStyle = '#fff'; g.lineWidth = 5; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, -64); g.stroke(); g.fillStyle = '#FFD43B'; g.beginPath(); g.arc(0, 0, 11, 0, 7); g.fill();
    g.font = '900 36px Inter'; const w = g.measureText(name).width + 44; card(-w / 2, -126, w, 64, '#172033', 16); text(name, 0, -93, 36); g.restore();
  });
}
function drawCaption(line, t) {
  const words = line.cap.split(' '), groups = [];
  for (let i = 0; i < words.length; i += 3) groups.push(words.slice(i, i + 3));
  const total = line.cap.length; let at = line.start, chosen = null, idx = 0;
  for (const gr of groups) { const d = (line.end - line.start) * gr.join(' ').length / total; if (t >= at) { chosen = gr; idx = clamp(Math.floor((t - at) / d * gr.length), 0, gr.length - 1); } at += d; }
  if (!chosen || t > line.end + 0.3) return;
  g.font = '900 68px Inter, "Noto Sans Telugu", sans-serif'; const gapw = 22, ws = chosen.map((w) => g.measureText(w).width), sum = ws.reduce((a, b) => a + b, 0) + gapw * (ws.length - 1);
  const sc = Math.min(1, 980 / sum); g.save(); g.translate(540, 1480); g.scale(sc, sc); let x = -sum / 2; g.textAlign = 'left'; g.textBaseline = 'middle'; g.lineJoin = 'round';
  chosen.forEach((w, i) => { g.lineWidth = 16; g.strokeStyle = '#141414'; g.strokeText(w, x, 0); g.fillStyle = i === idx ? LOOKS_.acc : '#fff'; g.fillText(w, x, 0); x += ws[i] + gapw; });
  g.restore();
}
function brand() {
  card(770, 60, 260, 86, 'rgba(23,32,51,.92)', 24); g.fillStyle = '#FFD43B'; g.beginPath(); g.arc(814, 103, 24, 0, 7); g.fill(); text('P', 814, 105, 32, '#172033'); text(S.brand, 850, 105, 36, '#fff', 'left', 170);
}

window.draw = (t) => {
  let i = S.scenes.length - 1; while (i > 0 && S.scenes[i].at > t) i--;
  const sc = S.scenes[i], st = stations[i], lt = t - sc.at, dur = sc.until - sc.at;
  stations.forEach((s, k) => { s.group.visible = Math.abs(k - i) <= 1; });
  st.update(lt, dur, t);
  tick(lt, t);
  const fly = eio(lt / 1.0), from = i ? stations[i - 1] : st;
  const pose = (s, p) => ({ pos: new THREE.Vector3(Math.sin(-0.25 + 0.5 * p) * s.dist, s.height, Math.cos(-0.25 + 0.5 * p) * s.dist * (1 - 0.08 * p)).add(s.origin), look: new THREE.Vector3(0, s.look, 0).add(s.origin) });
  const a = pose(from, 1), b = pose(st, lt / dur), pos = a.pos.lerp(b.pos, i ? fly : 1), look = a.look.lerp(b.look, i ? fly : 1);
  if (i) pos.y += Math.sin(Math.PI * fly) * 3;
  camera.position.copy(pos); camera.lookAt(look);
  sun.position.set(look.x - 8, 16, 10); sun.target.position.set(look.x, 0, 0);
  renderer.render(scene, camera);
  paint(g, renderer.domElement, art, t);
  drawLabels(st, lt); drawCard(sc.card, i, lt); if (sc.line) drawCaption(sc.line, t); brand();
  card(0, 0, W * t / S.duration, 12, LOOKS_.acc, 0);
};
window.frame = (t) => { window.draw(t); return out.toDataURL('image/jpeg', 0.92); };

(async () => {
  try {
    S = await (await fetch('storyboard.json', { cache: 'no-store' })).json();
    art = ART[S.render] || ART.standard;
    LOOKS_ = STYLES[S.style] || STYLES.village;
    if (art.night) LOOKS_ = { ...LOOKS_, sky: STYLES.neon.sky, ground: STYLES.neon.ground, acc: STYLES.neon.acc, dark: STYLES.neon.dark };
    sun.shadow.normalBias = 0.04;
    { const c = sky.getContext('2d'), gr = c.createLinearGradient(0, 0, 0, 512); LOOKS_.sky.forEach((col, i) => gr.addColorStop(i / 2, col)); c.fillStyle = gr; c.fillRect(0, 0, 4, 512); scene.background.needsUpdate = true; }
    ground.material.color.setHex(LOOKS_.ground); sun.intensity = LOOKS_.sun; hemi.intensity = LOOKS_.hemi;
    await document.fonts.load('900 60px Inter'); await document.fonts.load('900 60px "Noto Sans Telugu"', 'తె');
    await load(THREE, S.character);
    stations = S.scenes.map((sc, i) => { const group = new THREE.Group(); group.position.x = i * GAP; scene.add(group);
      const made = (BUILDERS[sc.set] || BUILDERS.presenter)(THREE, group, sc, { style: S.style, character: S.character }); return { dist: 23, height: 7.4, look: 3.1, ...made, group, origin: group.position }; });
    dress(THREE, scene, [...stations.map((s) => s.group), ground], art);
    window.ready = true;
  } catch (e) { window.bootError = String(e.stack || e); }
})();
