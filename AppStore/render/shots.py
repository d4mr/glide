"""Renders the App Store screenshots' scenes: a phone (or iPad) in front of a
MacBook on a dark desk, at night. The two screens show real captures of the app
and light the room; a little colour glows on the wall behind. compose.mjs adds the words.

    blender -b -P shots.py -- <laptop.glb> <phone.glb> <captures dir> <out dir> <phone|pad> <percent> <samples> [name …]

Laptop and phone models by Ranguel, CC Attribution; see site/render/devices.py.
The iPad is built here. Units are centimetres. The desk is z = 0, the laptop's
screen faces -Y, and so does the phone before `rot` turns it.
"""
import bpy, bmesh, math, sys
from mathutils import Matrix, Vector

LAPTOP, GLB, CAPS, OUT, KIND, PERCENT, SAMPLES, *ONLY = sys.argv[sys.argv.index('--') + 1:]
PAD = KIND == 'pad'
ICE, LILAC, ROSE, PEACH = (.45, .80, 1), (.55, .42, 1), (1, .42, .62), (1, .58, .34)

# rot: lean back, turn, roll in degrees. at: x, y and height off the desk. eye/aim: camera. mac: x, y, turn.
# neon: hidden tubes that wash the wall, as (x, y, z, length, roll, colour).
SHOTS = {
    'spaces': dict(rot=(-16, -20, 7), at=(.7, -14, 3.6), mac=(-3, 17, 8), eye=(5, -56, 17), aim=(.4, -7, 11.8), lens=56, shift=.113,
                   neon=[(-4, 67, 32, 60, 78, LILAC)]),
    'scroll': dict(rot=(-30, 14, 12), at=(-.3, -14, 3.8), mac=(1, 19, -10), eye=(-5, -56, 21), aim=(0, -7, 13.2), lens=51, shift=.092,
                   neon=[(6, 67, 31, 60, -76, ROSE)]),
    'control': dict(rot=(-6, 26, -6), at=(-.5, -15, 2.6), mac=(3, 14, -10), eye=(-6, -62, 10), aim=(0, -7, 10), lens=62, shift=.103,
                    neon=[(9, 67, 33, 70, 52, PEACH)]),
    'remote': dict(rot=(-24, -16, -13), at=(.5, -14, 3.8), mac=(-4, 20, 12), eye=(5, -54, 19), aim=(.3, -8, 12.5), lens=52, shift=.106,
                   neon=[(0, 67, 29.5, 90, 86, PEACH), (0, 67, 32, 90, 86, ROSE)]),
    'find': dict(rot=(-4, -24, 4), at=(.6, -15, 2.6), mac=(-2, 14, 9), eye=(4, -64, 9), aim=(.4, -7, 9.9), lens=62, shift=.117,
                 neon=[(0, 67, 33, 90, 90, ICE)]),
    # The search results image (search-screens.mjs draws its screens): wide, bright and sharp all through. Only made when named.
    'search': dict(size=(3840, 2560), rot=(-6, -10, 9), at=(5.2, -14, 1.2), mac=(-1.5, 12, 0), eye=(1, -92, 17), aim=(0, 12, 13), lens=118, shift=0,
                   neon=[(0, 67, 26, 120, 90, (.10, .22, 1))], sharp=1, mac_seen=1.05),
}

def material(name, color=(0, 0, 0), metallic=0., rough=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Metallic'].default_value = metallic; b.inputs['Roughness'].default_value = rough
    return m

def rewire(m, build):
    t = m.node_tree; t.nodes.clear()
    out = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(build(t), out.inputs['Surface'])

def glass(t):
    """Clear from the front, a mirror at the edges: it only adds reflections."""
    mix, fresnel = t.nodes.new('ShaderNodeMixShader'), t.nodes.new('ShaderNodeFresnel')
    fresnel.inputs['IOR'].default_value = 1.33
    gloss = t.nodes.new('ShaderNodeBsdfGlossy'); gloss.inputs['Roughness'].default_value = .06
    t.links.new(fresnel.outputs[0], mix.inputs[0]); t.links.new(t.nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1]); t.links.new(gloss.outputs[0], mix.inputs[2])
    return mix.outputs[0]

def shows(path, seen, cast):
    """A screen: `seen` = 1 is the capture's exact colours."""
    def build(t):
        e, i, uv = t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeTexImage'), t.nodes.new('ShaderNodeUVMap')
        i.image = bpy.data.images.load(path); i.extension = 'EXTEND'; uv.uv_map = 'capture'
        t.links.new(uv.outputs[0], i.inputs[0]); t.links.new(i.outputs[0], e.inputs[0])
        split(t, e, seen, cast)
        return e.outputs[0]
    return build

