"""Studio 3D scenes: the 3D version of every Auto Cards `vis` type, plus the studio set, lighting, camera rigs and the mannequin.
A scene builder returns update(lt, d, t) which poses everything for that moment (pure function of time)."""
import bpy, math, random
from mathutils import Vector
import kit3d as K
import assets

TAU = math.tau
THEMES = {
    'pop':    dict(bg='#F1E8D2', floor='#F7F1E4', acc='#FFC21A', acc2='#2F6FE0', card='#26324A', text='#1A1A1E', dark=False, key=1.0, rim1='#FFC21A', rim2='#2F6FE0'),
    'noir':   dict(bg='#12356B', floor='#0E2447', acc='#35D0EC', acc2='#FFC21A', card='#16304D', text='#FFFFFF', dark=True, key=0.9, rim1='#35D0EC', rim2='#FFC21A'),
    'sunset': dict(bg='#4A2478', floor='#3A1B61', acc='#FF8A5B', acc2='#FFD43B', card='#4A2A6B', text='#FFFFFF', dark=True, key=0.95, rim1='#FF8A5B', rim2='#B76CFF'),
}
clamp = lambda v, a=0.0, b=1.0: max(a, min(b, v))
seg = lambda t, a, b: clamp((t - a) / ((b - a) or 1e-6))
eo = lambda t: 1 - (1 - t) ** 3
eio = lambda t: 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2
def eob(t): c1 = 1.70158; c3 = c1 + 1; return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def pop(lt, a=0.0, dur=0.4): return max(0.0, eob(seg(lt, a, a + dur)))
FLOOR_Z = -2.4

# ───────────── the studio set (built once per video) ─────────────
class Studio:
    def __init__(self, th_name):
        self.th = THEMES.get(th_name, THEMES['pop']); th = self.th; sc = bpy.context.scene
        # cyclorama: floor -> curved wall
        prof = [(-45, FLOOR_Z)] + [(6 + 6 * math.sin(a), FLOOR_Z + 6 - 6 * math.cos(a)) for a in [i * math.pi / 2 / 14 for i in range(15)]] + [(12, 60)]
        v, f = [], []
        for (y, z) in prof: v += [(-70, y, z), (70, y, z)]
        for i in range(len(prof) - 1): a = i * 2; f.append((a, a + 1, a + 3, a + 2))
        K.begin_shot()
        self.cyc = K.mesh_obj('cyc', v, f, K._mat('cyc', K.srgb(th['bg']), Roughness=0.55), smooth=True)
        # glossy floor sheet over the cyc floor (reflections of the models)
        self.floor = K.mesh_obj('floor', [(-70, -45, FLOOR_Z + 0.002), (70, -45, FLOOR_Z + 0.002), (70, 6, FLOOR_Z + 0.002), (-70, 6, FLOOR_Z + 0.002)], [(0, 1, 2, 3)], K._mat('floor', K.srgb(th['floor']), Roughness=0.30, **{'Specular IOR Level': 0.45}))
        self.setcol = K.STAGE; K.STAGE = None
        # world: soft studio fill
        w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bgn = w.node_tree.nodes['Background']
        bgn.inputs[0].default_value = K.srgb(th['bg']); bgn.inputs[1].default_value = 1.1
        # lights
        self.lights = {}
        def area(name, loc, energy, size, col='#FFFFFF', tgt=(0, 0, 0.3)):
            d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size; d.color = K.srgb(col)[:3]; d.shape = 'RECTANGLE'; d.size_y = size * 0.7
            o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); o.location = loc
            o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); self.lights[name] = o; return o
        k = th['key']
        area('key', (-6, -12, 9), 4200 * k, 10, '#FFF3E6'); area('fill', (8, -11, 3), 1500 * k, 9, '#E6EEFF')
        area('rim1', (9, 6, 11), 900, 5, th['rim1']); area('rim2', (-9, 5, 10), 800, 5, th['rim2'])
        area('top', (0, -3, 14), 1800 * k, 12, '#FFFFFF')
        # camera
        cd = bpy.data.cameras.new('cam'); cd.lens = 50; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.shift_y = -0.10
        cd.dof.use_dof = True; cd.dof.aperture_fstop = 3.2
        self.cam = bpy.data.objects.new('cam', cd); bpy.context.scene.collection.objects.link(self.cam); sc.camera = self.cam
    def set_bg(self, hexcol, floorcol=None):
        self.cyc.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = K.srgb(hexcol)
        if floorcol: self.floor.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = K.srgb(floorcol)
    def light_scale(self, name, k): self.lights[name].data.energy *= k

