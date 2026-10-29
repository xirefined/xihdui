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
meshes = [o for o in scene.objects if o.type == 'MESH']
ball = scene.objects.get(opt['object']) if opt.get('object') else max(meshes, key=lambda o: o.dimensions.length)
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
light('xi_key', k, 4 * r, (c.x - 4 * r, c.y - 5 * r, c.z + 4 * r))
light('xi_fill', f, 6 * r, (c.x + 6 * r, c.y - 4 * r, c.z - 1 * r))
light('xi_rim', f * 0.8, 3 * r, (c.x + 2 * r, c.y + 6 * r, c.z + 4 * r))
world = bpy.data.worlds.new('xi_world'); world.use_nodes = True
bg = world.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.25, 0.25, 0.28, 1); bg.inputs['Strength'].default_value = 0.6
scene.world = world

scene.render.engine = 'CYCLES'; scene.cycles.samples = int(opt.get('samples', 64)); scene.cycles.use_denoising = True
scene.cycles.device = 'CPU'
scene.render.film_transparent = True
scene.cycles.film_transparent_glass = opt.get('clearglass', '0') == '1'   # (glass: the world behind it shows through, not clear)
scene.render.resolution_x = scene.render.resolution_y = size; scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'          # (no filmic tone curve: the colours as given)
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print('rendered', out)
