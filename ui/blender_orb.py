"""Renders the nameplates' "!" in a ball of clear glass (a developer's tool: its pictures ship ready-made in ui/art, so players never need
Blender; docs/BLENDER_ICONS.md). A solid glass ball (Blender's own sphere) that bends the light; in its middle the menus' "!"
(ui/art/exclaim.png, ui/exclaim.py's shape), a rounded solid, lit from up and left as the other ball icons (ui/blender_icons.py) are.
What the glass shows is the room round it, drawn by direction, and what it reflects, drawn the same way. Nothing is drawn on the render
afterwards.
  blender --background --factory-startup --python ui/blender_orb.py -- green|red|yellow <out.png> [name=value ...]"""
import math, os, sys
import bpy, mathutils
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
PIECE, OUT = a[0], a[1]
R = 15.7                                                          # the ball's radius, texels of the 32-texel icon
# the "!": colour, size, turn, thickness, its own glow and lamp. The glass: its index, where its edge begins to darken and to what, how much its
# far side reflects (the "!"'s own faint image in it). The room seen through it: the pale floor's light and where it ends, the dark below and its
# warm and cool sides, the light gathered low right (inside: strength, where, how wide; at the edge; how far its colours part), the edge's paleness
# and flecks, how much it darkens outward. Its reflections: the lamp at its upper left edge (strength, half its length, where, how far it melts
# inward), a thin edge, the sheen over what is inside (strength, width, middle, how sharply it ends)
O = dict(size=512, samples=256, color='', scale=.68, turn=-24, puff=1.0, amb=.10, markkey=7.5, ior=1.45, limb=.96, rimdark=.12, echo=.4,
         top=.22, l0=.17, l1=.30, l2=.22, floorw=.2, see=.006, warm=.012, caustic=1.2, cr=.94, cw=.14, edgelow=1.2, fringe=1.2, pale=.10, fleck=1., shade=.3,
         key=16, hk=.7, ha=58, hr=.95, hd=.14, edgetop=.1, front=1.5, sheenw=.42, atrace='', acx=16., acy=16., flat=9., smooth=22, sx=-.40, sy=.46, cut=.2, tint='', fill=0.)
# the Square Enix ball's own: reflecting strongly (rior) while bending little, so its gloss curves over the E; a stronger sheen; no warm or floor light in its glass (the grey ball inside gives its light), the E's height, a glass that bends less
# (so the E, as large as the game's, keeps its straight sides), the grey ball's size and grey
SE = dict(rior=2.0, front=1.6, warm=0., see=0., top=0., caustic=0., eh=1.3, ior=1.15, core=.95, grey='.28,.28,.29')
O.update(ar=6.69, aw=3.69, ahw=6.41, ahl=6.69, ahead=51., aspan=87., agap=1.5, agreen='.51,.70,.16', aorange='.80,.48,.09', rior=0., eh=1.3, core=.95, grey='.28,.28,.29'); given = set()
for s in a[2:]:
    k, v = s.split('=', 1); given.add(k); O[k] = v if isinstance(O[k], str) else float(v)