CAM_MODES = ['push', 'orbitL', 'orbitR', 'crane', 'pull', 'dutch']
def camera(st, mode, lt, d, base_d=13.5, tz=0.3, focus=None):
    """pose the camera: punch-in on the cut + a slow move + tiny handheld breathing"""
    p = lt / max(d, 0.1); e = eio(clamp(p)); punch = 1 + 0.16 * (1 - eo(clamp(lt / 0.35)))
    az = el = 0.0; dist = base_d; roll = 0.0; z = tz
    if mode == 'push': dist = base_d * (1.06 - 0.12 * e); el = 0.08
    elif mode == 'orbitL': az = -0.22 + 0.34 * e; el = 0.10; dist = base_d * 0.98
    elif mode == 'orbitR': az = 0.22 - 0.34 * e; el = 0.06; dist = base_d * 0.98
    elif mode == 'crane': el = 0.30 - 0.24 * e; dist = base_d * 0.97
    elif mode == 'pull': dist = base_d * (0.90 + 0.14 * e); el = 0.05
    elif mode == 'dutch': az = 0.10 - 0.14 * e; roll = 0.04 * (1 - e) ; dist = base_d * (1.0 - 0.06 * e); el = 0.12
    dist /= punch
    az += math.sin(lt * 1.3) * 0.006; el += math.sin(lt * 1.7 + 1) * 0.004
    pos = Vector((dist * math.sin(az) * math.cos(el), -dist * math.cos(az) * math.cos(el), z + dist * math.sin(el)))
    tgt = Vector((0, 0, z)); q = (tgt - pos).to_track_quat('-Z', 'Y'); eul = q.to_euler(); eul.rotate_axis('Z', 0); st.cam.location = pos
    st.cam.rotation_euler = eul
    if roll: st.cam.rotation_euler.y += roll
    st.cam.data.dof.focus_distance = (tgt - pos).length * (1.0 if focus is None else focus)

# ───────────── helpers for scenes ─────────────
def acc(th, which=1): return th['acc'] if which == 1 else th['acc2']
def label_pill(text, th, y=-1.9, z=FLOOR_Z + 0.55, size=0.55, col=None):
    pill_mat = K.plastic(col or th['acc'], 0.3, 0.5); t = K.text3d(text, size, K.matte('#1A1A1E', 0.4), 0.10, (0, -0.28, z), maxw=4.0)
    K.STAGE  # width needs depsgraph
    bpy.context.view_layer.update(); w = t.dimensions.x * 1.0 + 0.9
    b = K.box((w, 0.35, size * 1.9), pill_mat, 0.17, (0, y + 0.0, z)); t.location.y = y - 0.22
    root = K.empty('pill', (0, 0, 0)); b.parent = root; t.parent = root; return root
def orbiters(th, n=7, R=3.0):
    rs = []
    for k in range(n): rs.append(K.sphere(0.12 + 0.05 * (k % 3), K.plastic([th['acc'], th['acc2'], '#FFFFFF'][k % 3], 0.25), (0, 0, 0), 20, 10))
    def up(t, cz=0.4):
        for k, o in enumerate(rs):
            a = t * 0.9 + k * TAU / n; r = R * (1 + 0.06 * math.sin(t * 2 + k)); o.location = (r * math.cos(a), r * math.sin(a) * 0.5 - 0.5, cz + r * math.sin(a) * 0.55)
    return up
