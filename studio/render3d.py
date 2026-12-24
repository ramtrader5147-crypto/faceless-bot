#!/usr/bin/env python
"""Render the 3D frames of an Auto Cards project with Blender (bpy module).  Run with the studio venv python:
   python render3d.py <project_dir> [--quality draft|standard|studio] [--engine cycles|eevee] [--fps 30]
                      [--t0 S --t1 S] [--every N] [--budget SECONDS] [--size WxH]
Resumable: frames already on disk are skipped. Exit code 3 = time budget reached, run again to continue."""
import os, sys, json, math, time, argparse, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
import kit3d as K, scenes3d as S, assets, styles

QUAL = dict(draft=dict(res=(540, 960), spp=6, denoise=True), fast=dict(res=(720, 1280), spp=16, denoise=True), standard=dict(res=(1080, 1920), spp=40, denoise=True), studio=dict(res=(1080, 1920), spp=160, denoise=True))
norm = lambda w: re.sub(r"[^a-z0-9']+", '', str(w).lower())

def pick_gpu(sc):
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
            try: pr.compute_device_type = t; pr.get_devices()
            except Exception: continue
            gp = [d for d in pr.devices if d.type != 'CPU']
            if gp:
                for d in pr.devices: d.use = d.type != 'CPU'
                sc.cycles.device = 'GPU'; return t
    except Exception: pass
    sc.cycles.device = 'CPU'; return 'CPU'

def setup_render(sc, quality, engine, size):
    q = QUAL[quality]; sc.render.resolution_x, sc.render.resolution_y = size or q['res']; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.display_settings.display_device = 'sRGB'
    if engine == 'eevee':
        sc.render.engine = 'BLENDER_EEVEE'
        try: sc.eevee.taa_render_samples = max(16, q['spp'])
        except Exception: pass
        return 'eevee'
    sc.render.engine = 'CYCLES'; dev = pick_gpu(sc); cy = sc.cycles
    cy.samples = q['spp']; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.08 if quality == 'fast' else 0.03;
    sc.render.use_persistent_data = True      # keep the scene loaded between frames
    cy.use_denoising = q['denoise']
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 4; cy.transmission_bounces = 6; cy.transparent_max_bounces = 6; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.sample_clamp_indirect = 8; sc.render.threads_mode = 'AUTO'
    return 'cycles/' + dev

def load_plan(proj):
    script = json.load(open(os.path.join(proj, 'script.json'), encoding='utf-8')); lines = json.load(open(os.path.join(proj, 'data', 'lines.json')))
    words = json.load(open(os.path.join(proj, 'data', 'words.json'))); dur = lines['duration']; ls = lines['lines']
    shots = []
    for i, ln in enumerate(script['lines']):
        st = 0.0 if i == 0 else ls[i]['start'] - 0.08; en = ls[i]['end']
        shots.append(dict(i=i, at=st, vis=ln.get('vis') or dict(t='quote', text=' '.join(ln['text'].split()[:3])), text=ln['text']))
        if ln.get('vis2') and en - st > 3.2:
            ws = [w for w in words if w['line'] == i]
            if ws:
                mid = ws[int(len(ws) * 0.55)]
                if mid['s'] - st > 1.4 and en - mid['s'] > 1.0: shots.append(dict(i=i, at=mid['s'] - 0.08, vis=ln['vis2'], text=ln['text']))
    shots.sort(key=lambda s: s['at'])
    for k, s in enumerate(shots): s['end'] = shots[k + 1]['at'] if k + 1 < len(shots) else dur; s['k'] = k
    def hit(s):
        w = s['vis'].get('hit')
        if w:
            n = norm(w)
            for x in words:
                if x['line'] == s['i'] and norm(x['w']).startswith(n): return max(0.15, x['s'] - s['at'])
        return 0.45
    for s in shots: s['hit'] = hit(s)
    return script, dur, shots

