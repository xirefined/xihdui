"""Renders a ball model in Blender (a developer's tool: the pictures it makes ship ready-made in ui\\art, so players
never need Blender). Run by Blender, scripts in the .blend disabled:
  blender --background --disable-autoexec --factory-startup <model.blend|.obj> --python ui\\blender_ball.py -- <out.png>
      [size=512] [color=r,g,b] [metallic=1] [roughness=0.35] [ior=1.45] [transmission=0] [key=3] [fill=0.6]
      [object=<name>] [samples=64] [view=front|top] [import=<model.obj>] [clearglass=0|1]
The ball is seen square on (orthographic, filling the picture), on a clear background, lit by a soft key light from
the upper left, a fill from the right and a dim rim, as the game's own shaded balls are. Colours are linear 0-1."""
import math, sys
import bpy

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = args[0]
opt = dict(a.split('=', 1) for a in args[1:])
size = int(opt.get('size', 512))
col = [float(v) for v in opt.get('color', '0.8,0.6,0.2').split(',')]

scene = bpy.context.scene
if not bpy.data.objects:                                   # (an .obj: imported into an empty scene)
    pass
if opt.get('import'):
    bpy.ops.wm.obj_import(filepath=opt['import'])
if opt.get('sphere') == '1':                               # (Blender's own sphere: no model, nothing to credit)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=1.0, location=(0, 0, 0))
meshes = [o for o in scene.objects if o.type == 'MESH']
ball = scene.objects.get(opt['object']) if opt.get('object') else max(meshes, key=lambda o: o.dimensions.length)
if opt.get('sphere') == '1': ball = bpy.context.active_object   # (not the startup scene's cube)
for o in list(scene.objects):                              # only the ball (and nothing else in view)
    if o is not ball and o.type in ('MESH', 'LIGHT', 'CAMERA', 'CURVE', 'EMPTY'):
        o.hide_render = True

# smooth shading (a low-poly model's facets would show in its reflections), subdivided once more when asked
for poly in ball.data.polygons: poly.use_smooth = True
if int(opt.get('subdiv', 0)):
    m = ball.modifiers.new('xi_subd', 'SUBSURF'); m.levels = m.render_levels = int(opt['subdiv'])
