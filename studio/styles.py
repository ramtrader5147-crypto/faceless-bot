"""3D style packs. Each shot is built as usual, then its materials and meshes are restyled."""
import colorsys
import bpy

NAMES = ('studio', 'clay', 'cartoon', 'neon', 'glass', 'lowpoly', 'paper', 'chalkboard')
DARK = ('neon', 'chalkboard')          # these need the dark colour theme
BACKDROP = dict(neon=dict(bg='#070B1C', floor='#04060F'), chalkboard=dict(bg='#1F3B2C', floor='#182F23'))

def _inp(b, name, value):
    s = b.inputs.get(name)
    if s is None: return
    for l in list(s.links):
        if name != 'Base Color': s.id_data.links.remove(l)
    s.default_value = value

def _tone(c, sat=1.0, val=1.0):
    h, s, v = colorsys.rgb_to_hsv(*c[:3])
    return (*colorsys.hsv_to_rgb(h, min(1, s * sat), min(1, v * val)), 1)

def material(m, style):
    if not m or not m.use_nodes or m.get('styled'): return
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None or m.name.startswith('outline'): return
    m['styled'] = 1
    col = tuple(b.inputs['Base Color'].default_value)
    glows = b.inputs['Emission Strength'].default_value > 0.5 and any(b.inputs['Emission Color'].default_value[:3])
    if style == 'clay':
        for k, v in (('Metallic', 0), ('Roughness', 0.8), ('Coat Weight', 0), ('Transmission Weight', 0), ('Subsurface Weight', 0.2), ('Specular IOR Level', 0.2)): _inp(b, k, v)
    elif style == 'cartoon' and not glows:
        c = _tone(col, 1.35, 1.05); _inp(b, 'Base Color', c)
        for k, v in (('Metallic', 0), ('Roughness', 1.0), ('Coat Weight', 0), ('Transmission Weight', 0), ('Specular IOR Level', 0), ('Emission Color', c), ('Emission Strength', 0.15)): _inp(b, k, v)
    elif style == 'neon' and not glows:
        hi, lo = max(col[:3]), min(col[:3])
        if hi < 0.05: c = (0.0, 0.12, 0.5, 1)                          # dark parts -> deep blue
        elif (hi - lo) / hi < 0.35: c = (0.0, 0.55, 0.75, 1)           # white / grey parts -> cyan
        else: c = _tone(col, 1.6, 1.0)
        _inp(b, 'Base Color', _tone(c, 1, 0.1))
        for k, v in (('Metallic', 0.4), ('Roughness', 0.25), ('Transmission Weight', 0), ('Emission Color', c), ('Emission Strength', 0.9)): _inp(b, k, v)
    elif style == 'glass' and not glows:
        _inp(b, 'Base Color', _tone(col, 1.1, 1.15))
        for k, v in (('Metallic', 0), ('Roughness', 0.07), ('Transmission Weight', 0.88), ('IOR', 1.45), ('Coat Weight', 0.5)): _inp(b, k, v)
    elif style == 'lowpoly':
        for k, v in (('Roughness', 0.65), ('Coat Weight', 0), ('Metallic', 0)): _inp(b, k, v)
    elif style == 'paper' and not glows:
        _inp(b, 'Base Color', _tone(col, 0.7, 1.05))
        for k, v in (('Metallic', 0), ('Roughness', 1.0), ('Coat Weight', 0), ('Transmission Weight', 0), ('Subsurface Weight', 0), ('Specular IOR Level', 0)): _inp(b, k, v)
    elif style == 'chalkboard':
        c = _tone(col, 0.6, 0.6)
        if max(c[:3]) < 0.06: c = (0.03, 0.05, 0.04, 1)
        _inp(b, 'Base Color', c)
        for k, v in (('Metallic', 0), ('Roughness', 1.0), ('Coat Weight', 0), ('Transmission Weight', 0), ('Specular IOR Level', 0), ('Emission Strength', 0.04), ('Emission Color', c)): _inp(b, k, v)

def _outline_material(chalk):
    name = 'outline_chalk' if chalk else 'outline_ink'
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    geo = nt.nodes.new('ShaderNodeNewGeometry'); out = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader')
    line = nt.nodes.new('ShaderNodeEmission'); line.inputs[0].default_value = (0.85, 0.88, 0.8, 1) if chalk else (0.006, 0.006, 0.01, 1)
    clear = nt.nodes.new('ShaderNodeBsdfTransparent')
    # the shell has flipped normals: its near side is 'backfacing' and stays invisible, only the rim behind the model shows
    nt.links.new(geo.outputs['Backfacing'], mix.inputs[0]); nt.links.new(line.outputs[0], mix.inputs[1]); nt.links.new(clear.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m

def mesh(o, style):
    if o.type != 'MESH' or o.get('styled'): return
    o['styled'] = 1
    if style in ('lowpoly', 'paper'):
        o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons))
        for md in list(o.modifiers):
            if md.type == 'SUBSURF': o.modifiers.remove(md)
        if style == 'lowpoly' and len(o.data.polygons) > 60:
            d = o.modifiers.new('low', 'DECIMATE'); d.ratio = 0.18
        o.data.update()
    if style in ('cartoon', 'chalkboard') and o.data.materials and len(o.data.polygons) > 5:
        o.data.materials.append(_outline_material(style == 'chalkboard'))
        s = o.modifiers.new('outline', 'SOLIDIFY'); s.thickness = 0.035; s.offset = 1; s.use_flip_normals = True
        s.material_offset = 100; s.use_rim = False

LIGHTS = dict(neon=0.12, chalkboard=0.55, cartoon=0.9)

def apply(objects, style):
    """restyle everything in one shot"""
    if style == 'studio' or style not in NAMES: return
    for o in list(objects):
        if getattr(o, 'data', None) is not None and hasattr(o.data, 'materials'):
            for m in list(o.data.materials): material(m, style)
        mesh(o, style)
