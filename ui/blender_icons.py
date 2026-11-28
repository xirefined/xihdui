"""Renders the nameplates' ball icons, all in one scene: the same lamps, sky and material, so they go together (a developer's
tool: its pictures ship ready-made in ui/art, so players never need Blender). Each is one ball (Blender's own icosphere), its
marks sculpted in its own surface and coloured on it; nothing is drawn on the render afterwards.
  blender --background --factory-startup --python ui/blender_icons.py -- <piece> <out.png> [name=value ...]
pieces: dots  white, its border blue, three round dimples across it    info  blue, a white "i" raised on it, outlined
        globe  the Earth, a white M raised on it (shape=<ui/globe_icon.py --shape's file>)
size= the picture's side (the icon's 32 texels), samples=, and any light or piece setting below"""
import math, sys
import bpy, mathutils
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
PIECE, OUT = a[0], a[1]
R = 15.7                                                          # the ball's radius, texels of the 32-texel icon
# the scene: the lamp up and left, a faint light in front, a blue one behind, low right; the sky above and below; the material
O = dict(size=512, samples=192, deg=9, world=.50, above='.42,.66,1', below='.05,.14,.50', key=6.6, keysize=5, fill=.25, back=2.4,
         coat=.42, coatrough=.42, rough=.6, spec=.1, edge0=.62, edge1=.95, navy='.002,.006,.03')
O.update(dict(
    dots=dict(span=12.6, inner=51.9, gap=1.4, depth=.075, foot=.16, white='.74,.82,.94', blue='.010,.13,.42', dots='.010,.12,.40'),
    globe=dict(shape='', sea='.06,.24,.55', land='.20,.45,.14', snow='.85,.88,.92', white='1,1,1', line='.01,.05,.18', lon=-40., lat=-15., dark=.3, ice=99., lift=.06, outline=.6),
    info=dict(blue='.04,.26,.62', white='1,1,1', line='.002,.045,.20', lift=.085, outline=.95, fill=.9))[PIECE])
for s in a[2:]:
    k, v = s.split('=', 1); O[k] = v if isinstance(O[k], str) else float(v)
col = lambda k: np.array([float(x) for x in O[k].split(',')])
def sm(x, lo, hi):
    x = ((x - lo) / (hi - lo)).clip(0, 1); return x * x * (3 - 2 * x)
def over(c, k, m): return c * (1 - m[:, None]) + (col(k) if isinstance(k, str) else k) * m[:, None]

def dots(d):
    span, inner = math.radians(O['span']), math.radians(O['inner']); turn = inner - span - math.radians(O['gap'])
    c = over(np.tile(col('blue'), (len(d), 1)), 'white', 1 - sm(np.arccos((-d[:, 1]).clip(-1, 1)), inner - .010, inner + .010)); h = np.zeros(len(d))
    for k in (-1, 0, 1):                                          # (a cap of the ball: round over, a soft foot where it meets the ball; the outer two end by the border)
        r = np.arccos((d @ np.array([math.sin(k * turn), -math.cos(k * turn), 0.])).clip(-1, 1)) / span; f = O['foot']
        h -= np.sqrt(1 - (r / (1 + f)).clip(0, 1) ** 2) * sm(1 + f - r, 0, 2 * f); c = over(c, 'dots', 1 - sm(r, 1 - .036, 1 + .036))
    return d * (1 + O['depth'] * h)[:, None], c

def puffed(sd):
    """an inflated form over a flat shape (its distance on a grid over the icon): the height whose curvature is the same everywhere in
    it (as ui/question_mark.py's), texels"""
    G, u = len(sd), None
    for lev in range(4, -1, -1):
        k = 2 ** lev; I = (sd < 0).reshape(G // k, k, G // k, k).mean((1, 3)) > .5; u = np.zeros(I.shape) if u is None else np.repeat(np.repeat(u, 2, 0), 2, 1)
        for _ in range(500):
            t = np.zeros_like(u); t[1:-1, 1:-1] = u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]; u = np.where(I, (t + (k * 32 / G) ** 2) / 4, 0)
    for _ in range(6): u[1:-1, 1:-1] = (u[1:-1, 1:-1] * 4 + u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]) / 8
    return u