# its material: one principled shader, coloured as asked
mat = bpy.data.materials.new('xi_ball'); mat.use_nodes = True
p = next(n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
p.inputs['Base Color'].default_value = (*col, 1)
p.inputs['Metallic'].default_value = float(opt.get('metallic', 1))
p.inputs['Roughness'].default_value = float(opt.get('roughness', 0.35))
p.inputs['IOR'].default_value = float(opt.get('ior', 1.45))
tr = p.inputs.get('Transmission Weight') or p.inputs.get('Transmission')
tr.default_value = float(opt.get('transmission', 0))
ball.data.materials.clear(); ball.data.materials.append(mat)
if 'tint' in opt:                                          # (glass's colour: what it lets through, not its surface)
    p.inputs['Base Color'].default_value = (*[float(v) for v in opt['tint'].split(',')], 1)
if float(opt.get('coat', 0)) > 0:                          # (a clear coat: an enamel's crisp gloss over its colour)
    p.inputs['Coat Weight'].default_value = float(opt['coat'])
    p.inputs['Coat Roughness'].default_value = float(opt.get('coatrough', 0.05))
# a word printed on the ball under its coat (masks=<prefix>: <prefix>_fill.png and _edge.png, the ball's width
# across, seen from the front), and its colour given as passes (albedo=zero|ball|fill|edge: that part white, the rest
# black), which ui\badges.py adds up in each badge's colours (light is linear in a surface's colour). marble= a faint
# marbling in the ball's own colour, bump= a faint unevenness, so it is not a perfect plastic
if opt.get('albedo'):
    nt = mat.node_tree; L = nt.links.new
    def node(kind, **kw):
        n = nt.nodes.new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def op(kind, a, b=None, c=None):
        n = node('ShaderNodeMath', operation=kind)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    tc = node('ShaderNodeTexCoord'); sep = node('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    uv = node('ShaderNodeCombineXYZ')
    L(op('MULTIPLY_ADD', sep.outputs[0], 0.5, 0.5), uv.inputs[0]); L(op('MULTIPLY_ADD', sep.outputs[2], 0.5, 0.5), uv.inputs[1])
    front = op('LESS_THAN', sep.outputs[1], 0.0)
    def mask(name):
        if not opt.get('masks'): return None
        t = node('ShaderNodeTexImage', interpolation='Closest', extension='CLIP')
        t.image = bpy.data.images.load(f"{opt['masks']}_{name}.png"); t.image.colorspace_settings.name = 'Non-Color'
        L(uv.outputs[0], t.inputs['Vector'])
        return op('MULTIPLY', t.outputs['Color'], front)
    fm, em = mask('fill'), mask('edge')
    zero = op('MULTIPLY', front, 0.0)
    fm = fm or zero; em = em or zero
    ballm = op('MAXIMUM', op('SUBTRACT', op('SUBTRACT', 1.0, fm), em), 0.0)
    nz = node('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = float(opt.get('marblescale', 2.5))
    nz.inputs['Detail'].default_value = 6; nz.inputs['Distortion'].default_value = 3.0
    L(tc.outputs['Object'], nz.inputs['Vector'])
    mb = float(opt.get('marble', 0.0))
    marb = op('MULTIPLY_ADD', op('SUBTRACT', nz.outputs['Fac'], 0.5), 2 * mb, 1.0)   # (1 +- marble)
    part = {'zero': zero, 'ball': op('MULTIPLY', ballm, marb), 'fill': fm, 'edge': em}[opt['albedo']]
    gray = node('ShaderNodeCombineXYZ')
    for i in range(3): L(part, gray.inputs[i])
    L(gray.outputs[0], p.inputs['Base Color'])
    if float(opt.get('bump', 0)) > 0:
        bp = node('ShaderNodeBump'); bp.inputs['Strength'].default_value = float(opt['bump'])
        L(nz.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], p.inputs['Normal'])

# camera: orthographic, square on, the ball filling the frame
import mathutils
corners = [ball.matrix_world @ mathutils.Vector(v) for v in ball.bound_box]   # (its bounding box's middle: a model's
c = sum(corners, mathutils.Vector()) / 8                                      #  origin need not be its centre)
r = max(ball.dimensions) / 2
cam = bpy.data.cameras.new('xi_cam'); cam.type = 'ORTHO'; cam.ortho_scale = 2 * r * 1.02
co = bpy.data.objects.new('xi_cam', cam); scene.collection.objects.link(co)
if opt.get('view', 'front') == 'top':
    co.location = (c.x, c.y, c.z + 10 * r); co.rotation_euler = (0, 0, 0)
else:
    co.location = (c.x, c.y - 10 * r, c.z); co.rotation_euler = (math.pi / 2, 0, 0)
scene.camera = co

# lights: a soft key from the upper left (toward the camera), a fill from the right, a rim from behind
def light(name, energy, size_, loc):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size_; l.shape = 'DISK'   # (round highlights)
    o = bpy.data.objects.new(name, l); scene.collection.objects.link(o)
    o.location = loc
    d = c - o.location; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
k = float(opt.get('key', 3)) * 100 * r * r; f = float(opt.get('fill', 0.6)) * 100 * r * r
if opt.get('lights') == 'bands':
    # a label's ball (the item badges): its middle kept even for the word. A wide strip above and a little behind
    # the camera (its reflection a band along the top edge), a soft wide one below (the lower glow), and a dim even
    # front light, so the colour reads but nothing bright lands in the middle
    def strip(name, energy, w, h, loc):
        l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.shape = 'RECTANGLE'; l.size = w; l.size_y = h
        o = bpy.data.objects.new(name, l); scene.collection.objects.link(o); o.location = loc
        d = c - o.location; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    top, bot = float(opt.get('top', 3)), float(opt.get('bottom', 1.2))
    th, bh = float(opt.get('topsize', 1.2)), float(opt.get('bottomsize', 3))   # (their heights: wider, broader bands)
    strip('xi_top', k * top / 3, 8 * r, th * r, (c.x, c.y - 2.2 * r, c.z + 6 * r))
    strip('xi_bottom', k * bot / 3, 8 * r, bh * r, (c.x, c.y - 3 * r, c.z - 5 * r))
    light('xi_front', f * float(opt.get('front', 1.0)), 12 * r, (c.x, c.y - 8 * r, c.z))
elif opt.get('lights') == 'left':
    # a bar's end caps (each a half of the one ball: the left half the bar's left end, the right half its right):
    # its light all from the left, so the left half has the glint and the right stays dim (no rim from behind)
    light('xi_key', k, 5 * r, (c.x - 7 * r, c.y - 4 * r, c.z + 2.5 * r))
    light('xi_fill', f * 0.4, 6 * r, (c.x - 5 * r, c.y - 5 * r, c.z - 3 * r))
    rf = float(opt.get('right', 0))               # (right=: a broad soft light from the front right, the shade side lifted)
    if rf > 0: light('xi_right', f * rf, 14 * r, (c.x + 6 * r, c.y - 6 * r, c.z + 1 * r))
else:
    light('xi_key', k, 4 * r, (c.x - 4 * r, c.y - 5 * r, c.z + 4 * r))
    light('xi_fill', f, 6 * r, (c.x + 6 * r, c.y - 4 * r, c.z - 1 * r))
    light('xi_rim', f * 0.8, 3 * r, (c.x + 2 * r, c.y + 6 * r, c.z + 4 * r))
world = bpy.data.worlds.new('xi_world'); world.use_nodes = True
bg = world.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.25, 0.25, 0.28, 1); bg.inputs['Strength'].default_value = 0.6
if 'world' in opt:                                         # (world=<grey>,<strength>: what the glass reflects and shows)
    wg, ws = (float(v) for v in opt['world'].split(','))
    bg.inputs['Color'].default_value = (wg, wg, wg, 1); bg.inputs['Strength'].default_value = ws
scene.world = world
if float(opt.get('volume', 0)) > 0:                        # (a milky glass: light scattered inside it, in its tint)
    vs = mat.node_tree.nodes.new('ShaderNodeVolumeScatter')
    vs.inputs['Color'].default_value = (*[float(v) for v in opt.get('tint', '1,1,1').split(',')], 1)
    vs.inputs['Density'].default_value = float(opt['volume']) / r
    vs.inputs['Anisotropy'].default_value = float(opt.get('aniso', 0.3))
    mo = next(n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeOutputMaterial')
    mat.node_tree.links.new(vs.outputs[0], mo.inputs['Volume'])

# a label inside the ball (pass=white|black|u|v|one): a flat plane through its middle facing the camera, seen through the
# glass. white and black (an emitting plane, 1 or 0) give how much of a label's colour reaches each pixel and what is
# there anyway; u, v and one (the plane's own coordinates as its brightness, and 1, nothing else lit) give which point of the
# label each pixel sees, bent by the glass. ui\badges.py prints the player's own word on it with these (no font in them)
lp = opt.get('pass')
if lp in ('white', 'black', 'u', 'v', 'one'):
    bpy.ops.mesh.primitive_plane_add(size=2 * r * float(opt.get('labelsize', 1.0)), location=(c.x, c.y - r * float(opt.get('labeldepth', 0.0)), c.z))
    pl = bpy.context.active_object; pl.rotation_euler = (math.pi / 2, 0, 0)
    pm = bpy.data.materials.new('xi_label'); pm.use_nodes = True; nt = pm.node_tree
    for n in list(nt.nodes):
        if n.bl_idname != 'ShaderNodeOutputMaterial': nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    if lp in ('u', 'v'):
        tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); comb = nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(tc.outputs['UV'], sep.inputs[0])
        for i in range(3): nt.links.new(sep.outputs[0 if lp == 'u' else 1], comb.inputs[i])
        nt.links.new(comb.outputs[0], em.inputs['Color'])
    else:
        em.inputs['Color'].default_value = (0, 0, 0, 1) if lp == 'black' else (1, 1, 1, 1)
    out_n = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out_n.inputs['Surface'])
    pl.data.materials.append(pm)

