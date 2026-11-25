"""Renders the nameplates' "!" in a glass ball (a developer's tool: its pictures ship ready-made in ui/art, so players never need
Blender). A solid ball of clear glass (Blender's own sphere) that bends the light; in its middle the menus' "!" (ui/art/exclaim.png,
ui/exclaim.py's shape), a rounded solid, lit from up and left as the other ball icons (ui/blender_icons.py) are. What the glass shows
is the room round it, drawn by direction: a floor the lamp falls on (seen upside down, the grey sheen), dark walls, a lamp behind it
(gathered into the light low and right), and, in its reflections, the lamp up and left. Nothing is drawn on the render afterwards.
  blender --background --factory-startup --python ui/blender_orb.py -- green|red <out.png> [name=value ...]"""
import math, os, sys
import bpy, mathutils
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
PIECE, OUT = a[0], a[1]
R = 15.7                                                          # the ball's radius, texels of the 32-texel icon
# the "!": its colour, size, turn and thickness, its own lamp; the glass: its index and how dark its edge goes; the room: the floor's light
# and its end's line, the light in front, the dark, the walls, the lamp behind and its spread, the lamp in the reflections and its place
O = dict(size=512, samples=256, color='', scale=.70, turn=-8, puff=1.0, amb=.10, markkey=7.5, ior=1.45, limb=.915, floor=.17, l0=.17, l1=.30, l2=.22,
         front=1.45, base=.004, ring=.03, kback=2.4, pool=.17, key=13, hi=66, melt=.10)
for s in a[2:]:
    k, v = s.split('=', 1); O[k] = v if isinstance(O[k], str) else float(v)
rgb = [float(x) for x in (O['color'] or dict(green='0.003,0.60,0.006', red='0.72,0.004,0.003')[PIECE]).split(',')]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene
def mat(n):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree
    for x in list(nt.nodes): nt.nodes.remove(x)
    return m, nt, nt.nodes.new('ShaderNodeOutputMaterial')
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=1); ball = bpy.context.active_object
for p in ball.data.polygons: p.use_smooth = True
m, nt, out = mat('glass'); L = nt.links.new
# its edge: darker and darker where it turns away
lw = nt.nodes.new('ShaderNodeNewGeometry'); se_ = nt.nodes.new('ShaderNodeSeparateXYZ'); L(lw.outputs['Position'], se_.inputs[0]); cx_ = nt.nodes.new('ShaderNodeCombineXYZ'); L(se_.outputs['X'], cx_.inputs[0]); L(se_.outputs['Z'], cx_.inputs[1]); le_ = nt.nodes.new('ShaderNodeVectorMath'); le_.operation = 'LENGTH'; L(cx_.outputs[0], le_.inputs[0]); rr_ = nt.nodes.new('ShaderNodeValToRGB'); L(le_.outputs['Value'], rr_.inputs[0]); rr_.color_ramp.interpolation = 'EASE'; rr_.color_ramp.elements[0].position = O['limb']; rr_.color_ramp.elements[0].color = (1, 1, 1, 1); rr_.color_ramp.elements[1].position = .999; rr_.color_ramp.elements[1].color = (.06, .06, .07, 1)
g = nt.nodes.new('ShaderNodeBsdfGlass'); L(rr_.outputs[0], g.inputs['Color']); g.inputs['IOR'].default_value = O['ior']; g.inputs['Roughness'].default_value = 0
rf = nt.nodes.new('ShaderNodeBsdfRefraction'); rf.inputs['IOR'].default_value = O['ior']; rf.inputs['Roughness'].default_value = 0
geo = nt.nodes.new('ShaderNodeNewGeometry'); mx = nt.nodes.new('ShaderNodeMixShader')
L(geo.outputs['Backfacing'], mx.inputs[0]); L(g.outputs[0], mx.inputs[1]); L(rf.outputs[0], mx.inputs[2])
# (lamps reach what is inside)
tr = nt.nodes.new('ShaderNodeBsdfTransparent'); lp = nt.nodes.new('ShaderNodeLightPath'); m2 = nt.nodes.new('ShaderNodeMixShader')
mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MAXIMUM'; L(lp.outputs['Is Shadow Ray'], mm.inputs[0]); L(lp.outputs['Is Diffuse Ray'], mm.inputs[1])
L(mm.outputs[0], m2.inputs[0]); L(mx.outputs[0], m2.inputs[1]); L(tr.outputs[0], m2.inputs[2]); L(m2.outputs[0], out.inputs['Surface']); ball.data.materials.append(m)
# what is round it, by direction
H = 1024; v, u = np.mgrid[0:H, 0:2 * H]; el = ((v + .5) / H - .5) * math.pi; az = -((u + .5) / (2 * H) - .5) * 2 * math.pi
x, y, z = np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)      # (y: away from the camera)
def sm(t, lo, hi):
    t = ((t - lo) / (hi - lo)).clip(0, 1); return t * t * (3 - 2 * t)
