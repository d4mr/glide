"""Renders the site's laptop and phone.

    blender -b -P devices.py -- <laptop.glb> <phone.glb> <out dir> [samples]

Models by Ranguel, CC Attribution (credited in the site's footer):
  https://sketchfab.com/3d-models/none-fdbe27ae59a4421983a8252ba9bb88e1
  https://sketchfab.com/3d-models/none-00c7189b1cb84cc79dc4d919400f3f03

The laptop's lid and the phone's face are parallel to the image plane, and the
camera is moved with lens shift only, so the screens stay perfect rectangles
that live HTML can sit on. Screen positions are written to devices.json.
Units are centimetres.
"""
import bpy, json, math, sys
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index('--') + 1:]
LAPTOP, PHONE, OUT = args[:3]
SAMPLES = int(args[3]) if len(args) > 3 else 128
result = {}

def load(path, turn=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'; prefs.get_devices()
    for d in prefs.devices: d.use = True
    s.cycles.device = 'GPU'; s.cycles.samples = SAMPLES; s.cycles.use_denoising = True
    s.render.film_transparent = True
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.70, .77, 1, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .55
    bpy.ops.import_scene.gltf(filepath=path)
    m = Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Scale(100, 4)
    for o in s.objects:
        if not o.parent: o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()
    return s

def tune(name, color=None, **inputs):
    for m in bpy.data.materials:
        if m.name.split('.')[0] != name: continue
        b = m.node_tree.nodes['Principled BSDF']
        if color:
            for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
            b.inputs['Base Color'].default_value = (*color, 1)
        for k, v in inputs.items():
            i = b.inputs[k.replace('_', ' ')]
            for l in list(i.links): m.node_tree.links.remove(l)
            i.default_value = v

def bounds(name):
    pts = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        ids = {i for i, m in enumerate(o.data.materials) if m and m.name.split('.')[0] == name}
        for p in o.data.polygons:
            if p.material_index in ids: pts += [o.matrix_world @ o.data.vertices[v].co for v in p.vertices]
    return [Vector(f(p[i] for p in pts) for i in range(3)) for f in (min, max)]

def light(at, size, power, aim=(0, 0, 0), color=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = color
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o)
    o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()

def camera(s, at, width, plane_y, px, centre):
    """Looks straight along +Y; `width` cm across the image at depth plane_y."""
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o)
    o.location = at; o.rotation_euler = (math.pi/2, 0, 0); s.camera = o
    c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.lens = 36 * (plane_y - at[1]) / width
    c.shift_x = (centre[0] - at[0]) / width; c.shift_y = (centre[1] - at[2]) / width; c.clip_end = 2000
    s.render.resolution_x, s.render.resolution_y = px
    bpy.context.view_layer.update()

def screen(s, name):
    lo, hi = bounds(name)
    p = [world_to_camera_view(s, s.camera, Vector(c)) for c in ((lo.x, lo.y, lo.z), (hi.x, lo.y, hi.z))]
    return dict(left=p[0].x*100, top=(1-p[1].y)*100, width=(p[1].x-p[0].x)*100, height=(p[1].y-p[0].y)*100)

def finish(s, name, display):
    result[name] = dict(screen=screen(s, display), size=[s.render.resolution_x, s.render.resolution_y])
    s.render.filepath = f'{OUT}/{name}.png'
    bpy.ops.render.render(write_still=True)

SILVER = (.60, .615, .65)

s = load(LAPTOP)
tune('Anodized aluminum', SILVER, Metallic=1., Roughness=.34)
tune('OLED', (0, 0, 0), Emission_Strength=0.)
tune('Backlight', (0, 0, 0), Emission_Strength=0.)
tune('Keycap', Roughness=.62, Specular_IOR_Level=.2, Metallic=0.)
tune('Top case speaker grill', (.40, .41, .44), Metallic=1., Roughness=.42)
for glass in ('Display glass', 'Display glass nanotexture', 'Display frame'):
    tune(glass, (.001, .001, .002), Roughness=.6, Specular_IOR_Level=.04, Transmission_Weight=0., Metallic=0.)
tune('Touchpad glass', (.52, .535, .57), Metallic=1., Roughness=.3); tune('Touchpad tint', (.52, .535, .57))
lo, hi = bounds('OLED')
# The screen's glow on the keyboard. The page covers the panel itself.
light((0, lo.y - .5, (lo.z + hi.z) / 2), (hi.x - lo.x, hi.z - lo.z), 260, (0, -200, lo.z), (.25, .5, 1))
bpy.context.scene.objects[-1].visible_camera = False
light((-38, -40, 50), (44, 28), 30000, (0, 0, 0))
light((42, -26, 36), (18, 48), 17000, (0, 0, 4), (.8, .88, 1))
light((0, 40, 48), (70, 10), 16000, (0, 0, 0), (.62, .76, 1))
light((0, -80, 6), (76, 8), 8000, (0, -12, -1))
camera(s, (0, lo.y - 118, 25), 47, lo.y, (2200, 1570), (0, 8.15))
finish(s, 'laptop', 'OLED')

s = load(PHONE, 180)
tune('Anodized aluminum', (.62, .645, .70), Metallic=1., Roughness=.26); tune('Plastic antena', (.42, .44, .50)); tune('Metal tint', (.62, .645, .70))
tune('OLED', (0, 0, 0), Emission_Strength=0.)
for glass in ('Glass', 'OLED', 'Display Frame'):
    tune(glass, (.001, .001, .002), Roughness=.6, Specular_IOR_Level=.03, Transmission_Weight=0., Metallic=0., Coat_Weight=0.)
lo, hi = bounds('Anodized aluminum'); mid = (lo.z + hi.z) / 2
light((-16, lo.y - 14, mid + 14), (8, 26), 2300, (0, 0, mid))
light((18, lo.y - 8, mid + 2), (6, 30), 2100, (0, 0, mid), (.75, .85, 1))
light((0, lo.y - 4, mid + 22), (18, 6), 1500, (0, 0, mid + 6))
plane = bounds('OLED')[0].y
camera(s, (0, plane - 70, mid), 8.5, plane, (1020, 2040), ((lo.x + hi.x) / 2, mid))
finish(s, 'phone', 'OLED')
json.dump(result, open(f'{OUT}/devices.json', 'w'), indent=1)