# the two arrows' own: their shape (ar to agap), colours and size; flat faces with a rounded edge; the glass the "!" orbs'
ARROWS = dict(ar=7.6, aw=4., ahw=7.4, ahl=11., ahead=45., aspan=180., agap=1.5, agreen='.30,.74,.04', aorange='.95,.42,.02', scale=.6, turn=0., flat=.07, smooth=8)   # (aspan 180: every tail ends at the cut, parallel to the other head)
if PIECE == 'se': O.update({k: v for k, v in SE.items() if k not in given})
if PIECE == 'arrows': O.update({k: v for k, v in ARROWS.items() if k not in given})
rgb = [float(x) for x in (O['color'] or dict(green='0.003,0.60,0.006', yellow='0.003,0.60,0.006', red='0.72,0.004,0.003', se='0,0,0', arrows='0,0,0')[PIECE]).split(',')]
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
lw = nt.nodes.new('ShaderNodeNewGeometry'); se_ = nt.nodes.new('ShaderNodeSeparateXYZ'); L(lw.outputs['Position'], se_.inputs[0]); cx_ = nt.nodes.new('ShaderNodeCombineXYZ'); L(se_.outputs['X'], cx_.inputs[0]); L(se_.outputs['Z'], cx_.inputs[1]); le_ = nt.nodes.new('ShaderNodeVectorMath'); le_.operation = 'LENGTH'; L(cx_.outputs[0], le_.inputs[0]); rr_ = nt.nodes.new('ShaderNodeValToRGB'); L(le_.outputs['Value'], rr_.inputs[0]); rr_.color_ramp.interpolation = 'EASE'; rr_.color_ramp.elements[0].position = O['limb']; rr_.color_ramp.elements[0].color = (1, 1, 1, 1); rr_.color_ramp.elements[1].position = .999; rr_.color_ramp.elements[1].color = (O['rimdark'],) * 3 + (1,)
g = nt.nodes.new('ShaderNodeBsdfGlass'); L(rr_.outputs[0], g.inputs['Color']); g.inputs['IOR'].default_value = O['ior']; g.inputs['Roughness'].default_value = 0
if O['rior']:                                                      # (reflecting as strongly as glass of index rior, while bending light only as ior says)
    gr = nt.nodes.new('ShaderNodeBsdfRefraction'); L(rr_.outputs[0], gr.inputs['Color']); gr.inputs['IOR'].default_value = O['ior']; gr.inputs['Roughness'].default_value = 0
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0; fz = nt.nodes.new('ShaderNodeFresnel'); fz.inputs['IOR'].default_value = O['rior']
    g = nt.nodes.new('ShaderNodeMixShader'); L(fz.outputs[0], g.inputs[0]); L(gr.outputs[0], g.inputs[1]); L(gl.outputs[0], g.inputs[2])
rf = nt.nodes.new('ShaderNodeBsdfRefraction'); rf.inputs['IOR'].default_value = O['ior']; rf.inputs['Roughness'].default_value = 0
geo = nt.nodes.new('ShaderNodeNewGeometry'); mx = nt.nodes.new('ShaderNodeMixShader')
bf = nt.nodes.new('ShaderNodeMath'); bf.operation = 'MULTIPLY'; L(geo.outputs['Backfacing'], bf.inputs[0]); bf.inputs[1].default_value = 1 - O['echo']; L(bf.outputs[0], mx.inputs[0]); L(g.outputs[0], mx.inputs[1]); L(rf.outputs[0], mx.inputs[2])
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
# a room, by where each direction is seen through the ball: a pale floor (seen on top), its end a soft curved line; a dark wall below with a warm side and a cool one
line = O['l0'] + O['l1'] * px_ - O['l2'] * (px_ + .1) ** 2
add(O['top'] * (.18 + .82 * np.exp(-(((px_ + .42) / .70) ** 2 + ((py_ - .55) / .62) ** 2))) * sm(py_ - line, -O['floorw'], O['floorw']) * seen, (1, 1, .99))
add(O['see'] * seen, (1.15, 1, .9)); add(O['warm'] * np.exp(-(((px_ - .55) / .40) ** 2 + ((py_ + .15) / .50) ** 2)) * seen, (1.3, .75, .5)); add(O['warm'] * .7 * np.exp(-(((px_ + .55) / .30) ** 2 + ((py_ + .20) / .35) ** 2)) * seen, (.55, .75, 1.3))
# the lamp behind, up and left: gathered to a soft spot inside, low and right, and to a bright edge there, each colour a little apart
for c, dt in enumerate((-1, 0, 1)):
    rr_c = np.hypot(px_ - .0, py_ + .0); E[..., c] += O['caustic'] * np.exp(-((rr_c - O['cr'] - .005 * dt) / O['cw']) ** 2) * np.exp(-(at(-46) / 34) ** 2) * seen
    E[..., c] += O['edgelow'] * arc(136, 34, 62 + dt * O['fringe'], 6) + O['edgelow'] * .30 * arc(95, 60, 60 + dt * O['fringe'], 7)