def fit(o, maxw):
    bpy.context.view_layer.update()
    if o.dimensions.x > maxw: o.scale = (maxw / o.dimensions.x,) * 3


# ───────────── glTF assets (robot hero, props) ─────────────
def import_glb(path):
    """import a .glb into the current shot collection; returns the new objects"""
    lc = bpy.context.view_layer.layer_collection.children[K.STAGE.name]; bpy.context.view_layer.active_layer_collection = lc
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]
def world_bounds(objs, evaluated=True):
    dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in objs:
        if o.type != 'MESH': continue
        eo_ = o.evaluated_get(dg) if evaluated else o
        for c in eo_.bound_box:
            w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi
def fit_objs(objs, height, floor_z=None):
    """wrap imported objects in two empties: inner centres them, outer scales to `height`; returns outer"""
    bpy.context.view_layer.update(); lo, hi = world_bounds(objs); c = (lo + hi) / 2; h = max(hi.z - lo.z, 1e-3)
    inner = K.empty('inner'); outer = K.empty('outer')
    for o in objs:
        if o.parent is None: o.parent = inner
    inner.location = (-c.x, -c.y, -c.z); inner.parent = outer; outer.scale = (height / h,) * 3
    return outer, inner
def play(arm, name, lt, loop=True, speed=1.0):
    act = bpy.data.actions.get(name)
    if act is None: return
    if arm.animation_data is None: arm.animation_data_create()
    if arm.animation_data.action != act:
        arm.animation_data.action = act
        try:
            if act.slots and arm.animation_data.action_slot is None: arm.animation_data.action_slot = act.slots[0]
        except Exception: pass
    a0, a1 = act.frame_range; n = max(1.0, a1 - a0); f = lt * 24 * speed; f = a0 + ((f % n) if loop else min(f, n))
    bpy.context.scene.frame_set(int(f), subframe=f - int(f))

ROBOT_MOODS = dict(shock=('Idle', 'Jump'), point=('ThumbsUp', None), wave=('Wave', None), grin=('Dance', None), think=('No', None), smirk=('Yes', None))
def scene_hero_robot(v, X, path):
    th = X['th']; objs = import_glb(path); arm = next(o for o in objs if o.type == 'ARMATURE'); head = next((o for o in objs if o.name.startswith('Head') and o.type == 'MESH'), None)
    play(arm, 'Idle', 0); outer, inner = fit_objs(objs, 5.6)
    lab = label_pill(str(v['label']).upper(), th, z=-1.9) if v.get('label') else None
    mood = v.get('mood', 'grin'); pre, post = ROBOT_MOODS.get(mood, ROBOT_MOODS['grin']); orb = orbiters(th, 5, 3.8) if mood in ('wave', 'point') else None
    keys = head.data.shape_keys.key_blocks if head is not None and head.data.shape_keys else None
    k0 = outer.scale[0]; hh = 5.6 / k0      # height in the model's own units, measured at fit time
    def update(lt, d, t):
        h = X['hit']
        if post and lt > h: play(arm, post, lt - h, loop=False, speed=1.1)
        else: play(arm, pre, lt, True, 1.0)
        sc = pop(lt, 0, 0.4) + 1e-3; outer.scale = (k0 * sc,) * 3; outer.location = (0, 0, FLOOR_Z + 0.02 + hh * k0 * sc / 2)
        outer.rotation_euler = (0, 0, math.sin(lt * 1.1) * 0.18)
        outer.location.x = 0; bpy.context.view_layer.update(); lo2, hi2 = world_bounds(objs); outer.location.x = -(lo2.x + hi2.x) / 2     # keep the robot centred while it dances
        if keys:
            for kb in keys:
                if kb.name != 'Basis': kb.value = 0.0
            if mood == 'shock' and 'Surprised' in keys: keys['Surprised'].value = eo(seg(lt, h, h + 0.2))
            if mood == 'think' and 'Sad' in keys: keys['Sad'].value = 0.5
        if orb: orb(t, 1.8)
        if lab: lab.scale = (pop(lt, 0.3, 0.4) + 1e-3,) * 3
    return update, dict(base_d=16.0, tz=0.6)
