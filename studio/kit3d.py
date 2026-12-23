"""Studio 3D kit (runs inside Blender's python, `import bpy`): materials, shape builders, a procedural model library and a mannequin.
Everything is generated from code (no downloads needed); assets.py can add Poly Haven CC0 models/HDRIs when the PC is online."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Euler, Matrix

TAU = math.tau
FONT = None
STAGE = None          # collection of the current shot

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)

# ───────────── stage management ─────────────
def begin_shot():
    global STAGE
    STAGE = bpy.data.collections.new('shot'); bpy.context.scene.collection.children.link(STAGE); return STAGE
def end_shot():
    global STAGE
    if STAGE is None: return
    for o in list(STAGE.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.scene.collection.children.unlink(STAGE); bpy.data.collections.remove(STAGE); STAGE = None
    bpy.data.orphans_purge(do_recursive=True)

def link(o):
    STAGE.objects.link(o); return o
def empty(name='e', loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); link(o); o.location = loc
    if parent: o.parent = parent
    return o
def mesh_obj(name, verts, faces, mat=None, smooth=True, parent=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); link(o); o.location = loc
    if mat: me.materials.append(mat)
    if parent: o.parent = parent
    return o
def mod(o, kind, **kw):
    m = o.modifiers.new(kind, kind)
    for k, v in kw.items(): setattr(m, k, v)
    return m
def smooth(o, bevel=0.0, seg=3, sub=0):
    if bevel: mod(o, 'BEVEL', width=bevel, segments=seg, limit_method='ANGLE', angle_limit=math.radians(35), harden_normals=False)
    if sub: mod(o, 'SUBSURF', levels=sub, render_levels=sub)
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    return o

# ───────────── materials ─────────────
def _mat(name, base, **inp):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = base if len(base) == 4 else (*base, 1)
    for k, v in inp.items():
        if k in b.inputs: b.inputs[k].default_value = v
    return m
def plastic(c, rough=0.28, coat=0.6): return _mat('plastic', srgb(c) if isinstance(c, str) else c, Roughness=rough, **{'Coat Weight': coat, 'Coat Roughness': 0.08})
def metal(c, rough=0.18): return _mat('metal', srgb(c) if isinstance(c, str) else c, Metallic=1.0, Roughness=rough)
def clay(c, rough=0.55): return _mat('clay', srgb(c) if isinstance(c, str) else c, Roughness=rough, **{'Subsurface Weight': 0.15})
def glass(c='#BFE3F2', rough=0.04, ior=1.45):
    return _mat('glass', srgb(c), Roughness=rough, IOR=ior, **{'Transmission Weight': 1.0})
def emit(c, strength=6.0):
    col = srgb(c) if isinstance(c, str) else c
    return _mat('emit', col, **{'Emission Color': col, 'Emission Strength': strength, 'Roughness': 0.5})
def matte(c, rough=0.9): return _mat('matte', srgb(c) if isinstance(c, str) else c, Roughness=rough)
def glow_alpha(m, a):
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = a; return m

# ───────────── shape builders ─────────────
def box(size=(1, 1, 1), mat=None, bevel=0.06, loc=(0, 0, 0), parent=None):
    x, y, z = [s / 2 for s in size]
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh_obj('box', v, f, mat, loc=loc, parent=parent); return smooth(o, bevel, 4)
def sphere(r=1, mat=None, loc=(0, 0, 0), seg=48, rings=24, parent=None, scale=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    me = bpy.data.meshes.new('sph'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new('sph', me); link(o); o.location = loc; o.scale = scale
    if mat: me.materials.append(mat)
    if parent: o.parent = parent
    return o
def cylinder(r=1, h=1, mat=None, loc=(0, 0, 0), seg=48, bevel=0.03, parent=None, r2=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    me = bpy.data.meshes.new('cyl'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('cyl', me); link(o); o.location = loc
    if mat: me.materials.append(mat)
    if parent: o.parent = parent
    return smooth(o, bevel, 3)
def torus(R=1, r=0.2, mat=None, loc=(0, 0, 0), seg=64, tseg=24, parent=None, arc=TAU):
    n = max(3, int(seg * arc / TAU)); verts, faces = [], []
    for i in range(n + 1):
        a = arc * i / n
        for j in range(tseg):
            b = TAU * j / tseg
            verts.append(((R + r * math.cos(b)) * math.cos(a), r * math.sin(b), (R + r * math.cos(b)) * math.sin(a)))
    for i in range(n):
        for j in range(tseg):
            a, b = i * tseg + j, i * tseg + (j + 1) % tseg
            faces.append((a, b, b + tseg, a + tseg))
    return mesh_obj('torus', verts, faces, mat, loc=loc, parent=parent)   # lies in the XZ plane (faces the camera)
def lathe(profile, mat=None, seg=56, loc=(0, 0, 0), parent=None, sub=1):
    """profile = [(radius, z), ...] bottom to top; revolve around Z"""
    verts, faces = [], []
    for (r, z) in profile:
        for k in range(seg): a = TAU * k / seg; verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(len(profile) - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    o = mesh_obj('lathe', verts, faces, mat, loc=loc, parent=parent)
    if sub: mod(o, 'SUBSURF', levels=sub, render_levels=sub)
    return o
def outline(pts, depth=0.4, mat=None, bevel=0.05, loc=(0, 0, 0), parent=None):
    """extrude a closed 2D outline (x, z) into a bevelled solid facing the camera (-Y)"""
    n = len(pts); h = depth / 2
    verts = [(x, -h, z) for x, z in pts] + [(x, h, z) for x, z in pts]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n): j = (i + 1) % n; faces.append((i, j, j + n, i + n))
    o = mesh_obj('outline', verts, faces, mat, smooth=False, loc=loc, parent=parent)
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    mod(o, 'BEVEL', width=bevel, segments=4, limit_method='ANGLE', angle_limit=math.radians(30))
    return o
def text3d(s, size=1.0, mat=None, depth=0.12, loc=(0, 0, 0), parent=None, maxw=None, align='CENTER', bevel=0.012):
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = str(s); cu.size = size; cu.extrude = depth / 2; cu.bevel_depth = bevel; cu.bevel_resolution = 3
    cu.align_x = align; cu.align_y = 'CENTER'
    if FONT: cu.font = FONT
    o = bpy.data.objects.new('txt', cu); link(o); o.location = loc; o.rotation_euler = (math.radians(90), 0, 0)
    if mat: cu.materials.append(mat)
    if parent: o.parent = parent
    if maxw:
        bpy.context.view_layer.update(); w = o.dimensions.x
        if w > maxw: o.scale = (maxw / w,) * 3
    return o
def set_text(o, s): o.data.body = str(s)

# ───────────── 2D outlines ─────────────
def heart_pts(n=72, s=0.115):
    return [(s * 16 * math.sin(t) ** 3, s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) + 0.1) for t in [TAU * i / n for i in range(n)]]
def star_pts(R=1.5, r=0.7, k=5, round_=True):
    pts = []
    for i in range(k * 2):
        a = math.pi / 2 + i * math.pi / k; q = R if i % 2 == 0 else r; pts.append((q * math.cos(a), q * math.sin(a)))
    return pts
def bolt_pts(): return [(0.3, 1.7), (-1.0, -0.1), (-0.1, -0.1), (-0.5, -1.7), (1.0, 0.3), (0.1, 0.3), (0.9, 1.7)]
def shield_pts(n=40):
    L = [(-1.2, 1.4), (0, 1.8), (1.2, 1.4)]; R_ = []
    for i in range(n + 1): t = i / n; R_.append((1.2 * (1 - t ** 2.2) ** 0.8 * (1 - 0.15 * t), 1.4 - 3.4 * t))
    right = [(x, z) for x, z in R_]; left = [(-x, z) for x, z in reversed(R_[:-1])]
    return [(0, 1.8), (1.2, 1.4)] + right[1:] + left + [(-1.2, 1.4)]
def leaf_pts(n=30):
    up = [(0.0, -1.5 + 3.0 * t) for t in [i / n for i in range(n + 1)]]; pts = []
    for i in range(n + 1): t = i / n; pts.append((1.0 * math.sin(math.pi * t) ** 0.9 * (1 - 0.3 * t), -1.5 + 3.0 * t))
    for i in range(n, -1, -1): t = i / n; pts.append((-1.0 * math.sin(math.pi * t) ** 0.9 * (1 - 0.3 * t), -1.5 + 3.0 * t))
    return pts
def crescent_pts(n=40):
    outer = [(1.5 * math.cos(a), 1.5 * math.sin(a)) for a in [math.radians(40 + 280 * i / n) for i in range(n + 1)]]
    inner = [(0.55 + 1.2 * math.cos(a), 0.0 + 1.2 * math.sin(a)) for a in [math.radians(320 - 280 * i / n) for i in range(n + 1)]]
    return outer + inner
def thick_polyline(path, w=0.36):
    """closed outline around a polyline (mitre-free, fine for check marks)"""
    L, R_ = [], []
    for i, (x, z) in enumerate(path):
        a = path[max(0, i - 1)]; b = path[min(len(path) - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dz) or 1; nx, nz = -dz / n, dx / n
        L.append((x + nx * w / 2, z + nz * w / 2)); R_.append((x - nx * w / 2, z - nz * w / 2))
    return L + R_[::-1]
def check_pts(): return thick_polyline([(-1.25, 0.0), (-0.5, -0.8), (1.3, 1.0)], 0.5)
def arrow_pts(): return [(-1.6, -0.35), (0.4, -0.35), (0.4, -1.0), (1.8, 0.0), (0.4, 1.0), (0.4, 0.35), (-1.6, 0.35)]

# ───────────── model library: each builder returns (root, update(t)) ─────────────
def _root(): return empty('model')
def m_heart(th=None):
    r = _root(); o = outline(heart_pts(), 1.0, plastic('#E0243A', 0.18, 1.0), 0.28, parent=r); mod(o, 'SUBSURF', levels=2, render_levels=2)
    return r, lambda t: setattr(r, 'scale', (1 + max(0, math.sin(t * 7)) * 0.10,) * 3)
def m_star(th=None):
    r = _root(); o = outline(star_pts(1.7, 0.78), 0.55, metal('#FFC83A', 0.2), 0.12, parent=r); return r, lambda t: setattr(r, 'rotation_euler', (0, 0, math.sin(t * 1.5) * 0.35))
def m_bolt(th=None):
    r = _root(); outline(bolt_pts(), 0.6, plastic('#FFC400', 0.2, 1.0), 0.1, parent=r); return r, lambda t: setattr(r, 'rotation_euler', (0, 0, math.sin(t * 2) * 0.12))
def m_shield(th=None):
    r = _root(); outline(shield_pts(), 0.5, plastic('#3A7BD5', 0.2), 0.12, parent=r); c = outline([(x * 0.55, z * 0.55 + 0.1) for x, z in check_pts()], 0.2, plastic('#FFFFFF', 0.3), 0.05, parent=r); c.location.y = -0.3
    return r, lambda t: setattr(r, 'rotation_euler', (0, 0, math.sin(t * 1.4) * 0.3))
def m_leaf(th=None):
    r = _root(); outline(leaf_pts(), 0.35, plastic('#4FBF6B', 0.35), 0.1, parent=r).rotation_euler = (0, 0.5, 0); box((0.08, 0.06, 3.0), plastic('#2E7D45'), 0.02, loc=(0, -0.22, 0), parent=r).rotation_euler = (0, 0.5, 0)
    return r, lambda t: setattr(r, 'rotation_euler', (0, 0, math.sin(t * 1.3) * 0.4))
def m_moon(th=None):
    r = _root(); a = cylinder(1.6, 0.7, plastic('#FFD76A', 0.4, 0.2), (0, 0, 0), 72, 0.1, r); a.rotation_euler = (math.radians(90), 0, 0)
    cut = cylinder(1.35, 1.2, matte('#000000'), (0.75, 0, 0.25), 72, 0.0, r); cut.rotation_euler = (math.radians(90), 0, 0); cut.hide_render = True; cut.hide_viewport = True
    mod(a, 'BOOLEAN', operation='DIFFERENCE', object=cut, solver='EXACT')
    for i, (x, z, s) in enumerate([(1.6, 1.3, 0.2), (2.0, -0.2, 0.14), (1.3, -1.2, 0.17)]): sphere(s, emit('#FFFFFF', 8), (x, -0.1, z), 16, 8, parent=r)
    return r, lambda t: setattr(r, 'rotation_euler', (0, 0, math.sin(t * 1.2) * 0.3))
def m_clock(th=None):
    r = _root(); face = cylinder(1.7, 0.3, plastic('#FFFFFF', 0.35), (0, 0, 0), 64, 0.05, r); face.rotation_euler = (math.radians(90), 0, 0)
    rim = torus(1.72, 0.14, metal('#2B2B33', 0.25), (0, -0.05, 0), 72, 18, r)
    for k in range(12):
        a = TAU * k / 12; box((0.07, 0.06, 0.28 if k % 3 == 0 else 0.15), matte('#1A1A1E'), 0.01, (1.42 * math.sin(a), -0.17, 1.42 * math.cos(a)), r).rotation_euler = (0, -a, 0)
    hp = empty('hp', (0, -0.22, 0), r); mp = empty('mp', (0, -0.26, 0), r)
    box((0.14, 0.05, 0.95), matte('#1A1A1E'), 0.02, (0, 0, 0.42), hp); box((0.09, 0.05, 1.35), matte('#D62839'), 0.02, (0, 0, 0.6), mp); sphere(0.12, matte('#1A1A1E'), (0, -0.3, 0), 16, 8, r)
    def up(t): mp.rotation_euler = (0, -t * 2.6, 0); hp.rotation_euler = (0, -t * 2.6 / 12, 0)
    return r, up
def m_calendar(th=None):
    r = _root(); box((3.0, 0.4, 3.2), plastic('#FFFFFF', 0.4), 0.12, parent=r); box((3.0, 0.45, 0.95), plastic('#D62839', 0.3), 0.1, (0, -0.02, 1.13), r)
    for x in (-0.8, 0.8): cylinder(0.12, 0.7, metal('#2B2B33'), (x, 0, 1.75), 24, 0.02, r).rotation_euler = (0, 0, 0)
    for rr_ in range(3):
        for c in range(4): box((0.42, 0.06, 0.34), plastic('#D62839' if rr_ * 4 + c == 6 else '#E2DDD0', 0.5), 0.03, (-1.05 + c * 0.7, -0.22, 0.25 - rr_ * 0.62), r)
    return r, lambda t: setattr(r, 'rotation_euler', (0, 0, math.sin(t * 1.3) * 0.25))
def m_globe(th=None):
    r = _root(); m = bpy.data.materials.new('globe'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = 1.6; tex.inputs['Detail'].default_value = 8; tex.inputs['Roughness'].default_value = 0.55
    co = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(co.outputs['Object'], tex.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.5; ramp.color_ramp.elements[0].color = srgb('#1F6FD1'); ramp.color_ramp.elements[1].position = 0.53; ramp.color_ramp.elements[1].color = srgb('#3FA34D')
    nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.4
    g = sphere(1.7, m, (0, 0, 0), 96, 48, r); at = sphere(1.82, emit('#7CC8FF', 0.6), (0, 0, 0), 64, 32, r); glow_alpha(at.data.materials[0], 0.18); at.data.materials[0].surface_render_method = 'BLENDED'
    return r, lambda t: setattr(g, 'rotation_euler', (0.35, 0, t * 0.5))
def m_money(th=None):
    r = _root(); c = cylinder(1.7, 0.36, metal('#FFC83A', 0.22), (0, 0, 0), 72, 0.08, r); c.rotation_euler = (math.radians(90), 0, 0)
    t_ = torus(1.45, 0.07, metal('#E0A91E', 0.25), (0, -0.19, 0), 72, 12, r); t3 = text3d('$', 2.6, metal('#FFE08A', 0.25), 0.16, (0, -0.2, 0), r)
    return r, lambda t: setattr(r, 'rotation_euler', (0, 0, t * 1.4))
def m_lock(th=None):
    r = _root(); box((2.6, 1.0, 2.0), metal('#FFB938', 0.28), 0.22, (0, 0, -0.5), r); sh = torus(0.85, 0.18, metal('#C9C2B5', 0.2), (0, 0, 0.5), 48, 16, r, arc=math.pi)
    sphere(0.22, matte('#1A1A1E'), (0, -0.52, -0.35), 24, 12, r); box((0.14, 0.1, 0.55), matte('#1A1A1E'), 0.02, (0, -0.52, -0.75), r)
    return r, lambda t: setattr(r, 'rotation_euler', (0, 0, math.sin(t * 1.5) * 0.35))
def m_rocket(th=None):
    r = _root(); body = lathe([(0.01, -2.0), (0.85, -1.6), (1.0, -0.6), (0.95, 0.9), (0.6, 1.9), (0.01, 2.6)], plastic('#F4F1EA', 0.25), 56, parent=r)
    for a in (0, 2.094, 4.188):
        fp = empty('fin', (0, 0, -1.0), r); fp.rotation_euler = (0, 0, a); outline([(0.85, -0.2), (2.0, -1.1), (2.0, -0.3), (0.85, 1.3)], 0.14, plastic('#D62839', 0.3), 0.04, parent=fp).rotation_euler = (0, 0, 0)
        # the outline lies in XZ; the empty swings it around the body
    win = sphere(0.42, glass('#7CC8FF', 0.03), (0, -0.85, 0.5), 32, 16, r); sphere(0.5, plastic('#3A7BD5', 0.2), (0, -0.8, 0.5), 32, 16, r, (1, 0.3, 1))
    fl = cylinder(0.6, 1.5, emit('#FF8A3D', 8), (0, 0, -2.8), 32, 0.0, r, r2=0.02); fl.rotation_euler = (math.pi, 0, 0)
    def up(t): r.rotation_euler = (0, 0.5, 0); fl.scale = (1 + 0.1 * math.sin(t * 40), 1 + 0.1 * math.sin(t * 40), 1 + 0.25 * math.sin(t * 33)); r.location.z = math.sin(t * 2) * 0.12
    return r, up
def m_bulb(th=None):
    r = _root(); gl = sphere(1.35, glass('#FFF3C2', 0.02), (0, 0, 0.5), 64, 32, r); fil = sphere(0.3, emit('#FFD84A', 14), (0, 0, 0.5), 24, 12, r)
    for i, (rr_, z) in enumerate([(0.62, -1.0), (0.58, -1.3), (0.5, -1.6)]): cylinder(rr_, 0.26, metal('#B9B3A5' if i < 2 else '#8A8478', 0.3), (0, 0, z), 40, 0.04, r)
    return r, lambda t: setattr(fil.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', 10 + 5 * math.sin(t * 6))
def m_trophy(th=None):
    r = _root(); gold = metal('#FFC83A', 0.18)
    lathe([(0.01, -1.6), (0.95, -1.6), (0.95, -1.35), (0.3, -1.25), (0.22, -0.4), (0.9, 0.1), (1.35, 1.2), (1.4, 1.9), (1.2, 1.9), (0.0, 0.2)], gold, 64, parent=r)
    for s in (-1, 1): torus(0.55, 0.09, gold, (s * 1.45, 0, 1.25), 32, 12, r, arc=math.pi).rotation_euler = (0, 0, math.pi / 2 if s < 0 else -math.pi / 2)
    box((2.0, 1.2, 0.35), plastic('#6B4426', 0.4), 0.08, (0, 0, -1.85), r)
    return r, lambda t: setattr(r, 'rotation_euler', (0, 0, t * 0.9))
def m_book(th=None):
    r = _root(); box((2.4, 0.5, 3.1), plastic('#B8302F', 0.35), 0.1, (-0.0, 0.0, 0), r); box((2.1, 0.38, 2.9), matte('#F4F1EA'), 0.03, (0.12, -0.04, 0), r)
    for z in (-0.7, -0.2, 0.3, 0.8): box((1.5, 0.02, 0.07), matte('#C9C2B5'), 0.0, (0.1, -0.24, z), r)
    box((2.4, 0.52, 0.12), plastic('#8E2423', 0.35), 0.03, (0, 0, 1.52), r); return r, lambda t: setattr(r, 'rotation_euler', (0.15, 0, math.sin(t * 1.2) * 0.5))
def m_magnifier(th=None):
    r = _root(); torus(1.35, 0.17, metal('#3A3A44', 0.25), (0, 0, 0.5), 72, 18, r); g = cylinder(1.3, 0.06, glass('#BFE3F2', 0.02), (0, 0, 0.5), 64, 0.0, r); g.rotation_euler = (math.radians(90), 0, 0)
    h = cylinder(0.2, 2.0, plastic('#8A5A3C', 0.4), (1.45, 0, -1.55), 24, 0.04, r); h.rotation_euler = (0, math.radians(-45), 0)
    return r, lambda t: (setattr(r, 'location', (math.sin(t * 2) * 0.35, 0, math.cos(t * 1.7) * 0.15)), setattr(r, 'rotation_euler', (0, 0, math.sin(t * 1.3) * 0.2)))
def m_chart(th=None):
    r = _root(); bars = []
    for i, (h, c) in enumerate([(1.2, '#4AA8F0'), (2.2, '#4AA8F0'), (3.3, '#4FBF6B')]): bars.append((box((0.9, 0.9, 1.0), plastic(c, 0.25), 0.08, (-1.2 + i * 1.2, 0, 0), r), h))
    ar = outline(arrow_pts(), 0.35, plastic('#D62839', 0.25), 0.07, parent=r); ar.location = (0, -0.9, 1.6); ar.scale = (0.9, 1, 0.9); ar.rotation_euler = (0, math.radians(-28), 0)
    def up(t):
        k = min(1, (t % 5) / 1.0); e = 1 - (1 - k) ** 3
        for b, h in bars: b.scale = (1, 1, max(0.05, h * e)); b.location.z = -1.6 + h * e / 2
        ar.scale = (0.9 * e, 1, 0.9 * e)
    return r, up
def m_people(th=None):
    r = _root()
    for x, s, c in [(-1.5, 0.82, '#3A7BD5'), (1.5, 0.82, '#E85D75'), (0, 1.0, '#4FBF6B')]:
        g = empty('p', (x, 0, 0), r); g.scale = (s, s, s); sphere(0.5, clay('#E8B89A'), (0, 0, 1.0), 32, 16, g); lathe([(0.01, -1.0), (0.75, -0.95), (0.8, -0.2), (0.55, 0.45), (0.01, 0.5)], clay(c), 40, parent=g)
    return r, lambda t: [setattr(ch, 'location', (ch.location.x, 0, abs(math.sin(t * 3 + i)) * 0.18)) for i, ch in enumerate(r.children)]
def m_apple(th=None):
    r = _root(); a = lathe([(0.01, -1.4), (0.8, -1.25), (1.45, -0.4), (1.5, 0.35), (1.0, 1.1), (0.25, 1.0), (0.01, 0.75)], plastic('#D62839', 0.2, 1.0), 64, parent=r)
    cylinder(0.07, 0.8, matte('#5A4030'), (0.05, 0, 1.2), 12, 0.01, r).rotation_euler = (0, 0.25, 0)
    lf = outline([(0, 0), (0.5, 0.3), (1.0, 0.1), (0.5, -0.3)], 0.08, plastic('#4FBF6B', 0.4), 0.03, parent=r); lf.location = (0.2, 0, 1.45)
    return r, lambda t: setattr(r, 'rotation_euler', (0, 0, t * 0.9))
def m_cloud(th=None):
    r = _root(); w = plastic('#FFFFFF', 0.6, 0.1)
    for x, z, s in [(-1.3, -0.3, 0.9), (-0.1, 0.3, 1.25), (1.2, -0.2, 1.0), (0.1, -0.4, 1.0)]: sphere(s, w, (x, 0, z), 40, 20, r, (1, 0.8, 0.9))
    drops = [sphere(0.1, glass('#7CC8FF', 0.02), (-0.8 + i * 0.8, 0, -1.8), 16, 8, r, (0.7, 0.7, 1.3)) for i in range(3)]
    def up(t):
        for i, d in enumerate(drops): d.location.z = -1.6 - ((t * 1.6 + i * 0.4) % 1.2)
    return r, up
def m_brain(th=None):
    r = _root(); pk = clay('#F08FA3', 0.5)
    for x, z, s in [(-0.7, 0.4, 1.05), (0.7, 0.4, 1.05), (-0.9, -0.5, 0.8), (0.9, -0.5, 0.8), (0, -0.7, 0.8), (0, 0.9, 0.75)]:
        o = sphere(s, pk, (x, 0, z), 40, 20, r); mod(o, 'DISPLACE', strength=0.18, texture=_tex()); mod(o, 'SUBSURF', levels=1, render_levels=1)
    return r, lambda t: (setattr(r, 'rotation_euler', (0, 0, math.sin(t * 1.3) * 0.45)), setattr(r, 'scale', (1 + max(0, math.sin(t * 4)) * 0.03,) * 3))
def _tex():
    t = bpy.data.textures.new('n', 'CLOUDS'); t.noise_scale = 0.35; t.noise_depth = 3; return t
def m_eye(th=None):
    r = _root(); sphere(1.5, plastic('#FFFFFF', 0.2, 1.0), (0, 0, 0), 64, 32, r); ir = sphere(0.8, plastic('#3A9BD5', 0.25), (0, -1.28, 0), 40, 20, r, (1, 0.3, 1)); pu = sphere(0.4, matte('#0A0A0C', 0.2), (0, -1.5, 0), 24, 12, r, (1, 0.3, 1))
    def up(t): x = math.sin(t * 1.6) * 0.25; ir.location.x = x; pu.location.x = x * 1.05; r.rotation_euler = (0, 0, math.sin(t * 1.1) * 0.2)
    return r, up
def m_house(th=None):
    r = _root(); box((3.0, 2.4, 2.0), plastic('#F2C46B', 0.5), 0.08, (0, 0, -0.4), r); roof = outline([(-2.0, 0), (0, 1.5), (2.0, 0)], 2.6, plastic('#D62839', 0.4), 0.06, parent=r); roof.location = (0, 0, 0.55)
    box((0.7, 0.1, 1.2), plastic('#8A5A3C', 0.5), 0.03, (0, -1.22, -0.8), r); box((0.7, 0.1, 0.7), glass('#BFE3F2', 0.02), 0.03, (1.0, -1.22, -0.25), r)
    return r, lambda t: setattr(r, 'rotation_euler', (0, 0, math.sin(t * 1.0) * 0.55))
def m_car(th=None):
    r = _root(); box((4.0, 1.7, 0.9), plastic('#3A7BD5', 0.2, 1.0), 0.28, (0, 0, -0.1), r); box((2.2, 1.55, 0.8), plastic('#3A7BD5', 0.2, 1.0), 0.3, (-0.2, 0, 0.7), r); box((1.9, 1.6, 0.55), glass('#BFE3F2', 0.02), 0.2, (-0.2, 0, 0.72), r)
    for x in (-1.35, 1.35):
        for y in (-0.85, 0.85): w = cylinder(0.5, 0.35, matte('#1A1A1E'), (x, y, -0.55), 32, 0.06, r); w.rotation_euler = (math.radians(90), 0, 0); cylinder(0.25, 0.37, metal('#C9C2B5'), (x, y, -0.55), 24, 0.02, r).rotation_euler = (math.radians(90), 0, 0)
    r.rotation_euler = (0, 0, 0.5); return r, lambda t: setattr(r, 'rotation_euler', (0, 0, 0.5 + math.sin(t * 0.9) * 0.5))
def m_phone(th=None):
    r = _root(); box((1.9, 0.22, 3.7), plastic('#1A1A1E', 0.2), 0.2, parent=r); sc = box((1.65, 0.05, 3.4), emit('#4AA8F0', 1.6), 0.08, (0, -0.12, 0), r)
    for x, z, s in [(-0.3, 0.7, 0.4), (0.35, -0.2, 0.3)]: sphere(s, emit('#FFFFFF', 3), (x, -0.16, z), 24, 12, r, (1, 0.2, 1))
    return r, lambda t: setattr(r, 'rotation_euler', (0.1, 0, math.sin(t * 1.4) * 0.5))
def m_sun(th=None):
    r = _root(); sphere(1.3, emit('#FFC83A', 9), (0, 0, 0), 48, 24, r); rays = empty('rays', parent=r)
    for k in range(12): a = TAU * k / 12; cylinder(0.12, 0.9, emit('#FFB938', 6), (2.0 * math.cos(a), 0, 2.0 * math.sin(a)), 16, 0.02, rays).rotation_euler = (0, math.pi / 2 - a, 0) if False else (0, -a + math.pi / 2, 0)
    return r, lambda t: setattr(rays, 'rotation_euler', (0, t * 0.5, 0))
def m_fire(th=None):
    r = _root(); layers = []
    for i, (rad, h, c, s) in enumerate([(1.3, 3.4, '#FF5A1F', 6), (0.95, 2.6, '#FF9A2E', 8), (0.55, 1.7, '#FFE27A', 10)]):
        o = lathe([(0.01, 0), (rad, h * 0.12), (rad * 0.8, h * 0.5), (rad * 0.4, h * 0.85), (0.01, h)], emit(c, s), 40, (0, 0, -1.6), r); layers.append((o, i))
    def up(t):
        for o, i in layers: o.scale = (1 + 0.06 * math.sin(t * 9 + i), 1 + 0.06 * math.cos(t * 8 + i), 1 + 0.12 * math.sin(t * 7 + i * 2)); o.rotation_euler = (0, 0, t * (1 + i))
    return r, up
def m_drop(th=None):
    r = _root(); lathe([(0.01, -1.6), (0.7, -1.45), (1.25, -0.75), (1.2, 0.0), (0.7, 0.9), (0.3, 1.7), (0.01, 2.2)], glass('#4AA8F0', 0.02, 1.33), 64, parent=r)
    return r, lambda t: setattr(r, 'scale', (1 + 0.04 * math.sin(t * 4), 1 + 0.04 * math.sin(t * 4), 1 - 0.04 * math.sin(t * 4)))
def m_question(th=None):
    r = _root(); text3d('?', 4.2, plastic('#3A7BD5', 0.2, 1.0), 0.7, (0, 0, 0), r, bevel=0.06); return r, lambda t: setattr(r, 'rotation_euler', (0, 0, math.sin(t * 1.5) * 0.45))
def m_tick(th=None):
    r = _root(); outline(check_pts(), 0.5, plastic('#4FBF6B', 0.25), 0.1, parent=r); return r, lambda t: None

MODELS = dict(heart=m_heart, star=m_star, bolt=m_bolt, shield=m_shield, leaf=m_leaf, moon=m_moon, clock=m_clock, calendar=m_calendar, globe=m_globe,
              money=m_money, lock=m_lock, rocket=m_rocket, bulb=m_bulb, trophy=m_trophy, book=m_book, magnifier=m_magnifier, chart=m_chart, people=m_people,
              apple=m_apple, cloud=m_cloud, brain=m_brain, eye=m_eye, house=m_house, car=m_car, phone=m_phone, sun=m_sun, fire=m_fire, drop=m_drop, question=m_question)
def build_model(name, th=None):
    return (MODELS.get(name) or m_question)(th)
