"""Renders the paper glider in the demo's document and its wallpaper.

    blender -b -P scene.py -- <out dir>
"""
import bpy, math, sys
import numpy as np
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]

# Wallpaper: folded ribbons of light, in the icon's blues.
w, h = 1512, 980
x, y = np.meshgrid(np.linspace(0, 1.54, w), np.linspace(1, 0, h))
col = np.zeros((h, w, 3)); deep, blue, cyan, pale = (np.array(c) for c in ((.01, .01, .16), (.03, .10, .95), (.20, .62, 1.), (.82, .95, 1.)))
t = np.clip(y * .75 + x * .22, 0, 1)[..., None]
col += deep * (1 - t) + (blue * .55) * t
for i in range(7):
    k = i / 6
    mid = .08 + k * .62 + .17 * np.sin(x * (2.1 + k * .6) + k * 1.9 + .4) + .06 * np.sin(x * 4.3 - k * 3)
    d = (y - mid) / (.13 + .13 * k + .05 * np.sin(x * 3 + k * 5))
    lit = np.where(d > 0, np.exp(-(d * 1.5) ** 2), np.exp(-(d * 9) ** 2))[..., None]
    rim = np.exp(-(d * 17) ** 2)[..., None]
    c = blue * (1 - k) + cyan * k
    col = col * (1 - .62 * lit) + c * .74 * lit + pale * rim * (.16 + .3 * k) * (.5 + .5 * np.sin(x * 2.3 + k * 4))[..., None]
rng = np.random.default_rng(3); col = np.clip(col + rng.normal(0, .004, col.shape), 0, 1)
img = bpy.data.images.new('wall', w, h); px = np.ones((h, w, 4), np.float32); px[..., :3] = col[::-1]
img.pixels.foreach_set(px.ravel()); img.filepath_raw = f'{OUT}/wallpaper.png'; img.file_format = 'PNG'; img.save()

bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 128; s.cycles.use_denoising = True
s.view_settings.view_transform = 'Standard'
s.render.resolution_x, s.render.resolution_y = 1000, 480
wd = bpy.data.worlds.new('w'); s.world = wd; wd.use_nodes = True
wd.node_tree.nodes['Background'].inputs[0].default_value = (.32, .55, .95, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .6
def mat(name, c, rough=.8):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; return m
paper, table = mat('paper', (.93, .93, .95)), mat('table', (.10, .28, .86), .55)
v = [(0, 3.4, 0), (-.09, -3, .32), (-2.3, -3, .62), (.09, -3, .32), (2.3, -3, .62), (0, -3, -.85), (-1.15, .2, .28), (1.15, .2, .28)]
f = [(0, 1, 2), (0, 4, 3), (0, 5, 1), (0, 3, 5)]
me = bpy.data.meshes.new('plane'); me.from_pydata(v, [], f)
o = bpy.data.objects.new('plane', me); s.collection.objects.link(o); me.materials.append(paper)
so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .018
o.rotation_euler = (math.radians(9), math.radians(-13), math.radians(62)); o.location = (0, 0, 1.75)
bpy.ops.mesh.primitive_plane_add(size=200); bpy.context.object.data.materials.append(table)
def area(at, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.size = size; l.energy = power; l.color = col
    q = bpy.data.objects.new('l', l); s.collection.objects.link(q); q.location = at; q.rotation_euler = (Vector((0, 0, 1)) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
area((-6, 5, 9), 2.2, 620, (1, .97, .92)); area((7, -6, 6), 6, 260, (.7, .82, 1))
c = bpy.data.cameras.new('c'); q = bpy.data.objects.new('c', c); s.collection.objects.link(q); s.camera = q
c.lens = 52; q.location = (1.5, -13, 7.6); q.rotation_euler = (Vector((0, .2, 1.35)) - q.location).to_track_quat('-Z', 'Y').to_euler()
s.render.filepath = f'{OUT}/glider-photo.png'; bpy.ops.render.render(write_still=True)