def scene_prop(v, X, model, path):
    th = X['th']; objs = import_glb(path); outer, inner = fit_objs(objs, 3.8); hold = K.empty('prop'); outer.parent = hold; orb = orbiters(th, 7, 3.6)
    lab = label_pill(str(v['label']).upper(), th) if v.get('label') else None
    def update(lt, d, t):
        s = 1.1 * pop(lt, 0, 0.55) + 1e-3; hold.scale = (s,) * 3; hold.location = (0, 0, 0.5 + math.sin(lt * 2.4) * 0.12); hold.rotation_euler = (0.18, 0, lt * 0.8)
        orb(t)
        if lab: lab.scale = (pop(lt, 0.3, 0.4) + 1e-3,) * 3
    return update, dict(base_d=14.0, tz=0.2)

# ───────────── scenes ─────────────
def scene_icon(v, X):
    th = X['th']; pr = None
    try: pr = assets.match_prop(X.get('text', '')) if X.get('props', True) else None
    except Exception as e: print('  prop lookup failed:', e)
    if pr:
        try: return scene_prop(v, X, *pr)
        except Exception as e: print('  prop import failed (%s), using built-in model' % e)
    root, upm = K.build_model(v.get('icon') or 'question', th); hold = K.empty('hold'); root.parent = hold; orb = orbiters(th, 7, 3.4)
    lab = label_pill(str(v['label']).upper(), th) if v.get('label') else None
    def update(lt, d, t):
        s = 1.15 * pop(lt, 0, 0.55) + 1e-3; upm(t); hold.scale = (s,) * 3; hold.location = (0, 0, 0.5 + math.sin(lt * 2.4) * 0.12); orb(t)
        if lab: lab.scale = (pop(lt, 0.3, 0.4) + 1e-3,) * 3
    return update, dict(base_d=14.0, tz=0.2)
def scene_big(v, X):
    th = X['th']; txt = K.text3d('0', 3.4, K.plastic(th['acc'], 0.22, 1.0), 0.8, (0, -0.6, 0.6), bevel=0.06); lab = label_pill(str(v['label']).upper(), th, z=-0.95) if v.get('label') else None
    ring = None
    if v.get('ring') is not None:
        K.torus(3.0, 0.22, K.plastic(th['card'], 0.4), (0, 0.4, 0.6), 96, 20); ring = K.torus(3.0, 0.24, K.plastic(th['acc'], 0.2, 0.6), (0, 0.38, 0.6), 96, 20, arc=TAU * clamp(v['ring'] / 100))
        ring.rotation_euler = (0, 0, 0); ring.rotation_mode = 'XYZ'
    def update(lt, d, t):
        p = eo(seg(lt, 0.05, 0.9)); val = v.get('value')
        s = (v.get('pre', '') + (str(v.get('text', '')) if val is None else (f"{val * p:,.{v.get('dec', 0)}f}")) + v.get('suf', ''))
        K.set_text(txt, s); txt.scale = (1, 1, 1); fit(txt, 4.6); sc = pop(lt, 0, 0.5) + 1e-3; txt.scale = tuple(a * sc for a in txt.scale)
        if lab: lab.scale = (pop(lt, 0.45, 0.4) + 1e-3,) * 3
    return update, dict(base_d=14.0, tz=0.3)