def map_capture(o, slots, inverse):
    """Lays the capture across the display, edge to edge."""
    me = o.data; faces = [p for p in me.polygons if p.material_index in slots]
    pts = {v: inverse @ o.matrix_world @ me.vertices[v].co for p in faces for v in p.vertices}
    lo, hi = ([f(p[i] for p in pts.values()) for i in range(3)] for f in (min, max))
    layer = me.uv_layers.new(name='capture')
    for p in faces:
        for l in p.loop_indices:
            q = pts[me.loops[l].vertex_index]; layer.data[l].uv = ((q.x - lo[0]) / (hi[0] - lo[0]), (q.z - lo[2]) / (hi[2] - lo[2]))

def slab(name, w, h, r, depth, y, mat, bevel=0.):
    bm = bmesh.new(); ring = []
    for cx, cz, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for k in range(25):
            a = math.radians(a0 + k * 3.75); ring.append(bm.verts.new((cx + r * math.cos(a), y, cz + r * math.sin(a))))
    face = bm.faces.new(ring)
    if depth:
        ext = bmesh.ops.extrude_face_region(bm, geom=[face]); bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 5; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(50)
        for p in me.polygons: p.use_smooth = True
        o.modifiers.new('n', 'WEIGHTED_NORMAL')
    return o

def split(t, e, seen, cast):
    """Emission of `seen` to the camera and `cast` to the room."""
    ray, mix = t.nodes.new('ShaderNodeLightPath'), t.nodes.new('ShaderNodeMapRange')
    mix.inputs['To Min'].default_value = cast; mix.inputs['To Max'].default_value = seen
    t.links.new(ray.outputs['Is Camera Ray'], mix.inputs['Value']); t.links.new(mix.outputs[0], e.inputs[1])

def glow(color, seen, cast=None):
    def build(t):
        e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color, 1); split(t, e, seen, seen if cast is None else cast)
        return e.outputs[0]
    return build

def group(new, matrix):
    bpy.context.view_layer.update()
    for o in new:
        if o.parent not in new: o.matrix_world = matrix @ o.matrix_world
    bpy.context.view_layer.update()

def bring(path):
    before, mats = set(bpy.data.objects), set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    group(new, Matrix.Scale(100, 4))
    return new, {m for m in bpy.data.materials if m not in mats}

def tint(m, color, rough, metallic=1.):
    b = m.node_tree.nodes['Principled BSDF']
    for k, v in (('Base Color', (*color, 1)), ('Roughness', rough), ('Metallic', metallic)):
        for l in list(b.inputs[k].links): m.node_tree.links.remove(l)
        b.inputs[k].default_value = v

def screen(objects, capture, seen, cast):
    for o in objects:
        if o.type != 'MESH': continue
        slots = {i for i, m in enumerate(o.data.materials) if m and m.name.split('.')[0] == 'OLED'}
        if not slots: continue
        map_capture(o, slots, Matrix())
        for i in slots:
            if not o.data.materials[i].get('lit'): rewire(o.data.materials[i], shows(capture, seen, cast)); o.data.materials[i]['lit'] = 1

def laptop(capture, seen=.55):
    new, mats = bring(LAPTOP)
    for m in mats:
        n = m.name.split('.')[0]
        if n == 'Anodized aluminum': tint(m, (.42, .43, .46), .5)
        elif n in ('Touchpad glass', 'Touchpad tint'): tint(m, (.36, .37, .40), .5)
        elif n == 'Keycap': tint(m, (.012, .012, .014), .6, 0)
        elif n == 'Backlight': rewire(m, glow((.6, .75, 1), .05))
        elif n.startswith('Display glass'): rewire(m, lambda t: t.nodes.new('ShaderNodeBsdfTransparent').outputs[0])
        elif n == 'Display frame': tint(m, (.002, .002, .002), .5, 0)
    screen(new, capture, seen, 5.5)
    group(new, Matrix.Translation((0, 0, 1)))
    return new

def device(capture):
    if PAD:
        before = set(bpy.data.objects)
        slab('body', 21.55, 28.16, 1.9, .51, 0, material('metal', (.42, .43, .46), 1., .42), .09)
        slab('face', 21.33, 27.94, 1.8, 0, -.004, material('bezel', (.001, .001, .001), 0, .5))
        slab('display', 19.82, 26.42, 1.05, 0, -.008, material('OLED'))
        g = slab('cover', 21.33, 27.94, 1.8, 0, -.03, material('cover')); rewire(g.data.materials[0], glass)
        new = [o for o in bpy.data.objects if o not in before]
    else:
        new, mats = bring(GLB)
        group(new, Matrix.Rotation(math.pi, 4, 'Z'))
        for m in mats:
            n = m.name.split('.')[0]
            if n == 'Glass': rewire(m, glass)
            elif n in ('Anodized aluminum', 'Metal tint'): tint(m, (.42, .43, .46), .4)
    screen(new, capture, 1.05, 7)
    return new