def blob(dx, dy, dz, w):
    d_ = np.array([dx, dy, dz], float); d_ /= np.linalg.norm(d_); return np.exp(-(np.degrees(np.arccos((x * d_[0] + y * d_[1] + z * d_[2]).clip(-1, 1))) / w) ** 2)
E = np.zeros((H, 2 * H, 3))
def add(k, c=(1, 1, 1)): E[...] += k[..., None] * np.array(c)
# where the light from each direction comes out, seen from the front: the ball turns it round and upside down (px right, py up)
bb = np.linspace(0, .9995, 4000); tt = 2 * np.degrees(np.arcsin(bb) - np.arcsin(bb / O['ior'])); t_ = np.degrees(np.arccos(y.clip(-1, 1))); f_ = np.degrees(np.arctan2(z, x))
b_ = np.interp(t_, tt, bb); px_, py_ = -np.cos(np.radians(f_)) * b_, -np.sin(np.radians(f_)) * b_; seen = t_ < tt[-1]
def arc(c, half, t0, w): return np.exp(-(np.abs((f_ - c + 180) % 360 - 180) / half) ** 2.4) * np.exp(-((t_ - t0) / w) ** 2)
def at(c): return np.abs((np.degrees(np.arctan2(py_, px_)) - c + 180) % 360 - 180)
add(O['base'] + 0 * x, (.95, .97, 1.05)); add(.013 * np.exp(-(((px_ - .34) / .30) ** 2 + ((py_ + .10) / .34) ** 2)) * seen, (1.2, .55, .4)); add(.007 * np.exp(-(((px_ + .48) / .18) ** 2 + ((py_ + .28) / .22) ** 2)) * seen, (.3, .5, 1.4))
# the lit floor: the sheen, its end a curved line, low at the left, higher at the right, its light strongest up and left
line = O['l0'] + O['l1'] * px_ - O['l2'] * (px_ + .1) ** 2
add(O['floor'] * np.exp(-(((px_ + .50) / .52) ** 2 + ((py_ - .50) / .46) ** 2)) * 1.5 * sm(py_ - line, -.22, .30) * seen, (.97, 1, 1.03))
# the room's walls, dim, round its edge; the lamp behind, up and left: gathered low and right
add(O['ring'] * sm(b_, .74, .97) * (.40 + .60 * np.exp(-(at(-58) / 80) ** 2) + .35 * np.exp(-(at(8) / 40) ** 2)) * seen, (1, .985, .96))
add(O['kback'] * arc(136, 40, 64, 6)); add(O['kback'] * O['pool'] * arc(138, 36, 52, 12), (1, .99, .97)); add(O['kback'] * O['pool'] * .42 * arc(138, 46, 40, 14), (1, .99, .97))
add(.5 * blob(-1, .28, .10, 6), (1, .85, .5)); add(.4 * blob(-1, .28, -.14, 5), (.45, .6, 1)); add(.4 * blob(1, .25, .18, 7), (.7, .85, 1))
# what the glass reflects (its own lamps: a long one that lies along its upper left edge, a faint one at its side)
E2 = np.zeros_like(E); E2[...] = .25 * E
def addr(k, c=(1, 1, 1)): E2[...] += k[..., None] * np.array(c)
addr(O['key'] * arc(132, 27, O['hi'], 8), (1, .995, .98)); addr(O['key'] * .22 * arc(130, 40, 40, 9), (1, .995, .98)); addr(O['key'] * O['melt'] * arc(134, 24, 72, 18), (1, .995, .98)); addr(O['key'] * .06 * arc(130, 50, 84, 24)); addr(O['key'] * .16 * arc(-44, 26, 44, 8)); addr(O['key'] * .42 * arc(181, 12, 40, 9), (1, .88, .52)); addr(O['key'] * .32 * arc(202, 8, 40, 8), (.45, .62, 1)); addr(O['key'] * .14 * arc(18, 16, 42, 8), (.75, .88, 1))
# the same sheen again in front (the room behind the viewer, lit): it lies over what is inside
br = np.cos(np.radians(t_) / 2); qx_, qy_ = np.cos(np.radians(f_)) * br, np.sin(np.radians(f_)) * br; l2_ = O['l0'] + O['l1'] * qx_ - O['l2'] * (qx_ + .1) ** 2
addr(O['front'] * (.10 + 1.5 * np.exp(-(((qx_ + .46) / .46) ** 2 + ((qy_ - .48) / .42) ** 2))) * sm(qy_ - l2_, -.22, .30) * sm(br, .02, .10) * (1 - sm(br, .80, .95)), (.97, 1, 1.03))
def picture(name, e):
    im = bpy.data.images.new(name, 2 * H, H, float_buffer=True, is_data=True); px = np.ones((H, 2 * H, 4), np.float32); px[..., :3] = e; im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); return im
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; n2 = w.node_tree; bg = n2.nodes['Background']
t1, t2 = n2.nodes.new('ShaderNodeTexEnvironment'), n2.nodes.new('ShaderNodeTexEnvironment'); t1.image = picture('through', E); t2.image = picture('reflected', E2)
lp2 = n2.nodes.new('ShaderNodeLightPath'); mw = n2.nodes.new('ShaderNodeMix'); mw.data_type = 'RGBA'; n2.links.new(lp2.outputs['Is Transmission Ray'], mw.inputs[0]); n2.links.new(t2.outputs[0], mw.inputs[6]); n2.links.new(t1.outputs[0], mw.inputs[7]); n2.links.new(mw.outputs[2], bg.inputs[0])
# the "!": exclaim.png (32 a texel, its middle 4.8, 6.65) as it lies on the icon, its middle at the ball's
pic = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art', 'exclaim.png')); pic.colorspace_settings.name = 'Non-Color'
e = np.empty(pic.size[0] * pic.size[1] * pic.channels, np.float32); pic.pixels.foreach_get(e); e = e.reshape(pic.size[1], pic.size[0], pic.channels)[::-1, :, 0]
def inside(px, py):                                                # (texels right and down of its own middle)
    u, v = ((px - .019 * -py) / 1.666 + 4.8) * 32 - .5, (py / 1.628 + 6.65) * 32 - .5; u0, v0 = np.floor(u).astype(int), np.floor(v).astype(int); o = np.zeros(px.shape)
    for dv in (0, 1):
        for du in (0, 1):
            q, p = v0 + dv, u0 + du; ok = (q >= 0) & (p >= 0) & (q < e.shape[0]) & (p < e.shape[1])
            o[ok] += (e[q[ok], p[ok]] * (np.where(dv, v - v0, 1 - v + v0) * np.where(du, u - u0, 1 - u + u0))[ok])
    return o > .5