def scene_bars(v, X):
    th = X['th']; items = v['items'][:4]; n = len(items); mx = max(i['value'] for i in items); w = min(1.2, 4.4 / n - 0.35); gap = 0.4; x0 = -(n * w + (n - 1) * gap) / 2 + w / 2
    bars, vt = [], []
    for k, it in enumerate(items):
        c = th['acc'] if it['value'] == mx else th['acc2']; b = K.box((w, w, 1.0), K.plastic(c, 0.22, 0.7), 0.1, (x0 + k * (w + gap), 0, FLOOR_Z + 0.5)); bars.append(b)
        vt.append(K.text3d('0', 0.8, K.plastic('#FFFFFF', 0.3), 0.14, (x0 + k * (w + gap), -0.7, 0), maxw=w + 0.4)); K.text3d(str(it['label']).upper()[:9], 0.38, K.plastic(th['acc'], 0.3), 0.1, (x0 + k * (w + gap), -0.8, FLOOR_Z + 0.02 + 0.28), maxw=w + 0.3).rotation_euler = (math.radians(55), 0, 0)
    def update(lt, d, t):
        for k, it in enumerate(items):
            g = clamp(eob(seg(lt, 0.1 + 0.18 * k, 0.8 + 0.18 * k)), 0, 1.06); h = max(0.05, 4.4 * it['value'] / mx * g)
            bars[k].scale = (1, 1, h); bars[k].location.z = FLOOR_Z + h / 2 + 0.02; vt[k].location.z = FLOOR_Z + h + 0.65
            K.set_text(vt[k], v.get('pre', '') + f"{it['value'] * clamp(g):,.{v.get('dec', 0)}f}" + v.get('suf', ''))
    return update, dict(base_d=15.0, tz=0.8)
def scene_myth(v, X):
    th = X['th']; fact = v.get('kind') == 'fact'; slab = K.box((4.4, 0.55, 3.3), K.plastic(th['card'], 0.3, 0.7), 0.22, (0, 0.2, 0.4))
    tx = K.text3d(str(v.get('text', '')).upper().replace(' ', '\n') if len(str(v.get('text', ''))) > 12 else str(v.get('text', '')).upper(), 0.9, K.plastic('#FFFFFF', 0.3), 0.16, (0, -0.2, 1.05), maxw=3.7)
    badge = K.box((1.9, 0.4, 0.8), K.plastic('#2FB45A' if fact else '#D62839', 0.3, 0.6), 0.3, (0, -0.1, 2.35)); bt = K.text3d('FACT' if fact else 'MYTH', 0.55, K.plastic('#FFFFFF', 0.3), 0.1, (0, -0.4, 2.35), maxw=1.6)
    if fact: mark = K.outline([(x * 0.7, z * 0.7) for x, z in K.check_pts()], 0.5, K.plastic('#2FB45A', 0.2, 1.0), 0.1, (0, -0.6, -0.5))
    else:
        mark = K.empty('x', (0, -0.8, -0.55)); xm = K.plastic('#D62839', 0.2, 1.0)
        for ang in (45, -45): K.box((2.2, 0.36, 0.45), xm, 0.18, parent=mark).rotation_euler = (0, math.radians(ang), 0)
    def update(lt, d, t):
        sc = pop(lt, 0, 0.45) + 1e-3; slab.scale = (sc,) * 3; tx.scale = (sc * tx.scale.x / max(tx.scale.x, 1e-6),) * 3 if False else tx.scale
        for o in (badge, bt): o.scale = (pop(lt, 0.2, 0.35) + 1e-3,) * 3
        h = X['hit']; p = pop(lt, h, 0.3) if lt > h else 0.0; mark.scale = (p * 1.0 + 1e-3,) * 3; mark.rotation_euler = (0, 0, (1 - clamp(p)) * 0.4)
    return update, dict(base_d=14.5, tz=0.5)
def scene_warn(v, X):
    th = X['th']; wall = K.box((60, 0.3, 40), K.matte('#4A0F18', 0.7), 0.0, (0, 6, 8)); tri = K.outline([(-2.2, -1.6), (2.2, -1.6), (0, 2.3)], 0.7, K.plastic('#E0222F', 0.25, 0.8), 0.3, (0, -0.4, 0.6))
    mk = K.text3d('!', 3.0, K.plastic('#FFFFFF', 0.3), 0.3, (0, -0.95, 0.2)); lab = label_pill(str(v['label']).upper(), th, z=-1.9, col='#FFD43B') if v.get('label') else None
    lg = bpy.data.lights.new('wl', 'POINT'); lg.energy = 3000; lg.color = (1, 0.1, 0.1); lo = bpy.data.objects.new('wl', lg); K.link(lo); lo.location = (0, -5, 1)
    def update(lt, d, t):
        s = (pop(lt, 0, 0.4) + 1e-3) * (1 + max(0, math.sin(lt * 6)) * 0.05); sh = math.sin(lt * 60) * 0.12 * max(0, 1 - lt * 2) if lt < 0.5 else 0
        for o in (tri, mk): o.scale = (s,) * 3; o.location.x = sh
        lg.energy = 2500 + 1800 * max(0, math.sin(lt * 6))
        if lab: lab.scale = (pop(lt, 0.3, 0.4) + 1e-3,) * 3
    return update, dict(base_d=14.0, tz=0.4, shake=True)
