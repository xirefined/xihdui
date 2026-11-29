"""The menu cursor's gem in Blender (modelled in code, no one else's model or texture): the crystal style's outline
(ui/cursor.py's gem_shape: the game's own corners), the head's two top faces either side of a ridge raised at the notch
and mirrored underneath, the tail a double pyramid (the + on top), its edges rounded a hair so they catch the light.
Grey and glossy under a warm key strip, a cool fill and a dim light from below; one rendering per game frame, the
lights turned about the view axis to the angle whose light on the facets best matches that frame's (found by trying
every 15 degrees). ui/cursor.py colours them. A developer's tool: the picture ships ready-made, so players never need
Blender.
  blender --background --disable-autoexec --factory-startup --python blender_cursor.py -- <out strip.png> [name=value ...]
One unit is a texel of the game's 32 x 21 frame; the camera sees it straight from above."""
import bpy, sys, math, os
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0])
P = dict(h=3., hb=1.5, bev=.15, rough=.05, ke=8., kf=2., ku=.8, ws=.6, px=256, samples=96)
for a in argv[1:]:
    k, v = a.split('='); P[k] = float(v)
ANGLES = [0, 30, 60, 180, 45, 315]             # (degrees, frame by frame)
FIT = dict(TIP=(30.9, 9.97), WT=(10.95, 1.5), NOTCH=(16.2, 10.1), WB=(10.95, 18.43),
           TAIL=[(0.98, 9.97), (4.8, 5.92), (12.97, 10.1), (4.92, 14.03)])
def grown(pts, g):
    """as ui/cursor.py's: the outline moved g texels outward"""
    pts = [np.array(q, float) for q in pts]; n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)); s = -1 if area > 0 else 1
    out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        def nrm(a, b): d = (b - a) / np.linalg.norm(b - a); return np.array([-d[1], d[0]]) * s
        n1, n2 = nrm(p0, p1), nrm(p1, p2); out.append(tuple(p1 + (n1 + n2) * (g / max(0.25, 1 + n1 @ n2))))
    return out
TIP, WT, NOTCH, WB = grown([FIT['TIP'], FIT['WT'], FIT['NOTCH'], FIT['WB']], .7); TAIL = grown(FIT['TAIL'], .7)
TC = ((TAIL[0][0] + TAIL[2][0]) / 2, (TAIL[1][1] + TAIL[3][1]) / 2)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(P['samples']); sc.cycles.use_denoising = True; sc.cycles.seed = 0
sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x = int(P['px']); sc.render.resolution_y = int(P['px']) * 21 // 32
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
CY = 10.0
def V(x, y, z=0.0): return (x, CY - y, z)
def mk(name, verts, faces):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT'); ob.select_set(False)
    return ob
head = mk('head', [V(*WT), V(*TIP), V(*WB), V(*NOTCH, P['h']), V(*NOTCH, -P['hb'])],
          [(0, 1, 3), (3, 1, 2), (0, 4, 1), (4, 2, 1), (0, 3, 4), (3, 2, 4)])
tail = mk('tail', [V(*t) for t in TAIL] + [V(*TC, .75 * P['h']), V(*TC, -.75 * P['hb'])],
          [(i, (i + 1) % 4, 4) for i in range(4)] + [((i + 1) % 4, i, 5) for i in range(4)])
mat = bpy.data.materials.new('gem'); mat.use_nodes = True
b = mat.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (.5, .5, .5, 1); b.inputs['Roughness'].default_value = P['rough']
b.inputs['IOR'].default_value = 1.55; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = .03
for ob in (head, tail):
    ob.data.materials.append(mat)
    m = ob.modifiers.new('bev', 'BEVEL'); m.width = P['bev']; m.segments = 3; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(10)

world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True; wn = world.node_tree
bg = wn.nodes['Background']; bg.inputs['Strength'].default_value = P['ws']
tc = wn.nodes.new('ShaderNodeTexCoord'); sep = wn.nodes.new('ShaderNodeSeparateXYZ'); ramp = wn.nodes.new('ShaderNodeValToRGB')
wn.links.new(tc.outputs['Generated'], sep.inputs[0]); wn.links.new(sep.outputs['Z'], ramp.inputs[0]); wn.links.new(ramp.outputs[0], bg.inputs['Color'])
ramp.color_ramp.elements[0].position = .35; ramp.color_ramp.elements[0].color = (.12, .08, .05, 1)   # (warm above, dim below)
ramp.color_ramp.elements[1].position = .75; ramp.color_ramp.elements[1].color = (1, .9, .78, 1)

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 32; cam.location = (16, CY - 10.5, 60)
rig = bpy.data.objects.new('rig', None); sc.collection.objects.link(rig); rig.location = (16, CY - 10.5, 0)
def strip(name, e, col, loc, rot, size):
    pm = bpy.data.meshes.new(name); s = size
    pm.from_pydata([(-s[0], -s[1], 0), (s[0], -s[1], 0), (s[0], s[1], 0), (-s[0], s[1], 0)], [], [(0, 1, 2, 3)])
    po = bpy.data.objects.new(name, pm); sc.collection.objects.link(po); po.parent = rig
    po.location = loc; po.rotation_euler = rot
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = e; em.inputs['Color'].default_value = (*col, 1)
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], o.inputs[0]); pm.materials.append(m)
    po.visible_camera = False
strip('key', P['ke'], (1, .93, .82), (-14, 10, 22), (math.radians(-25), math.radians(-30), 0), (4, 30))
strip('fill', P['kf'], (.85, .9, 1), (16, -12, 20), (math.radians(30), math.radians(35), 0), (3, 10))
strip('under', P['ku'], (1, .8, .6), (0, 0, -15), (math.radians(180), 0, 0), (40, 40))
bpy.context.view_layer.update()

tmp = OUT + '.frames'; os.makedirs(tmp, exist_ok=True); frames = []
for i, ang in enumerate(ANGLES):
    rig.rotation_euler = (0, 0, math.radians(ang))
    sc.render.filepath = os.path.join(tmp, f'f{i}.png'); bpy.ops.render.render(write_still=True)
    frames.append(sc.render.filepath)
imgs = [bpy.data.images.load(f) for f in frames]          # the six side by side, one strip
w, h = imgs[0].size
px = np.zeros((h, w * len(imgs), 4), np.float32)
for i, im in enumerate(imgs):
    px[:, i * w:(i + 1) * w] = np.array(im.pixels[:], np.float32).reshape(h, w, 4)
out = bpy.data.images.new('strip', w * len(imgs), h, alpha=True)
out.pixels = px.ravel(); out.filepath_raw = OUT; out.file_format = 'PNG'; out.save()
for im in imgs: bpy.data.images.remove(im)
for f in frames: os.remove(f)
os.rmdir(tmp)
print('cursor light ->', OUT)
