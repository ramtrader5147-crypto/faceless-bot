// Auto Cards: topic-agnostic scenes (hero, x-ray, big number, icon, bars, myth/fact, list, warning, quote).
// Every renderer is a pure function of time: R.<type>(v, lt, d, t, X) with X = { th, hit, i, n }.
// `v` is the line's "vis" object written by the director (scripts/director.py), so no per-video code is needed.
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, TAU, rr, circle, ell, line, fillAll, bigText } from './lib.js';
import * as K from './kit.js';
import { LOOK } from './style.js';

export const THEMES = {
  pop: { bg: '#F4F1EA', bg2: '#E4DCCB', text: '#1A1A1E', acc: '#FFD43B', acc2: '#3A7BD5', card: '#FFFFFF', dark: false },
  noir: { bg: '#0E1A2B', bg2: '#0B2238', text: '#FFFFFF', acc: '#4FD1E8', acc2: '#FFD43B', card: '#16304D', dark: true },
  sunset: { bg: '#2A1740', bg2: '#3B2158', text: '#FFFFFF', acc: '#FF8A5B', acc2: '#FFD43B', card: '#4A2A6B', dark: true },
};

// ───────── backgrounds ─────────
/** flat bg + a few big soft shapes drifting (flat tones only). variant changes the layout so cuts feel different */
export function backdrop(th, t, variant = 0) {
  if (LOOK.pack) { LOOK.pack.back(t, variant); return; }
  fillAll(th.bg);
  ctx.save(); ctx.globalAlpha = th.dark ? 0.55 : 0.8;
  for (let k = 0; k < 4; k++) {
    const r = 220 + rnd(variant * 7 + k) * 260, x = rnd(variant * 3 + k + 1) * W + Math.sin(t * 0.5 + k) * 40, y = 200 + rnd(variant * 5 + k + 2) * 1100 + Math.cos(t * 0.4 + k) * 40;
    circle(x, y, r, th.bg2);
  }
  ctx.restore();
}
function floorBand(th) { ctx.fillStyle = th.bg2; ctx.fillRect(-300, 1560, W + 600, 700); }

// ───────── icons (flat, ink outline, ~±200 units at s = 1) ─────────
const P = (fill, lw = 12) => { ctx.fillStyle = fill; ctx.fill(); if (lw) { ctx.lineWidth = lw; ctx.strokeStyle = C.ink; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke(); } };
const arc = (x, y, r, a = 0, b = TAU) => { ctx.beginPath(); ctx.arc(x, y, r, a, b); };
const poly = (pts) => { ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); };
const star = (cx, cy, R, r, n = 5, rot = -Math.PI / 2) => poly(Array.from({ length: n * 2 }, (_, i) => { const a = rot + i * Math.PI / n, q = i % 2 ? r : R; return [cx + Math.cos(a) * q, cy + Math.sin(a) * q]; }));
const txt = (s, x, y, size, fill = C.ink) => { ctx.fillStyle = fill; ctx.font = `900 ${size}px Inter`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(s, x, y); };