G = 512; gs = 2 / G; X, Zz = np.meshgrid((np.arange(G) + .5) * gs - 1, (np.arange(G) + .5) * gs - 1)
t = np.arange(-16, 16, .02); ty, tx = np.nonzero(inside(*np.meshgrid(t, t))); mid = (t[tx.min()] + t[tx.max()]) / 2, (t[ty.min()] + t[ty.max()]) / 2
ins = inside(X * 15.6 / O['scale'] + mid[0], -Zz * 15.6 / O['scale'] + mid[1])
c_ = None
for lev in range(4, -1, -1):
    k = 2 ** lev; I = ins.reshape(G // k, k, G // k, k).mean((1, 3)) > .5; c_ = np.zeros(I.shape) if c_ is None else np.repeat(np.repeat(c_, 2, 0), 2, 1)
    for _ in range(400):
        t = np.zeros_like(c_); t[1:-1, 1:-1] = c_[:-2, 1:-1] + c_[2:, 1:-1] + c_[1:-1, :-2] + c_[1:-1, 2:]; c_ = np.where(I, (t + (k * gs) ** 2) / 4, 0)
h = np.sqrt(2 * c_.clip(0)) * O['puff']; f = np.zeros((G + 1, G + 1))
for (i, j) in ((0, 0), (1, 0), (0, 1), (1, 1)): f[i:i + G, j:j + G] += h / 4
n_ = np.pad(ins, 1); vin = n_[:-1, :-1] & n_[1:, :-1] & n_[:-1, 1:] & n_[1:, 1:]; vany = n_[:-1, :-1] | n_[1:, :-1] | n_[:-1, 1:] | n_[1:, 1:]
V, fr, bk = [], {}, {}
for i, j in zip(*np.nonzero(vany)):
    fr[i, j] = len(V); V.append((j * gs - 1, -f[i, j] if vin[i, j] else 0, i * gs - 1))
    if vin[i, j]: bk[i, j] = len(V); V.append((j * gs - 1, f[i, j], i * gs - 1))
    else: bk[i, j] = fr[i, j]
F = []
for i, j in zip(*np.nonzero(ins)):
    q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; F += [[fr[c] for c in q], [bk[c] for c in q[::-1]]]
me = bpy.data.meshes.new('b'); me.from_pydata(V, [], F); me.update(); ob = bpy.data.objects.new('b', me); sc.collection.objects.link(ob); ob.rotation_euler = (0, 0, math.radians(O['turn']))
bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
q = ob.modifiers.new('r', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = .006; q = ob.modifiers.new('s', 'SMOOTH'); q.factor = .5; q.iterations = 22
for nn in ('r', 's'): bpy.ops.object.modifier_apply(modifier=nn)
for p in ob.data.polygons: p.use_smooth = True
mk = bpy.data.materials.new('mark'); mk.use_nodes = True; p = next(x for x in mk.node_tree.nodes if x.bl_idname == 'ShaderNodeBsdfPrincipled')
p.inputs['Base Color'].default_value = (*rgb, 1); p.inputs['Roughness'].default_value = .30; p.inputs['Specular IOR Level'].default_value = .6
p.inputs['Emission Color'].default_value = (*rgb, 1); p.inputs['Emission Strength'].default_value = O['amb']; ob.data.materials.append(mk)
only = bpy.data.collections.new('only'); only.objects.link(ob)     # (its lamps light it alone: in the glass they would show)
def light(name, energy, size, loc, colour=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy * 100; l.size = size; l.shape = 'DISK'; l.color = colour
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (-mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_transmission = False; o.visible_camera = False; o.light_linking.receiver_collection = only
light('key', O['markkey'], 5, (-4.2, -5.2, 5.0)); light('back', 1.0, 3.5, (4.2, -1, -4.2))
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 2 * 16 / R; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); co.location = (0, -10, 0); co.rotation_euler = (math.pi / 2, 0, 0); sc.camera = co
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = int(O['samples']); cy.use_denoising = True; cy.max_bounces = 16; cy.transmission_bounces = 12
r.film_transparent = True; cy.film_transparent_glass = False; r.resolution_x = r.resolution_y = int(O['size']); r.resolution_percentage = 100
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'
r.filepath = OUT; bpy.ops.render.render(write_still=True)
