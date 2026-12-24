// Captions: 1-3 words, Inter Black, white with a thick ink outline, ONE yellow word, centre lower third.
// Each script line has "caps": "WHAT IF *YOU | SWALLOW *GUM?"  ("|" = next caption, "*" = the yellow word).
// Without "caps", the line is chunked automatically (2-3 words, the longest word goes yellow).
// A chunk appears 0.05 s before its first word and stays until the next chunk (or shortly after the line ends).
import { ctx, C, clamp, lerp, seg, eob } from './lib.js';
import { T, lineWords } from './timing.js';
import { LOOK } from './style.js';

export const CAP = { y: 1400, size: 150, maxW: 900 };
let caps = [];

function autoChunks(text) {
  const ws = text.toUpperCase().split(/\s+/).filter(Boolean), out = [];
  for (let i = 0; i < ws.length;) { const n = ws.length - i === 4 ? 2 : Math.min(3, ws.length - i); out.push(ws.slice(i, i + n)); i += n; }
  return out.map((c) => { const k = c.reduce((b, w, j) => (w.replace(/[^A-Z]/g, '').length > c[b].replace(/[^A-Z]/g, '').length ? j : b), 0); return c.map((w, j) => (j === k ? '*' + w : w)).join(' '); });
}

export function buildCaptions(script) {
  caps = [];
  script.lines.forEach((ln, i) => {
    const chunks = (ln.caps ? ln.caps.split('|') : autoChunks(ln.text)).map((s) => s.trim()).filter(Boolean);
    const ws = lineWords(i); if (!ws.length) return;
    const counts = chunks.map((c) => c.split(/\s+/).length), N = counts.reduce((a, b) => a + b, 0);
    const nm = (w) => String(w).toLowerCase().replace(/[^a-z0-9']+/g, '');
    let acc = 0, from = 0;
    chunks.forEach((c, j) => {
      // find the chunk's first word in the spoken line (from where the last chunk started); else place it by word count
      const first = nm(c.split(/\s+/)[0]);
      let idx = j === 0 ? 0 : ws.findIndex((w, k) => k > from && first && (nm(w.w) === first || (first.length > 2 && nm(w.w).startsWith(first))));
      if (idx < 0) idx = Math.max(from + (j ? 1 : 0), Math.min(ws.length - 1, Math.round(acc * ws.length / N)));
      acc += counts[j]; from = idx;
      caps.push({ line: i, s: ws[idx].s - 0.05, words: c.split(/\s+/).map((w) => ({ txt: w.replace('*', ''), hi: w.startsWith('*') })) });
    });
  });
  caps.forEach((c, k) => {
    const next = caps[k + 1], lineEnd = T.lines[c.line].end;
    c.e = next ? (next.s - lineEnd > 0.7 && next.line !== c.line ? lineEnd + 0.35 : next.s) : T.dur;
  });
  return caps;
}
export const captionList = () => caps;

export function drawCaption(t) {
  const c = caps.find((c) => t >= c.s && t < c.e); if (!c) return;
  const lt = t - c.s, size = CAP.size;
  ctx.font = `900 ${size}px Inter`; ctx.letterSpacing = '-2px';
  const sp = size * 0.26;
  c.words.forEach((w) => (w.w = ctx.measureText(w.txt).width));
  const width = (ws) => ws.reduce((a, w) => a + w.w, 0) + sp * (ws.length - 1);
  let lines = [c.words];
  if (width(c.words) > CAP.maxW && c.words.length > 1) {
    let best = null;
    for (let i = 1; i < c.words.length; i++) { const a = c.words.slice(0, i), b = c.words.slice(i), m = Math.max(width(a), width(b)); if (!best || m < best.m) best = { m, l: [a, b] }; }
    lines = best.l;
  }
  const fit = Math.min(1, CAP.maxW / Math.max(...lines.map(width)));
  const anim = LOOK.capanim, col = LOOK.pack ? LOOK.pack.cap : { fill: C.white, hi: C.yellow, stroke: C.ink };
  const k = seg(lt, 0, 0.22);
  const sc = (anim === 'pop' ? lerp(0.65, 1, eob(k)) : 1) * fit;
  const dy = anim === 'slide' ? (1 - eob(k)) * 140 : 0;
  ctx.save(); ctx.translate(540, CAP.y + dy); ctx.scale(sc, sc);
  if (anim === 'fade' || anim === 'slide') ctx.globalAlpha = k;
  ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; ctx.lineJoin = 'round';
  const lh = size, y0 = -(lines.length - 1) * lh / 2;
  const active = Math.min(c.words.length - 1, Math.floor(lt / Math.max(0.2, (c.e - c.s) * 0.9) * c.words.length));
  let n = 0;
  lines.forEach((ln, li) => {
    let x = -width(ln) / 2; const y = y0 + li * lh;
    if (col.box) { ctx.fillStyle = col.box; ctx.beginPath(); ctx.roundRect(x - 36, y - size * 0.56, width(ln) + 72, size * 1.1, 28); ctx.fill(); }
    for (const w of ln) {
      const idx = n++;
      let yy = y, s = 1;
      if (anim === 'bounce') { const b = seg(lt, idx * 0.07, idx * 0.07 + 0.3); if (b <= 0) { x += w.w + sp; continue; } yy = y - (1 - eob(b)) * 110; }
      if (anim === 'type' && lt < idx * 0.16) { x += w.w + sp; continue; }
      if (anim === 'wave') yy = y + Math.sin(t * 7 + idx * 1.1) * 14;
      const hi = anim === 'karaoke' ? idx === active : w.hi;
      if (anim === 'karaoke' && hi) s = 1.08;
      ctx.save(); ctx.translate(x + w.w / 2, yy); ctx.scale(s, s); const lx = -w.w / 2;
      if (col.glow) { ctx.shadowColor = col.glow; ctx.shadowBlur = 36; }
      if (col.stroke) { ctx.lineWidth = 30; ctx.strokeStyle = col.stroke; ctx.strokeText(w.txt, lx, 10); ctx.strokeText(w.txt, lx, 0); }
      ctx.shadowBlur = 0;
      ctx.fillStyle = hi ? col.hi : col.fill; ctx.fillText(w.txt, lx, 0); ctx.restore(); x += w.w + sp;
    }
  });
  ctx.letterSpacing = '0px'; ctx.restore();
}