def sampled(u, x, y):
    """a grid over the icon read at points (texels from its middle)"""
    G = len(u); fx, fy = ((x + 16) * G / 32 - .5).clip(0, G - 2), ((y + 16) * G / 32 - .5).clip(0, G - 2); ix, iy = fx.astype(int), fy.astype(int); fx, fy = fx - ix, fy - iy
    return u[iy, ix] * (1 - fx) * (1 - fy) + u[iy, ix + 1] * fx * (1 - fy) + u[iy + 1, ix] * (1 - fx) * fy + u[iy + 1, ix + 1] * fx * fy
def grid(G=512): return np.meshgrid((np.arange(G) + .5) * 32 / G - 16, (np.arange(G) + .5) * 32 / G - 16)

def info(d):
    def shape(x, y):                                               # (its bar and its dot: texels from the middle, as it is seen)
        x0, x1, y0, y1, rr = -2.48, 2.48, -4.14, 12.34, 1.25; qx, qy = np.abs(x - (x0 + x1) / 2) - (x1 - x0) / 2 + rr, np.abs(y - (y0 + y1) / 2) - (y1 - y0) / 2 + rr
        return np.minimum(np.hypot(qx.clip(0), qy.clip(0)) + np.minimum(np.maximum(qx, qy), 0) - rr, np.hypot(x, y + 9.65) - 2.62)
    x, y = d[:, 0] * R, -d[:, 2] * R; front = d[:, 1] < 0; sd = np.where(front, shape(x, y), 9)
    h = O['lift'] * np.sqrt(2 * sampled(puffed(shape(*grid())), x, y).clip(0)) / 1.7 * front
    c = over(np.tile(col('blue'), (len(d), 1)), 'line', 1 - sm(sd, O['outline'] - .05, O['outline'] + .05)); c = over(c, 'white', 1 - sm(sd, -.05, .05))
    return d + h[:, None] * np.array([0, -1, 0]), c                # (raised toward the viewer, so it keeps its shape)

def globe(d):
    """the Earth (Natural Earth's land, ui/globe_icon.py: turned to face the viewer at lon, lat) with an M raised toward the viewer, white,
    outlined, as the "i" is"""
    Z = np.load(O['shape'])
    lam = Z['land']; Hh, Ww = lam.shape
    th, ph = math.radians(O['lon']), math.radians(O['lat'])
    # (the ball's points in the Earth's frame: the viewer looks along +y; turn about the vertical, then tilt)
    x, y, z = d[:, 0], d[:, 1], d[:, 2]
    y1, z1 = y * math.cos(ph) - z * math.sin(ph), y * math.sin(ph) + z * math.cos(ph)
    lon = np.degrees(np.arctan2(x, -y1)) + O['lon']; lat = np.degrees(np.arcsin(z1.clip(-1, 1)))
    u = (((lon + 180) % 360) / 360 * Ww).astype(int).clip(0, Ww - 1); v = ((90 - lat) / 180 * Hh).astype(int).clip(0, Hh - 1); land = lam[v, u]
    c = col('sea') * (1 - land[:, None]) + col('land') * land[:, None]
    c = c * (1 + O['dark'] * (np.abs(lat[:, None]) / 90 - .3))            # (a little lighter toward the poles)
    ice = sm(np.abs(lat), O['ice'] - 4, O['ice'] + 2); c = over(c, 'snow', ice * .9)
    sd = Z['m']; xr, yr = d[:, 0] * R, -d[:, 2] * R; front = d[:, 1] < 0; s_ = np.where(front, sampled(sd, xr, yr), 9)
    h = O['lift'] * np.sqrt(2 * sampled(puffed(sd), xr, yr).clip(0)) / 1.7 * front
    c = over(c, 'line', 1 - sm(s_, O['outline'] - .05, O['outline'] + .05)); c = over(c, 'white', 1 - sm(s_, -.05, .05))
    return d + h[:, None] * np.array([0, -1, 0]), c

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=int(O['deg']), radius=1)
ball = bpy.context.active_object; me = ball.data
co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(float); d = co / np.linalg.norm(co, axis=1, keepdims=True)
place, colour = dict(dots=dots, info=info, globe=globe)[PIECE](d)
me.vertices.foreach_set('co', place.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
at = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.hstack([colour, np.ones((len(d), 1))]).astype(np.float32).ravel()); me.update()

