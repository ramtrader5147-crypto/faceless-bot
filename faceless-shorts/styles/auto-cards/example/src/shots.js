// AUTO CARDS: generic shot builder. No per-video code: every line of script.json carries a "vis" plan
// (written by scripts/director.py) and this file turns the plan into timed shots + sound cues.
//   line.vis  = { t: 'hero'|'xray'|'big'|'icon'|'bars'|'myth'|'warn'|'list'|'quote', hit: 'word', ...params }
//   line.vis2 = optional second visual for long lines (switches partway through the line)
import { T, L, Le, Wd, lineWords } from './core/timing.js';
import { R, THEMES } from './core/auto.js';

const SOUND = { hero: 'pop', xray: 'sparkle', big: 'thud', icon: 'pop', bars: 'slide', myth: 'slam', warn: 'alarm', list: 'pop', quote: 'pop' };

export function buildShots(script) {
  const th = THEMES[script.theme] || THEMES.pop;
  const S = [], CUES = [];
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const hitTime = (v, i, st) => {
    try { if (v.hit) return Math.max(0.15, Wd(v.hit, i) - st); } catch (e) { /* word not found: fall back */ }
    return 0.45;
  };
  const make = (v, i, st, id) => {
    const hit = hitTime(v, i, st);
    const X = { th, hit, i, n: script.lines.length };
    if (v.t === 'list') X.itemT = (v.hits || []).map((w) => { try { return Wd(w, i) - st; } catch (e) { return null; } });
    const fn = R[v.t] || R.quote;
    S.push({ id, at: st, cam: [540, 820], zoom: v.t === 'hero' ? 0.05 : 0.08, note: v.t + (v.text ? ': ' + v.text : v.icon ? ': ' + v.icon : ''), draw: (lt, d, t) => fn(v, lt, d, t, X) });
    cue(st, 'whoosh', { gain: 0.8 });
    const sn = SOUND[v.t];
    if (sn) cue(st + Math.min(hit, 1.2), sn, sn === 'alarm' ? { dur: 1.2, gain: 0.5 } : sn === 'slide' ? { dur: 0.8 } : { gain: 0.6 });
  };
  script.lines.forEach((ln, i) => {
    const st = i === 0 ? 0 : L(i) - 0.08, d = Le(i) - st;
    const v = ln.vis || { t: 'quote', text: ln.text.split(/\s+/).slice(0, 3).join(' ') };
    make(v, i, st, `S${String(i + 1).padStart(2, '0')}`);
    if (ln.vis2 && d > 3.2) {
      const ws = lineWords(i), mid = ws[Math.floor(ws.length * 0.55)];
      if (mid && mid.s - st > 1.4 && Le(i) - mid.s > 1.0) make(ln.vis2, i, mid.s - 0.08, `S${String(i + 1).padStart(2, '0')}b`);
    }
  });
  return { shots: S, cues: CUES };
}