def scene_quote(v, X):
    th = X['th']; words = str(v.get('text', '')).upper().split()[:3] or ['']; n = len(words); objs = []
    for k, w in enumerate(words):
        o = K.text3d(w, 1.9 if n < 3 else 1.5, K.plastic(th['acc'] if k == n - 1 else ('#FFFFFF' if th['dark'] else '#26324A'), 0.28, 0.7), 0.55, (0, -0.2, 1.6 - k * 1.9), maxw=4.5, bevel=0.05); objs.append(o)
    bar = K.box((1.0, 0.25, 0.22), K.plastic(th['acc2'], 0.3), 0.1, (0, -0.1, 1.6 - n * 1.9 + 0.5)); ic = None
    if v.get('icon'): ic = K.build_model(v['icon'], th)
    def update(lt, d, t):
        for k, o in enumerate(objs): s = pop(lt, 0.05 + 0.2 * k, 0.4) + 1e-3; o.scale = (s,) * 3 if False else o.scale
        for k, o in enumerate(objs): o.rotation_euler.x = math.radians(90) + (1 - clamp(pop(lt, 0.05 + 0.2 * k, 0.45))) * 0.8; o.location.y = -0.2 + (1 - clamp(pop(lt, 0.05 + 0.2 * k, 0.45))) * 1.2
        bar.scale = (4.0 * eo(seg(lt, 0.2, 0.9)) + 1e-3, 1, 1)
        if ic: ic[1](t); ic[0].scale = (0.32,) * 3; ic[0].location = (0, 0, 4.1 + math.sin(lt * 2) * 0.1)
    return update, dict(base_d=14.5, tz=0.6)