m = bpy.data.materials.new('ball'); m.use_nodes = True; nt = m.node_tree; L = nt.links.new
p = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
p.inputs['Roughness'].default_value = O['rough']; p.inputs['Coat Roughness'].default_value = O['coatrough']; p.inputs['Specular IOR Level'].default_value = O['spec']
ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'col'
# its very edge, where the ball turns away, navy and not shiny (by the ball, not its marks' own sides)
ge = nt.nodes.new('ShaderNodeNewGeometry'); se = nt.nodes.new('ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], se.inputs[0])
xz = nt.nodes.new('ShaderNodeCombineXYZ'); L(se.outputs['X'], xz.inputs[0]); L(se.outputs['Z'], xz.inputs[1]); ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(xz.outputs[0], ln.inputs[0])
em = nt.nodes.new('ShaderNodeMapRange'); em.interpolation_type = 'SMOOTHSTEP'; L(ln.outputs['Value'], em.inputs[0])
for i, x in enumerate((math.sqrt(1 - (1 - O['edge0']) ** 2), math.sqrt(1 - (1 - O['edge1']) ** 2), 0., 1.)): em.inputs[i + 1].default_value = x
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(em.outputs[0], mx.inputs[0]); L(ca.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*col('navy'), 1); L(mx.outputs[2], p.inputs['Base Color'])
ct = nt.nodes.new('ShaderNodeMath'); ct.operation = 'MULTIPLY_ADD'; L(em.outputs[0], ct.inputs[0]); ct.inputs[1].default_value = -O['coat']; ct.inputs[2].default_value = O['coat']; L(ct.outputs[0], p.inputs['Coat Weight'])
me.materials.clear(); me.materials.append(m)

cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 2 * 16 / R
co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); co_.location = (0, -10, 0); co_.rotation_euler = (math.pi / 2, 0, 0); sc.camera = co_
def light(name, energy, size, loc, colour=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy * 100; l.size = size; l.shape = 'DISK'; l.color = colour
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (-mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('key', O['key'], O['keysize'], (-4.2, -5.2, 5.0)); light('fill', O['fill'], 8, (2, -8, -1), (.75, .87, 1)); light('back', O['back'], 3.5, (4.2, 1.6, -4.2), (.35, .62, 1))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nw = w.node_tree; bg = nw.nodes['Background']; bg.inputs[1].default_value = O['world']
g = nw.nodes.new('ShaderNodeTexCoord'); sp = nw.nodes.new('ShaderNodeSeparateXYZ'); nw.links.new(g.outputs['Generated'], sp.inputs[0])
mr = nw.nodes.new('ShaderNodeMapRange'); nw.links.new(sp.outputs['Z'], mr.inputs[0]); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1
rp = nw.nodes.new('ShaderNodeValToRGB'); nw.links.new(mr.outputs[0], rp.inputs[0]); rp.color_ramp.elements[0].color = (*col('below'), 1); rp.color_ramp.elements[1].color = (*col('above'), 1); nw.links.new(rp.outputs[0], bg.inputs[0])
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = int(O['samples']); cy.use_denoising = True
r.film_transparent = True; r.resolution_x = r.resolution_y = int(O['size']); r.resolution_percentage = 100
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'
r.filepath = OUT; bpy.ops.render.render(write_still=True)