scene.render.engine = 'CYCLES'; scene.cycles.samples = int(opt.get('samples', 64)); scene.cycles.use_denoising = True
scene.cycles.device = 'CPU'
scene.render.film_transparent = True
scene.cycles.film_transparent_glass = opt.get('clearglass', '0') == '1'   # (glass: the world behind it shows through, not clear)
scene.render.resolution_x = scene.render.resolution_y = size; scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'          # (no filmic tone curve: the colours as given)
if opt.get('albedo') and opt.get('rgba') != '1':           # (the colour passes: linear, 16-bit grey; rgba=1: the ball's outline)
    scene.view_settings.view_transform = 'Raw'; scene.render.image_settings.color_depth = '16'
    scene.render.image_settings.color_mode = 'BW'
if lp in ('u', 'v', 'one'):                                # (the coordinates: linear, 16-bit grey (what PIL reads), nothing else lit)
    scene.view_settings.view_transform = 'Raw'; scene.render.image_settings.color_depth = '16'
    if True:
        scene.render.image_settings.color_mode = 'BW'
        for o in scene.objects:
            if o.type == 'LIGHT': o.hide_render = True
        bg.inputs['Strength'].default_value = 0.0
        scene.cycles.use_denoising = False
# Blender writes notes into the PNG it renders (the .blend's path on this PC, the date, the scene, render times): none
# of it belongs in a picture that ships, so the stamps are off and any text left is taken out after the render
for name in dir(scene.render):
    if name.startswith('use_stamp'):
        try: setattr(scene.render, name, False)
        except (AttributeError, TypeError): pass   # (read-only in some versions)
scene.render.filepath = out
bpy.ops.render.render(write_still=True)

def strip_png_text(path):
    """The PNG without its text and Exif chunks; every other chunk, the pixels with them, byte for byte."""
    import struct
    d = open(path, 'rb').read()
    if d[:8] != b'\x89PNG\r\n\x1a\n':
        return
    out_b, i = [d[:8]], 8
    while i < len(d):
        n = struct.unpack('>I', d[i:i + 4])[0]
        if d[i + 4:i + 8] not in (b'tEXt', b'iTXt', b'zTXt', b'eXIf'):
            out_b.append(d[i:i + 12 + n])
        i += 12 + n
    open(path, 'wb').write(b''.join(out_b))

strip_png_text(out)
print('rendered', out)
