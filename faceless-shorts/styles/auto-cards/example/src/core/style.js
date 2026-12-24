// Style packs for the 2D video: colours, backdrop, finishing effect, caption look, transition and particles.
// script.look2d picks a pack; script.transition / particles / capanim override its defaults. Everything is a pure function of time.
import { ctx, C, W, H, TAU, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, line, fillAll } from './lib.js';

const T_ = (bg, bg2, text, acc, acc2, card, dark) => ({ bg, bg2, text, acc, acc2, card, dark });
const grad = (stops, x0 = 0, y0 = 0, x1 = 0, y1 = H) => { const g = ctx.createLinearGradient(x0, y0, x1, y1); stops.forEach((c, i) => g.addColorStop(i / (stops.length - 1), c)); return g; };
const grid = (step, color, w, dx = 0, dy = 0) => {
  ctx.strokeStyle = color; ctx.lineWidth = w; ctx.beginPath();
  for (let x = -step + (dx % step); x < W + step; x += step) { ctx.moveTo(x, -300); ctx.lineTo(x, H + 300); }
  for (let y = -step + (dy % step); y < H + step; y += step) { ctx.moveTo(-300, y); ctx.lineTo(W + 300, y); }
  ctx.stroke();
};
const vignette = (a) => { const g = ctx.createRadialGradient(W / 2, H / 2, H * 0.25, W / 2, H / 2, H * 0.65); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${a})`); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); };
const grain = (t, n, color) => { ctx.fillStyle = color; const f = Math.floor(t * 30); for (let i = 0; i < n; i++) ctx.fillRect(rnd(i + f * 13) * W, rnd(i * 3 + f * 7) * H, 3, 3); };

export const STYLES = {
  neon: {
    theme: T_('#07071A', '#141040', '#FFFFFF', '#00F0FF', '#FF2BD6', '#161650', true), transition: 'glitch', particles: 'sparks', capanim: 'pop',
    cap: { fill: '#FFFFFF', hi: '#00F0FF', stroke: '#14003A', glow: '#FF2BD6' },
    back(t) { fillAll('#07071A'); grid(120, 'rgba(0,240,255,0.14)', 3, t * 20, t * 45); for (let k = 0; k < 3; k++) { ctx.save(); ctx.shadowColor = k % 2 ? '#00F0FF' : '#FF2BD6'; ctx.shadowBlur = 40; ctx.strokeStyle = ctx.shadowColor; ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(540, 820, 330 + k * 110 + Math.sin(t * 2 + k) * 14, t * 0.4 * (k % 2 ? 1 : -1), t * 0.4 * (k % 2 ? 1 : -1) + 4.2); ctx.stroke(); ctx.restore(); } },
    over() { vignette(0.45); },
  },
  comic: {
    theme: T_('#FFE14D', '#FFC61A', '#14141C', '#FF4D5E', '#2F80FF', '#FFFFFF', false), transition: 'zoom', particles: 'none', capanim: 'bounce',
    cap: { fill: '#FFFFFF', hi: '#FF4D5E', stroke: '#14141C', box: null },
    back(t, v) { fillAll('#FFE14D'); ctx.save(); ctx.translate(540, 820); ctx.rotate(t * 0.12 + v); ctx.fillStyle = '#FFCE26'; for (let k = 0; k < 18; k++) { ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, 1900, k * TAU / 18, k * TAU / 18 + TAU / 36); ctx.fill(); } ctx.restore(); },
    over() { ctx.fillStyle = 'rgba(20,20,28,0.09)'; for (let y = 0; y < H; y += 26) for (let x = (y / 26) % 2 ? 13 : 0; x < W; x += 26) { const d = Math.abs(y - H / 2) / (H / 2); if (d > 0.55) { ctx.beginPath(); ctx.arc(x, y, (d - 0.55) * 18, 0, TAU); ctx.fill(); } } ctx.strokeStyle = '#14141C'; ctx.lineWidth = 26; ctx.strokeRect(13, 13, W - 26, H - 26); },
  },
  chalkboard: {
    theme: T_('#20402F', '#27493700', '#F2F5E9', '#FFE27A', '#9FD8FF', '#2E5540', true), transition: 'wipe', particles: 'dust', capanim: 'type',
    cap: { fill: '#F2F5E9', hi: '#FFE27A', stroke: '#10251B' },
    back(t) { fillAll('#20402F'); ctx.fillStyle = 'rgba(255,255,255,0.035)'; for (let i = 0; i < 26; i++) ell(rnd(i) * W, rnd(i + 40) * H, 180 + rnd(i + 3) * 200, 40, 'rgba(255,255,255,0.025)', rnd(i + 9) - 0.5); },
    over(t) { grain(t, 900, 'rgba(255,255,255,0.10)'); ctx.strokeStyle = '#8A5A3C'; ctx.lineWidth = 46; ctx.strokeRect(23, 23, W - 46, H - 46); },
  },
  synthwave: {
    theme: T_('#1B0B3B', '#2D1260', '#FFFFFF', '#FF6EC7', '#FFD166', '#3A1878', true), transition: 'slide', particles: 'stars', capanim: 'slide',
    cap: { fill: '#FFFFFF', hi: '#FFD166', stroke: '#3D0A5C', glow: '#FF6EC7' },
    back(t) { fillAll('#1B0B3B'); ctx.fillStyle = grad(['#12052B', '#3B1070', '#B83280']); ctx.fillRect(-300, -300, W + 600, 1500); ctx.save(); circle(540, 900, 320, grad(['#FFD166', '#FF5E8A'], 0, 580, 0, 1220)); ctx.fillStyle = '#B83280'; for (let k = 0; k < 6; k++) ctx.fillRect(200, 930 + k * 42, 680, 6 + k * 4); ctx.restore();
      ctx.fillStyle = '#12052B'; ctx.fillRect(-300, 1200, W + 600, 1000); ctx.strokeStyle = '#FF6EC7'; ctx.lineWidth = 3; ctx.beginPath(); for (let k = 0; k < 14; k++) { const p = ((k + t * 0.8) % 14) / 14, y = 1200 + p * p * 820; ctx.moveTo(-300, y); ctx.lineTo(W + 300, y); } for (let k = -8; k <= 8; k++) { ctx.moveTo(540 + k * 45, 1200); ctx.lineTo(540 + k * 330, 2050); } ctx.stroke(); },
    over() { ctx.fillStyle = 'rgba(0,0,0,0.16)'; for (let y = 0; y < H; y += 8) ctx.fillRect(0, y, W, 3); },
  },
  minimal: {
    theme: T_('#FAFAF8', '#EDEDE8', '#111111', '#FFB29E', '#FF5A36', '#FFFFFF', false), transition: 'fade', particles: 'none', capanim: 'slide',
    cap: { fill: '#FFFFFF', hi: '#FF8A6B', stroke: null, box: '#111111' },
    back(t) { fillAll('#FAFAF8'); ctx.fillStyle = '#FF5A36'; ctx.fillRect(90, 170, 120 + Math.sin(t) * 40, 14); ctx.strokeStyle = '#E4E4DD'; ctx.lineWidth = 3; ctx.strokeRect(60, 140, W - 120, H - 280); },
    over() {},
  },
  paper: {
    theme: T_('#EFE4CF', '#E3D3B3', '#3A2E22', '#E07A5F', '#3D7C8C', '#FBF6EA', false), transition: 'wipe', particles: 'leaves', capanim: 'bounce',
    cap: { fill: '#3A2E22', hi: '#C4482C', stroke: null, box: '#FBF6EA' },
    back(t, v) { fillAll('#EFE4CF'); for (let k = 0; k < 4; k++) { const y = 1250 + k * 170; ctx.save(); ctx.shadowColor = 'rgba(60,40,20,0.25)'; ctx.shadowBlur = 24; ctx.shadowOffsetY = -8; ctx.fillStyle = ['#D9C39B', '#C9A877', '#B98F62', '#A4774E'][k]; ctx.beginPath(); ctx.moveTo(-100, H + 100); for (let x = -100; x <= W + 100; x += 60) ctx.lineTo(x, y + Math.sin(x * 0.006 + k * 2 + v + t * 0.3) * 60); ctx.lineTo(W + 100, H + 100); ctx.fill(); ctx.restore(); } },
    over(t) { grain(0, 2500, 'rgba(90,60,30,0.10)'); },
  },
  cyber: {
    theme: T_('#05100B', '#0B2418', '#E9FFF2', '#39FF88', '#FFEA00', '#0E2E1F', true), transition: 'glitch', particles: 'rain', capanim: 'type',
    cap: { fill: '#E9FFF2', hi: '#39FF88', stroke: '#00140A', glow: '#39FF88' },
    back(t) { fillAll('#05100B'); ctx.font = '700 34px monospace'; ctx.textAlign = 'center'; for (let c = 0; c < 27; c++) { const speed = 120 + rnd(c) * 260; for (let k = 0; k < 14; k++) { const y = ((t * speed + rnd(c + 50) * H - k * 40) % (H + 600)) - 300; ctx.fillStyle = `rgba(57,255,136,${0.35 * (1 - k / 14)})`; ctx.fillText(String.fromCharCode(48 + Math.floor(rnd(c * 31 + k + Math.floor(t * 6)) * 42)), 20 + c * 40, y); } } },
    over(t) { ctx.fillStyle = 'rgba(0,0,0,0.2)'; for (let y = 0; y < H; y += 6) ctx.fillRect(0, y, W, 2); ctx.fillStyle = 'rgba(57,255,136,0.07)'; ctx.fillRect(0, (t * 500) % (H + 200) - 200, W, 120); vignette(0.5); },
  },
  aurora: {
    theme: T_('#0B1030', '#1C2760', '#FFFFFF', '#6EF3C5', '#B69CFF', '#202C6B', true), transition: 'circle', particles: 'bubbles', capanim: 'wave',
    cap: { fill: '#FFFFFF', hi: '#6EF3C5', stroke: '#10163F' },
    back(t, v) { fillAll('#0B1030'); ['#6EF3C5', '#7B61FF', '#FF7AC6', '#35A7FF'].forEach((c, k) => { const x = 540 + Math.sin(t * 0.35 + k * 1.7 + v) * 480, y = 800 + Math.cos(t * 0.27 + k * 2.3) * 700, g = ctx.createRadialGradient(x, y, 0, x, y, 700); g.addColorStop(0, c + '99'); g.addColorStop(1, c + '00'); ctx.fillStyle = g; ctx.fillRect(-300, -300, W + 600, H + 600); }); },
    over() { vignette(0.3); },
  },
  candy: {
    theme: T_('#FFD6EA', '#FFB8DA', '#4A1D4F', '#FF5FA2', '#38C6F4', '#FFFFFF', false), transition: 'spin', particles: 'confetti', capanim: 'bounce',
    cap: { fill: '#FFFFFF', hi: '#FFE14D', stroke: '#8E2C6B' },
    back(t) { fillAll('#FFD6EA'); ctx.save(); ctx.translate(540, 960); ctx.rotate(-0.5); ctx.fillStyle = '#FFC4E0'; for (let x = -1500 + (t * 40) % 220; x < 1500; x += 220) ctx.fillRect(x, -1600, 110, 3200); ctx.restore(); for (let k = 0; k < 9; k++) circle(rnd(k) * W, ((rnd(k + 9) * H - t * 40) % H + H) % H, 30 + rnd(k + 2) * 50, 'rgba(255,255,255,0.55)'); },
    over() {},
  },
  cinema: {
    theme: T_('#14110F', '#2A221C', '#F6EEE3', '#E9B872', '#8FB8C9', '#2E2620', true), transition: 'flash', particles: 'dust', capanim: 'fade',
    cap: { fill: '#F6EEE3', hi: '#E9B872', stroke: '#0B0908' },
    back(t, v) { fillAll('#14110F'); const x = 540 + Math.sin(t * 0.2 + v) * 300, g = ctx.createRadialGradient(x, 650, 0, x, 650, 1200); g.addColorStop(0, '#5A4330'); g.addColorStop(1, '#14110F'); ctx.fillStyle = g; ctx.fillRect(-300, -300, W + 600, H + 600); },
    over(t) { const g = ctx.createRadialGradient((t * 90) % 1500 - 200, 200, 0, (t * 90) % 1500 - 200, 200, 700); g.addColorStop(0, 'rgba(255,170,80,0.20)'); g.addColorStop(1, 'rgba(255,170,80,0)'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); grain(t, 700, 'rgba(255,255,255,0.09)'); vignette(0.55); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, 130); ctx.fillRect(0, H - 130, W, 130); },
  },
};

export let LOOK = { pack: null, transition: 'flash', particles: 'none', capanim: 'pop' };
export function setLook(script) {
  const pack = STYLES[script.look2d] || null;
  const pick = (k, dflt) => (script[k] && script[k] !== 'auto' ? script[k] : (pack ? pack[k] : dflt));
  LOOK = { pack, transition: pick('transition', 'flash'), particles: pick('particles', 'none'), capanim: pick('capanim', 'pop') };
  return pack;
}

export function drawParticles(t) {
  const kind = LOOK.particles; if (kind === 'none') return;
  const n = { confetti: 70, snow: 110, sparks: 60, bubbles: 30, stars: 60, rain: 90, dust: 70, leaves: 24, hearts: 26 }[kind]; if (!n) return;
  const cols = ['#FF4D5E', '#FFD43B', '#4FD1E8', '#7BE07B', '#B76CFF'];
  ctx.save();
  for (let i = 0; i < n; i++) {
    const a = rnd(i + 1), b = rnd(i + 101), c = rnd(i + 201), col = cols[i % cols.length];
    const fall = (v) => ((b * H + t * v) % (H + 100)) - 50, rise = (v) => H - fall(v), x = a * W + Math.sin(t * (0.6 + c) + i) * 30;
    ctx.globalAlpha = 1;
    if (kind === 'confetti') { const y = fall(160 + c * 220); ctx.save(); ctx.translate(x, y); ctx.rotate(t * (2 + c * 4) + i); ctx.scale(1, Math.abs(Math.sin(t * 3 + i))); ctx.fillStyle = col; ctx.fillRect(-9, -16, 18, 32); ctx.restore(); }
    else if (kind === 'snow') { ctx.globalAlpha = 0.85; circle(x, fall(60 + c * 120), 3 + c * 8, '#FFFFFF'); }
    else if (kind === 'sparks') { const y = rise(220 + c * 380); ctx.globalAlpha = 0.9 * (y / H); line([[x, y], [x, y + 18 + c * 30]], c > 0.5 ? '#FFB347' : '#FFE27A', 4 + c * 3); }
    else if (kind === 'bubbles') { ctx.globalAlpha = 0.5; ctx.strokeStyle = '#FFFFFF'; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(x, rise(50 + c * 90), 12 + c * 34, 0, TAU); ctx.stroke(); }
    else if (kind === 'stars') { ctx.globalAlpha = 0.35 + 0.65 * Math.abs(Math.sin(t * (1 + c * 2) + i)); circle(a * W, b * H, 2 + c * 4, '#FFFFFF'); }
    else if (kind === 'rain') { const y = fall(1100 + c * 500); ctx.globalAlpha = 0.35; line([[a * W, y], [a * W - 8, y + 46]], '#BFE3F2', 3); }
    else if (kind === 'dust') { ctx.globalAlpha = 0.25 + 0.3 * c; circle(x + Math.sin(t * 0.3 + i) * 60, fall(12 + c * 24), 2 + c * 4, '#FFF4DA'); }
    else if (kind === 'leaves') { ctx.save(); ctx.translate(x + Math.sin(t + i) * 90, fall(70 + c * 90)); ctx.rotate(t * (0.5 + c) + i); ell(0, 0, 24, 11, c > 0.5 ? '#C96F3B' : '#7E9B4A'); ctx.restore(); }
    else if (kind === 'hearts') { const y = rise(90 + c * 120), s = 0.5 + c; ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.globalAlpha = 0.8; ctx.fillStyle = '#FF5C7A'; ctx.beginPath(); ctx.moveTo(0, 14); ctx.bezierCurveTo(-30, -6, -18, -28, 0, -12); ctx.bezierCurveTo(18, -28, 30, -6, 0, 14); ctx.fill(); ctx.restore(); }
  }
  ctx.restore();
}

/** call inside the shot's save(): moves / clips the incoming shot for the first moments after a cut */
export function enterShot(i, lt, th) {
  if (i === 0) return; const k = eo(clamp(lt / 0.35)); if (k >= 1) return; const tr = LOOK.transition;
  if (tr === 'slide') { fillAll(th.acc); ctx.translate((i % 2 ? 1 : -1) * (1 - k) * W, 0); }
  else if (tr === 'zoom') { ctx.translate(540, 960); ctx.scale(lerp(1.7, 1, k), lerp(1.7, 1, k)); ctx.translate(-540, -960); }
  else if (tr === 'spin') { fillAll(th.acc2); ctx.translate(540, 960); ctx.rotate((1 - k) * 0.9); ctx.scale(lerp(0.3, 1, k), lerp(0.3, 1, k)); ctx.translate(-540, -960); }
  else if (tr === 'circle') { fillAll(th.acc); ctx.beginPath(); ctx.arc(540, 860, 40 + k * 1500, 0, TAU); ctx.clip(); }
}
/** call after the shot is drawn */
export function exitCut(i, lt, th, canvas) {
  if (i === 0) return; const tr = LOOK.transition;
  if (tr === 'flash' && lt < 0.12) { ctx.fillStyle = '#FFFFFF'; ctx.globalAlpha = 0.55 * (1 - lt / 0.12); ctx.fillRect(0, 0, W, H); }
  if (tr === 'fade' && lt < 0.25) { ctx.fillStyle = th.bg; ctx.globalAlpha = 1 - lt / 0.25; ctx.fillRect(0, 0, W, H); }
  if (tr === 'wipe' && lt < 0.4) { const k = eio(clamp(lt / 0.4)); [th.acc2, th.acc].forEach((col, j) => { ctx.fillStyle = col; ctx.fillRect(clamp(k * 1.25 - j * 0.12) * W * 1.05, 0, W * 1.1, H); }); }
  if (tr === 'glitch' && lt < 0.22) { const f = Math.floor(lt * 30); for (let s = 0; s < 14; s++) { const y = rnd(s + f * 17) * H, h = 20 + rnd(s * 3 + f) * 110, dx = (rnd(s * 7 + f * 5) - 0.5) * 220 * (1 - lt / 0.22); ctx.drawImage(canvas, 0, y, W, h, dx, y, W, h); ctx.fillStyle = s % 2 ? 'rgba(0,240,255,0.18)' : 'rgba(255,43,214,0.18)'; ctx.fillRect(0, y, W, h * 0.25); } }
  ctx.globalAlpha = 1;
}