const ICON = {
  clock(t) { arc(0, 0, 190); P(C.white, 14); arc(0, 0, 150); ctx.lineWidth = 6; ctx.strokeStyle = '#D8D2C4'; ctx.stroke();
    for (let k = 0; k < 12; k++) { const a = k * TAU / 12; line([[Math.cos(a) * 130, Math.sin(a) * 130], [Math.cos(a) * 150, Math.sin(a) * 150]], C.ink, 8); }
    const a1 = t * 1.2 - Math.PI / 2, a2 = a1 * 12 / 5; line([[0, 0], [Math.cos(a1) * 100, Math.sin(a1) * 100]], C.ink, 18); line([[0, 0], [Math.cos(a2) * 140, Math.sin(a2) * 140]], C.red, 10); circle(0, 0, 16, C.ink); },
  calendar() { rr(-170, -170, 340, 350, 30); P(C.white, 12); rr(-170, -170, 340, 100, [30, 30, 0, 0]); P(C.red, 12); for (const x of [-80, 80]) { rr(x - 12, -205, 24, 70, 12); P(C.ink, 0); }
    for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) { rr(-130 + c * 70, -40 + r * 66, 48, 40, 8); ctx.fillStyle = (r * 4 + c === 6) ? C.red : '#D8D2C4'; ctx.fill(); } },
  heart(t) { const b = 1 + Math.max(0, Math.sin(t * 7)) * 0.1; ctx.save(); ctx.scale(b, b); ctx.beginPath(); ctx.moveTo(0, 170); ctx.bezierCurveTo(-260, -10, -170, -190, 0, -70); ctx.bezierCurveTo(170, -190, 260, -10, 0, 170); P(C.red, 14); ell(-85, -60, 34, 22, '#F2707E', -0.6); ctx.restore(); },
  brain() { for (const [x, y, r] of [[-70, -40, 100], [70, -40, 100], [-90, 50, 80], [90, 50, 80], [0, 70, 85]]) { arc(x, y, r); P(C.pink, 0); }
    for (const [x, y, r] of [[-70, -40, 100], [70, -40, 100], [-90, 50, 80], [90, 50, 80], [0, 70, 85]]) { arc(x, y, r); ctx.lineWidth = 12; ctx.strokeStyle = C.ink; ctx.stroke(); }
    for (const [x, y, r] of [[-70, -40, 94], [70, -40, 94], [-90, 50, 74], [90, 50, 74], [0, 70, 79]]) { arc(x, y, r); ctx.fillStyle = C.pink; ctx.fill(); }
    ctx.lineWidth = 9; ctx.strokeStyle = C.pinkDark; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(0, -120); ctx.quadraticCurveTo(-30, 0, 0, 130); ctx.moveTo(-90, -30); ctx.quadraticCurveTo(-40, 0, -70, 60); ctx.moveTo(90, -30); ctx.quadraticCurveTo(40, 0, 70, 60); ctx.stroke(); },
  moon(t) { arc(0, 0, 170); P('#FFE9A8', 14); arc(60, -40, 150); ctx.save(); ctx.globalCompositeOperation = 'destination-out'; ctx.fill(); ctx.restore();
    for (const [x, y, s] of [[110, -120, 22], [170, 20, 14], [90, 120, 18]]) { star(x, y, s * (1 + Math.sin(t * 4 + x) * 0.2), s * 0.45, 4, 0); P(C.acc2 === '#FFD43B' ? C.acc2 : '#FFD43B', 6); } },
  sun(t) { for (let k = 0; k < 12; k++) { const a = k * TAU / 12 + t * 0.4; line([[Math.cos(a) * 150, Math.sin(a) * 150], [Math.cos(a) * 210, Math.sin(a) * 210]], C.ink, 30); line([[Math.cos(a) * 150, Math.sin(a) * 150], [Math.cos(a) * 210, Math.sin(a) * 210]], '#FFB938', 18); }
    arc(0, 0, 125); P('#FFD43B', 14); },
  fire(t) { const w = Math.sin(t * 9) * 8; ctx.beginPath(); ctx.moveTo(0, 190); ctx.bezierCurveTo(-190, 150, -170, -30, -30 + w, -200); ctx.bezierCurveTo(-20, -90, 40, -90, 70, -20); ctx.bezierCurveTo(90, -60, 110, -100, 100, -130); ctx.bezierCurveTo(200, -30, 200, 150, 0, 190); P('#FF8A3D', 14);
    ctx.beginPath(); ctx.moveTo(0, 175); ctx.bezierCurveTo(-100, 150, -90, 40, 0, -40 + w); ctx.bezierCurveTo(100, 40, 100, 150, 0, 175); P('#FFD43B', 0); },
  drop(t) { ctx.beginPath(); ctx.moveTo(0, -200); ctx.bezierCurveTo(60, -90, 160, 10, 160, 80); ctx.bezierCurveTo(160, 160, 90, 200, 0, 200); ctx.bezierCurveTo(-90, 200, -160, 160, -160, 80); ctx.bezierCurveTo(-160, 10, -60, -90, 0, -200); P('#4AA8F0', 14); ell(-70, 80, 22, 46, '#A9D8FA', 0.3); },
  bolt() { poly([[30, -210], [-130, 30], [-10, 30], [-50, 210], [140, -50], [10, -50]]); P('#FFD43B', 14); },
  globe(t) { arc(0, 0, 180); P('#4AA8F0', 14); ctx.save(); arc(0, 0, 174); ctx.clip();
    for (const [x, y, rx, ry] of [[-60, -50, 70, 50], [60, 40, 55, 75], [-20, 110, 40, 30], [110, -70, 40, 28]]) ell(x + Math.sin(t) * 10, y, rx, ry, C.leaf, 0.3); ctx.restore();
    ctx.lineWidth = 6; ctx.strokeStyle = C.ink; ctx.globalAlpha = 0.35; ctx.beginPath(); ctx.ellipse(0, 0, 80, 178, 0, 0, TAU); ctx.moveTo(-178, 0); ctx.lineTo(178, 0); ctx.stroke(); ctx.globalAlpha = 1; },
  money() { arc(0, 0, 180); P('#FFD43B', 14); arc(0, 0, 138); ctx.lineWidth = 8; ctx.strokeStyle = '#D9A614'; ctx.stroke(); txt('$', 0, 8, 210); },
  lock() { ctx.lineWidth = 40; ctx.strokeStyle = C.ink; ctx.beginPath(); ctx.arc(0, -60, 90, Math.PI, 0); ctx.lineTo(90, -20); ctx.moveTo(-90, -60); ctx.lineTo(-90, -20); ctx.stroke(); ctx.lineWidth = 20; ctx.strokeStyle = '#C9C2B5'; ctx.stroke();
    rr(-140, -30, 280, 220, 36); P('#FFB938', 14); circle(0, 60, 28, C.ink); rr(-10, 70, 20, 60, 8); P(C.ink, 0); },
  star(t) { star(0, 10, 200 * (1 + Math.sin(t * 5) * 0.03), 90); P('#FFD43B', 14); },
  rocket(t) { const f = 1 + Math.sin(t * 25) * 0.15; ctx.save(); ctx.rotate(0.6);
    ctx.beginPath(); ctx.moveTo(0, 130); ctx.quadraticCurveTo(-50, 200 * f, 0, 260 * f); ctx.quadraticCurveTo(50, 200 * f, 0, 130); P('#FF8A3D', 10);
    poly([[-80, 40], [-150, 150], [-60, 110]]); P(C.red, 12); poly([[80, 40], [150, 150], [60, 110]]); P(C.red, 12);
    ctx.beginPath(); ctx.moveTo(0, -220); ctx.bezierCurveTo(110, -120, 100, 40, 70, 130); ctx.lineTo(-70, 130); ctx.bezierCurveTo(-100, 40, -110, -120, 0, -220); P(C.white, 14); arc(0, -50, 42); P('#4AA8F0', 10); ctx.restore(); },
  leaf() { ctx.save(); ctx.rotate(-0.5); ctx.beginPath(); ctx.moveTo(0, -210); ctx.bezierCurveTo(190, -80, 160, 120, 0, 200); ctx.bezierCurveTo(-160, 120, -190, -80, 0, -210); P(C.leaf, 14); line([[0, -170], [0, 230]], C.ink, 10); for (const y of [-80, 0, 80]) { line([[0, y], [70, y - 50]], C.ink, 7); line([[0, y], [-70, y - 50]], C.ink, 7); } ctx.restore(); },
  bulb(t) { for (let k = 0; k < 7; k++) { const a = -Math.PI + (k + 0.5) * Math.PI / 7; line([[Math.cos(a) * 215, -50 + Math.sin(a) * 215], [Math.cos(a) * 255, -50 + Math.sin(a) * 255]], '#FFB938', 14 + Math.sin(t * 6 + k) * 3); }
    arc(0, -50, 150); P('#FFE27A', 14); rr(-60, 85, 120, 50, 12); P('#C9C2B5', 12); rr(-45, 135, 90, 40, 14); P('#8A8478', 12);
    ctx.lineWidth = 9; ctx.strokeStyle = C.ink; ctx.beginPath(); ctx.moveTo(-40, 85); ctx.quadraticCurveTo(-40, -10, 0, -10); ctx.quadraticCurveTo(40, -10, 40, 85); ctx.stroke(); },
  eye(t) { ctx.beginPath(); ctx.moveTo(-210, 0); ctx.quadraticCurveTo(0, -200, 210, 0); ctx.quadraticCurveTo(0, 200, -210, 0); P(C.white, 14); const lx = Math.sin(t * 1.6) * 28; arc(lx, 0, 85); P(C.acc2 === '#FFD43B' ? '#3A7BD5' : C.acc2, 10); circle(lx, 0, 40, C.ink); circle(lx - 22, -24, 14, C.white); },
  house() { rr(-150, -30, 300, 220, 14); P('#F2C46B', 14); poly([[-200, -20], [0, -190], [200, -20]]); P(C.red, 14); rr(-40, 70, 80, 120, 10); P('#8A5A3C', 10); rr(70, 20, 60, 60, 8); P('#BFE3F2', 10); },
  car() { rr(-210, -10, 420, 130, 40); P('#3A7BD5', 14); poly([[-120, -10], [-70, -100], [80, -100], [140, -10]]); P('#3A7BD5', 14); poly([[-90, -20], [-55, -80], [10, -80], [10, -20]]); P('#BFE3F2', 8); poly([[30, -20], [30, -80], [70, -80], [105, -20]]); P('#BFE3F2', 8);
    for (const x of [-120, 120]) { circle(x, 120, 52, C.ink); circle(x, 120, 22, '#C9C2B5'); } },
  phone() { rr(-105, -200, 210, 400, 38); P(C.ink, 0); rr(-90, -180, 180, 360, 26); P('#4AA8F0', 0); circle(-30, -70, 36, C.white); circle(40, 20, 28, C.acc2 === '#FFD43B' ? '#FFD43B' : '#FFD43B'); rr(-62, 80, 124, 28, 14); ctx.fillStyle = C.white; ctx.fill(); rr(-30, -196, 60, 10, 5); ctx.fillStyle = '#333'; ctx.fill(); },
  trophy() { ctx.beginPath(); ctx.moveTo(-110, -170); ctx.lineTo(110, -170); ctx.bezierCurveTo(110, 10, 60, 60, 0, 70); ctx.bezierCurveTo(-60, 60, -110, 10, -110, -170); P('#FFD43B', 14);
    ctx.lineWidth = 22; ctx.strokeStyle = C.ink; ctx.beginPath(); ctx.arc(-120, -110, 50, Math.PI * 0.5, Math.PI * 1.5); ctx.moveTo(120, -60); ctx.arc(120, -110, 50, Math.PI * 1.5, Math.PI * 0.5); ctx.stroke();
    rr(-24, 70, 48, 70, 6); P('#FFB938', 12); rr(-90, 140, 180, 50, 14); P('#8A5A3C', 12); star(0, -70, 50, 22); ctx.fillStyle = C.white; ctx.fill(); },
  book() { ctx.beginPath(); ctx.moveTo(0, -130); ctx.quadraticCurveTo(-120, -170, -200, -130); ctx.lineTo(-200, 140); ctx.quadraticCurveTo(-120, 100, 0, 150); ctx.closePath(); P(C.white, 14);
    ctx.beginPath(); ctx.moveTo(0, -130); ctx.quadraticCurveTo(120, -170, 200, -130); ctx.lineTo(200, 140); ctx.quadraticCurveTo(120, 100, 0, 150); ctx.closePath(); P('#F4F1EA', 14);
    for (const y of [-60, -10, 40]) { line([[-160, y], [-40, y + 12]], '#C9C2B5', 8); line([[40, y + 12], [160, y]], '#C9C2B5', 8); } },
  shield() { ctx.beginPath(); ctx.moveTo(0, -200); ctx.lineTo(160, -140); ctx.bezierCurveTo(160, 70, 110, 150, 0, 210); ctx.bezierCurveTo(-110, 150, -160, 70, -160, -140); ctx.closePath(); P('#3A7BD5', 14); line([[-70, 0], [-20, 55], [80, -60]], C.white, 28); },
  magnifier(t) { const o = Math.sin(t * 2) * 14; ctx.save(); ctx.translate(o, 0); arc(-30, -30, 130); P('#BFE3F2', 16); ell(-70, -75, 36, 20, C.white, -0.7); line([[62, 62], [185, 185]], C.ink, 52); line([[62, 62], [185, 185]], '#8A5A3C', 32); ctx.restore(); },
  chart(t) { const g = eo(seg(t % 4, 0, 0.8)); for (const [i, h, c] of [[0, 90, '#4AA8F0'], [1, 160, '#4AA8F0'], [2, 250, C.leaf]]) { rr(-170 + i * 125, 170 - h * g, 100, h * g, 10); P(c, 12); }
    line([[-190, 60], [-60, -20], [20, 20], [170, -150]], C.red, 22); poly([[205, -185], [120, -160], [175, -100]]); P(C.red, 8); },
  people() { for (const [x, s, c] of [[-100, 0.85, '#3A7BD5'], [100, 0.85, '#E85D75'], [0, 1, C.leaf]]) { ctx.save(); ctx.translate(x, 0); ctx.scale(s, s); circle(0, -100, 62, C.skin); ctx.lineWidth = 12; arc(0, -100, 62); ctx.strokeStyle = C.ink; ctx.stroke(); ctx.beginPath(); ctx.moveTo(-95, 190); ctx.quadraticCurveTo(-95, 0, 0, 0); ctx.quadraticCurveTo(95, 0, 95, 190); ctx.closePath(); P(c, 12); ctx.restore(); } },
  apple() { arc(-45, 20, 120); P(C.red, 0); arc(45, 20, 120); P(C.red, 0); ctx.lineWidth = 14; ctx.strokeStyle = C.ink; ctx.beginPath(); ctx.arc(-45, 20, 120, Math.PI * 0.55, Math.PI * 1.5); ctx.arc(45, 20, 120, Math.PI * 1.5, Math.PI * 0.45); ctx.stroke();
    ell(-70, -10, 24, 44, '#F2707E', 0.4); line([[0, -90], [14, -170]], '#5A4030', 16); ctx.save(); ctx.translate(14, -150); ctx.rotate(-0.5); ell(50, 0, 60, 26, C.leaf); ctx.restore(); },
  cloud(t) { ctx.beginPath(); for (const [x, y, r] of [[-100, 40, 80], [0, -20, 110], [110, 30, 85], [20, 70, 80]]) { ctx.moveTo(x + r, y); ctx.arc(x, y, r, 0, TAU); } P(C.white, 0);
    for (const [x, y, r] of [[-100, 40, 80], [0, -20, 110], [110, 30, 85], [20, 70, 80]]) { arc(x, y, r); ctx.lineWidth = 12; ctx.strokeStyle = C.ink; ctx.stroke(); }
    for (const [x, y, r] of [[-100, 40, 74], [0, -20, 104], [110, 30, 79], [20, 70, 74]]) { arc(x, y, r); ctx.fillStyle = C.white; ctx.fill(); }
    for (let k = 0; k < 3; k++) { const y = 150 + ((t * 160 + k * 55) % 120); line([[-60 + k * 60, y], [-72 + k * 60, y + 36]], '#4AA8F0', 12); } },
  question(t) { const b = 1 + Math.sin(t * 5) * 0.04; ctx.save(); ctx.scale(b, b); circle(0, 0, 185, '#3A7BD5'); arc(0, 0, 185); ctx.lineWidth = 14; ctx.strokeStyle = C.ink; ctx.stroke(); txt('?', 0, 14, 300, C.white); ctx.restore(); },
};
export const ICON_NAMES = Object.keys(ICON);

