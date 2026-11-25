"""The linkpearl as a thing in Blender (no one else's model, texture or photograph): a ball and a matching pair of claws, turned away from
the eye, in nacre (clouds of slow colour under a thin film and a clear coat), under the game's lights. A developer's tool: its picture
ships ready-made, so players never need Blender.
  blender --background --disable-autoexec --factory-startup --python blender_pearl.py -- <rendering.png> [name=value ...]
  python linkpearl.py <rendering.png> art/linkpearl.png
One unit is a texel of the 32-texel icon; the camera sees the icon straight on."""
import bpy, math, sys
from mathutils import Vector

P = dict(px=1024, samples=256, rough=.34, coat=1.0, coat_rough=.11, film=250., sss=.4, key=11., warm=7., sky=1., fill=1., low=1., hue=1., mottle=.5, val=1.25, keyang=16.5, warmang=11., edge=1., cloud=.9, lustre=.5, grain=.7, twist=.2, env=.9)
argv = sys.argv[sys.argv.index('--') + 1:]
for a in argv[1:]:
    k, v = a.split('='); P[k] = float(v)

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene
def at(x, y, z=0.): return Vector((x - 16, 16 - y, z))
C, R0 = at(14.55, 15.2), 12.75

# the ball, and a pair of claws that mirror each other about the line they grow out along, the whole turned away from the eye (as the
# game's is: one matching pair, fitted with its turn to the game's silhouette). A claw: how far out, how far across, how thick
TURN = (17.4, 35.0, 22.0)           # (degrees: the line's tilt up, how far it is turned away, its roll)
CLAW = [(7.1, 7.5, 2.9), (10.51, 7.4, 2.8), (15.93, 7.0, 2.6), (18.6, 7.0, 1.95), (19.5, 5.2, 1.3), (19.1, 3.0, 0.68)]
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=R0, location=C); body = bpy.context.object
th, be, ph = (math.radians(v) for v in TURN); parts = []
A = Vector((math.cos(be) * math.cos(th), math.cos(be) * math.sin(th), -math.sin(be))); up = Vector((-math.sin(th), math.cos(th), 0)); W = up * math.cos(ph) + A.cross(up) * math.sin(ph)
for sg in (1, -1):
    c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1.; c.bevel_resolution = 14; c.use_fill_caps = True; sp = c.splines.new('POLY'); sp.points.add(95)
    for i, q in enumerate(sp.points):
        z = [Vector(v) for v in CLAW]; u = i / 95
        while len(z) > 1: z = [x * (1 - u) + y * u for x, y in zip(z, z[1:])]
        q.co = (*(C + A * z[0][0] + W * (sg * z[0][1])), 1); q.radius = z[0][2]
    o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=CLAW[-1][2], location=C + A * CLAW[-1][0] + W * (sg * CLAW[-1][1])); parts += [o, bpy.context.object]
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
body.select_set(True); bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
m = body.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .09; m.use_smooth_shade = True
m = body.modifiers.new('s', 'CORRECTIVE_SMOOTH'); m.iterations = 40; m.smooth_type = 'LENGTH_WEIGHTED'; m.use_only_smooth = True; m.factor = .6
for m in list(body.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
# (the remesh leaves the ball a little faceted: what is on it is put back on the true ball)
for v in body.data.vertices:
    w = body.matrix_world @ v.co - C; r = w.length
    if r < R0 + .10 and r > R0 - .4: v.co = body.matrix_world.inverted() @ (C + w * (R0 / r))
for f in body.data.polygons: f.use_smooth = True

# nacre
mat = bpy.data.materials.new('nacre'); mat.use_nodes = True; nt = mat.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links
def node(t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def ramp(st):
    n = node('ShaderNodeValToRGB'); n.color_ramp.interpolation = 'B_SPLINE'; e = n.color_ramp.elements
    while len(e) < len(st): e.new(.5)
    for x, (p, c) in zip(e, st): x.position = p; x.color = (*c, 1)
    return n
g = .50 * P['val']; h = P['hue']
def tone(r, gr, bl): return (g * (1 + h * r), g * (1 + h * gr), g * (1 + h * bl))
face = node('ShaderNodeLayerWeight'); face.inputs['Blend'].default_value = .5
tex = node('ShaderNodeTexCoord'); noise = node('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = .16; noise.inputs['Detail'].default_value = 2.; noise.inputs['Distortion'].default_value = .6
L.new(tex.outputs['Object'], noise.inputs['Vector'])
mix = node('ShaderNodeMath', operation='MULTIPLY_ADD'); mix.inputs[1].default_value = P['mottle']; mix.inputs[2].default_value = -.5 * P['mottle']; L.new(noise.outputs['Fac'], mix.inputs[0])
add = node('ShaderNodeMath', operation='ADD'); L.new(face.outputs['Facing'], add.inputs[0]); L.new(mix.outputs[0], add.inputs[1])
r = ramp([(0, tone(.06, -.01, -.06)), (.28, tone(.07, -.02, -.06)), (.46, tone(.0, .01, -.02)), (.64, tone(-.06, -.02, .08)), (.82, tone(.02, -.01, .02)), (1, tone(.0, .01, .0))])
L.new(add.outputs[0], r.inputs['Fac']); col = r.outputs['Color']
def clouds(scale, detail, twist, seed, lo, hi):
    mp = node('ShaderNodeMapping'); mp.inputs['Location'].default_value = (seed * 7.3, seed * 3.1, seed); mp.inputs['Rotation'].default_value = (.4, .5, .6); mp.inputs['Scale'].default_value = (1, 1.35, 1)
    L.new(tex.outputs['Object'], mp.inputs[0]); z = node('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = scale * P['grain']; z.inputs['Detail'].default_value = detail; z.inputs['Roughness'].default_value = .45
    z.inputs['Distortion'].default_value = twist * P['twist']; L.new(mp.outputs[0], z.inputs['Vector']); m = node('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); m.inputs[1].default_value = lo; m.inputs[2].default_value = hi; L.new(z.outputs['Fac'], m.inputs[0]); return m.outputs[0]
def blend(kind, fac, a, c, amount):
    n = node('ShaderNodeMix', data_type='RGBA', blend_type=kind); k = node('ShaderNodeMath', operation='MULTIPLY'); k.inputs[1].default_value = amount; L.new(fac, k.inputs[0]); L.new(k.outputs[0], n.inputs[0]); L.new(a, n.inputs[6]); n.inputs[7].default_value = (*c, 1); return n.outputs[2]
for c, (sc_, det, tw, seed, lo, hi), am in (((1.28, .86, .92), (.13, 2, 1.4, 1, .46, .68), .9), ((.82, 1.14, .96), (.14, 2, 1.6, 5, .48, .68), .8), ((.80, .95, 1.34), (.12, 2, 1.2, 9, .46, .66), .9), ((1.24, 1.12, .78), (.15, 2, 1.2, 14, .50, .70), .7)):
    col = blend('MULTIPLY', clouds(sc_, det, tw, seed, lo, hi), col, c, am * P['cloud'])
col = blend('MULTIPLY', clouds(.22, 3, 1.8, 20, .46, .72), col, (.66, .66, .68), P['cloud']); col = blend('SCREEN', clouds(.20, 3, 1.6, 27, .50, .74), col, (.30, .29, .28), P['cloud'])
L.new(col, b.inputs['Base Color']); b.inputs['Metallic'].default_value = P['lustre']
b.inputs['Roughness'].default_value = P['rough']; b.inputs['IOR'].default_value = 1.62
b.inputs['Coat Weight'].default_value = P['coat']; b.inputs['Coat Roughness'].default_value = P['coat_rough']; b.inputs['Coat IOR'].default_value = 1.5
b.inputs['Subsurface Weight'].default_value = P['sss']; b.inputs['Subsurface Radius'].default_value = (1., .8, .7); b.inputs['Subsurface Scale'].default_value = 3.
for k, v in (('Thin Film Thickness', P['film']), ('Thin Film IOR', 1.38)):
    if k in b.inputs: b.inputs[k].default_value = v
body.data.materials.clear(); body.data.materials.append(mat)

# lights: each either lights the body or is seen in its polish, so one can be set without the other
def panel(name, d, ang, dist, col, strength, diffuse, glossy):
    d = Vector(d).normalized(); bpy.ops.mesh.primitive_circle_add(vertices=96, radius=dist * math.tan(math.radians(ang)), fill_type='NGON', location=C + d * dist)
    o = bpy.context.object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    k = bpy.data.materials.new(name); k.use_nodes = True; t = k.node_tree; t.nodes.clear()
    e, u = t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeOutputMaterial'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = strength; t.links.new(e.outputs[0], u.inputs[0])
    o.data.materials.append(k); o.visible_camera = False; o.visible_diffuse = diffuse; o.visible_glossy = glossy; o.visible_shadow = False; o.visible_transmission = False
def mirror(x, y):
    """the way the ball's point x, y (of its radius, right and up) sends the eye"""
    z = math.sqrt(1 - x * x - y * y); return (2 * z * x, 2 * z * y, 2 * z * z - 1)
panel('key', mirror(-.185, .455), P['keyang'], 80, (1, .985, .975), P['key'], False, True)
panel('warm', mirror(-.655, -.285), P['warmang'], 80, (1, .90, .74), P['warm'], False, True)
panel('lamp', (-.62, .74, .42), 18, 80, (1, .965, .93), 8.4 * P['sky'], True, False)
panel('fill', (.75, -.35, .55), 34, 80, (.80, .88, 1), .26 * P['fill'], True, False)
panel('under', (.15, -.98, -.10), 24, 80, (.88, .95, 1), 3.4 * P['low'], True, False)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']
tc, sep, rr = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ'), t.nodes.new('ShaderNodeValToRGB')
t.links.new(tc.outputs['Generated'], sep.inputs[0]); mm = t.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY_ADD'; mm.inputs[1].default_value = .5; mm.inputs[2].default_value = .5
t.links.new(sep.outputs['Y'], mm.inputs[0]); t.links.new(mm.outputs[0], rr.inputs['Fac']); e = rr.color_ramp.elements; e[0].position = .0; e[0].color = (.26, .27, .29, 1); e[1].position = 1; e[1].color = (1.0, .97, .94, 1)
x = e.new(.44); x.color = (.12, .12, .13, 1); x = e.new(.60); x.color = (.62, .60, .58, 1)
wn = t.nodes.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 1.7; wn.inputs['Detail'].default_value = 2; wn.inputs['Distortion'].default_value = .5; t.links.new(tc.outputs['Generated'], wn.inputs['Vector'])
wm = t.nodes.new('ShaderNodeMapRange'); wm.inputs[1].default_value = .36; wm.inputs[2].default_value = .66; wm.inputs[3].default_value = 1 - P['env']; wm.inputs[4].default_value = 1 + 1.2 * P['env']; t.links.new(wn.outputs['Fac'], wm.inputs[0])
wx = t.nodes.new('ShaderNodeVectorMath'); wx.operation = 'SCALE'; t.links.new(rr.outputs['Color'], wx.inputs[0]); t.links.new(wm.outputs[0], wx.inputs['Scale']); t.links.new(wx.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = .62

cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 32; co = bpy.data.objects.new('c', cam); co.location = (0, 0, 60); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(P['samples']); sc.cycles.use_denoising = True; sc.cycles.seed = 1
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = int(P['px']); sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = argv[0]
bpy.ops.render.render(write_still=True)
