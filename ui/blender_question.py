"""Renders the new adventurer's question mark (a developer's tool: its picture ships ready-made in ui/art, so players never need
Blender): ui/question_mark.py's shape (Times New Roman's "?", its dot round and in front) as rounded solids, the white swelling out of
the red, with the other ball icons' lamp (ui/blender_icons.py), the sky and the light in front neutral, so the red stays red. Nothing is
drawn on the render afterwards.
  python ui/question_mark.py --shape <shape.npz>
  blender --background --factory-startup --python ui/blender_question.py -- <shape.npz> <out.png> [name=value ...]"""
import math, sys
import bpy, mathutils
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
SHAPE, OUT = a[0], a[1]
# the scene; the material; the colours; how far the red and the white swell, the white's step and the groove round it, the outline's width over
# the game's (the solids are smoothed, which draws them in)
O = dict(size=512, samples=192, world=.40, above='.75,.78,.82', below='.28,.10,.10', key=9, keysize=5, fill=.6, back=.4, coat=.12, coatrough=.24, rough=.6, spec=.02,
         red='.92,0,0', white='.86,.86,.85', dark='.40,0,0', edge=.06, redh=1.1, whiteh=.28, rise=.35, seam=.10, groove=.05, grow=.10)
for s in a[2:]:
    k, v = s.split('=', 1); O[k] = v if isinstance(O[k], str) else float(v)
col = lambda k: np.array([float(x) for x in O[k].split(',')])
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene
Q = np.load(SHAPE); G = len(Q['red']); gs = 34 / G                  # (distances, texels, on a grid over the icon and a texel round it)

def puffed(sd):
    """an inflated form over a flat shape: the height whose curvature is the same everywhere in it"""
    u = None
    for lev in range(5, -1, -1):
        k = 2 ** lev; I = (sd < 0).reshape(G // k, k, G // k, k).mean((1, 3)) > .5; u = np.zeros(I.shape) if u is None else np.repeat(np.repeat(u, 2, 0), 2, 1)
        for _ in range(400):
            t = np.zeros_like(u); t[1:-1, 1:-1] = u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]; u = np.where(I, (t + (k * gs) ** 2) / 4, 0)
    for _ in range(8): u[1:-1, 1:-1] = (u[1:-1, 1:-1] * 4 + u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]) / 8
    return np.sqrt(2 * u.clip(0))

def solid(name, red, white, lift):
    """one mesh: the red's rounded height, the white's added on it; coloured by the white's outline"""
    hr = puffed(red) * O['redh']; w = np.clip(-white / .55, 0, 1); hw = puffed(white) * O['whiteh']
    h = hr + hw + O['rise'] * .25 * (1 - (1 - w) ** 2) * (white < 0) - O['groove'] * np.exp(-((white - .02) / O['seam']) ** 2) * (red < -.2)
    ins = red < 0; n = np.pad(ins, 1); V, fr, bk, C = [], {}, {}, []
    hp = np.pad(h, 1); f = (hp[:-1, :-1] + hp[1:, :-1] + hp[:-1, 1:] + hp[1:, 1:]) / 4; wp = np.pad(white, 1, mode='edge'); wf = (wp[:-1, :-1] + wp[1:, :-1] + wp[:-1, 1:] + wp[1:, 1:]) / 4
    vin = n[:-1, :-1] & n[1:, :-1] & n[:-1, 1:] & n[1:, 1:]; vany = n[:-1, :-1] | n[1:, :-1] | n[:-1, 1:] | n[1:, 1:]
    t = np.clip(.5 - wf / .07, 0, 1); t = t * t * (3 - 2 * t)
    for i, j in zip(*np.nonzero(vany)):
        x, z = j * gs - 1 - 16, -(i * gs - 1 - 16); c = col('red') * (1 - t[i, j]) + col('white') * t[i, j]
        fr[i, j] = len(V); V.append((x / 16, (-f[i, j] if vin[i, j] else 0) / 16 - lift / 16, z / 16)); C.append(c)
        if vin[i, j]: bk[i, j] = len(V); V.append((x / 16, f[i, j] * .6 / 16 - lift / 16, z / 16)); C.append(col('red'))
        else: bk[i, j] = fr[i, j]
    F = []
    for i, j in zip(*np.nonzero(ins)):
        p = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F += [[fr[k] for k in p], [bk[k] for k in p[::-1]]]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    at = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.hstack([np.array(C), np.ones((len(C), 1))]).astype(np.float32).ravel()); me.update()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); me.materials.append(m)
    q = ob.modifiers.new('s', 'SMOOTH'); q.factor = .5; q.iterations = 6
    return ob

m = bpy.data.materials.new('q'); m.use_nodes = True; nt = m.node_tree; L = nt.links.new
p = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
p.inputs['Roughness'].default_value = O['rough']; p.inputs['Coat Weight'].default_value = O['coat']; p.inputs['Coat Roughness'].default_value = O['coatrough']; p.inputs['Specular IOR Level'].default_value = O['spec']
ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'col'
lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; em = nt.nodes.new('ShaderNodeMapRange'); em.interpolation_type = 'SMOOTHSTEP'; L(lw.outputs['Facing'], em.inputs[0])
for i, x in enumerate((1 - O['edge'] * 1.6, 1., 0., 1.)): em.inputs[i + 1].default_value = x
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(em.outputs[0], mx.inputs[0]); L(ca.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*col('dark'), 1); L(mx.outputs[2], p.inputs['Base Color'])
solid('hook', Q['red'] - O['grow'], Q['white'], 0); solid('dot', Q['dot_red'] - O['grow'], Q['dot_white'], 1.0)

cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 2
co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); co_.location = (0, -10, 0); co_.rotation_euler = (math.pi / 2, 0, 0); sc.camera = co_
def light(name, energy, size, loc, colour=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy * 100; l.size = size; l.shape = 'DISK'; l.color = colour
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (-mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('key', O['key'], O['keysize'], (-4.2, -5.2, 5.0)); light('fill', O['fill'], 8, (2, -8, -1), (1, .95, .92)); light('back', O['back'], 3.5, (4.2, 1.6, -4.2), (1, .75, .65))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nw = w.node_tree; bg = nw.nodes['Background']; bg.inputs[1].default_value = O['world']
g = nw.nodes.new('ShaderNodeTexCoord'); sp = nw.nodes.new('ShaderNodeSeparateXYZ'); nw.links.new(g.outputs['Generated'], sp.inputs[0])
mr = nw.nodes.new('ShaderNodeMapRange'); nw.links.new(sp.outputs['Z'], mr.inputs[0]); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1
rp = nw.nodes.new('ShaderNodeValToRGB'); nw.links.new(mr.outputs[0], rp.inputs[0]); rp.color_ramp.elements[0].color = (*col('below'), 1); rp.color_ramp.elements[1].color = (*col('above'), 1); nw.links.new(rp.outputs[0], bg.inputs[0])
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = int(O['samples']); cy.use_denoising = True
r.film_transparent = True; r.resolution_x = r.resolution_y = int(O['size']); r.resolution_percentage = 100
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'
r.filepath = OUT; bpy.ops.render.render(write_still=True)