/** draw an icon centred at x, y with scale s */
export function icon(name, x, y, s, t = 0) {
  const f = ICON[name] || ICON.question;
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s); f(t); ctx.restore();
}

// ───────── text helpers ─────────
/** wrap + auto-size a phrase into a box; draws outlined bold text centred at (x, y) */
function fitText(text, x, y, maxW, maxSize, fill, minSize = 70, sc = 1) {
  ctx.save(); ctx.font = `900 ${maxSize}px Inter`;
  const words = String(text).split(/\s+/); let size = maxSize, rows = [words.join(' ')];
  for (; size >= minSize; size -= 8) {
    ctx.font = `900 ${size}px Inter`; rows = []; let cur = '';
    for (const w of words) { const nx = cur ? cur + ' ' + w : w; if (ctx.measureText(nx).width > maxW && cur) { rows.push(cur); cur = w; } else cur = nx; }
    rows.push(cur); if (rows.length <= 3 && rows.every((r) => ctx.measureText(r).width <= maxW)) break;
  }
  ctx.restore();
  const lh = size * 1.05, y0 = y - (rows.length - 1) * lh / 2;
  rows.forEach((r, k) => bigText(r, x, y0 + k * lh, size, fill, 0, sc));
  return { rows, size };
}
const pop = (lt, a = 0, dur = 0.35) => eob(seg(lt, a, a + dur));
const shadowBlob = (x, y, w) => { ctx.save(); ctx.globalAlpha = 0.18; ell(x, y, w, w * 0.16, '#000'); ctx.restore(); };
const orbit = (th, t, cx, cy, R, n = 6) => { for (let k = 0; k < n; k++) { const a = t * 0.9 + k * TAU / n, r = R * (1 + 0.06 * Math.sin(t * 2 + k)); const c = [th.acc, th.acc2, C.white][k % 3]; circle(cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.78, 10 + (k % 3) * 5, c); } };

