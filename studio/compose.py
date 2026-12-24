#!/usr/bin/env python
"""Compose the final video from Blender frames: motion-graphics layer + grade + captions + audio.
   python compose.py <project_dir> [--out video.mp4] [--fps 30] [--src-every N] [--t0 S --t1 S] [--stills t1,t2,...] [--no-mograph]
Motion graphics (all code, no assets):
  * cut transitions chosen by the incoming scene: band wipe (accent colour), whip pan with RGB split, zoom punch, flash
  * kinetic captions: pop-in with overshoot, yellow key word, thick ink outline, safe lower-third, never covers the subject
  * thin progress bar (top safe area), bloom on highlights, vignette, film grain, gentle S-curve + saturation
  * --src-every N: 3D frames rendered at fps/N are blended up to full fps (2x faster renders), overlays stay at full fps"""
import os, sys, re, json, math, argparse, subprocess, bisect
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

THEME_ACC = dict(pop='#FFC21A', noir='#35D0EC', sunset='#FF8A5B')
INK = (26, 26, 30); YEL = (255, 212, 59); WHITE = (255, 255, 255)
nm = lambda w: re.sub(r"[^a-z0-9']+", '', str(w).lower())
clamp = lambda v, a=0.0, b=1.0: max(a, min(b, v))
def eob(t): c1 = 1.70158; c3 = c1 + 1; return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def hexrgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# ───────────── captions (port of captions.js) ─────────────
def auto_chunks(text):
    ws = text.upper().split(); out = []; i = 0
    while i < len(ws):
        n = 2 if len(ws) - i == 4 else min(3, len(ws) - i); c = ws[i:i + n]; i += n
        k = max(range(len(c)), key=lambda j: len(re.sub(r'[^A-Z]', '', c[j]))); out.append(' '.join(('*' + w if j == k else w) for j, w in enumerate(c)))
    return out
def build_captions(script, lines, words, dur):
    caps = []
    for i, ln in enumerate(script['lines']):
        chunks = [c.strip() for c in (ln['caps'].split('|') if ln.get('caps') else auto_chunks(ln['text'])) if c.strip()]
        ws = [w for w in words if w['line'] == i]
        if not ws: continue
        counts = [len(c.split()) for c in chunks]; N = sum(counts); acc = 0; frm = 0
        for j, c in enumerate(chunks):
            first = nm(c.split()[0]); idx = 0 if j == 0 else next((k for k, w in enumerate(ws) if k > frm and first and (nm(w['w']) == first or (len(first) > 2 and nm(w['w']).startswith(first)))), -1)
            if idx < 0: idx = max(frm + (1 if j else 0), min(len(ws) - 1, round(acc * len(ws) / N)))
            acc += counts[j]; frm = idx
            caps.append(dict(line=i, s=ws[idx]['s'] - 0.05, words=[(w.replace('*', ''), w.startswith('*')) for w in c.split()]))
    for k, c in enumerate(caps):
        nx = caps[k + 1] if k + 1 < len(caps) else None; le = lines['lines'][c['line']]['end']
        c['e'] = (le + 0.35 if (nx['s'] - le > 0.7 and nx['line'] != c['line']) else nx['s']) if nx else dur
    return caps
class CapPainter:
    def __init__(self, font_path, W, H):
        self.k = W / 1080; self.W = W; self.size = int(150 * self.k); self.font = ImageFont.truetype(font_path, self.size); self.cache = {}; self.cy = int(1400 * self.k)
    def layer(self, c):
        key = id(c)
        if key in self.cache: return self.cache[key]
        f = self.font; sp = self.size * 0.26; maxw = 900 * self.k; ws = [(t, hi, f.getlength(t)) for t, hi in c['words']]
        width = lambda a: sum(w[2] for w in a) + sp * (len(a) - 1); lines = [ws]
        if width(ws) > maxw and len(ws) > 1:
            best = min(range(1, len(ws)), key=lambda i: max(width(ws[:i]), width(ws[i:]))); lines = [ws[:best], ws[best:]]
        fit = min(1.0, maxw / max(width(l) for l in lines)); pad = int(40 * self.k); lh = self.size
        w_img = int(max(width(l) for l in lines) + pad * 2); h_img = int(lh * len(lines) + pad * 2)
        im = Image.new('RGBA', (w_img, h_img), (0, 0, 0, 0)); d = ImageDraw.Draw(im); sw = max(2, int(15 * self.k))
        for li, l in enumerate(lines):
            x = (w_img - width(l)) / 2; y = pad + li * lh + lh / 2
            for t, hi, wd in l:
                d.text((x, y + 10 * self.k), t, font=f, fill=INK, anchor='lm', stroke_width=sw, stroke_fill=INK)
                d.text((x, y), t, font=f, fill=YEL if hi else WHITE, anchor='lm', stroke_width=sw, stroke_fill=INK); x += wd + sp
        self.cache[key] = (im, fit); return self.cache[key]
    def paint(self, base, t, caps, starts):
        k = bisect.bisect_right(starts, t) - 1
        if k < 0: return
        c = caps[k]
        if not (c['s'] <= t < c['e']): return
        im, fit = self.layer(c); lt = t - c['s']; sc = (0.65 + 0.35 * eob(clamp(lt / 0.2)) if lt < 0.2 else 1.0) * fit
        if abs(sc - 1) > 0.004: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
        base.paste(im, (int((self.W - im.width) / 2), int(self.cy - im.height / 2)), im)

