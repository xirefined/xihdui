"""Renders the nameplates' chest (the nameplate icon sheet's texels 128-160, 32-64, and the small cells) from the game's own chest model
(ROM/8/113.DAT, exported to .glb by xi-tools: docs/BLENDER_ICONS.md), its texture as it is: turned and tilted as the game's icon
(fitted to it), lit by the other icons' lamp, up and left (a developer's tool: the picture ships ready-made in ui/art).
  blender --background --factory-startup --python ui/blender_chest.py -- <113.glb> <out.png> [name=value ...]"""
import math, sys
import bpy, mathutils
a = sys.argv[sys.argv.index('--') + 1:]; GLB, OUT = a[0], a[1]
O = dict(size=512, samples=128, az=125., el=40., fill=.95, key=9., keysize=4., world=1.2, vc=1., tint=0., tr=1., tg=1., tb=1.)    # (the angle fitted to the game's icon)
for s in a[2:]:
    k, v = s.split('='); O[k] = float(v)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=GLB)
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.data.materials]
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.data.materials]: bpy.data.objects.remove(o)
sc = bpy.context.scene
# the materials: the texture times the vertex colours (FFXI colours its models by vertex)
for o in obs:
    for m in o.data.materials:
        if not m or not m.use_nodes: continue
        nt = m.node_tree; p = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
        if not p: continue
        p.inputs['Roughness'].default_value = .7; p.inputs['Specular IOR Level'].default_value = .2
        if O['tint']:                                                # (the texture's grey times a brown)
            link = next((l for l in nt.links if l.to_socket == p.inputs['Base Color']), None)
            mt = nt.nodes.new('ShaderNodeMix'); mt.data_type = 'RGBA'; mt.blend_type = 'MULTIPLY'; mt.inputs[0].default_value = 1; mt.inputs[7].default_value = (O['tr'], O['tg'], O['tb'], 1)
            if link: nt.links.new(link.from_socket, mt.inputs[6]); nt.links.remove(link)
            nt.links.new(mt.outputs[2], p.inputs['Base Color'])
        if O['vc'] and o.data.color_attributes:
            vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = o.data.color_attributes[0].name
            link = next((l for l in nt.links if l.to_socket == p.inputs['Base Color']), None)
            mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
            if link: nt.links.new(link.from_socket, mul.inputs[6]); nt.links.remove(link)
            nt.links.new(vc.outputs['Color'], mul.inputs[7]); nt.links.new(mul.outputs[2], p.inputs['Base Color'])
# its bounds
pts = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)]); mid = (lo + hi) / 2
# the camera: orthographic, round the model by az, above it by el, its frame filled to `fill`
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
az, el = math.radians(O['az']), math.radians(O['el']); d = mathutils.Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
co.location = mid + d * 50; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
bpy.context.view_layer.update()
R = co.matrix_world.to_3x3().inverted(); q = [R @ (p - mid) for p in pts[::max(1, len(pts) // 4000)]]
span = max(max(v.x for v in q) - min(v.x for v in q), max(v.y for v in q) - min(v.y for v in q)); cam.ortho_scale = span / O['fill']
cx = (max(v.x for v in q) + min(v.x for v in q)) / 2; cy = (max(v.y for v in q) + min(v.y for v in q)) / 2
co.location = mid + d * 50 + co.matrix_world.to_3x3() @ mathutils.Vector((cx, cy, 0))
bpy.context.view_layer.update()
# the lamp: up and left of the camera, in front (as the other icons')
def light(name, energy, size, loc):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy * 100 * (span ** 2); l.size = size * span; o = bpy.data.objects.new(name, l); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (mid - loc).to_track_quat('-Z', 'Y').to_euler()
M = co.matrix_world.to_3x3()
light('key', O['key'], O['keysize'], mid + (M @ mathutils.Vector((-4.2, 5.0, 5.2))) / 5.2 * span * 3)
light('fill', O['key'] * .25, 6, mid + (M @ mathutils.Vector((3, -1, 6))) / 6 * span * 3)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = O['world']
r = sc.render; r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(O['samples']); sc.cycles.use_denoising = True
r.film_transparent = True; r.resolution_x = r.resolution_y = int(O['size']); r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'
r.filepath = OUT; bpy.ops.render.render(write_still=True)
print('bounds', lo, hi)