CAM_BY_TYPE = dict(hero=['orbitL', 'push', 'orbitR'], xray=['crane', 'push'], big=['pull', 'push'], warn=['push'], myth=['push', 'orbitR'], bars=['crane', 'orbitL'], icon=['orbitR', 'push', 'orbitL', 'crane'], quote=['push', 'dutch', 'orbitL'])

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('proj'); ap.add_argument('--quality', default='standard'); ap.add_argument('--engine', default='cycles'); ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--t0', type=float, default=0); ap.add_argument('--t1', type=float, default=1e9); ap.add_argument('--every', type=int, default=1); ap.add_argument('--budget', type=float, default=1e9); ap.add_argument('--size', default='')
    ap.add_argument('--no-props', action='store_true'); ap.add_argument('--times', default=''); ap.add_argument('--shard', default='', help='i/n: render only every n-th frame, starting at i'); ap.add_argument('--require-gpu', action='store_true'); a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    proj = os.path.abspath(a.proj); fr_dir = os.path.join(proj, 'frames3d'); os.makedirs(fr_dir, exist_ok=True); t_start = time.time()
    script, dur, shots = load_plan(proj); fps = a.fps; total = int(math.ceil(dur * fps))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try: bpy.ops.preferences.addon_enable(module='io_scene_gltf2')
    except Exception: pass
    sc = bpy.context.scene; size = tuple(int(x) for x in a.size.split('x')) if a.size else None
    info = setup_render(sc, a.quality, a.engine, size)
    if a.require_gpu and info.endswith('/CPU'): sys.exit('no usable GPU')
    fnt = os.path.join(proj, 'fonts', 'Inter-Black.otf')
    if os.path.exists(fnt): K.FONT = bpy.data.fonts.load(fnt); K.FONT.use_fake_user = True
    theme = script.get('theme', 'pop'); look = script.get('look3d', 'studio')
    if look in styles.BACKDROP: S.THEMES[theme] = dict(S.THEMES.get(theme, S.THEMES['noir']), **styles.BACKDROP[look])
    st = S.Studio(theme); th = S.THEMES.get(theme, S.THEMES['pop'])
    if look in styles.LIGHTS:
        for name in st.lights: st.light_scale(name, styles.LIGHTS[look])
        if look == 'neon': sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.35
    if not th['dark']: sc.view_settings.exposure = -1.5   # the light backdrop clips to white without this
    json.dump([dict(at=s['at'], end=s['end'], t=s['vis']['t'], k=s['k']) for s in shots], open(os.path.join(proj, 'data', 'shots3d.json'), 'w'))
    want = [int(float(x) * fps) for x in a.times.split(',') if x] if a.times else [f for f in range(int(a.t0 * fps), min(total, int(a.t1 * fps))) if f % a.every == 0]
    if a.shard:
        i, n = map(int, a.shard.split('/')); want = want[i::n]
    todo = [f for f in want if not os.path.exists(os.path.join(fr_dir, '%06d.png' % f))]
    print('3D render: %s  %dx%d  %d frames to do (%d total)  engine=%s' % (os.path.basename(proj), sc.render.resolution_x, sc.render.resolution_y, len(todo), total, info), flush=True)
    done = 0; cur = None; upd = None; cfg = None
    for f in todo:
        t = f / fps; s = next((x for x in shots if x['at'] <= t < x['end']), shots[-1])
        if cur is not s:
            if cur is not None: K.end_shot()
            K.begin_shot(); X = dict(th=th, hit=s['hit'], i=s['i'], text=s['text'], props=not a.no_props)
            fn = S.SCENES.get(s['vis']['t'], S.scene_quote)
            if s['vis']['t'] == 'list': s['vis'] = dict(t='quote', text=' '.join(s['vis'].get('items', ['']))[:30])
            try: upd, cfg = fn(s['vis'], X)
            except Exception as e:
                print('  scene %s failed (%s) -> quote' % (s['vis']['t'], e), flush=True); K.end_shot(); K.begin_shot()
                upd, cfg = S.scene_quote(dict(t='quote', text=s['vis'].get('label') or s['vis'].get('text') or ' '), X)
            styles.apply(K.STAGE.objects, look)
            modes = CAM_BY_TYPE.get(s['vis']['t'], ['push']); mode = modes[s['k'] % len(modes)]; cur = s
            bg = (s['vis']['t'] == 'warn' and '#4A0F18') or None
        lt = t - s['at']; d = s['end'] - s['at']; upd(lt, d, t)
        S.camera(st, mode, lt, d, cfg.get('base_d', 14.0), cfg.get('tz', 0.3))
        if cfg.get('shake') and lt < 0.5: st.cam.location.x += math.sin(lt * 80) * 0.12 * (1 - lt * 2)
        sc.render.filepath = os.path.join(fr_dir, '%06d.png' % f); bpy.ops.render.render(write_still=True); done += 1
        if time.time() - t_start > a.budget: print('budget reached after %d frames' % done, flush=True); sys.exit(3)
    json.dump([dict(title=t, licence=l, source=src) for t, l, src in {(c[0], c[1], c[2]) for c in assets.CREDITS}], open(os.path.join(proj, 'data', 'credits.json'), 'w'))
    print('3D render complete: %d frames' % done, flush=True)

if __name__ == '__main__': main()