# ───────────── cut transitions ─────────────
TRANS_BY_TYPE = dict(hero='whip', big='zoom', myth='flash', warn='flash', icon='band', quote='band', bars='band', xray='band', list='band')
HALF = 0.13   # seconds each side of the cut
def t_band(a, p, col, H, W):
    yy, xx = np.mgrid[0:H, 0:W]; u = (xx + 0.35 * yy) / (W + 0.35 * H)
    lead = 2 * p * 1.4 - 0.2 if p < 0.5 else None
    cover = (u < 2 * p * 1.4 - 0.2) if p < 0.5 else (u > (2 * p - 1) * 1.4 - 0.2)
    edge = (np.abs(u - ((2 * p * 1.4 - 0.2) if p < 0.5 else ((2 * p - 1) * 1.4 - 0.2))) < 0.012)
    out = a.copy(); out[cover] = np.array(col, np.float32) / 255; out[edge] = 1.0; return out
def t_whip(a, p, sign, H, W):
    m = int(W * 0.16 * math.sin(math.pi * p) ** 1.5) * sign
    if abs(m) < 2: return a
    taps = [np.roll(a, int(m * j / 8), axis=1) for j in range(-8, 9)]; out = sum(taps) / len(taps)
    out[..., 0] = np.roll(out[..., 0], int(m * 0.12), axis=1); out[..., 2] = np.roll(out[..., 2], -int(m * 0.12), axis=1); return out