def box(objects):
    # Real vertices: a tilted bounding box would lift the device off the desk.
    pts = [o.matrix_world @ v.co for o in objects if o.type == 'MESH' for v in o.data.vertices]
    return [Vector(f(p[i] for p in pts) for i in range(3)) for f in (min, max)]

def strip(at, size, power, color, aim):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = color
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.visible_camera = False
    o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()

def render(name, shot):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.get_devices()
    for d in prefs.devices: d.use = True
    s.cycles.device = 'GPU'; s.cycles.samples = int(SAMPLES); s.cycles.use_denoising = True
    s.cycles.transparent_max_bounces = 16; s.cycles.sample_clamp_indirect = 4
    s.view_settings.view_transform = 'Standard'
    s.render.resolution_x, s.render.resolution_y = shot.get('size') or ((2064, 2752) if PAD else (1320, 2868)); s.render.resolution_percentage = int(PERCENT)
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.02, .03, .07, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .12

    if PAD:   # nearly the Mac's size: a long lens from far back keeps the Mac big behind it
        aim = Vector((0, -8, shot['aim'][2] * 1.3)); x, z, y = shot['rot']; back = (Vector(shot['eye']) - Vector(shot['aim'])) * 6
        shot = dict(shot, eye=tuple(aim + back), aim=tuple(aim), rot=(x * .8, z * .8, y * .7), at=(0, -16, 3),
                    mac=(shot['mac'][0], 14, shot['mac'][2]), lens=shot['lens'] * 4.1, shift=shot['shift'] + (.035 if name in ('control', 'find') else 0))
    mx, my, turn = shot['mac']
    group(laptop(f'{CAPS}/mac-{name}.png', shot.get('mac_seen', .55)), Matrix.Translation((mx, my, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z'))

    phone = device(f'{CAPS}/{KIND}-{name}.png'); lo, hi = box(phone)
    x, z, y = (math.radians(a) for a in shot['rot'])
    turned = Matrix.Rotation(z, 4, 'Z') @ Matrix.Rotation(x, 4, 'X') @ Matrix.Rotation(y, 4, 'Y'); centre = Matrix.Translation(-(lo + hi) / 2)
    group(phone, turned @ centre)
    ax, ay, lift = shot['at']
    raised = Matrix.Translation((ax, ay, lift - box(phone)[0].z)); group(phone, raised)
    lo, hi = box(phone); middle = (lo + hi) / 2

    bpy.ops.mesh.primitive_plane_add(size=900); bpy.context.object.data.materials.append(material('desk', (.035, .036, .042), 0, .42))
    bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 70, 0), rotation=(math.pi/2, 0, 0)); bpy.context.object.data.materials.append(material('wall', (.11, .11, .125), 0, .9))
    for nx, ny, nz, length, roll, color in shot['neon']:
        bpy.ops.mesh.primitive_cylinder_add(radius=.32, depth=length, location=(nx, ny, nz), rotation=(0, math.radians(roll), 0))
        m = material('neon'); rewire(m, glow(color, 1.3, 15)); bpy.context.object.data.materials.append(m); bpy.context.object.visible_camera = False   # only its glow shows

    # Two soft strips behind the device draw its edges out of the dark.
    tall = hi.z - lo.z
    for side, power in ((-1, 900), (1, 700)):
        strip(middle + Vector((side * (hi.x - lo.x) * 1.5, 7, 3)), (1.6, tall * 1.1), power, shot['neon'][0][5] if side < 0 else (.55, .70, 1), middle)

    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); s.camera = o
    c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.lens = shot['lens']; c.clip_end = 5000; c.shift_y = shot['shift']
    o.location = shot['eye']; o.rotation_euler = (Vector(shot['aim']) - o.location).to_track_quat('-Z', 'Y').to_euler()
    c.dof.use_dof = True; c.dof.focus_distance = (middle - o.location).length; c.dof.aperture_fstop = shot.get('sharp', .075)   # f/7.5, in centimetres
    s.render.filepath = f'{OUT}/{KIND}-{name}.png'; bpy.ops.render.render(write_still=True)

for name, shot in SHOTS.items():
    if name in ONLY or not ONLY and name != 'search': render(name, shot)