// ───────── scene renderers ─────────
const MOODS = {
  shock: { eyes: 'wide', mouth: 'o', brow: 1, arm: K.ARM.down }, smirk: { eyes: 'n', mouth: 'smirk', brow: 0.3, arm: K.ARM.hip },
  point: { eyes: 'n', mouth: 'grin', brow: 0.2, arm: K.ARM.point, finger: 0 }, wave: { eyes: 'n', mouth: 'grin', brow: 0.4, arm: K.ARM.wave },
  grin: { eyes: 'n', mouth: 'grin', brow: 0.2, arm: K.ARM.hip }, think: { eyes: 'n', mouth: 'flat', brow: 0.6, arm: K.ARM.mouth },
};
export const R = {
  hero(v, lt, d, t, X) {
    const th = X.th; backdrop(th, t, X.i); floorBand(th);
    const m = MOODS[v.mood] || MOODS.grin, hitT = X.hit;
    const react = lt > hitT ? 1 : 0, bob = Math.sin(lt * 3) * 6;
    const arm = m.arm === K.ARM.point || m.arm === K.ARM.wave ? K.armPose(K.ARM.down, m.arm, eio(seg(lt, 0.05, 0.4))) : m.arm;
    const shake = v.mood === 'shock' && react ? Math.sin(lt * 70) * 6 * Math.max(0, 1 - (lt - hitT) * 2) : 0;
    shadowBlob(540, 1530, 230);
    K.man({ x: 540 + shake, y: 1170 + bob, s: 1.55, arm, finger: m.finger != null ? Math.sin(lt * 11) * 0.35 : null, eyes: v.mood === 'shock' && !react ? 'n' : m.eyes, mouth: v.mood === 'shock' && !react ? 'smile' : m.mouth, brow: v.mood === 'shock' && !react ? 0 : m.brow, look: v.mood === 'think' ? Math.sin(lt * 1.5) * 0.4 : 0 });
    if (v.mood === 'shock') K.shockLines(540, 625, 300, react ? clamp((lt - hitT) * 5) : 0);
    if (v.mood === 'think') for (let k = 0; k < 3; k++) circle(780 + k * 55, 520 - k * 55 - Math.sin(lt * 4 + k) * 5, 14 + k * 8, th.card);
    if (v.mood === 'wave' || v.mood === 'point') { orbit(th, t, 540, 800, 420, 5); }
    if (v.label) K.pill(String(v.label).toUpperCase(), 540, 330, 62, th.acc, C.ink, pop(lt, 0.25));
  },
  xray(v, lt, d, t, X) {
    K.xray(t); const beat = Math.max(0, Math.sin(lt * 7)) * 0.9;
    K.man({ x: 540, y: 1120, s: 1.5, xray: true, mouth: 'o', eyes: 'wide', brow: 0.8, pulse: beat });
    K.pill(String(v.label || 'INSIDE YOUR BODY').toUpperCase(), 540, 300, 64, X.th.acc, C.ink, pop(lt, 0.2));
    K.arrow(160, 800, 220, 0, 0); // reserved
  },
  big(v, lt, d, t, X) {
    const th = X.th; backdrop(th, t, X.i);
    const p = eo(seg(lt, 0.05, 0.9)), val = v.value == null ? null : v.value * p;
    const shown = val == null ? String(v.text || '') : (v.dec ? val.toFixed(v.dec) : Math.round(val).toLocaleString('en-US'));
    const s = (v.pre || '') + shown + (v.suf || ''), sc = pop(lt, 0, 0.45);
    if (v.ring != null) { // percent ring
      ctx.save(); ctx.translate(540, 720); ctx.lineCap = 'round'; ctx.lineWidth = 64; ctx.strokeStyle = th.bg2; arc(0, 0, 330); ctx.stroke();
      ctx.strokeStyle = th.acc; ctx.beginPath(); ctx.arc(0, 0, 330, -Math.PI / 2, -Math.PI / 2 + TAU * clamp(v.ring / 100) * p); ctx.stroke(); ctx.restore();
    }
    ctx.save(); ctx.font = '900 400px Inter'; const w400 = ctx.measureText(s).width; ctx.restore();
    const size = Math.min(430, 400 * 880 / Math.max(1, w400)); bigText(s, 540, 720, size, th.acc, -0.04 * (1 - p), sc);
    if (v.label) K.pill(String(v.label).toUpperCase(), 540, 720 + size * 0.62 + 70, 74, th.dark ? C.white : C.ink, th.dark ? C.ink : C.white, pop(lt, 0.45));
    if (v.icon) icon(v.icon, 190, 330, 0.5 + 0.04 * Math.sin(t * 3), t);
  },
  icon(v, lt, d, t, X) {
    const th = X.th; backdrop(th, t, X.i); const sc = pop(lt, 0, 0.5);
    orbit(th, t, 540, 700, 380, 7); shadowBlob(540, 1010, 190 * sc);
    icon(v.icon, 540, 700 + Math.sin(lt * 2.5) * 12, 2.0 * Math.max(0.01, sc), t);
    if (v.label) K.pill(String(v.label).toUpperCase(), 540, 1090, 76, th.acc, C.ink, pop(lt, 0.35));
  },
  bars(v, lt, d, t, X) {
    const th = X.th; backdrop(th, t, X.i); const it = v.items, mx = Math.max(...it.map((o) => o.value)), n = it.length, bw = Math.min(260, 760 / n - 30), gap = 40;
    const x0 = 540 - (n * bw + (n - 1) * gap) / 2, base = 1130, maxH = 700;
    ctx.fillStyle = th.dark ? '#FFFFFF' : C.ink; ctx.globalAlpha = 0.25; ctx.fillRect(x0 - 40, base, n * bw + (n - 1) * gap + 80, 10); ctx.globalAlpha = 1;
    it.forEach((o, k) => {
      const g = eob(seg(lt, 0.1 + k * 0.18, 0.75 + k * 0.18)), h = Math.max(6, maxH * (o.value / mx) * clamp(g, 0, 1.08)), x = x0 + k * (bw + gap);
      rr(x, base - h, bw, h, 20); ctx.fillStyle = o.value === mx ? th.acc : th.acc2; ctx.fill(); ctx.lineWidth = 12; ctx.strokeStyle = C.ink; ctx.stroke();
      const lab = (v.pre || '') + (v.dec ? (o.value * clamp(g)).toFixed(v.dec) : Math.round(o.value * clamp(g)).toLocaleString('en-US')) + (v.suf || '');
      bigText(lab, x + bw / 2, base - h - 55, Math.min(100, 330 / Math.max(2, lab.length * 0.6)), th.dark ? C.white : C.white, 0, 1);
      K.pill(String(o.label).toUpperCase().slice(0, 12), x + bw / 2, base + 80, 46, th.dark ? C.white : C.ink, th.dark ? C.ink : C.white, pop(lt, 0.3 + k * 0.18));
    });
  },
  myth(v, lt, d, t, X) {
    const th = X.th, fact = v.kind === 'fact'; backdrop(th, t, X.i);
    const sc = pop(lt, 0, 0.4); rr(540 - 440 * sc, 330, 880 * sc, 780, 60); ctx.fillStyle = th.card; ctx.fill(); ctx.lineWidth = 14; ctx.strokeStyle = C.ink; ctx.stroke();
    K.pill(fact ? 'FACT' : 'MYTH', 540, 330, 66, fact ? C.leaf : C.red, C.white, pop(lt, 0.15));
    fitText(v.text || '', 540, 620, 760, 130, C.white, 72, sc);
    const hs = X.hit; if (lt > hs) {
      const p = eo(seg(lt, hs, hs + 0.22));
      if (fact) { ctx.save(); ctx.translate(540, 930); ctx.scale(lerp(2, 1, p), lerp(2, 1, p)); ctx.globalAlpha = p; line([[-120, 0], [-40, 80], [130, -90]], C.ink, 66); line([[-120, 0], [-40, 80], [130, -90]], C.leaf, 44); ctx.restore(); }
      else K.redX(540, 940, lerp(0.9, 0.52, p), p);
    }
  },
  warn(v, lt, d, t, X) {
    const th = X.th; fillAll('#4A0F18'); ctx.save(); ctx.globalAlpha = 0.5; for (let k = 0; k < 6; k++) circle(rnd(k) * W, 200 + rnd(k + 8) * 1000 + Math.sin(t + k) * 30, 160 + rnd(k + 3) * 150, '#6B1623'); ctx.restore();
    const sh = lt < 0.5 ? Math.sin(lt * 60) * 8 * (1 - lt * 2) : 0, pulse = 1 + Math.max(0, Math.sin(lt * 6)) * 0.05;
    K.warning(540 + sh, 620, 1.55 * pop(lt, 0, 0.4) * pulse);
    if (v.label) K.pill(String(v.label).toUpperCase(), 540, 1070, 76, C.yellow, C.ink, pop(lt, 0.3));
  },
  list(v, lt, d, t, X) {
    const th = X.th; backdrop(th, t, X.i); const n = v.items.length;
    v.items.forEach((s, k) => {
      const a = (X.itemT && X.itemT[k] != null ? X.itemT[k] : (0.2 + k * (d - 0.3) / (n + 0.5))), p = pop(lt, a, 0.4), y = 480 + k * 230;
      if (p <= 0) return; ctx.save(); ctx.translate(540, y); ctx.scale(p, p);
      rr(-440, -90, 880, 180, 50); ctx.fillStyle = th.card; ctx.fill(); ctx.lineWidth = 12; ctx.strokeStyle = C.ink; ctx.stroke();
      circle(-340, 0, 54, C.leaf); ctx.lineWidth = 12; arc(-340, 0, 54); ctx.stroke(); line([[-366, 2], [-346, 24], [-312, -18]], C.white, 16);
      ctx.save(); ctx.beginPath(); ctx.rect(-270, -90, 690, 180); ctx.clip(); fitText(s.toUpperCase(), 75, 0, 640, 66, C.white, 44); ctx.restore(); ctx.restore();
    });
  },
  quote(v, lt, d, t, X) {
    const th = X.th; backdrop(th, t, X.i); const words = String(v.text || '').split(/\s+/).filter(Boolean), n = Math.max(1, words.length);
    const sz = n === 1 ? 250 : n === 2 ? 200 : 160, y0 = 700 - (n - 1) * sz * 0.5;
    words.forEach((w, k) => { const p = pop(lt, 0.05 + k * 0.22, 0.4); if (p > 0) bigText(w.toUpperCase(), 540, y0 + k * sz * 1.05, Math.min(sz, 940 / Math.max(3, w.length * 0.78)), k === n - 1 ? th.acc : (th.dark ? C.white : C.white), (k % 2 ? 0.03 : -0.03) * (1 - clamp(p)), p); });
    const u = eo(seg(lt, 0.2, 0.9)); ctx.fillStyle = th.acc2; rr(540 - 300 * u, y0 + n * sz * 1.05 - sz * 0.35, 600 * u, 26, 13); ctx.fill();
    if (v.icon) icon(v.icon, 540, 280 + Math.sin(lt * 2) * 10, 0.62 * pop(lt, 0.1), t);
  },
};