# ───────────── mannequin (hero + x-ray) ─────────────
class Mannequin:
    def __init__(self, th, xray=False):
        self.th = th; self.xray = xray
        skin = K.clay('#E8B89A', 0.5); shirt = K.plastic(th['acc2'], 0.4, 0.3); pants = K.clay('#24304D', 0.6)
        if xray:
            gl = K._mat('holo', K.srgb('#35D0EC'), Roughness=0.2, Alpha=0.28, **{'Emission Color': K.srgb('#35D0EC'), 'Emission Strength': 0.9}); gl.surface_render_method = 'BLENDED'; shirt = pants = gl
        self.root = K.empty('man', (0, 0, 0)); R = self.root
        self.torso = K.lathe([(0.01, 0.0), (0.75, 0.05), (0.95, 0.9), (1.0, 1.7), (0.85, 2.3), (0.45, 2.55), (0.01, 2.6)], shirt, 48, (0, 0, 0), R)
        self.neck = K.cylinder(0.25, 0.4, skin, (0, 0, 2.7), 24, 0.02, R); self.head = K.empty('head', (0, 0, 3.4), R)
        K.sphere(0.72, skin, (0, 0, 0), 48, 24, self.head, (1, 0.95, 1.05))
        hair = K.sphere(0.76, K.clay('#3B2A20', 0.7), (0, 0.1, 0.13), 40, 20, self.head, (1.0, 0.95, 0.85))
        self.eyes = []; self.pupils = []
        for sx in (-1, 1):
            e = K.sphere(0.15, K.plastic('#FFFFFF', 0.2, 0), (sx * 0.27, -0.62, 0.1), 20, 10, self.head, (1, 0.5, 1.15)); self.eyes.append(e)
            self.pupils.append(K.sphere(0.075, K.matte('#101014', 0.2), (sx * 0.27, -0.69, 0.1), 16, 8, self.head))
        self.brows = [K.box((0.32, 0.07, 0.07), K.matte('#3B2A20'), 0.02, (sx * 0.27, -0.64, 0.36), self.head) for sx in (-1, 1)]
        self.mouth = K.sphere(0.13, K.matte('#6B2A2A', 0.5), (0, -0.66, -0.3), 20, 10, self.head, (1.4, 0.4, 0.8))
        self.cheeks = [K.sphere(0.12, K.matte('#F29AA7', 0.8), (sx * 0.43, -0.55, -0.12), 14, 8, self.head, (1, 0.3, 0.7)) for sx in (-1, 1)]
        self.arms = {}
        for sx, name in ((1, 'R'), (-1, 'L')):
            sh = K.empty('sh' + name, (sx * 1.0, 0, 2.05), R); K.sphere(0.3, shirt, (0, 0, 0), 24, 12, sh)
            K.cylinder(0.24, 1.1, shirt, (0, 0, -0.55), 24, 0.03, sh); el = K.empty('el' + name, (0, 0, -1.1), sh); K.sphere(0.25, skin, (0, 0, 0), 20, 10, el)
            K.cylinder(0.21, 1.0, skin, (0, 0, -0.5), 24, 0.03, el); K.sphere(0.27, skin, (0, 0, -1.05), 24, 12, el); self.arms[name] = (sh, el)
        for sx in (-1, 1):
            K.cylinder(0.34, 2.6, pants, (sx * 0.45, 0, -1.3), 32, 0.04, R); K.box((0.7, 1.0, 0.3), K.plastic('#F4F1EA', 0.4), 0.1, (sx * 0.45, -0.25, -2.65), R)
        self.heart = None
        if xray:
            ribm = K.plastic('#EAF7FF', 0.3, 0.5)
            for i in range(6): z = 0.7 + i * 0.28; K.torus(0.62 - 0.03 * i, 0.04, ribm, (0, -0.0, z), 40, 8, R, arc=math.pi * 1.6).rotation_euler = (math.pi / 2, 0, math.pi * 0.7)
            for i in range(10): K.sphere(0.09, ribm, (0, 0.25, 0.2 + i * 0.25), 12, 6, R)
            self.heart = K.outline(K.heart_pts(36, 0.03), 0.3, K.plastic('#E0243A', 0.2, 1.0), 0.06, (-0.18, -0.35, 1.25), R)
            K.sphere(0.3, K.plastic('#F08FA3', 0.3, 0.6), (0.2, -0.25, 0.55), 24, 12, R, (1, 0.7, 1.4))
    def pose(self, mood, lt, hit):
        A = self.arms; R_ = A['R']; L_ = A['L']; react = lt > hit; bob = math.sin(lt * 3) * 0.04
        for s, e in A.values(): s.rotation_euler = (0, 0, 0); e.rotation_euler = (0, 0, 0)
        self.head.rotation_euler = (0, 0, 0); self.root.location.z = bob; self.root.rotation_euler = (0, 0, math.sin(lt * 1.2) * 0.12)
        eyes_s = 1.0; mouth = (1.4, 0.4, 0.8); brow = 0.0
        if mood == 'shock':
            k = eo(seg(lt, hit, hit + 0.18)) if react else 0
            for n, sgn in (('R', 1), ('L', -1)): A[n][0].rotation_euler = (0, sgn * -(0.4 + 1.8 * k), 0); A[n][1].rotation_euler = (-0.5 * k, 0, 0)
            eyes_s = 1 + 0.5 * k; mouth = (0.8 + 0.5 * k, 0.5, 1.0 + 1.6 * k); brow = k; self.root.location.x = math.sin(lt * 70) * 0.08 * max(0, 1 - (lt - hit) * 2) if react else 0
        elif mood == 'point':
            k = eo(seg(lt, 0.05, 0.4)); R_[0].rotation_euler = (-0.2 * k, -2.5 * k, 0); R_[1].rotation_euler = (0, 0, 0); L_[0].rotation_euler = (0, 0.3, 0); mouth = (2.2, 0.4, 1.0)
        elif mood == 'wave':
            k = eo(seg(lt, 0.05, 0.4)); R_[0].rotation_euler = (0, -2.6 * k, 0); R_[1].rotation_euler = (0, math.sin(lt * 9) * 0.5 * k, 0); mouth = (2.2, 0.4, 1.0)
        elif mood == 'think':
            k = eo(seg(lt, 0.05, 0.5)); R_[0].rotation_euler = (-1.1 * k, -0.35 * k, 0); R_[1].rotation_euler = (-2.0 * k, 0, 0); self.head.rotation_euler = (0, 0.12 * math.sin(lt * 1.4), 0.15); mouth = (0.7, 0.4, 0.5); brow = 0.6
        elif mood == 'smirk':
            R_[0].rotation_euler = (0, -0.6, 0); L_[0].rotation_euler = (0, 0.6, 0); R_[1].rotation_euler = (-1.2, 0, 0); L_[1].rotation_euler = (-1.2, 0, 0); mouth = (1.6, 0.4, 0.55); brow = 0.3
        else:  # grin: hands on hips
            R_[0].rotation_euler = (0, -0.55, 0); L_[0].rotation_euler = (0, 0.55, 0); R_[1].rotation_euler = (-1.3, 0, 0); L_[1].rotation_euler = (-1.3, 0, 0); mouth = (2.4, 0.4, 0.8); brow = 0.2
        for e in self.eyes: e.scale = (1, 0.5, 1.15 * eyes_s)
        for b in self.brows: b.location.z = 0.36 + 0.14 * brow
        self.mouth.scale = mouth
        if self.heart: b = 1 + max(0, math.sin(lt * 7)) * 0.16; self.heart.scale = (b, b, b)