add(O['pale'] * sm(b_, .70, 1.0) * seen, (1, .98, .95))
for (ang, w_, k_, c_) in ((150, 9, 1.0, (1, .92, .5)), (182, 8, .8, (.5, .6, 1.1)), (208, 7, .5, (1, .55, .45)), (60, 10, .45, (.9, 1, .6)), (28, 9, .5, (1.1, .85, .6)), (330, 10, .5, (.75, .8, 1.2))):
    add(O['fleck'] * k_ * np.exp(-(np.abs((np.degrees(np.arctan2(py_, px_)) - ang + 180) % 360 - 180) / w_) ** 2) * np.exp(-((b_ - .965) / .03) ** 2) * seen, c_)
# what the glass reflects (its own lamps: a long one that lies along its upper left edge, a faint one at its side)
E2 = np.zeros_like(E); E2[...] = .25 * E
def addr(k, c=(1, 1, 1)): E2[...] += k[..., None] * np.array(c)
# the lamp, up and left: a crescent on the ball, a thin one at its edge; a faint sheen over what is inside
br = np.cos(np.radians(t_) / 2); qx_, qy_ = np.cos(np.radians(f_)) * br, np.sin(np.radians(f_)) * br
qa = np.abs((np.degrees(np.arctan2(qy_, qx_)) - 133 + 180) % 360 - 180) / O['ha']; ww = np.clip(1 - qa ** 2, 0, 1) ** 2.4      # (a crescent bent round the ball, tapering to its ends, sharp outside and melting inward)
addr(O['key'] * O['hk'] * ww * np.where(br > O['hr'], np.exp(-((br - O['hr']) / .03) ** 2), np.exp(-((O['hr'] - br) / O['hd']) ** 1.3)))
for c, dt in enumerate((-1, 0, 1)): E2[..., c] += O['edgetop'] * O['key'] * arc(132, 34, 38 + 1.2 * dt, 10)
addr(O['front'] * np.exp(-(((qx_ - O['sx']) / O['sheenw']) ** 2 + ((qy_ - O['sy']) / (O['sheenw'] * .85)) ** 2)) * (sm(qy_ - O['l0'] - O['l1'] * qx_, -O['cut'], O['cut']) if O['cut'] else 1))
E *= (1 - O['shade'] * sm(b_, .45, .97) * (1 - .85 * np.exp(-(at(-46) / 48) ** 2)) * seen)[..., None]
# coloured glass (the yellow orb: the green "!" in a yellow ball): what is seen through it tinted, and as much light as fill says gathered in it; its reflections stay white
if PIECE == 'yellow' and not O['tint']: O['tint'], O['fill'] = '1,.72,.06', .8
if O['tint']: tc_ = np.array([float(x) for x in O['tint'].split(',')]); E = E * tc_ + O['fill'] * seen[..., None] * tc_
def picture(name, e):
    im = bpy.data.images.new(name, 2 * H, H, float_buffer=True, is_data=True); px = np.ones((H, 2 * H, 4), np.float32); px[..., :3] = e; im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); return im
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; n2 = w.node_tree; bg = n2.nodes['Background']
t1, t2 = n2.nodes.new('ShaderNodeTexEnvironment'), n2.nodes.new('ShaderNodeTexEnvironment'); t1.image = picture('through', E); t2.image = picture('reflected', E2)
lp2 = n2.nodes.new('ShaderNodeLightPath'); mw = n2.nodes.new('ShaderNodeMix'); mw.data_type = 'RGBA'; n2.links.new(lp2.outputs['Is Transmission Ray'], mw.inputs[0]); n2.links.new(t2.outputs[0], mw.inputs[6]); n2.links.new(t1.outputs[0], mw.inputs[7]); n2.links.new(mw.outputs[2], bg.inputs[0])
if PIECE != 'se':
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
    if PIECE == 'arrows':
        # two arrows chasing round the middle, a half turn apart, fitted to the game's: each a band round one circle ending in a triangular
        # head (wide, on a short stem); each tail cut along a line parallel to the other head's inner edge (tip to inner barb), agap away from it (texels of the
        # 32-texel icon: the circle's radius, the band's width, the head's half width and length, where the head begins, degrees
        # counter-clockwise from the right)
        def head(a):
            return O['ar'] * math.cos(a), -O['ar'] * math.sin(a), -math.sin(a), -math.cos(a), math.cos(a), -math.sin(a)
        def arrows(dx, dy):
            out = []
            for k in (0, 1):
                a, b = math.radians(O['ahead'] + 180 * k), math.radians(O['ahead'] + 180 * (1 - k))
                ex, ey, tx, ty, nx, ny = head(a); u = (dx - ex) * tx + (dy - ey) * ty; v = (dx - ex) * nx + (dy - ey) * ny
                hd = (u >= 0) & (u <= O['ahl']) & (np.abs(v) <= O['ahw'] * (1 - u / O['ahl']))
                band = (np.abs(np.hypot(dx, dy) - O['ar']) < O['aw'] / 2) & (((a - np.arctan2(-dy, dx)) % (2 * math.pi)) <= math.radians(O['aspan']))   # (aspan degrees behind the head)
                ox, oy, otx, oty, onx, ony = head(b); T = np.array([ox + O['ahl'] * otx, oy + O['ahl'] * oty]); d = np.array([ox - O['ahw'] * onx, oy - O['ahw'] * ony]) - T
                d /= np.hypot(*d); nrm = np.array([-d[1], d[0]])
                if (np.array([ox, oy]) - T) @ nrm > 0: nrm = -nrm
                out.append((hd | band) & (((dx - T[0]) * nrm[0] + (dy - T[1]) * nrm[1]) >= O['agap']))   # (the head's inner barb too: the heads meet in the middle)
            return out
        if O['atrace']:                                                 # (traced: masks over the 32-texel cell, and the half turn's middle)
            T_ = np.load(O['atrace']); n_ = T_.shape[1]; cx_, cy_ = O['acx'], O['acy']
            ii = ((cy_ - Zz * 15.6 / O['scale']) * n_ / 32).astype(int).clip(0, n_ - 1); jj = ((cx_ + X * 15.6 / O['scale']) * n_ / 32).astype(int).clip(0, n_ - 1)
            g_, o_ = T_[0][ii, jj], T_[1][ii, jj]
        else: g_, o_ = arrows(X * 15.6 / O['scale'], -Zz * 15.6 / O['scale'])
        marks = [(g_, [float(x) for x in O['agreen'].split(',')]), (o_, [float(x) for x in O['aorange'].split(',')])]
    else: marks = [(ins, rgb)]
    obs = []
    for ins, rgb in marks:
        c_ = None
        for lev in range(4, -1, -1):
            k = 2 ** lev; I = ins.reshape(G // k, k, G // k, k).mean((1, 3)) > .5; c_ = np.zeros(I.shape) if c_ is None else np.repeat(np.repeat(c_, 2, 0), 2, 1)
            for _ in range(400):
                t = np.zeros_like(c_); t[1:-1, 1:-1] = c_[:-2, 1:-1] + c_[2:, 1:-1] + c_[1:-1, :-2] + c_[1:-1, 2:]; c_ = np.where(I, (t + (k * gs) ** 2) / 4, 0)
        h = np.minimum(np.sqrt(2 * c_.clip(0)) * O['puff'], O['flat']); f = np.zeros((G + 1, G + 1))   # (flat: a plateau, its edge rounded)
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
        q = ob.modifiers.new('r', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = .006; q = ob.modifiers.new('s', 'SMOOTH'); q.factor = .5; q.iterations = int(O['smooth'])
        for nn in ('r', 's'): bpy.ops.object.modifier_apply(modifier=nn)
        for p in ob.data.polygons: p.use_smooth = True
        mk = bpy.data.materials.new('mark'); mk.use_nodes = True; p = next(x for x in mk.node_tree.nodes if x.bl_idname == 'ShaderNodeBsdfPrincipled')
        p.inputs['Base Color'].default_value = (*rgb, 1); p.inputs['Roughness'].default_value = .30; p.inputs['Specular IOR Level'].default_value = .6
        p.inputs['Emission Color'].default_value = (*rgb, 1); p.inputs['Emission Strength'].default_value = O['amb']; ob.data.materials.append(mk)
        obs.append(ob)
else:
    # Square Enix's E (the logo's: its outline and colours as the logo's own SVG has them, black and #e20a16), a plain picture: laid on a
    # grey ball inside the glass, straight from the front, so it keeps its outline and its colours (no light on it); the ball lit as a
    # ball is, so it reads round
    EW, EH = 479.9, 570.9                                          # (the E's box; its stem and arms, and the red bar, in the logo's units)
    INK = [(0, 124.1, 0, 570.9), (0, 479.9, 0, 99.3), (0, 479.9, 463.4, 570.9)]; BAR = (231.7, 438.6, 223.4, 331.0)
    PX = 1024; S_ = 4; yy, xx = (np.mgrid[0:PX * S_, 0:int(PX * EW / EH) * S_] + .5) / S_ * EH / PX
    def cover(boxes): return np.any([(xx >= a0) & (xx < a1) & (yy >= b0) & (yy < b1) for a0, a1, b0, b1 in boxes], 0).astype(np.float32)
    ink, bar = cover(INK), cover([BAR]); hh, ww = ink.shape
    shrink = lambda m: m.reshape(hh // S_, S_, ww // S_, S_).mean((1, 3))
    ink, bar = shrink(ink), shrink(bar); red = np.array([0xe2, 0x0a, 0x16]) / 255.; red = np.where(red < .04045, red / 12.92, ((red + .055) / 1.055) ** 2.4)
    al = np.maximum(ink, bar); rgbE = (bar[..., None] * red) / np.maximum(al, 1e-6)[..., None]
    pe = bpy.data.images.new('E', ww // S_, hh // S_, alpha=True, float_buffer=True); px_e = np.dstack([rgbE, al])[::-1].astype(np.float32); pe.pixels.foreach_set(px_e.ravel()); pe.update(); pe.pack()
    h_ = O['eh']; w_ = h_ * EW / EH
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=O['core']); ob = bpy.context.active_object
    for p in ob.data.polygons: p.use_smooth = True
    mk = bpy.data.materials.new('core'); mk.use_nodes = True; nt = mk.node_tree; L_ = nt.links.new
    p = next(x for x in nt.nodes if x.bl_idname == 'ShaderNodeBsdfPrincipled'); o_ = next(x for x in nt.nodes if x.bl_idname == 'ShaderNodeOutputMaterial')
    p.inputs['Base Color'].default_value = (*[float(x) for x in O['grey'].split(',')], 1); p.inputs['Roughness'].default_value = .45; p.inputs['Specular IOR Level'].default_value = .3
    tc = nt.nodes.new('ShaderNodeTexCoord'); se_ = nt.nodes.new('ShaderNodeSeparateXYZ'); L_(tc.outputs['Object'], se_.inputs[0])
    ux = nt.nodes.new('ShaderNodeMath'); ux.operation = 'MULTIPLY_ADD'; L_(se_.outputs['X'], ux.inputs[0]); ux.inputs[1].default_value = 1 / w_; ux.inputs[2].default_value = .5
    uy = nt.nodes.new('ShaderNodeMath'); uy.operation = 'MULTIPLY_ADD'; L_(se_.outputs['Z'], uy.inputs[0]); uy.inputs[1].default_value = 1 / h_; uy.inputs[2].default_value = .5
    cv = nt.nodes.new('ShaderNodeCombineXYZ'); L_(ux.outputs[0], cv.inputs[0]); L_(uy.outputs[0], cv.inputs[1])
    t_ = nt.nodes.new('ShaderNodeTexImage'); t_.image = pe; t_.extension = 'CLIP'; t_.interpolation = 'Cubic'; L_(cv.outputs[0], t_.inputs['Vector'])
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'LESS_THAN'; L_(se_.outputs['Y'], fr.inputs[0]); fr.inputs[1].default_value = 0     # (on the front half only)
    am = nt.nodes.new('ShaderNodeMath'); am.operation = 'MULTIPLY'; L_(t_.outputs['Alpha'], am.inputs[0]); L_(fr.outputs[0], am.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission'); L_(t_.outputs['Color'], em.inputs['Color']); mx_ = nt.nodes.new('ShaderNodeMixShader')
    L_(am.outputs[0], mx_.inputs[0]); L_(p.outputs[0], mx_.inputs[1]); L_(em.outputs[0], mx_.inputs[2]); L_(mx_.outputs[0], o_.inputs['Surface']); ob.data.materials.append(mk); obs = [ob]
only = bpy.data.collections.new('only'); [only.objects.link(o) for o in obs]     # (its lamps light it alone: in the glass they would show)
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