def t_zoom(a, p, H, W):
    z = 1 + 0.2 * (p * 2 if p < 0.5 else (1 - p) * 2) ** 2; img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); acc = np.zeros_like(a)
    for q in (0.0, 0.33, 0.66, 1.0):
        zz = 1 + (z - 1) * (0.6 + 0.4 * q); cw, ch = W / zz, H / zz; box = ((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)
        acc += np.asarray(img.resize((W, H), Image.BILINEAR, box=box), np.float32) / 255
    return acc / 4
def t_flash(a, p, H, W): return np.clip(a + 0.9 * (1 - abs(2 * p - 1)) ** 2.2, 0, 1)

# ───────────── grade ─────────────
class Grade:
    def __init__(self, W, H, dark):
        yy, xx = np.mgrid[0:H, 0:W]; r = ((xx / W - 0.5) ** 2 + (yy / H - 0.5) ** 2) * 3.0; self.vig = (1 - 0.30 * np.clip(r, 0, 1.2) ** 1.2)[..., None].astype(np.float32); self.W, self.H = W, H; self.dark = dark; self.rng = np.random.default_rng(7)
    def __call__(self, a):
        lum = a.mean(axis=2, keepdims=True); a = lum + (a - lum) * 1.07                       # saturation
        a = a + 0.20 * (a - 0.5) * (1 - np.abs(2 * a - 1))                                     # gentle S-curve
        a = a * (1.06 if self.dark else 1.0)
        bright = np.clip(a.max(axis=2) - 0.78, 0, 1)                                            # bloom on highlights
        bl = Image.fromarray((bright * 255 * 2.5).clip(0, 255).astype(np.uint8)).resize((self.W // 4, self.H // 4)).filter(ImageFilter.GaussianBlur(7)).resize((self.W, self.H), Image.BILINEAR)
        a = a + (np.asarray(bl, np.float32) / 255)[..., None] * (0.55 if self.dark else 0.0)   # no bloom on the light theme
        a = a * self.vig + self.rng.normal(0, 0.005, a.shape[:2])[..., None].astype(np.float32)
        return np.clip(a, 0, 1)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('proj'); ap.add_argument('--out', default=''); ap.add_argument('--fps', type=int, default=30); ap.add_argument('--src-every', type=int, default=1)
    ap.add_argument('--t0', type=float, default=0); ap.add_argument('--t1', type=float, default=1e9); ap.add_argument('--stills', default=''); ap.add_argument('--no-mograph', action='store_true'); ap.add_argument('--crf', type=int, default=16); ap.add_argument('--size', default='', help='WxH: upscale the 3D frames to this')
    a = ap.parse_args(); P = lambda *x: os.path.join(a.proj, *x)
    script = json.load(open(P('script.json'), encoding='utf-8')); lines = json.load(open(P('data', 'lines.json'))); words = json.load(open(P('data', 'words.json'))); dur = lines['duration']
    shots = json.load(open(P('data', 'shots3d.json'))); fr_dir = P('frames3d'); have = sorted(int(f[:-4]) for f in os.listdir(fr_dir) if f.endswith('.png'))
    if not have: sys.exit('no frames in ' + fr_dir)
    theme = script.get('theme', 'pop'); acc = hexrgb(THEME_ACC.get(theme, '#FFC21A')); first = Image.open(os.path.join(fr_dir, '%06d.png' % have[0])); W, H = first.size
    if a.size: W, H = map(int, a.size.split('x'))
    def load(n):
        im = Image.open(os.path.join(fr_dir, '%06d.png' % n)).convert('RGB')
        return np.asarray(im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS), np.float32)
    caps = build_captions(script, lines, words, dur); starts = [c['s'] for c in caps]; font = P('fonts', 'Inter-Black.otf')
    fam = dict(te='Telugu', hi='Devanagari', mr='Devanagari', ta='Tamil', kn='Kannada', ml='Malayalam', bn='Bengali').get(script.get('language'))
    if fam: font = subprocess.run(['fc-match', '-f', '%{file}', 'Noto Sans %s:bold' % fam], capture_output=True, text=True, check=True).stdout
    cp = CapPainter(font, W, H); gr = Grade(W, H, theme != 'pop')
    cuts = [(s['at'], TRANS_BY_TYPE.get(s['t'], 'band'), s['k']) for s in shots if s['k'] > 0]
    def src(f):
        i = bisect.bisect_right(have, f) - 1; i = max(i, 0); p0 = have[i]
        if a.src_every > 2: print('note: src-every > 2 ghosts fast motion; use 2 for final videos', file=sys.stderr) if f == 0 else None
        if a.src_every > 1 and i + 1 < len(have) and 0 < have[i + 1] - p0 <= a.src_every * 2 and f > p0:
            w = (f - p0) / (have[i + 1] - p0); A = load(p0); B = load(have[i + 1])
            return (A * (1 - w) + B * w) / 255
        return load(p0) / 255
    def frame(f):
        t = f / a.fps; arr = src(f)
        if not a.no_mograph:
            for (ct, kind, k) in cuts:
                if abs(t - ct) < HALF:
                    p = (t - ct + HALF) / (2 * HALF)
                    arr = t_band(arr, p, acc, H, W) if kind == 'band' else t_whip(arr, p, 1 if k % 2 else -1, H, W) if kind == 'whip' else t_zoom(arr, p, H, W) if kind == 'zoom' else t_flash(arr, p, H, W); break
            arr = gr(arr)
        im = Image.fromarray((arr * 255 + 0.5).astype(np.uint8)); cp.paint(im, t, caps, starts)
        if not a.no_mograph:
            d = ImageDraw.Draw(im); k = W / 1080; y = int(150 * k); x0, x1 = int(70 * k), W - int(70 * k); d.rounded_rectangle((x0, y, x1, y + int(10 * k)), 5, fill=(255, 255, 255)) if False else None
            strip = im.crop((x0, y, x1, y + int(10 * k))).convert('RGBA'); ov = Image.new('RGBA', strip.size, (255, 255, 255, 70)); strip = Image.alpha_composite(strip, ov); dd = ImageDraw.Draw(strip)
            dd.rounded_rectangle((0, 0, int(strip.width * clamp(t / dur)), strip.height), int(5 * k), fill=acc + (255,)); im.paste(strip.convert('RGB'), (x0, y))
        return im
    if a.stills:
        for t in [float(x) for x in a.stills.split(',') if x]: frame(int(t * a.fps)).save(P('review_%05.2f.png' % t)); print('wrote', P('review_%05.2f.png' % t))
        return
    f0, f1 = int(a.t0 * a.fps), min(int(math.ceil(dur * a.fps)), int(a.t1 * a.fps)); out = a.out or P('renders', 'video3d.mp4'); os.makedirs(os.path.dirname(out), exist_ok=True)
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(a.fps), '-i', '-']
    mix = P('data', 'mix.wav')
    if os.path.exists(mix): cmd += ['-ss', str(f0 / a.fps), '-t', str((f1 - f0) / a.fps), '-i', mix, '-c:a', 'aac', '-b:a', '192k']
    cmd += ['-c:v', 'libx264', '-preset', 'medium', '-crf', str(a.crf), '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-shortest', out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        pr.stdin.write(np.asarray(frame(f)).tobytes())
        if f % 60 == 0: print('\rcompose %d/%d' % (f - f0, f1 - f0), end='', flush=True)
    pr.stdin.close(); pr.wait(); print('\nwrote', out)
if __name__ == '__main__': main()