def scene_hero(v, X):
    rp = assets.robot() if X.get('props', True) else None
    if rp:
        try: return scene_hero_robot(v, X, rp)
        except Exception as e: print('  robot failed (%s), using mannequin' % e)
    th = X['th']; m = Mannequin(th); m.root.location = (0, 0, -1.6 + 3.0 * 0.0); m.root.scale = (0.86,) * 3
    lab = label_pill(str(v['label']).upper(), th, z=-1.9) if v.get('label') else None
    mood = v.get('mood', 'grin'); orb = orbiters(th, 5, 3.6) if mood in ('wave', 'point') else None
    base_z = FLOOR_Z + 2.65 * 0.86
    def update(lt, d, t):
        m.pose(mood, lt, X['hit']); m.root.location.z += base_z; s = 0.86 * pop(lt, 0, 0.35) + 1e-3; m.root.scale = (s,) * 3
        if orb: orb(t, 1.3)
        if lab: lab.scale = (pop(lt, 0.3, 0.4) + 1e-3,) * 3
    return update, dict(base_d=16.5, tz=1.3)
def scene_xray(v, X):
    th = X['th']; m = Mannequin(th, xray=True); s0 = 0.86; base_z = FLOOR_Z + 2.65 * s0; wall = K.box((70, 0.3, 50), K.matte('#06121F', 0.6), 0.0, (0, 6.5, 8))
    lab = label_pill(str(v.get('label') or 'INSIDE YOUR BODY').upper(), th, z=-1.9, col='#35D0EC')
    def update(lt, d, t):
        m.pose('shock', lt, 99); m.root.location.z += base_z; s = s0 * pop(lt, 0, 0.35) + 1e-3; m.root.scale = (s,) * 3; lab.scale = (pop(lt, 0.3, 0.4) + 1e-3,) * 3
    return update, dict(base_d=13.5, tz=0.8)

SCENES = dict(icon=scene_icon, big=scene_big, bars=scene_bars, myth=scene_myth, warn=scene_warn, quote=scene_quote, hero=scene_hero, xray=scene_xray, list=scene_quote)
